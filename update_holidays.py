"""
국가별 공휴일 JSON(holiday_list_{code}.json) 생성 스크립트.

이 저장소(CalendarHoliday)가 공휴일 데이터의 단일 소스다. 여기서 생성 → 커밋 → GitHub push
하면 raw.githubusercontent.com을 통해 MyCalendar 앱이 런타임에 그대로 받아간다. MyCalendar
저장소에는 더 이상 생성 로직이 없고, 앱에 내장할 스냅샷이 필요할 때
`sync_holidays_from_calendarholiday.py`(MyCalendar 저장소)로 이 저장소의 결과물을 복사해간다.

- Nager.Date(date.nager.at)가 지원하는 국가 중 54개국은 Nager를 우선 사용 (global=true &
  Public 타입만 채택 — 문화적 기념일이 섞이지 않은 정제된 데이터).
- 정부 공식 목록과 두 소스가 크게 어긋나는 4개국(in, eg, ph, uy)은 manual/{code}.json(사람이 옮겨 적은
  원본)을 소스로 쓴다.
- 독일은 주(州)마다 그 주에만 있는 공휴일을 holiday_list_de-{주}.json으로 따로 만든다(REGION_COUNTRIES).
- Nager 미지원 또는 데이터 결측 9개국(tw, th, my, il, sa, ae, vn, bd, lk)은 Google Calendar
  공휴일 캘린더에서 생성. vn은 Nager 자체 지원국이지만 음력 공휴일(뗏, 훙브엉기념일)이
  통째로 빠져있어 여기로 옮김.
- holiday_corrections.json에 등록된 국가별 add/remove 규칙을 마지막에 적용한다. 원본이 실제로는
  공휴일이 아닌 걸 잘못 태깅한 경우, 특정 연도부터만 제정된 공휴일을 소스가 모든 연도에 똑같이
  보여주는 경우, 소스가 특정 연도 하나만 날짜를 잘못 계산한 경우, 두 소스 모두 놓친 임시공휴일
  등을 사람이 한 번 확인해서 등록한다(스키마는 파일 안 _readme 참고).

API 키는 코드에 넣지 않고 GOOGLE_API_KEY 환경변수 또는 .google_api_key 파일(git 추적 제외)에서
읽는다.

사용법: `python3 update_holidays.py` (인자 없음, 214개국 전체 — 더블클릭 런처도 이 방식)
        `python3 update_holidays.py kr pe` (국가 코드를 인자로 주면 그 나라들만 처리 — 정정
        하나 검증하려고 매번 214개국을 다 돌릴 필요 없게)
"""
import json
import os
import sys
import time
import urllib.parse
from pathlib import Path

import requests

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR  # 이 저장소 루트 = raw.githubusercontent가 서빙하는 경로
CORRECTIONS_FILE = SCRIPT_DIR / 'holiday_corrections.json'
API_KEY_FILE = SCRIPT_DIR / '.google_api_key'

START_YEAR = 2015
END_YEAR = 2035

# 국가 자체가 이 연도 이전엔 지금 형태로 존재하지 않았던 경우(소련 해체 등)만 국가 전체를
# 컷오프한다. 단순히 공휴일 한두 개가 최근에 생긴 경우는 국가를 통째로 자르면 멀쩡한 나머지
# 데이터까지 버리게 되므로, 그런 경우는 holiday_corrections.json의 from_year로 개별 처리한다
# (2026-09-20 46개국 역사 조사 결과 — 상세 근거는 refactoring-log.md 참고).
COUNTRY_START_YEAR_OVERRIDES = {
    'ru': 1992,  # 소련 해체(1991.12) 이전엔 "러시아 연방" 자체가 없었음
    'ua': 1991,  # 소련에서 독립(1991.8)
}

# Nager.Date 지원국 중 실제 채택 54개국(eg·ph는 manual로 옮김): 우리 국가코드 -> Nager countryCode
# (vn 제외: Nager에 베트남 음력 공휴일(뗏 연휴, 훙브엉기념일)이 전혀 없어서 Google Calendar로
#  되돌림. 2026-09-11 확인: CN/HK 등 다른 음력 국가는 Nager에도 정상 반영되어 있어 VN만의
#  결측으로 보임.)
NAGER_COUNTRIES = {
    'kr': 'KR', 'jp': 'JP', 'cn': 'CN', 'hk': 'HK', 'id': 'ID',
    'sg': 'SG', 'au': 'AU', 'nz': 'NZ',
    'us': 'US', 'ca': 'CA', 'mx': 'MX', 'br': 'BR', 'ar': 'AR', 'cl': 'CL',
    'co': 'CO', 'pe': 'PE',
    'gb': 'GB', 'ie': 'IE', 'fr': 'FR', 'de': 'DE', 'at': 'AT', 'ch': 'CH',
    'it': 'IT', 'es': 'ES', 'pt': 'PT', 'nl': 'NL', 'be': 'BE', 'se': 'SE',
    'no': 'NO', 'dk': 'DK', 'fi': 'FI', 'ru': 'RU', 'ua': 'UA', 'pl': 'PL',
    'tr': 'TR',
    'za': 'ZA',
    # 2026-12-14 EU 미지원국 + 아이슬란드(15개국)
    'cz': 'CZ', 'sk': 'SK', 'hu': 'HU', 'ro': 'RO', 'bg': 'BG', 'gr': 'GR', 'hr': 'HR',
    'si': 'SI', 'ee': 'EE', 'lv': 'LV', 'lt': 'LT', 'lu': 'LU', 'mt': 'MT', 'cy': 'CY', 'is': 'IS',
    # 2026-12-14 1차 확장(이슬람 명절 없는 나라) 중 Nager가 맞는 3개국 — 나머지 13개국은 MANUAL_COUNTRIES(python holidays)
    'sv': 'SV', 'ni': 'NI', 'ge': 'GE',
}

# Nager는 영국처럼 지역별로 다른 공휴일이 있는 나라를 global=false + counties=[...]로 태깅한다
# (예: Easter Monday/Summer Bank Holiday는 잉글랜드·웨일스·북아일랜드엔 있고 스코틀랜드엔
# 없음). 우리 global==true만 채택하는 기본 필터는 이런 "전국은 아니지만 사실상 대표 지역
# (잉글랜드) 공휴일"까지 다 걸러버려서, 2026-09-23 검증에서 Easter Monday/Summer Bank
# Holiday가 GB 데이터 전 연도에서 통째로 누락된 게 발견됨. 국가별로 "이 지역 코드가
# counties에 있으면 global=false여도 채택" 예외를 둔다 — 매년 수작업으로 날짜를 추가하는
# 것보다 소스 자체에서 정확하게 가져오는 게 유지보수가 쉬움.
NAGER_INCLUDE_COUNTY = {
    'GB': 'GB-ENG',  # 잉글랜드 기준(인구 대다수) — New Year's Day/Easter Monday/Summer Bank Holiday 등
}

# 일부 나라는 연방 공식 공휴일인데도 Nager가 "Public" 대신 다른 타입으로만 태깅해서
# 기본 필터(Public 타입만 채택)에 걸러지는 경우가 있다 — 2026-10-01 검증에서 미국 Columbus Day가
# 매년 global=true인데 타입이 "Bank"뿐이라(또는 "Public"+"Bank" 둘 다인 정상 항목과 달리
# "Bank" 단독) 전부 누락된 걸 발견. 국가별로 "이 타입도 Public과 동급으로 채택" 예외를 둔다.
NAGER_INCLUDE_TYPE = {
    'US': 'Bank',  # Columbus Day — 연방/은행 공휴일이지만 Nager가 Public으로 안 태깅함
}

# 주(州)별 공휴일 파일을 따로 만드는 나라: 우리 국가코드 -> 주 코드 목록(Nager counties의 "DE-" 뒤).
# 전국 파일(holiday_list_de.json)은 그대로 두고 주마다 그 주에만 있는 공휴일을 holiday_list_de-{주}.json으로
# 만든다 — 배포된 옛 앱은 주 파일을 요청하지 않으므로 지역 공휴일이 전국 공휴일처럼 보이지 않는다(2026-11-22).
# 일부 자치단체만 쉬는 날(작센·튀링겐 성체축일, 아우크스부르크 평화축제)은 Nager에도 없고 넣지 않는다.
# 바이에른 성모승천일(가톨릭 다수 자치단체, 뮌헨 포함)은 Nager에 없어 holiday_corrections.json으로 넣는다.
REGION_COUNTRIES = {
    'de': ['BW', 'BY', 'BE', 'BB', 'HB', 'HH', 'HE', 'MV', 'NI', 'NW', 'RP', 'SL', 'SN', 'ST', 'SH', 'TH'],
}

# 현지 이름(localName) 대신 영어 이름(name)을 쓰는 나라 — 아일랜드는 localName이 아일랜드어(게일어)인데
# 사용자 대부분이 영어를 쓴다(2026-11-22, 공휴일 노출 때).
NAGER_ENGLISH_NAME = {'IE'}

# Nager 미지원(또는 데이터 결측으로 제외) 9개국(in은 manual로 옮김): Google Calendar 방식
GOOGLE_ONLY_CALENDARS = {
    'tw': {'id': 'zh-tw.taiwan#holiday@group.v.calendar.google.com'},
    'th': {'id': 'th.th#holiday@group.v.calendar.google.com'},
    'my': {'id': 'en.malaysia#holiday@group.v.calendar.google.com'},
    'il': {'id': 'iw.jewish#holiday@group.v.calendar.google.com'},
    'vn': {'id': 'vi.vietnamese#holiday@group.v.calendar.google.com'},
    'sa': {'id': 'ar.saudiarabian#holiday@group.v.calendar.google.com'},
    'ae': {'id': 'ar.ae#holiday@group.v.calendar.google.com'},
    # 2026-12-14: python holidays에 bd는 이슬람 명절이 없고 lk는 2026~이 비어 있어 Google(2021~2027만 제공, 이름은 영어뿐)
    'bd': {'id': 'en.bd#holiday@group.v.calendar.google.com'},
    'lk': {'id': 'en.lk#holiday@group.v.calendar.google.com'},
}


# 정부 공식 목록을 사람이 옮겨 적은 원본(manual/{code}.json)을 소스로 쓰는 나라. 두 소스 모두
# 그 나라가 실제로 쉬는 날과 맞지 않아 정정 규칙이 원본보다 많아질 때 쓴다 — 인도는 중앙정부
# 공휴일을 매년 DoPT가 고시(델리 선택 공휴일 3개 포함)하는데 Google은 2021~2031만, 날짜·항목도
# 고시와 달랐다(2026-11-14). 파일 형식: {"_source": 근거, "YYYY": [{"date","name","estimated"?}]}.
MANUAL_COUNTRIES = {'in', 'eg', 'ph', 'uy',
                    # 2026-12-14: Nager가 크게 틀린 13개국 — make_manual_from_pyholidays.py로 생성
                    'ec', 'bo', 'py', 've', 'cr', 'pa', 'gt', 'do', 'hn', 'md', 'am', 'rs', 'me',
                    # 2026-12-14 2차(이슬람 명절 국가) — 2027~ 이슬람 명절은 estimated
                    'pk', 'ng', 'kz', 'uz', 'az', 'al', 'ba', 'mk', 'ke', 'qa',
                    # 2026-12-14 3차(이슬람 명절 추정값이 없는 나라)
                    'by', 'mn', 'kh', 'la', 'mo', 'cu', 'jm', 'ht', 'ao', 'mz', 'zw', 'zm', 'na', 'bw', 'bs', 'mg', 'ci',
                    # 2026-12-14 4차(이슬람 명절 국가)
                    'tt', 'np', 'mm', 'tz', 'tj', 'tm', 'rw', 'lb', 'iq', 'ly', 'af', 'ps',
                    # 2026-12-14 5차(지난해 이슬람 명절 추정값이 많은 나라)
                    'ma', 'dz', 'tn', 'jo', 'kw', 'bh', 'om', 'gh', 'ug', 'et', 'cm', 'sn', 'bn', 'mv', 'kg', 'sd', 'ye',
                    # 2026-12-14 6차
                    'fj', 'mu', 'sr', 'gy', 'bi', 'cf', 'gw', 'tg', 'tl', 'bf', 'bj', 'dj', 'er', 'gm', 'gn', 'km', 'ml', 'mr', 'ne', 'sl', 'so', 'ss', 'td', 'ga',
                    # 2026-12-14 7차(작은 나라·해외 영토)
                    'ad', 'ag', 'bb', 'bt', 'bz', 'cd', 'cg', 'cv', 'dm', 'fm', 'gd', 'gq', 'ki', 'kn', 'lc', 'li', 'lr', 'ls', 'mc', 'mh', 'mw', 'nr', 'pg', 'pw', 'sb', 'sc', 'sm', 'st', 'sz', 'to', 'tv', 'va', 'vc', 'vu', 'ws', 'pr', 're', 'gp', 'mq', 'gf', 'yt', 'nc', 'pf', 'gu', 'vi', 'aw', 'cw', 'im', 'je', 'gg', 'gi', 'fo', 'bm', 'ky'}
MANUAL_DIR = SCRIPT_DIR / 'manual'


def build_manual_holidays(country_code):
    with open(MANUAL_DIR / f'{country_code}.json', encoding='utf-8') as f:
        data = json.load(f)
    data.pop('_source', None)
    return {
        year: [{'date': h['date'], 'name': h['name']} for h in entries]
        for year, entries in data.items()
    }


def load_google_api_key():
    env_key = os.environ.get('GOOGLE_API_KEY', '').strip()
    if env_key:
        return env_key
    if API_KEY_FILE.is_file():
        key = API_KEY_FILE.read_text(encoding='utf-8').strip()
        if key:
            return key
    return None


def load_corrections():
    if not CORRECTIONS_FILE.is_file():
        return {}
    with open(CORRECTIONS_FILE, encoding='utf-8') as f:
        data = json.load(f)
    data.pop('_readme', None)
    return data


def apply_corrections(holidays_by_year, country_rules):
    """소스 데이터 오류를 정정한다. country_rules는 규칙 리스트, 각 규칙은
    {"action": "remove"|"add"|"modify", "name": ..., ...}:
    - remove, name만: 모든 연도에서 그 이름과 일치하는 항목 제거(원본이 실제로는 공휴일이
      아닌데 같은 방식으로 태깅한 경우)
    - remove, from_year 포함: 그 연도 이전에서만 제거, 그 연도부터는 유지(특정 연도부터
      제정된 공휴일인데 소스가 모든 연도에 동일하게 보여주는 경우 — 예: 독일 통일의 날은
      1990년부터인데 소스는 1976년에도 보여줌)
    - remove, year+date 포함: 정확히 그 연도·그 날짜의 그 항목 하나만 제거(소스가 특정 연도
      하나만 날짜를 잘못 계산한 경우 — 보통 올바른 날짜를 add로 같이 등록함)
    - add, year+date: 그 연도에 없으면 추가(두 소스 모두 놓친 임시공휴일, 또는 위 remove로
      지운 잘못된 날짜 대신 올바른 날짜를 넣을 때)
    - modify, name+to+year+date: 정확히 그 연도·그 날짜의 그 이름과 일치하는 항목의 이름만
      `to`로 바꾼다(날짜는 그대로) — 소스가 대체공휴일을 원래 공휴일과 같은 이름으로 표시하는
      경우(예: 어린이날이 주말과 겹쳐 날짜가 옮겨져도 이름은 그대로 "어린이날") remove+add
      없이 이름만 고칠 때 사용
    관련된 규칙을 같은 나라 목록에 나란히 적어두면 하나의 정정으로 같이 관리하기 쉽다
    (holiday_corrections.json 참고).

    주의: remove/modify는 원본 소스 데이터에만 적용되고, add는 그 다음에 실행된다. 즉 같은
    실행에서 add로 새로 만든 항목은 그 뒤에 나오는 modify의 대상이 될 수 없다(2026-10-01
    미국 신정 연도경계 사례에서 실제로 걸림 — 그 항목은 add할 때부터 원하는 이름으로 넣어야
    함)."""
    if not country_rules:
        return

    always_remove = set()
    from_year_by_name = {}
    exact_removals = set()
    additions_by_year = {}
    renames = {}

    for rule in country_rules:
        name = rule['name']
        action = rule['action']
        if action == 'add':
            additions_by_year.setdefault(rule['year'], []).append(
                {'date': rule['date'], 'name': name}
            )
        elif action == 'modify':
            renames[(rule['year'], rule['date'], name)] = rule['to']
        elif 'date' in rule and 'year' in rule:
            exact_removals.add((rule['year'], rule['date'], name))
        elif 'from_year' in rule:
            from_year_by_name[name] = rule['from_year']
        else:
            always_remove.add(name)

    for year, entries in holidays_by_year.items():
        year_int = int(year)
        kept = []
        for h in entries:
            if h['name'] in always_remove:
                continue
            if (year, h['date'], h['name']) in exact_removals:
                continue
            if h['name'] in from_year_by_name and year_int < from_year_by_name[h['name']]:
                continue
            rename_key = (year, h['date'], h['name'])
            if rename_key in renames:
                h = {'date': h['date'], 'name': renames[rename_key]}
            kept.append(h)
        holidays_by_year[year] = kept

    for year, extra_list in additions_by_year.items():
        existing = holidays_by_year.setdefault(year, [])
        seen = {(h['date'], h['name']) for h in existing}
        for extra in extra_list:
            key = (extra['date'], extra['name'])
            if key not in seen:
                existing.append(extra)
                seen.add(key)
        existing.sort(key=lambda h: h['date'])


def merge_same_date(holidays_by_year):
    """같은 날짜에 공휴일이 여러 건 겹치면 이름을 "·"로 이어붙여 한 줄로 합친다(예: 2025-05-05
    KR 어린이날 + 부처님 오신 날 — 2026-10-05 검토 중 발견. 음력 기준인 부처님오신날이 어느
    해든 양력 5월 5일과 겹칠 수 있어 국가·연도를 가리지 않는 일반 규칙으로 둠). 입력은
    apply_corrections() 이후라 각 연도가 이미 날짜순으로 정렬돼 있다고 가정."""
    for year, entries in holidays_by_year.items():
        merged = {}
        for h in entries:
            parts = merged.setdefault(h['date'], [])
            # 같은 이름이 소스에 여러 번 오거나 공백만 다른 경우(SG "Chinese New Year" 2건, TW "元旦 補假"/"元旦補假")
            # "A·A"처럼 반복되지 않도록 공백을 무시하고 이미 있는 이름은 건너뜀 — 2026-11-20 발견.
            for part in h['name'].split('·'):
                key = ''.join(part.split())
                if key not in {''.join(p.split()) for p in parts}:
                    parts.append(part)
        holidays_by_year[year] = [{'date': date, 'name': '·'.join(parts)} for date, parts in merged.items()]


def load_committed_holidays(country_code):
    """이전에 커밋된 결과물을 읽어온다(없으면 빈 dict) — 이번 조회가 빈 응답으로 와서
    덮어쓰기 전에 비교할 기준."""
    path = OUTPUT_DIR / f'holiday_list_{country_code}.json'
    if not path.is_file():
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f).get('holidays', {})


def restore_empty_years(country_code, holidays_by_year):
    """소스가 '그 해엔 진짜 공휴일이 없다'와 '그 해 데이터를 못 준다'(연도 범위 밖, 일시적
    실패 등)를 구분하지 않고 둘 다 빈 배열로 응답하는 경우가 있다. 새로 받은 값이 비어 있는데
    이전에 커밋된 값엔 데이터가 있었다면, 실제로 공휴일이 없어진 게 아니라 이번 조회가 그 해
    데이터를 못 준 것으로 보고 기존 값을 유지한다(덮어쓰기로 인한 데이터 유실 방지)."""
    committed = load_committed_holidays(country_code)
    restored_years = []
    for year, entries in holidays_by_year.items():
        if not entries and committed.get(year):
            holidays_by_year[year] = committed[year]
            restored_years.append(year)
    if restored_years:
        print(f'  ℹ️ 빈 응답이라 기존 데이터 유지: {", ".join(restored_years)}')


def _escape(text):
    return text.replace('\\', '\\\\').replace('"', '\\"')


def write_json(country_code, holidays_by_year):
    """휴일 한 건 = 한 줄 형식으로 사람이 보기 편하게 저장."""
    lines = [
        '{',
        '  "meta": {',
        f'    "country": "{country_code.upper()}",',
        '    "version": 1',
        '  },',
        '  "holidays": {',
    ]

    years = list(holidays_by_year.keys())
    for i, year in enumerate(years):
        lines.append(f'    "{year}": [')
        days = holidays_by_year[year]
        for j, day in enumerate(days):
            comma = ',' if j < len(days) - 1 else ''
            lines.append(
                f'      {{ "date": "{_escape(day["date"])}", "name": "{_escape(day["name"])}" }}{comma}'
            )
        year_comma = ',' if i < len(years) - 1 else ''
        lines.append(f'    ]{year_comma}')

    lines.append('  }')
    lines.append('}')

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f'holiday_list_{country_code}.json'
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
        f.write('\n')
    return path


# --- Nager.Date 소스 ---

def fetch_nager_year(nager_code, year, regional_out=None):
    """그해 전국 공휴일 목록. regional_out(dict)을 주면 global=false 공휴일을 주 코드별로 거기에 모은다
    ({"BY": [{"date","name"}]}) — 주 파일용, API를 한 번 더 부르지 않으려고."""
    include_county = NAGER_INCLUDE_COUNTY.get(nager_code)
    include_type = NAGER_INCLUDE_TYPE.get(nager_code)
    url = f'https://date.nager.at/api/v3/PublicHolidays/{year}/{nager_code}'
    response = requests.get(url, timeout=15)
    if response.status_code == 204:
        return []  # 해당 연도 데이터 없음(주로 먼 미래)
    response.raise_for_status()
    result = []
    for item in response.json():
        is_global = item.get('global', False)
        types = item.get('types', [])
        if 'Public' not in types and not (include_type and include_type in types):
            continue
        date = item.get('date', '')  # "YYYY-MM-DD"
        if nager_code in NAGER_ENGLISH_NAME:
            name = item.get('name') or item.get('localName', '')
        else:
            name = item.get('localName') or item.get('name', '')
        if len(date) != 10:
            continue
        counties = item.get('counties') or []
        if regional_out is not None and not is_global:
            for county in counties:
                regional_out.setdefault(county.split('-', 1)[-1], []).append({'date': date[5:], 'name': name})
        matches_county = include_county and include_county in counties
        if is_global or matches_county:
            result.append({'date': date[5:], 'name': name})
    return result


def build_nager_holidays(nager_code, start_year=START_YEAR, regions=None):
    """연도별 전국 공휴일. regions(주 코드 목록)를 주면 (전국, {주: 연도별 주 공휴일})을 돌려준다."""
    holidays_by_year = {}
    regional_by_year = {region: {} for region in regions or []}
    for year in range(start_year, END_YEAR + 1):
        regional = {}
        try:
            holidays_by_year[str(year)] = fetch_nager_year(nager_code, year, regional if regions else None)
        except requests.exceptions.RequestException as e:
            print(f'  ⚠️ {year}년 조회 실패, 빈 목록으로 처리: {e}')
            holidays_by_year[str(year)] = []
        for region in regional_by_year:
            regional_by_year[region][str(year)] = regional.get(region, [])
        time.sleep(0.15)
    if regions is None:
        return holidays_by_year
    return holidays_by_year, regional_by_year


# --- Google Calendar 소스 (Nager 미지원 국가 전용) ---

def is_public_holiday(event, calendar_id):
    """구글 캘린더 이벤트가 진짜 '공휴일'인지 판별 (기념일/옵저번스/지역 한정 공휴일 제외)."""
    summary = event.get('summary', '')

    # 특정 주(州)/지역에만 적용되는 공휴일은 구글이 이름에 "(regional holiday)"를 붙인다
    # (말레이시아, 미국 등 여러 나라 캘린더에서 공통으로 쓰는 표기 — 2026-09-11 확인).
    # 앱 스키마엔 지역 구분이 없어 전국 공휴일처럼 보이게 되므로 아예 제외한다.
    if 'regional holiday' in summary.lower():
        return False

    desc = event.get('description', '').strip()

    if calendar_id.startswith('ko.'):
        return desc == '공휴일'

    # 기념일은 구글이 줄바꿈을 포함한 "숨기기 안내" 문구를 넣는다.
    if '\n' in desc:
        return False

    desc_lower = desc.lower()
    ignore_keywords = ['observance', '기념일', 'season', '記念日']
    return desc_lower not in ignore_keywords


def fetch_google_events(calendar_id, year, api_key):
    safe_calendar_id = urllib.parse.quote(calendar_id)
    url = f'https://www.googleapis.com/calendar/v3/calendars/{safe_calendar_id}/events'
    params = {
        'key': api_key,
        'timeMin': f'{year}-01-01T00:00:00Z',
        'timeMax': f'{year}-12-31T23:59:59Z',
        'singleEvents': 'true',
        'orderBy': 'startTime',
        'maxResults': '2500',
    }
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json().get('items', [])


def build_google_holidays(calendar_id, api_key):
    """Nager 미지원 국가용. 지원하지 않는 캘린더 ID면 None 반환."""
    holidays_by_year = {}
    for year in range(START_YEAR, END_YEAR + 1):
        try:
            events = fetch_google_events(calendar_id, year, api_key)
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                return None
            raise
        year_holidays = []
        for event in events:
            if not is_public_holiday(event, calendar_id):
                continue
            start_date = event['start'].get('date')
            if not start_date:
                continue
            # Google 태국 캘린더는 "วันรัฐธรรมนูญ" 앞에 보이지 않는 글자(U+200B)를 붙여 준다 — 이름 비교·정정이 어긋나므로 지운다
            summary = event.get('summary', '').replace('\u200b', '').replace('\ufeff', '').strip()
            year_holidays.append({'date': start_date[5:], 'name': summary})
        holidays_by_year[str(year)] = year_holidays
        time.sleep(0.1)
    return holidays_by_year


def main():
    # 인자 없이 실행(더블클릭 런처 포함)하면 기존대로 214개국 전체. 국가 코드를 인자로 주면
    # 그 나라들만 처리 — 수정 하나 검증하려고 214개국 API를 매번 전부 호출할 필요 없게.
    # 예: python3 update_holidays.py kr pe
    requested = {code.lower() for code in sys.argv[1:]}
    if requested:
        unknown = requested - set(NAGER_COUNTRIES) - set(GOOGLE_ONLY_CALENDARS) - MANUAL_COUNTRIES
        if unknown:
            print(f'❌ 모르는 국가 코드: {", ".join(sorted(unknown))}')
            return 1

    corrections = load_corrections()
    ok_countries = []
    failed_countries = []

    nager_targets = {
        code: nager_code for code, nager_code in NAGER_COUNTRIES.items()
        if not requested or code in requested
    }
    google_targets = {
        code: config for code, config in GOOGLE_ONLY_CALENDARS.items()
        if not requested or code in requested
    }

    for code, nager_code in nager_targets.items():
        print(f'[Nager] {code.upper()} 조회 중...')
        try:
            # max() — COUNTRY_START_YEAR_OVERRIDES는 "이 나라는 이 연도보다 앞설 수 없다"는
            # 하한선이라, 전역 START_YEAR가 그 값보다 나중이면(예: 2015 > 1992) 전역값을
            # 따라야 한다. 그냥 override 우선이면 전역 START_YEAR를 낮췄을 때 이 나라만
            # 도로 옛날로 튀는 버그가 생김.
            country_start_year = max(START_YEAR, COUNTRY_START_YEAR_OVERRIDES.get(code, START_YEAR))
            regions = REGION_COUNTRIES.get(code)
            if regions:
                holidays_by_year, regional_by_year = build_nager_holidays(nager_code, country_start_year, regions)
            else:
                holidays_by_year, regional_by_year = build_nager_holidays(nager_code, country_start_year), {}
            restore_empty_years(code, holidays_by_year)
            apply_corrections(holidays_by_year, corrections.get(code, []))
            merge_same_date(holidays_by_year)
            path = write_json(code, holidays_by_year)
            # 주 파일: holiday_list_{국가}-{주}.json, 정정 키도 "{국가}-{주}"
            for region, region_holidays in regional_by_year.items():
                region_code = f'{code}-{region.lower()}'
                restore_empty_years(region_code, region_holidays)
                apply_corrections(region_holidays, corrections.get(region_code, []))
                merge_same_date(region_holidays)
                write_json(region_code, region_holidays)
            if regional_by_year:
                print(f'  ✅ 주 파일 {len(regional_by_year)}개')
            ok_countries.append(code)
            print(f'  ✅ 저장: {path}')
        except Exception as e:
            failed_countries.append(code)
            print(f'  ❌ 실패: {e}')

    for code in sorted(MANUAL_COUNTRIES):
        if requested and code not in requested:
            continue
        print(f'[Manual] {code.upper()} 읽는 중...')
        try:
            # restore_empty_years는 쓰지 않는다 — 원본 파일이 곧 정답이라 "조회 실패"가 없다.
            holidays_by_year = build_manual_holidays(code)
            apply_corrections(holidays_by_year, corrections.get(code, []))
            merge_same_date(holidays_by_year)
            path = write_json(code, holidays_by_year)
            ok_countries.append(code)
            print(f'  ✅ 저장: {path}')
        except Exception as e:
            failed_countries.append(code)
            print(f'  ❌ 실패: {e}')

    api_key = load_google_api_key()
    if google_targets and api_key is None:
        print()
        print(f'⚠️ Google API 키를 찾을 수 없어 나머지 {len(google_targets)}개국은 건너뜁니다.')
        print(f'   GOOGLE_API_KEY 환경변수를 설정하거나 {API_KEY_FILE.name} 파일에 키를 저장하세요.')
        failed_countries.extend(google_targets.keys())
    else:
        for code, config in google_targets.items():
            print(f'[Google] {code.upper()} 조회 중...')
            try:
                holidays_by_year = build_google_holidays(config['id'], api_key)
                if holidays_by_year is None:
                    print(f'  ⏭️ 건너뜀: 지원하지 않는 캘린더 ID ({config["id"]})')
                    failed_countries.append(code)
                    continue
                restore_empty_years(code, holidays_by_year)
                apply_corrections(holidays_by_year, corrections.get(code, []))
                merge_same_date(holidays_by_year)
                path = write_json(code, holidays_by_year)
                ok_countries.append(code)
                print(f'  ✅ 저장: {path}')
            except Exception as e:
                failed_countries.append(code)
                print(f'  ❌ 실패: {e}')

    print()
    print(f'성공 {len(ok_countries)}개국 / 실패 {len(failed_countries)}개국')
    if failed_countries:
        print('실패한 국가:', ', '.join(c.upper() for c in failed_countries))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
