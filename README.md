# lotto-data

로또 6/45 회차별 당첨결과를 모아 두는 곳. 미니앱 '로또연구소'가 읽는다.

- 자료: `docs/lotto.json` (GitHub Pages 로 열림)
- 출처: 동행복권 추첨결과
- 갱신: 토요일 밤과 일요일·월요일에 GitHub Actions 가 `fetch.py` 를 돌린다.
- 한 줄: `[회차, 날짜, [번호 6개], 보너스, 1등 수, 1등 1인 금액, 2등 수, 2등 1인 금액, 3등 1인 금액]`

## 연금복권720+ (2026-12-15 추가)
- 자료: `docs/pension.json`, 수집 `pension.py` (목요일 밤·금요일 아침)
- 한 줄: `[회차, 날짜, 1등 조, '1등 여섯 자리', '보너스 여섯 자리']`

## 일요일 결과 알림
- `notify.py` + `.github/workflows/notify.yml` (일요일 09:30). 비밀값 ALERT_URL·LIST_TOKEN·MTLS_CERT·MTLS_KEY 가 없으면 건너뛴다.
- 신청 목록은 Cloudflare `lotto-note` (shop-engine `10. 로또수첩 서버(Cloudflare)`).
