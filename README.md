# 우아해수욕장 (wooabeach)

전국 해수욕장 이용객(2015~2025)·순위·개장 폐장일 정적 사이트(약 370페이지). https://wooabeach.wooahouse.com
- 출처(공공데이터포털, 해양수산부): 15056088 해수욕장 이용객 현황(연 1회, 다음 2027-07), 15056091 해수욕장 개폐장 일정(연 1회, 다음 2027-10, xlsx — **다운로드 한도로 대기 중이면 data/raw/15056091*.xlsx 를 넣고 build_data 재실행하면 개폐장 블록·/schedule/ 이 자동 생성됨**).
- `scripts/fetch_file.py {ID}` → data/raw(gitignore) → `scripts/build_data.py` → `scripts/build_site.py` → `scripts/check_site.py`.
- 이용객은 지자체 집계라 방식 차이·개장 기간 영향이 있다고 페이지에 명시. 동명 해수욕장은 이름-시군구 슬러그.
- NAVER_TOKEN(`scripts/common.py`)은 사용자에게 받아서 채울 것.
