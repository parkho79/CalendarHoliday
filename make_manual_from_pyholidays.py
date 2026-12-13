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
MANUAL_DIR = SCRIPT_DIR / 'manual'
START_YEAR = 2015
END_YEAR = 2035

# 국가별 python holidays 범주 — 기본은 public. cr은 pago no obligatorio 공휴일(8/2·8/31·12/1)도 쉬는 날이라 optional 포함
CATEGORIES = {
    'cr': ('public', 'optional'),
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
}


def main():
    """
    인자로 받은 나라마다 manual/{code}.json 을 쓴다
    """
    version = holidays.__version__
    for code in sys.argv[1:]:
        cats = CATEGORIES.get(code, ('public',))
        ref = holidays.country_holidays(code.upper(), years=range(START_YEAR, END_YEAR + 1), categories=cats)
        data = {'_source': f'{NOTES[code]} python holidays {version} {code.upper()}({"+".join(cats)}), {START_YEAR}~{END_YEAR}. 2026-12-14 생성(make_manual_from_pyholidays.py).'}
        for year in range(START_YEAR, END_YEAR + 1):
            entries = []
            for d in sorted(x for x in ref if x.year == year):
                # 같은 날 이름이 여러 개면 python holidays가 "; "로 이어 준다 — 항목을 나눠 생성기 merge_same_date가 "·"로 합치게
                for name in ref.get_list(d):
                    entries.append({'date': d.strftime('%m-%d'), 'name': name})
            data[str(year)] = entries
        path = MANUAL_DIR / f'{code}.json'
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        print(f'  ✅ {path.name}: {sum(len(v) for k, v in data.items() if k != "_source")}건')


if __name__ == '__main__':
    main()
