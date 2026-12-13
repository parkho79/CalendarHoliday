# CalendarHoliday

MyCalendar 앱(안드로이드 캘린더 앱)이 표시하는 공휴일 데이터의 **단일 소스**입니다. 여기서
생성한 JSON을 커밋·푸시하면 그게 곧 배포입니다 — `main` 브랜치의 `holiday_list_{code}.json`이
`raw.githubusercontent.com`을 통해 MyCalendar 앱에 그대로 서빙됩니다.

## 저장소 역할

- **여기(CalendarHoliday)** — 생성. `update_holidays.py`로 만들고 push하는 곳은 여기뿐입니다.
- **MyCalendar** (`github.com/parkho79/MyCalendar`) — 소비자. 이 저장소가 생성한 데이터를
  두 경로로 받습니다.
  1. **빌드 시점 번들**: MyCalendar 저장소의 `sync_holidays_from_calendarholiday.py`가 여기
     결과물을 복사해서 `app/src/main/assets/holidays/`에 커밋 — APK에 포함되어 오프라인
     최초 실행에도 즉시 표시됨(214개국 합쳐 gzip 기준 약 170KB, 압축 전 약 4MB).
  2. **런타임 갱신**: 앱의 `HolidayListInstaller`가 `raw.githubusercontent.com/parkho79/
     CalendarHoliday/main/holiday_list_{code}.json`을 ETag 조건부 GET으로 주기적으로 확인해서,
     앱 업데이트 없이도 이미 설치된 사용자에게 최신 데이터를 반영합니다.

과거엔 MyCalendar 저장소에도 별도 생성 스크립트가 있어서 두 저장소 내용이 손으로 맞춰야 하는
상태였고, 실제로 어긋난 적이 있었습니다(2026-09-10, 한국 데이터 8개 항목 차이). 지금은 생성이
여기 한 곳뿐이라 그런 어긋남이 구조적으로 불가능합니다.

## 데이터 생성 방법

`generate_holidays.command`(Mac) 또는 `generate_holidays.bat`(Windows)를 더블클릭하면
python3/`requests` 설치를 확인한 뒤 `update_holidays.py`를 실행하고, 끝나면 **OK/NOK**를
표시하고 아무 키나 누르면 창이 닫힙니다(214개국 전체).

터미널에서 직접 `python3 update_holidays.py`를 실행할 때는 국가 코드를 인자로 줘서 그
나라들만 처리할 수 있습니다(예: `python3 update_holidays.py kr pe`) — 정정 하나 검증하려고
매번 214개국 API를 전부 호출할 필요 없게. 인자 없이 실행하면 기존대로 전체를 처리합니다.

내부적으로:

- **Nager.Date**(date.nager.at, 무료·키 불필요) 지원국 중 54개국은 이걸 우선 사용합니다.
  `global == true && "Public" in types`만 채택해서, 문화적 기념일(밸런타인데이, 부활절 등)이
  섞여 들어오는 걸 막습니다. 단, Nager가 실제로는 전국 공휴일인데 `global: false`로 잘못
  분류해둔 경우가 있음을 2026-09-12에 38개국 전수 확인으로 발견함(영국 New Year's Day, 호주
  Anzac Day) — 이런 것과 Nager 원본에 아예 없는 항목(중국 청명절)은 `holiday_corrections.json`
  으로 보정한다.
- **수기 원본(`manual/{code}.json`)** 151개국(`in`, `eg`, `ph`, `uy` + 2026-12-14 7차 작은 나라·해외 영토 54개 + 6차 `fj`·`mu`·`sr`·`gy`·`bi`·`cf`·`gw`·`tg`·`tl`·`bf`·`bj`·`dj`·`er`·`gm`·`gn`·`km`·`ml`·`mr`·`ne`·`sl`·`so`·`ss`·`td`·`ga` + 5차 `ma`·`dz`·`tn`·`jo`·`kw`·`bh`·`om`·`gh`·`ug`·`et`·`cm`·`sn`·`bn`·`mv`·`kg`·`sd`·`ye` + 4차 `tt`·`np`·`mm`·`tz`·`tj`·`tm`·`rw`·`lb`·`iq`·`ly`·`af`·`ps` + 3차 `by`·`mn`·`kh`·`la`·`mo`·`cu`·`jm`·`ht`·`ao`·`mz`·`zw`·`zm`·`na`·`bw`·`bs`·`mg`·`ci` + `ec`·`bo`·`py`·`ve`·`cr`·`pa`·`gt`·`do`·`hn`·`md`·`am`·`rs`·`me`·`pk`·`ng`·`kz`·`uz`·`az`·`al`·`ba`·`mk`·`ke`·`qa` — 2026-12-14 추가분 147개국은 Nager가 크게 틀려 `make_manual_from_pyholidays.py`로 python holidays에서 생성, python holidays 새 버전이 나오면 다시 생성해 diff를 본다): 정부 공식 목록을 사람이 옮겨 적은
  파일이 소스입니다. 두 소스가 실제 쉬는 날과 크게 어긋나 정정 규칙이 원본보다 많아질 나라에 씁니다
  (인도: 매년 DoPT 고시, 이집트: 총리령 이동·이드 연장, 필리핀: 매년 대통령 포고, 우루과이: 월요일 이동 법).
  각 파일 `_source`에 근거가 있고, `"estimated": true`는 정부 발표 전 값입니다(생성 결과에는 안 들어감).
  매년 새 고시가 나오면 이 파일을 고칩니다.
- Nager 미지원 또는 데이터 결측 9개국(`tw`, `th`, `my`, `il`, `sa`, `ae`, `vn`, `bd`, `lk` — bd·lk는 2026-12-14 추가, Google이 2021~2027만 줌)은
  Google Calendar 공휴일 캘린더 API로 생성합니다. `.google_api_key` 파일(이 저장소 루트,
  git 추적 제외)이나 `GOOGLE_API_KEY` 환경변수에 키가 있어야 합니다. 키가 없으면 이 9개국만
  건너뜁니다. (`vn`은 Nager 자체 지원국이지만 음력 공휴일(뗏, 훙브엉기념일)이 통째로 빠져
  있어 2026-09-11에 여기로 옮김 — 다른 음력 국가(중국/홍콩)는 Nager에 정상 반영되어 있어
  베트남만의 결측으로 확인됨.)
- 두 소스 모두 놓치는 예외(그해에만 지정된 임시공휴일, 특정 대체공휴일 등), 원본이 실제로는
  공휴일이 아닌데 진짜 공휴일과 모든 필드가 동일하게 태깅되어 있어 자동으로 못 거르는 항목,
  특정 연도부터만 제정된 공휴일을 소스가 모든 연도에 동일하게 보여주는 경우, 소스가 특정
  연도 하나만 날짜를 잘못 계산한 경우는 전부 `holiday_corrections.json`에 국가별
  add/remove 규칙으로 등록하면 생성 결과에 자동 반영됩니다(스키마는 파일 안 `_readme` 참고).
  관련된 정정(예: 틀린 날짜 제거 + 올바른 날짜 추가)은 같은 나라 목록에 나란히 등록해서
  하나의 수정으로 같이 관리합니다.
- **독일 주별 파일**: 독일은 전국 파일(`holiday_list_de.json`) 말고 주마다 그 주에만 있는 공휴일을
  `holiday_list_de-{주}.json`(16개, `meta.country`는 `DE-BY` 식)으로 함께 만든다(`REGION_COUNTRIES`). 배포된
  옛 앱은 주 파일을 요청하지 않는다. 정정 키는 `de-by`처럼 쓴다(바이에른 성모승천일은 Nager에 없어 정정으로 넣음).
- 특정 주(州)/지역에만 적용되는 공휴일(구글이 이름에 `"(regional holiday)"`라고 표시)은
  `is_public_holiday()`가 자동으로 제외합니다.

생성 후에는:

```
git add -A && git commit -m "..." && git push
```

push하는 순간 **이미 설치된 사용자들에게도** 다음 `updateCheckAll()` 호출 시 반영됩니다.
MyCalendar 앱에 새로 번들할 스냅샷까지 갱신하려면(신규 설치 사용자의 오프라인 최초 경험),
MyCalendar 저장소에서 `python3 sync_holidays_from_calendarholiday.py`를 추가로 실행합니다.

**참고**: 이 동기화를 깜빡해도 조용히 넘어가지 않습니다 — MyCalendar의 릴리스 빌드
(`assembleRelease`/`bundleRelease`)는 `checkHolidayDataFreshness` Gradle 태스크가 이 저장소의
최신 커밋과 MyCalendar에 커밋된 마지막 동기화 커밋을 비교해서, 뒤처져 있으면 빌드 자체를
실패시킵니다. 그러니 여기 push한 뒤 MyCalendar 쪽 동기화를 안 하고 릴리스를 시도하면 그
시점에 바로 알게 됩니다.

## 전수조사 이력

- **2026-11-22: 전 파일(당시 국가 47 + 독일 주 16) × 2015~2035년(데이터 전 범위) 전수조사 완료.** 연도별로 python `holidays` 0.83
  참조값과 날짜를 대조하고, 차이는 법령·정부 발표·천문 계산으로 판단해 `holiday_corrections.json`(수기 원본 국가는
  `manual/`)과 결과 JSON을 같이 고쳤다(생성 스크립트 재실행 없이). 결과와 남은 결정은 MyCalendar `docs/refactoring-log.md` 11-22.
- **2026-12-14: EU 미지원국·아이슬란드 15개국(cz·sk·hu·ro·bg·gr·hr·si·ee·lv·lt·lu·mt·cy·is)을 추가하며 2015~2035 전수조사.** 정정 내용은 `holiday_corrections.json` `_readme` 12-14.
- **2026-12-14: 1차 확장 16개국(중남미 11·rs·me·md·ge·am) 추가하며 2015~2035 전수조사.** ni는 Nager(2026 Ley 1272 반영), sv·ge는 Nager + 정정 1건.
- **2026-12-14: 2차 확장 10개국(이슬람 명절 국가 pk·ng·kz·uz·az·al·ba·mk·ke·qa).** python holidays 원본, 2026 이전 추정값은 Google 공휴일 캘린더·Diyanet 날짜로 고침(`make_manual_from_pyholidays.py` FIXES), 2027~ 이슬람 명절은 estimated — 발표가 나오면 FIXES에 넣고 `LAST_CONFIRMED_YEAR`를 올린다.
- **2026-12-14: 3차 확장 17개국(이슬람 명절 추정값 없는 나라).** python holidays 원본 — Nager와 대조해 python이 법 규칙(주말 대체·이동·다리 휴일)·큰 명절(몽골 차강사르 등)을 더 정확히 담음을 확인. mo는 정부 공휴일·성금요일까지(오후 반일 제외), mg 어머니·아버지의 날 제외.
- **2026-12-14: 4차 확장 12개국(이슬람 명절 국가 tt·np·mm·tz·tj·tm·rw·lb·iq·ly·af·ps).** 지난해 추정값은 Google 공휴일 캘린더와 명절 묶음 단위로 대조해 FIXES(tz·af·lb·iq 2026), Google에 없는 mm 2015~2019·rw 2015~2017 이드 알아드하는 python 값. ir·sy는 Google Play 미제공국이라 넣지 않음.
- **2026-12-14: 5차 확장 17개국(지난해 이슬람 명절 추정값이 많은 나라).** 2021~2026은 Google 공휴일 캘린더와 명절 묶음 겹침으로 자동 고침(`pyholidays_google_fixes.json`), 2015~2020 이슬람 명절은 확인 소스가 없어 python 추정값 그대로(`manual/` estimated, `CONFIRMED_FROM`).
- **2026-12-14: 6차 확장 24개국(이슬람 명절이 있는 아프리카·남미·오세아니아 나라).** 5차와 같은 방식(2021~2026 Google 자동 고침, 2015~2020 추정값). python holidays가 fj는 2016년부터, gw는 2023년부터만 지원해 그 앞해는 비어 있음.
- **2026-12-14: 7차 확장 54개(작은 나라·인구 많은 해외 영토: ad·ag·bb·bt·bz·cd·cg·cv·dm·fm·gd·gq·ki·kn·lc·li·lr·ls·mc·mh·mw·nr·pg·pw·sb·sc·sm·st·sz·to·tv·va·vc·vu·ws·pr·re·gp·mq·gf·yt·nc·pf·gu·vi·aw·cw·im·je·gg·gi·fo·bm·ky).** 이슬람 명절이 없어 python holidays 원본 그대로. kp·ir·sy는 Google Play 미제공국, bd(이드 없음)·lk(2026 데이터 없음)는 소스 문제로 보류.
- **같은 범위의 전수조사를 다시 요청받으면 "이미 했다(날짜·범위)"고 먼저 알리고 다시 할지 묻는다.** 지난 해는 바뀌지 않는다.

### 해마다 할 일
1. 다음 해 정부 발표가 나오면 그해 `"estimated": true` 값만 확정값으로 고친다(대만 6월, 인도 7월, 인도네시아·필리핀 9월,
   중국 11~12월, 싱가포르·말레이시아 연중반 — 매년 갱신 목록은 refactoring-log "열린 후속 과제").
2. 이슬람 명절은 날짜가 다가오면 달 관측 발표로 한 번 더 확인한다(±1일).
3. 연말에 그해 갑자기 생긴 하루짜리 휴일(국장·선거·스포츠 우승 등)이 들어 있는지 훑는다.
4. 범위 끝을 1년 늘리고(`END_YEAR`) 새 연도를 아래 기준으로 채운다.

### 추정값 계산 기준(전수조사에서 확정 날짜로 검증함)
- **사우디·UAE(·튀르키예·이집트·필리핀 이드)**: 움 알쿠라(`hijridate`). 사우디 이드 알피트르 = 라마단 29일 다음 날부터 4일,
  이드 알아드하 = 아라파(9 둘힛자)부터 4일, 건국기념일·국경일이 금요일이면 앞 목요일·토요일이면 다음 일요일. UAE = 라마단 29일~샤왈 3일,
  아라파 + 3일, 이슬람 새해, 마울리드, 12/2~3(내각의 금요일 이동은 예측하지 않음).
- **말레이시아·싱가포르·인도네시아 이슬람 명절**: MABIMS(일몰 때 달 고도 3° 이상·이각 6.4° 이상, 이각은 지구 중심) — 쿠알라룸푸르·
  싱가포르·아체(인도네시아 서쪽 끝) 일몰 기준. 2026·2027 확정일 11개 중 9개 일치(인도네시아 이스라 미라지는 정부가 하루 일러 기존 값 유지).
- **싱가포르 디파발리**: 나라카 차투르다시 — 해가 시데리얼 천칭자리(180°, 라히리)에 드는 음력 달의 그믐 직전, 싱가포르 일출 때
  끄리슈나 14번째 티티인 날(2024~2027 MOM 발표 재현). **와이삭(싱가포르·말레이시아)**은 python holidays SG(2024~2027 일치),
  **인도네시아 와이삭**은 자카르타 시간 보름.
- **중국**: 2025 개정 全国年节及纪念日放假办法 법정일(설 4일·노동절 2일·국경절 3일) + 주말이면 근무일 补假. 调休는 매년 발표라 넣지 않는다.
- **대만**: 紀念日及節日實施條例(2025) 규칙 — 토요일이면 앞 근무일·일요일이면 다음 근무일 補假, 설은 연휴 뒤, 3일 이상 연휴의 주말 포함.
- **한국 선거일**: 공직선거법 34조(대선 임기만료 70일 전, 총선 50일 전, 지방선거 30일 전 "이후 첫 수요일" — 그날이 수요일이면 그날,
  선거일·전날·다음 날이 공휴일이면 다음 주 수요일).

## 알아둘 것

- Nager.Date는 대체공휴일이 있으면 **실제로 쉬는 날(효력 발생 날짜) 하나만** 표시합니다.
  원래 고정 날짜는 별도로 표시하지 않습니다. 예전 Google 데이터 방식(원래 날짜 + 대체 날짜를
  각각 표시)과 다르니, "날짜가 이상하다"고 오판하지 말고 실제 요일부터 확인하세요(주말과
  겹치는지).
- `meta.version` 필드는 스키마에만 있고 실제로 비교에 쓰이진 않습니다 — 갱신 여부 판단은
  HTTP ETag(`If-None-Match`)가 전담합니다.
- API 키는 **절대 커밋하지 마세요**. `.gitignore`에 `.google_api_key`가 이미 등록되어
  있습니다.
