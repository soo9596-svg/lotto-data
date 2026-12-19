"""로또수첩 '일요일 아침 결과' 알림 보내기. 일요일 아침 GitHub 자동 작업이 돌린다.

1. docs/lotto.json 에서 마지막 회차를 본다 (어제 토요일 추첨이 아니면 보내지 않는다).
2. 알림 신청자와 그 회차에 저장한 번호를 Cloudflare(ALERT_URL/list?round=N)에서 받는다. 익명 키와 번호뿐이다.
3. 사람마다 가장 좋은 등수를 셈해 앱인토스 대량 발송 API 로 보낸다 (mTLS 인증서, 밤 9시~아침 8시는 토스가 보류).

환경변수: ALERT_URL, LIST_TOKEN, MTLS_CERT, MTLS_KEY (PEM 글자 그대로), TEMPLATE_CODE
  python notify.py --dry    보내지 않고 보낼 내용만 찍는다
  python notify.py --check  인증서가 토스 서버에 먹는지만 본다 (메시지 안 보냄)
  python notify.py --force  어제 추첨이 아니어도 마지막 회차로 보낸다 (손으로 시험할 때)
"""
import datetime as dt
import json
import os
import sys
import tempfile

import requests

SEND_API = "https://apps-in-toss-api.toss.im/api-partner/v1/apps-in-toss/messenger/send-bulk-message"
VERIFY_API = "https://apps-in-toss-api.toss.im/api-partner/v1/apps-in-toss/users/anon-key/verify"
DRY = "--dry" in sys.argv or "--check" in sys.argv
CHECK = "--check" in sys.argv
FORCE = "--force" in sys.argv
RANK = ["낙첨", "1등", "2등", "3등", "4등", "5등"]


STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state", "sent.json")


def sent():
    """마지막으로 알림을 보낸 회차. PC 예약과 GitHub 예비 예약이 겹쳐도 두 번 보내지 않는다."""
    try:
        return json.load(open(STATE, encoding="utf-8"))["last"]
    except (OSError, ValueError, KeyError):
        return None


def mark(v):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump({"last": v}, open(STATE, "w", encoding="utf-8"))


def now_kst():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def rank(g, d):
    hit = len(set(g) & set(d[2]))
    if hit == 6:
        return 1
    if hit == 5:
        return 2 if d[3] in g else 3
    return {4: 4, 3: 5}.get(hit, 0)


def result_text(games, d):
    """알림 내용 '제{round}회 내 번호는 {res}이에요.' 의 res. 예: '3등 당첨', '5등 2게임 당첨', '낙첨'. 번호가 없으면 None(안 보냄)"""
    if not games:
        return None
    rs = [rank(g, d) for g in games]
    won = [r for r in rs if r]
    if not won:
        return "낙첨"
    best = min(won)
    n = rs.count(best)
    return "%s %d게임 당첨" % (RANK[best], n) if n > 1 else "%s 당첨" % RANK[best]


def cert_files(d):
    cf, kf = os.path.join(d, "c.pem"), os.path.join(d, "k.pem")
    open(cf, "w").write(os.environ["MTLS_CERT"].strip() + "\n")
    open(kf, "w").write(os.environ["MTLS_KEY"].strip() + "\n")
    return cf, kf


def check():
    with tempfile.TemporaryDirectory() as d:
        try:
            r = requests.post(VERIFY_API, json={"anonKey": "check-only"}, headers={"x-anon-key": "check-only"},
                              cert=cert_files(d), timeout=30)
        except requests.exceptions.SSLError as e:
            print("인증서 실패(TLS):", str(e)[:200])
            sys.exit(1)
        print("토스 서버 응답 HTTP", r.status_code, r.text[:300])
        if r.status_code in (401, 403):
            sys.exit(1)


def main():
    if not os.environ.get("MTLS_CERT") or not os.environ.get("LIST_TOKEN"):
        print("비밀값(MTLS_CERT·LIST_TOKEN 등)이 아직 없어 건너뜀")
        return
    if CHECK:
        check()
    j = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "lotto.json"), encoding="utf-8"))
    d = j["draws"][-1]
    today = (dt.datetime.utcnow() + dt.timedelta(hours=9)).date()
    if not FORCE and d[1] != str(today - dt.timedelta(days=1)):
        print("어제 추첨 결과가 아님:", d[0], d[1], "/ 오늘", today)
        if not CHECK:
            sys.exit(1)  # 자료가 늦게 들어온 것. 자동 작업을 빨간불로 남겨 알게 한다
        return
    if not FORCE and not DRY:
        if sent() == d[0]:
            print("제%d회는 이미 보냄" % d[0])
            return
        if not 8 <= now_kst().hour < 21:
            print("보낼 시간(8~21시)이 아님", now_kst())
            return
    r = requests.get(os.environ["ALERT_URL"].rstrip("/") + "/list?round=%d" % d[0],
                     headers={"Authorization": "Bearer " + os.environ["LIST_TOKEN"]}, timeout=30)
    r.raise_for_status()
    people = r.json()["subs"]
    print("제%d회 (%s) 신청 %d명" % (d[0], d[1], len(people)))
    ctx = []
    for p in people:
        res = result_text(p["games"], d)
        if not res:
            continue  # 그 회차에 저장한 번호가 없는 사람에게는 보내지 않는다
        ctx.append({"anonKey": p["anonKey"], "context": {"round": str(d[0]), "res": res}})
    tally = {}
    for c in ctx:
        tally[c["context"]["res"]] = tally.get(c["context"]["res"], 0) + 1
    print("  ", tally)
    if DRY:
        return
    if not ctx:
        mark(d[0])
        return
    with tempfile.TemporaryDirectory() as tmp:
        cf, kf = cert_files(tmp)
        code = os.environ.get("TEMPLATE_CODE", "lotto-research-result")
        for i in range(0, len(ctx), 2500):
            r = requests.post(SEND_API, json={"templateSetCode": code, "contextList": ctx[i:i + 2500]},
                              cert=(cf, kf), timeout=60)
            jj = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            s = jj.get("success") or {}
            print("  보냄 HTTP", r.status_code, jj.get("resultType"), "메시지", s.get("msgCount"), "푸시", s.get("sentPushCount"),
                  (jj.get("error") or ""))
            if r.status_code >= 400 or jj.get("resultType") != "SUCCESS":
                sys.exit(1)
            mark(d[0])  # 한 묶음이라도 나갔으면 다시 보내지 않는다


if __name__ == "__main__":
    main()
