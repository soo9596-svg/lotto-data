# 동행복권 연금복권720+ 당첨번호를 모아 docs/pension.json 으로 쓴다. 표준 라이브러리만 쓴다.
# 동행복권 결과 화면이 부르는 목록 주소 하나가 1회부터 전부 준다.
import json, os, time, urllib.request, datetime as dt

URL = 'https://www.dhlottery.co.kr/pt720/selectPstPt720WnList.do'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'pension.json')
HEAD = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.dhlottery.co.kr/pt720/result'}


def main():
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers=HEAD), timeout=30) as r:
                lst = json.loads(r.read().decode('utf-8'))['data']['result']
            break
        except Exception as e:
            print('  다시 받기', e)
            time.sleep(3 + i * 5)
    else:
        raise SystemExit('받기 실패')
    rows = []
    for x in lst:
        d, g, n, b = x['psltRflYmd'], int(x['wnBndNo']), x['wnRnkVl'], x['bnsRnkVl']
        assert 1 <= g <= 5 and len(n) == 6 and n.isdigit() and len(b) == 6 and b.isdigit(), x
        # [회차, 날짜, 1등 조, 1등 여섯 자리, 보너스 여섯 자리]
        rows.append([int(x['psltEpsd']), d[:4] + '-' + d[4:6] + '-' + d[6:], g, n, b])
    rows.sort()
    nums = [r[0] for r in rows]
    if nums != list(range(1, nums[-1] + 1)):
        raise SystemExit('빠진 회차 있음')
    if os.path.exists(OUT) and json.load(open(OUT, encoding='utf-8'))['last'] == nums[-1]:
        print('새 회차 없음', nums[-1])
        return
    now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)
    out = {'updated': now.strftime('%Y-%m-%d %H:%M'), 'source': '동행복권 추첨결과', 'last': nums[-1], 'draws': rows}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print('저장', len(rows), '회 /', rows[-1])


if __name__ == '__main__':
    main()
