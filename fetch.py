# 동행복권 로또 6/45 당첨결과를 모아 docs/lotto.json 으로 쓴다.
# 이미 받아 둔 회차는 그대로 두고 새 회차만 더 받는다. 표준 라이브러리만 쓴다.
import json, os, sys, time, urllib.request, urllib.parse, datetime as dt

URL = 'https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'lotto.json')
HEAD = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.dhlottery.co.kr/lt645/result'}


def page(top):
    """top 회부터 아래로 10개를 받는다."""
    q = urllib.parse.urlencode({'srchDir': 'center', 'srchLtEpsd': top})
    for i in range(3):
        try:
            req = urllib.request.Request(URL + '?' + q, headers=HEAD)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode('utf-8'))['data']['list'] or []
        except Exception as e:
            print('  다시 받기', top, e)
            time.sleep(2 + i * 3)
    raise SystemExit('받기 실패 %s' % top)


def row(x):
    nums = sorted(int(x['tm%dWnNo' % i]) for i in range(1, 7))
    assert len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums)
    d = x['ltRflYmd']
    # [회차, 날짜, 번호 6개, 보너스, 1등 수, 1등 1인 금액, 2등 수, 2등 금액, 3등 금액]
    return [int(x['ltEpsd']), d[:4] + '-' + d[4:6] + '-' + d[6:], nums, int(x['bnsWnNo']),
            int(x['rnk1WnNope'] or 0), int(x['rnk1WnAmt'] or 0),
            int(x['rnk2WnNope'] or 0), int(x['rnk2WnAmt'] or 0), int(x['rnk3WnAmt'] or 0)]


def main():
    old = {}
    if os.path.exists(OUT):
        for r in json.load(open(OUT, encoding='utf-8'))['draws']:
            old[r[0]] = r
    # 기대 회차: 2002-12-07 1회, 매주 토요일
    now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)
    guess = (now.date() - dt.date(2002, 12, 7)).days // 7 + 1
    have = max(old) if old else 0
    # 'center' 는 준 회차를 가운데 두고 10개를 준다. 아직 없는 회차면 빈 목록.
    e = guess + 1
    got = dict(old)
    while e >= 1:
        lst = page(e)
        if not lst:
            e -= 1
            continue
        eps = [int(x['ltEpsd']) for x in lst]
        for x in lst:
            got[int(x['ltEpsd'])] = row(x)
        low = min(eps)
        if low <= 1 or (have and low <= have):
            break
        e = max(1, low - 5)
    nums = sorted(got)
    miss = [n for n in range(1, nums[-1] + 1) if n not in got]
    if miss:
        raise SystemExit('빠진 회차 %s' % miss[:20])
    draws = [got[n] for n in nums]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out = {'updated': now.strftime('%Y-%m-%d %H:%M'), 'source': '동행복권 추첨결과', 'last': nums[-1], 'draws': draws}
    s = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    # 번호가 먼저 나오고 당첨금은 나중에 채워진다. 회차가 같아도 내용이 바뀌었으면 다시 쓴다.
    if old and all(got[n] == old.get(n) for n in nums):
        print('새 회차 없음', nums[-1])
        return
    open(OUT, 'w', encoding='utf-8').write(s)
    print('저장', len(draws), '회 /', nums[-1], '회', draws[-1][1], '/', len(s) // 1024, 'KB')


if __name__ == '__main__':
    main()
