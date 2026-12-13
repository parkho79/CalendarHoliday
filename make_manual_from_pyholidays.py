"""
python holidays 패키지의 공휴일로 manual/{code}.json(수기 원본 형식)을 만든다.

Nager 원본이 실제 쉬는 날과 크게 다른 나라(이동 공휴일 규칙 누락, 고정 공휴일 결측, 영어 이름 등)에 쓴다.
사용: python3 make_manual_from_pyholidays.py <국가코드...>   (예: python3 make_manual_from_pyholidays.py ec bo)
"""
import json
import sys
from pathlib import Path

import holidays

SCRIPT_DIR = Path(__file__).resolve().parent
# Google 공휴일 캘린더와 대조한 자동 고침(2021~2026 이슬람 명절)
GOOGLE_FIXES = json.loads((SCRIPT_DIR / 'pyholidays_google_fixes.json').read_text(encoding='utf-8'))
MANUAL_DIR = SCRIPT_DIR / 'manual'
START_YEAR = 2015
END_YEAR = 2035
# 이 해까지는 이슬람 명절을 실제 날짜(Google 공휴일 캘린더·Diyanet)와 대조해 FIXES에 반영했다 — 다음 해부터는 추정값
LAST_CONFIRMED_YEAR = 2026

# 국가별 python holidays 범주 — 기본은 public. cr은 pago no obligatorio 공휴일(8/2·8/31·12/1)도 쉬는 날이라 optional 포함
CATEGORIES = {
    'cr': ('public', 'optional'),
    # mo: 노동법 의무 휴일(public)만이면 연 10일 — 정부 공휴일(government)과 성금요일(python은 optional)까지
    'mo': ('public', 'government', 'optional'),
}

# 국가별 원본 근거(_source 첫머리)
NOTES = {
    'ec': '에콰도르: Ley Orgánica 2016 이동 규칙(화→월, 수·목→금 등)과 주말 대체(observado)가 Nager에 없어 python holidays로.',
    'bo': '볼리비아: 1/22 국가 창설일·10/17 존엄의 날·주말 대체(observado)가 Nager에 없고 비공휴일(2/2·8/2)이 있어 python holidays로.',
    'py': '파라과이: 이동 공휴일(Ley 6531 등)·2015 교황 방문 휴일이 Nager에 없어 python holidays로.',
    've': '베네수엘라: 성목요일·성금요일이 Nager에 없어 python holidays로.',
    'cr': '코스타리카: 2020~2024 월요일 이동(Ley 9875 등)이 Nager와 달라 python holidays(public+optional)로.',
    'pa': '파나마: 주말 대체(일요일이면 월요일)가 Nager에 없고 카니발 월요일(비공휴일)이 있어 python holidays로.',
    'gt': '과테말라: 이름이 영어이고 군인의 날 월요일 이동(Decreto 19-2018)·성모승천일이 Nager에 없어 python holidays로.',
    'do': '도미니카공화국: Ley 139-97 월요일 이동(복고 기념일 등)이 Nager에 없어 python holidays로.',
    'hn': '온두라스: 2014~ Semana Morazánica(3일)가 Nager에 없어 python holidays로.',
    'md': '몰도바: Nager에 지역·기념일이 섞이고 정교회 부활절·6/1 등이 없어 python holidays로.',
    'am': '아르메니아: Nager 날짜가 틀려(부활절 날에 새해 등) python holidays로.',
    'rs': '세르비아: 성토요일·주말 대체(slobodan dan)가 Nager에 없어 python holidays로.',
    'me': '몬테네그로: 주말 대체(neradni dan)가 Nager에 없어 python holidays(public)로. 종교별 휴일(정교회·가톨릭·이슬람·유대교 신자만)은 넣지 않음.',
    # 2026-12-14 2차(이슬람 명절 국가): 2027~는 python 추정값("estimated": true), 2026 이전 추정값은 FIXES로 실제 날짜(Google 공휴일 캘린더·Diyanet)
    'pk': '파키스탄: Nager 미지원.',
    'ng': '나이지리아: Nager에 이슬람 명절 대체·연방 정부 지정일이 없어 python holidays로.',
    'kz': '카자흐스탄: Nager에 주말 이동(қайта белгіленген демалыс)이 없어 python holidays로.',
    'uz': '우즈베키스탄: Nager 미지원.',
    'az': '아제르바이잔: Nager 미지원.',
    'al': '알바니아: Nager에 바이람이 없어 python holidays로. 2015·2016 바이람은 Diyanet(KMSH) 날짜로 고침.',
    'ba': '보스니아 헤르체고비나: 국가 공휴일만(엔티티·종교 휴일 제외). Nager에 바이람이 없어 python holidays로.',
    'mk': '북마케도니아: 전 국민 공휴일만(public, 민족·종교별 휴일 제외).',
    'ke': '케냐: Nager에 이드·주말 대체가 없어 python holidays로.',
    'qa': '카타르: Nager 미지원. 주말 금·토.',
    # 2026-12-14 3차(이슬람 명절 추정값이 없는 나라)
    'by': '벨라루스: Nager에 정부 이동일(перанесены, 지난해만)·정교회·가톨릭 부활절이 없어 python holidays로.',
    'mn': '몽골: Nager에 차강사르·나담이 없어 python holidays로.',
    'kh': '캄보디아: Nager 미지원.',
    'la': '라오스: Nager 미지원.',
    'mo': '마카오: Nager 미지원. 정부 공휴일(government)까지, 오후 반일 제외.',
    'cu': '쿠바: Nager에 12/31·주말 대체가 없어 python holidays로.',
    'jm': '자메이카: Nager에 주말 대체가 없어 python holidays로.',
    'ht': '아이티: Nager에 비공휴일(재의 수요일·성목요일 등)이 섞여 python holidays로.',
    'ao': '앙골라: 다리 휴일(ponte, Lei 11/18 규칙)이 Nager와 달라 python holidays로.',
    'mz': '모잠비크: 일요일 대체(ponte)가 Nager에 없어 python holidays로.',
    'zw': '짐바브웨: 주말 대체가 Nager에 없어 python holidays로.',
    'zm': '잠비아: Nager에 주말 대체·선거일이 없고 비공휴일(부활절 일요일)이 있어 python holidays로.',
    'na': '나미비아: 9/10 여성·인권의 날(2005~ 12/10에서 옮김)·선거일·주말 대체가 Nager와 달라 python holidays로.',
    'bw': '보츠와나: Nager에 성토요일·대통령의 날 둘째 날·주말 대체가 없어 python holidays로.',
    'bs': '바하마: 2014 개정(다수결 통치의 날 1/10, 노동절 6월 첫 금요일)이 Nager와 달라 python holidays로.',
    'mg': '마다가스카르: Nager 원본이 적어 python holidays로. 어머니·아버지의 날(일요일 기념일)은 넣지 않음.',
    'ci': '코트디부아르: Nager에 이슬람 명절·다음 날 휴일이 없어 python holidays로.',
    # 2026-12-14 4차(이슬람 명절 국가, 지난해 추정값이 적은 나라)
    'tt': '트리니다드 토바고: Nager 미지원.',
    'np': '네팔: Nager 미지원.',
    'mm': '미얀마: Nager 미지원. 2015~2019 이드 알아드하는 확인 소스 없음(python 값).',
    'tz': '탄자니아: Nager 미지원.',
    'tj': '타지키스탄: Nager 미지원.',
    'tm': '투르크메니스탄: Nager 미지원.',
    'rw': '르완다: Nager 미지원. 2015~2017 이드 알아드하는 확인 소스 없음(python 값).',
    'lb': '레바논: Nager 미지원.',
    'iq': '이라크: Nager 미지원. 주말 금·토.',
    'ly': '리비아: Nager 미지원. 주말 금·토.',
    'af': '아프가니스탄: Nager 미지원.',
    'ps': '팔레스타인: Nager 미지원. 주말 금·토.',
    # 2026-12-14 5차(지난해 이슬람 명절 추정값이 많은 나라): 2021~2026은 pyholidays_google_fixes.json으로 고침, 2015~2020 추정값은 확인 소스가 없어 estimated로 남김
    'ma': '모로코: Nager 이슬람 명절 날짜가 하루씩 일러 python holidays로. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'dz': '알제리: 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'tn': '튀니지. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'jo': '요르단: 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'kw': '쿠웨이트: Nager 미지원. 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'bh': '바레인: 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'om': '오만: Nager 미지원. 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'gh': '가나. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'ug': '우간다. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'et': '에티오피아: 에티오피아력 공휴일은 python holidays 계산. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'cm': '카메룬. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'sn': '세네갈. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'bn': '브루나이: 주말 금·일. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'mv': '몰디브: 주말 금·토. 2021~2026 이드 알피트르는 Google에 없음(python 값). 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'kg': '키르기스스탄. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'sd': '수단: 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'ye': '예멘: 주말 금·토. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    # 2026-12-14 6차(이슬람 명절이 있는 아프리카·남미·오세아니아 나라)
    'fj': '피지: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'mu': '모리셔스: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'sr': '수리남: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'gy': '가이아나: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'bi': '부룬디: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'cf': '중앙아프리카공화국: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'gw': '기니비사우: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'tg': '토고: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'tl': '동티모르: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'bf': '부르키나파소: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'bj': '베냉: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'dj': '지부티: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'er': '에리트레아: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'gm': '감비아: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'gn': '기니: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'km': '코모로: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'ml': '말리: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'mr': '모리타니: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'ne': '니제르: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'sl': '시에라리온: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'so': '소말리아: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'ss': '남수단: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'td': '차드: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    'ga': '가봉: Nager 미지원. 2015~2020 이슬람 명절 일부는 미확인 추정값.',
    # 2026-12-14 7차(작은 나라·해외 영토, 이슬람 명절 없음)
    'ad': 'Nager 미지원.',
    'ag': 'Nager 미지원.',
    'bb': 'Nager 미지원.',
    'bt': 'Nager 미지원.',
    'bz': 'Nager 미지원.',
    'cd': 'Nager 미지원.',
    'cg': 'Nager 미지원.',
    'cv': 'Nager 미지원.',
    'dm': 'Nager 미지원.',
    'fm': 'Nager 미지원.',
    'gd': 'Nager 미지원.',
    'gq': 'Nager 미지원.',
    'ki': 'Nager 미지원.',
    'kn': 'Nager 미지원.',
    'lc': 'Nager 미지원.',
    'li': 'Nager 미지원.',
    'lr': 'Nager 미지원.',
    'ls': 'Nager 미지원.',
    'mc': 'Nager 미지원.',
    'mh': 'Nager 미지원.',
    'mw': 'Nager 미지원.',
    'nr': 'Nager 미지원.',
    'pg': 'Nager 미지원.',
    'pw': 'Nager 미지원.',
    'sb': 'Nager 미지원.',
    'sc': 'Nager 미지원.',
    'sm': 'Nager 미지원.',
    'st': 'Nager 미지원.',
    'sz': 'Nager 미지원.',
    'to': 'Nager 미지원.',
    'tv': 'Nager 미지원.',
    'va': 'Nager 미지원.',
    'vc': 'Nager 미지원.',
    'vu': 'Nager 미지원.',
    'ws': 'Nager 미지원.',
    'pr': 'Nager 미지원.',
    're': 'Nager 미지원.',
    'gp': 'Nager 미지원.',
    'mq': 'Nager 미지원.',
    'gf': 'Nager 미지원.',
    'yt': 'Nager 미지원.',
    'nc': 'Nager 미지원.',
    'pf': 'Nager 미지원.',
    'gu': 'Nager 미지원.',
    'vi': 'Nager 미지원.',
    'aw': 'Nager 미지원.',
    'cw': 'Nager 미지원.',
    'im': 'Nager 미지원.',
    'je': 'Nager 미지원.',
    'gg': 'Nager 미지원.',
    'gi': 'Nager 미지원.',
    'fo': 'Nager 미지원.',
    'bm': 'Nager 미지원.',
    'ky': 'Nager 미지원.',
}

# 이슬람 명절을 실제 날짜와 대조한 첫해(이보다 앞은 estimated로 남김) — 없으면 START_YEAR
CONFIRMED_FROM = {code: 2021 for code in ['ma', 'dz', 'tn', 'jo', 'kw', 'bh', 'om', 'gh', 'ug', 'et', 'cm', 'sn', 'bn', 'mv', 'kg', 'sd', 'ye']}
CONFIRMED_FROM.update({code: 2021 for code in ['fj', 'mu', 'sr', 'gy', 'bi', 'cf', 'gw', 'tg', 'tl', 'bf', 'bj', 'dj', 'er', 'gm', 'gn', 'km', 'ml', 'mr', 'ne', 'sl', 'so', 'ss', 'td', 'ga']})

# 국가별로 넣지 않을 이름(공휴일이 아닌 기념일)
EXCLUDE_NAMES = {
    'mg': {"Fetin'ny reny", "Fetin'ny ray"},
    # 마카오 오후 반일 휴무(반일은 넣지 않는다)
    'mo': {'農曆除夕（下午）', '除夕（下午）'},
}

# 2026년 이전 python 추정값을 실제 날짜로: (연도, 원래 MM-DD, 바꿀 MM-DD 또는 None=삭제, 이름 또는 None=그대로). 추가는 원래 날짜를 None으로
FIXES = {
    # Google 공휴일 캘린더(en.pk)
    'pk': [('2025', '09-04', '09-06', None), ('2026', '06-24', '06-26', None), ('2026', '08-25', '08-26', None)],
    # Google(en.ng): 2026 이드 알피트르 3/19·3/20, 이드 엘 카비르 5/27·5/28, 마울루드 8/25
    'ng': [('2026', '03-21', None, None), ('2026', '03-22', None, None), ('2026', '03-23', None, None), ('2026', '03-24', None, None),
           ('2026', None, '03-19', 'Id el Fitr Holiday'), ('2026', None, '03-20', 'Id el Fitr'),
           ('2026', '05-29', '05-27', 'Id el Kabir'), ('2026', '05-28', '05-28', 'Id el Kabir Holiday'), ('2026', '08-26', '08-25', None)],
    # Diyanet 날짜(터키 데이터와 같음)
    # 2016 쿠르반은 9/12(월)라 대체일이 없다 — 대체일(9/12)을 먼저 지우고 9/11을 옮긴다
    'al': [('2015', '09-23', '09-24', None), ('2016', '07-06', '07-05', None), ('2016', '09-12', None, None), ('2016', '09-11', '09-12', None)],
    # Google(en.ke): 2025 이드는 3/31(월) 하루
    'ke': [('2025', '03-30', None, None), ('2025', '03-31', '03-31', 'Idd-ul-Fitr')],
    # 4차 — Google 공휴일 캘린더(en.<code>) 2026 실제 날짜
    'tz': [('2026', '03-21', '03-20', None), ('2026', '03-22', '03-21', None), ('2026', '05-28', '05-27', None), ('2026', '08-26', '08-25', None)],
    'af': [('2026', '03-20', '03-19', None), ('2026', '03-21', '03-20', None), ('2026', '03-22', '03-21', None), ('2026', '08-25', '08-26', None)],
    'lb': [('2026', '06-16', '06-17', None)],
    # 이라크: 정부가 늘린 이드 휴일·월드컵 예선 휴일(2026-04-01·02), 마울리드 8/26
    'iq': [('2026', '08-25', '08-26', None),
           ('2026', None, '03-18', 'عطلة عيد الفطر'), ('2026', None, '03-19', 'عطلة عيد الفطر'), ('2026', None, '03-23', 'عطلة عيد الفطر'),
           ('2026', None, '05-30', 'عطلة عيد الأضحى'), ('2026', None, '04-01', 'عطلة تأهل المنتخب لكأس العالم'),
           ('2026', None, '04-02', 'عطلة تأهل المنتخب لكأس العالم')],
}


def main():
    """
    인자로 받은 나라마다 manual/{code}.json 을 쓴다
    """
    version = holidays.__version__
    for code in sys.argv[1:]:
        cats = CATEGORIES.get(code, ('public',))
        cls = holidays.country_holidays(code.upper()).__class__
        years = range(START_YEAR, END_YEAR + 1)
        try:
            # 이슬람 명절이 있는 나라: 추정 표시 없는 이름(ref)과 표시 있는 이름(marked)을 비교해 추정값을 찾는다
            ref = cls(years=years, categories=cats, islamic_show_estimated=False)
            marked = cls(years=years, categories=cats)
        except TypeError:
            ref = marked = cls(years=years, categories=cats)
        data = {'_source': f'{NOTES[code]} python holidays {version} {code.upper()}({"+".join(cats)}), {START_YEAR}~{END_YEAR}. 2026-12-14 생성(make_manual_from_pyholidays.py).'}
        for year in range(START_YEAR, END_YEAR + 1):
            entries = []
            for d in sorted(x for x in ref if x.year == year):
                # 같은 날 이름이 여러 개면 python holidays가 "; "로 이어 준다 — 항목을 나눠 생성기 merge_same_date가 "·"로 합치게
                estimated = marked.get(d) != ref.get(d)
                for name in ref.get_list(d):
                    if name in EXCLUDE_NAMES.get(code, ()):
                        continue
                    entry = {'date': d.strftime('%m-%d'), 'name': name}
                    if estimated:
                        entry['estimated'] = True
                    entries.append(entry)
            data[str(year)] = entries
        apply_fixes(data, FIXES.get(code, []) + [tuple(f) for f in GOOGLE_FIXES.get(code, [])])
        # 지난해(LAST_CONFIRMED_YEAR 이하)는 FIXES로 실제 날짜를 맞췄으므로 추정 표시를 뗀다
        for year in range(CONFIRMED_FROM.get(code, START_YEAR), LAST_CONFIRMED_YEAR + 1):
            for e in data[str(year)]:
                e.pop('estimated', None)
        path = MANUAL_DIR / f'{code}.json'
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        print(f'  ✅ {path.name}: {sum(len(v) for k, v in data.items() if k != "_source")}건')


def apply_fixes(a_data, a_fixes):
    """
    [FIXES] 를 적용한다: 원래 날짜 항목을 옮기거나(이름도 바꿀 수 있음) 지우고, 원래 날짜가 None 이면 추가한다. 고친 항목은 추정 표시를 뗀다
    """
    for year, old, new, name in a_fixes:
        entries = a_data[year]
        if old is None:
            entries.append({'date': new, 'name': name})
        else:
            hits = [e for e in entries if e['date'] == old]
            assert hits, f'{year}-{old} 없음'
            for e in hits:
                if new is None:
                    entries.remove(e)
                else:
                    e['date'] = new
                    if name:
                        e['name'] = name
                    e.pop('estimated', None)
        entries.sort(key=lambda e: e['date'])


if __name__ == '__main__':
    main()
