#!/usr/bin/env python3
"""Generate airport SEO landing pages, JSON-LD, sitemap and root SEO blocks.

Reads the app data (const DATA / const REGIONS) from ./index.html, then writes:
  - /<code>/index.html  (20 clean-URL landing pages, e.g. /icn/index.html)
  - /sitemap.xml         (root + 20 airport clean URLs)
  - refreshed SEO blocks inside ./index.html (SEO_META, head JSON-LD, visible FAQ/links)

Run from the repository root:
  python3 scripts/generate_seo_pages.py
"""
from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://airtocity.com"
LASTMOD = "2026-12-21"
KBEATY_LASTMOD = "2026-12-22"
BRAND = "AirToCity"

# Per-airport SEO names, cities and destination labels (en / ko / ja).
# title_name + dest are used in <title>, descriptions and H1; full_name in FAQ questions.
AIRPORTS = {
    "ICN": {
        "rail": True,
        "en": {"title_name": "Incheon Airport", "full_name": "Incheon International Airport", "city": "Seoul", "dest": "Seoul"},
        "ko": {"title_name": "인천공항", "full_name": "인천국제공항", "city": "서울", "dest": "서울"},
        "ja": {"title_name": "仁川空港", "full_name": "仁川国際空港", "city": "ソウル", "dest": "ソウル"},
        "zh-CN": {"title_name": "仁川机场", "full_name": "仁川国际机场", "city": "首尔", "dest": "首尔"},
        "zh-TW": {"title_name": "仁川機場", "full_name": "仁川國際機場", "city": "首爾", "dest": "首爾"},
    },
    "GMP": {
        "rail": True,
        "en": {"title_name": "Gimpo Airport", "full_name": "Gimpo International Airport", "city": "Seoul", "dest": "Seoul"},
        "ko": {"title_name": "김포공항", "full_name": "김포국제공항", "city": "서울", "dest": "서울"},
        "ja": {"title_name": "金浦空港", "full_name": "金浦国際空港", "city": "ソウル", "dest": "ソウル"},
        "zh-CN": {"title_name": "金浦机场", "full_name": "金浦国际机场", "city": "首尔", "dest": "首尔"},
        "zh-TW": {"title_name": "金浦機場", "full_name": "金浦國際機場", "city": "首爾", "dest": "首爾"},
    },
    "NRT": {
        "rail": True,
        "en": {"title_name": "Narita Airport", "full_name": "Narita International Airport", "city": "Tokyo", "dest": "Tokyo"},
        "ko": {"title_name": "나리타공항", "full_name": "나리타국제공항", "city": "도쿄", "dest": "도쿄"},
        "ja": {"title_name": "成田空港", "full_name": "成田国際空港", "city": "東京", "dest": "東京"},
        "zh-CN": {"title_name": "成田机场", "full_name": "成田国际机场", "city": "东京", "dest": "东京"},
        "zh-TW": {"title_name": "成田機場", "full_name": "成田國際機場", "city": "東京", "dest": "東京"},
    },
    "HND": {
        "rail": True,
        "en": {"title_name": "Haneda Airport", "full_name": "Tokyo Haneda Airport", "city": "Tokyo", "dest": "Tokyo"},
        "ko": {"title_name": "하네다공항", "full_name": "하네다공항", "city": "도쿄", "dest": "도쿄"},
        "ja": {"title_name": "羽田空港", "full_name": "羽田空港", "city": "東京", "dest": "東京"},
        "zh-CN": {"title_name": "羽田机场", "full_name": "东京羽田机场", "city": "东京", "dest": "东京"},
        "zh-TW": {"title_name": "羽田機場", "full_name": "東京羽田機場", "city": "東京", "dest": "東京"},
    },
    "KIX": {
        "rail": True,
        "en": {"title_name": "Kansai Airport", "full_name": "Kansai International Airport", "city": "Osaka", "dest": "Osaka"},
        "ko": {"title_name": "간사이공항", "full_name": "간사이국제공항", "city": "오사카", "dest": "오사카"},
        "ja": {"title_name": "関西空港", "full_name": "関西国際空港", "city": "大阪", "dest": "大阪"},
        "zh-CN": {"title_name": "关西机场", "full_name": "关西国际机场", "city": "大阪", "dest": "大阪"},
        "zh-TW": {"title_name": "關西機場", "full_name": "關西國際機場", "city": "大阪", "dest": "大阪"},
    },
    "FUK": {
        "rail": True,
        "en": {"title_name": "Fukuoka Airport", "full_name": "Fukuoka Airport", "city": "Fukuoka", "dest": "Hakata & Tenjin"},
        "ko": {"title_name": "후쿠오카공항", "full_name": "후쿠오카공항", "city": "후쿠오카", "dest": "하카타·텐진"},
        "ja": {"title_name": "福岡空港", "full_name": "福岡空港", "city": "福岡", "dest": "博多・天神"},
        "zh-CN": {"title_name": "福冈机场", "full_name": "福冈机场", "city": "福冈", "dest": "博多·天神"},
        "zh-TW": {"title_name": "福岡機場", "full_name": "福岡機場", "city": "福岡", "dest": "博多·天神"},
    },
    "TPE": {
        "rail": True,
        "en": {"title_name": "Taoyuan Airport", "full_name": "Taiwan Taoyuan International Airport", "city": "Taipei", "dest": "Taipei"},
        "ko": {"title_name": "타오위안공항", "full_name": "타이완 타오위안국제공항", "city": "타이베이", "dest": "타이베이"},
        "ja": {"title_name": "桃園空港", "full_name": "台湾桃園国際空港", "city": "台北", "dest": "台北"},
        "zh-CN": {"title_name": "桃园机场", "full_name": "台湾桃园国际机场", "city": "台北", "dest": "台北"},
        "zh-TW": {"title_name": "桃園機場", "full_name": "臺灣桃園國際機場", "city": "臺北", "dest": "臺北"},
    },
    "BKK": {
        "rail": True,
        "en": {"title_name": "Suvarnabhumi Airport", "full_name": "Suvarnabhumi Airport", "city": "Bangkok", "dest": "Bangkok"},
        "ko": {"title_name": "수완나품공항", "full_name": "수완나품국제공항", "city": "방콕", "dest": "방콕"},
        "ja": {"title_name": "スワンナプーム空港", "full_name": "スワンナプーム国際空港", "city": "バンコク", "dest": "バンコク"},
        "zh-CN": {"title_name": "素万那普机场", "full_name": "素万那普机场", "city": "曼谷", "dest": "曼谷"},
        "zh-TW": {"title_name": "素萬那普機場", "full_name": "素萬那普機場", "city": "曼谷", "dest": "曼谷"},
    },
    "SIN": {
        "rail": True,
        "en": {"title_name": "Singapore Changi Airport", "full_name": "Singapore Changi Airport", "city": "Singapore", "dest": "City Center"},
        "ko": {"title_name": "창이공항", "full_name": "싱가포르 창이공항", "city": "싱가포르", "dest": "시내"},
        "ja": {"title_name": "チャンギ空港", "full_name": "シンガポール・チャンギ空港", "city": "シンガポール", "dest": "市内"},
        "zh-CN": {"title_name": "新加坡樟宜机场", "full_name": "新加坡樟宜机场", "city": "新加坡", "dest": "市区"},
        "zh-TW": {"title_name": "新加坡樟宜機場", "full_name": "新加坡樟宜機場", "city": "新加坡", "dest": "市區"},
    },
    "DAD": {
        "rail": False,
        "en": {"title_name": "Da Nang Airport", "full_name": "Da Nang International Airport", "city": "Da Nang", "dest": "Da Nang"},
        "ko": {"title_name": "다낭공항", "full_name": "다낭국제공항", "city": "다낭", "dest": "다낭"},
        "ja": {"title_name": "ダナン空港", "full_name": "ダナン国際空港", "city": "ダナン", "dest": "ダナン"},
        "zh-CN": {"title_name": "岘港机场", "full_name": "岘港国际机场", "city": "岘港", "dest": "岘港"},
        "zh-TW": {"title_name": "峴港機場", "full_name": "峴港國際機場", "city": "峴港", "dest": "峴港"},
    },
    "DPS": {
        "rail": False,
        "en": {"title_name": "Bali Airport", "full_name": "Ngurah Rai International Airport", "city": "Bali", "dest": "Bali"},
        "ko": {"title_name": "발리공항", "full_name": "응우라라이국제공항", "city": "발리", "dest": "발리"},
        "ja": {"title_name": "バリ空港", "full_name": "ングラ・ライ国際空港", "city": "バリ", "dest": "バリ"},
        "zh-CN": {"title_name": "巴厘岛机场", "full_name": "伍拉·赖国际机场", "city": "巴厘岛", "dest": "巴厘岛"},
        "zh-TW": {"title_name": "峇里島機場", "full_name": "伍拉·賴國際機場", "city": "峇里島", "dest": "峇里島"},
    },
    "MEL": {
        "rail": True,
        "en": {"title_name": "Melbourne Airport", "full_name": "Melbourne Airport", "city": "Melbourne", "dest": "Melbourne"},
        "ko": {"title_name": "멜버른공항", "full_name": "멜버른공항", "city": "멜버른", "dest": "멜버른"},
        "ja": {"title_name": "メルボルン空港", "full_name": "メルボルン空港", "city": "メルボルン", "dest": "メルボルン"},
        "zh-CN": {"title_name": "墨尔本机场", "full_name": "墨尔本机场", "city": "墨尔本", "dest": "墨尔本"},
        "zh-TW": {"title_name": "墨爾本機場", "full_name": "墨爾本機場", "city": "墨爾本", "dest": "墨爾本"},
    },
    "SYD": {
        "rail": True,
        "en": {"title_name": "Sydney Airport", "full_name": "Sydney Kingsford Smith Airport", "city": "Sydney", "dest": "Sydney"},
        "ko": {"title_name": "시드니공항", "full_name": "시드니공항", "city": "시드니", "dest": "시드니"},
        "ja": {"title_name": "シドニー空港", "full_name": "シドニー空港", "city": "シドニー", "dest": "シドニー"},
        "zh-CN": {"title_name": "悉尼机场", "full_name": "悉尼金斯福德·史密斯机场", "city": "悉尼", "dest": "悉尼"},
        "zh-TW": {"title_name": "雪梨機場", "full_name": "雪梨金斯福德·史密斯機場", "city": "雪梨", "dest": "雪梨"},
    },
    "LHR": {
        "rail": True,
        "en": {"title_name": "Heathrow Airport", "full_name": "London Heathrow Airport", "city": "London", "dest": "London"},
        "ko": {"title_name": "히스로공항", "full_name": "런던 히스로공항", "city": "런던", "dest": "런던"},
        "ja": {"title_name": "ヒースロー空港", "full_name": "ロンドン・ヒースロー空港", "city": "ロンドン", "dest": "ロンドン"},
        "zh-CN": {"title_name": "希思罗机场", "full_name": "伦敦希思罗机场", "city": "伦敦", "dest": "伦敦"},
        "zh-TW": {"title_name": "希思羅機場", "full_name": "倫敦希思羅機場", "city": "倫敦", "dest": "倫敦"},
    },
    "CDG": {
        "rail": True,
        "en": {"title_name": "Charles de Gaulle Airport", "full_name": "Paris Charles de Gaulle Airport", "city": "Paris", "dest": "Paris"},
        "ko": {"title_name": "샤를드골공항", "full_name": "파리 샤를드골공항", "city": "파리", "dest": "파리"},
        "ja": {"title_name": "シャルル・ド・ゴール空港", "full_name": "パリ・シャルル・ド・ゴール空港", "city": "パリ", "dest": "パリ"},
        "zh-CN": {"title_name": "戴高乐机场", "full_name": "巴黎戴高乐机场", "city": "巴黎", "dest": "巴黎"},
        "zh-TW": {"title_name": "戴高樂機場", "full_name": "巴黎戴高樂機場", "city": "巴黎", "dest": "巴黎"},
    },
    "FCO": {
        "rail": True,
        "en": {"title_name": "Rome Fiumicino Airport", "full_name": "Rome Fiumicino Airport", "city": "Rome", "dest": "Rome"},
        "ko": {"title_name": "로마 피우미치노공항", "full_name": "로마 피우미치노공항", "city": "로마", "dest": "로마"},
        "ja": {"title_name": "ローマ・フィウミチーノ空港", "full_name": "ローマ・フィウミチーノ空港", "city": "ローマ", "dest": "ローマ"},
        "zh-CN": {"title_name": "罗马菲乌米奇诺机场", "full_name": "罗马菲乌米奇诺机场", "city": "罗马", "dest": "罗马"},
        "zh-TW": {"title_name": "羅馬菲烏米奇諾機場", "full_name": "羅馬菲烏米奇諾機場", "city": "羅馬", "dest": "羅馬"},
    },
    "BCN": {
        "rail": True,
        "en": {"title_name": "Barcelona Airport", "full_name": "Barcelona–El Prat Airport", "city": "Barcelona", "dest": "Barcelona"},
        "ko": {"title_name": "바르셀로나공항", "full_name": "바르셀로나 엘프라트공항", "city": "바르셀로나", "dest": "바르셀로나"},
        "ja": {"title_name": "バルセロナ空港", "full_name": "バルセロナ・エルプラット空港", "city": "バルセロナ", "dest": "バルセロナ"},
        "zh-CN": {"title_name": "巴塞罗那机场", "full_name": "巴塞罗那-埃尔普拉特机场", "city": "巴塞罗那", "dest": "巴塞罗那"},
        "zh-TW": {"title_name": "巴塞隆納機場", "full_name": "巴塞隆納-埃爾普拉特機場", "city": "巴塞隆納", "dest": "巴塞隆納"},
    },
    "JFK": {
        "rail": True,
        "en": {"title_name": "John F. Kennedy Airport", "full_name": "John F. Kennedy International Airport", "city": "New York", "dest": "New York"},
        "ko": {"title_name": "JFK공항", "full_name": "존 F. 케네디국제공항", "city": "뉴욕", "dest": "뉴욕"},
        "ja": {"title_name": "JFK空港", "full_name": "ジョン・F・ケネディ国際空港", "city": "ニューヨーク", "dest": "ニューヨーク"},
        "zh-CN": {"title_name": "肯尼迪机场", "full_name": "约翰·F·肯尼迪国际机场", "city": "纽约", "dest": "纽约"},
        "zh-TW": {"title_name": "甘迺迪機場", "full_name": "約翰·F·甘迺迪國際機場", "city": "紐約", "dest": "紐約"},
    },
    "LAX": {
        "rail": False,
        "en": {"title_name": "Los Angeles Airport", "full_name": "Los Angeles International Airport", "city": "Los Angeles", "dest": "Los Angeles"},
        "ko": {"title_name": "로스앤젤레스공항", "full_name": "로스앤젤레스국제공항", "city": "로스앤젤레스", "dest": "로스앤젤레스"},
        "ja": {"title_name": "ロサンゼルス空港", "full_name": "ロサンゼルス国際空港", "city": "ロサンゼルス", "dest": "ロサンゼルス"},
        "zh-CN": {"title_name": "洛杉矶机场", "full_name": "洛杉矶国际机场", "city": "洛杉矶", "dest": "洛杉矶"},
        "zh-TW": {"title_name": "洛杉磯機場", "full_name": "洛杉磯國際機場", "city": "洛杉磯", "dest": "洛杉磯"},
    },
    "YVR": {
        "rail": True,
        "en": {"title_name": "Vancouver Airport", "full_name": "Vancouver International Airport", "city": "Vancouver", "dest": "Vancouver"},
        "ko": {"title_name": "밴쿠버공항", "full_name": "밴쿠버국제공항", "city": "밴쿠버", "dest": "밴쿠버"},
        "ja": {"title_name": "バンクーバー空港", "full_name": "バンクーバー国際空港", "city": "バンクーバー", "dest": "バンクーバー"},
        "zh-CN": {"title_name": "温哥华机场", "full_name": "温哥华国际机场", "city": "温哥华", "dest": "温哥华"},
        "zh-TW": {"title_name": "溫哥華機場", "full_name": "溫哥華國際機場", "city": "溫哥華", "dest": "溫哥華"},
    },
}

ROOT_FAQS = [
    (
        "What is AirToCity?",
        "AirToCity is a free airport-to-city transit cheat sheet covering 20 major airports. For each airport it compares the cheapest train or bus, the easiest limousine or direct route, and taxi costs, with travel times, last departures and late-night alternatives.",
    ),
    (
        "Which airports does AirToCity cover?",
        "AirToCity covers 20 airports: Incheon (ICN), Gimpo (GMP), Narita (NRT), Haneda (HND), Kansai (KIX), Fukuoka (FUK), Taoyuan (TPE), Suvarnabhumi (BKK), Changi (SIN), Da Nang (DAD), Bali (DPS), Melbourne (MEL), Sydney (SYD), Heathrow (LHR), Charles de Gaulle (CDG), Fiumicino (FCO), Barcelona (BCN), JFK (JFK), LAX (LAX) and Vancouver (YVR).",
    ),
    (
        "How do I find the last train or bus from an airport to the city?",
        "Open an airport guide or select the airport in the app. Every area card shows the last train or bus time for the cheapest route and the easiest route, plus late-night alternatives after the last departure.",
    ),
    (
        "Is AirToCity free to use?",
        "Yes. AirToCity is free and needs no sign-up. Fares are shown in the local currency and can be converted to KRW, JPY, EUR, USD, TWD or CNY, and the interface is available in English, Korean, Japanese and Chinese (Simplified & Traditional).",
    ),
    (
        "How does the departure-time calculator work?",
        "On the Airport Return tab, enter your flight time and choose international (3 hours before departure) or domestic (1.5 hours before). It works backwards from the airport transfer time and can add a calendar alert (.ics) with the time to leave.",
    ),
]

DEC_CURRENCIES = {"A$", "S$", "£", "€", "$", "C$"}


def extract_js_object(source: str, marker: str) -> str:
    """Return the object literal that follows `marker` (brace-matched, string-aware)."""
    i = source.index(marker) + len(marker)
    while i < len(source) and source[i] != "{":
        i += 1
    depth = 0
    instr = None
    j = i
    while j < len(source):
        c = source[j]
        if instr:
            if c == "\\":
                j += 2
                continue
            if c == instr:
                instr = None
            j += 1
            continue
        if c in "\"'":
            instr = c
            j += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                j += 1
                break
        j += 1
    return source[i:j]


def js_object_to_json(code: str) -> str:
    """Convert the JS object-literal subset used in index.html into JSON."""
    out = []
    i = 0
    n = len(code)
    while i < n:
        c = code[i]
        if c == '"':
            j = i + 1
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == '"':
                    break
                j += 1
            out.append(code[i : j + 1])
            i = j + 1
        elif c.isalpha() or c in "_$":
            j = i
            while j < n and (code[j].isalnum() or code[j] in "_$"):
                j += 1
            k = j
            while k < n and code[k] in " \t\n\r":
                k += 1
            word = code[i:j]
            out.append('"' + word + '"' if k < n and code[k] == ":" else word)
            i = j
        else:
            out.append(c)
            i += 1
    text = "".join(out)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return text


def load_data(source: str) -> dict:
    raw = extract_js_object(source, "const DATA = ")
    text = js_object_to_json(raw)
    # cardTips points at a separate const; the SEO generator does not need it.
    text = re.sub(r'"cardTips":\s*[A-Za-z0-9_]+', '"cardTips": null', text)
    return json.loads(text)


def fmt_fare(sym: str, amount) -> str:
    if sym in DEC_CURRENCIES and isinstance(amount, (int, float)) and float(amount) % 1 != 0:
        body = f"{amount:.2f}"
    else:
        body = f"{round(amount):,}"
    return f"{sym}{body}"


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def title_for(code: str, lang: str) -> str:
    a = AIRPORTS[code]
    m = a[lang]
    if lang == "en":
        tail = "Train, Bus & Taxi Cost, Last Train" if a["rail"] else "Bus, Taxi & Rideshare Cost, Last Bus"
        return f"{m['title_name']} ({code}) to {m['dest']}: {tail} | {BRAND}"
    if lang == "ko":
        tail = "전철·버스·택시 요금과 막차 정리" if a["rail"] else "버스·택시·그랩 요금과 막차 정리"
        return f"{m['title_name']} ({code}) → {m['dest']}: {tail} | {BRAND}"
    if lang == "zh-CN":
        tail = "电车·巴士·出租车费用与末班车" if a["rail"] else "巴士·出租车·网约车费用与末班车"
        return f"{m['title_name']} ({code}) → {m['dest']}：{tail} | {BRAND}"
    if lang == "zh-TW":
        tail = "電車·巴士·計程車費用與末班車" if a["rail"] else "巴士·計程車·叫車費用與末班車"
        return f"{m['title_name']} ({code}) → {m['dest']}：{tail} | {BRAND}"
    tail = "電車・バス・タクシー料金と終電まとめ" if a["rail"] else "バス・タクシー・配車アプリ料金と終電まとめ"
    return f"{m['title_name']} ({code}) → {m['dest']}: {tail} | {BRAND}"


def desc_for(code: str, lang: str, zone_count: int) -> str:
    m = AIRPORTS[code][lang]
    if lang == "en":
        return (
            f"{m['title_name']} ({code}) to {m['dest']}: compare fares, travel times, "
            f"last departures and late-night options for {zone_count} areas — cheapest vs easiest route in one tap."
        )
    if lang == "ko":
        return (
            f"{m['title_name']} ({code}) → {m['dest']}: 가장 싼 길과 쉬운 길의 요금, 소요시간, 막차, "
            f"심야 이동 방법을 {zone_count}개 지역별로 한눈에 비교하세요."
        )
    if lang == "zh-CN":
        return (
            f"{m['title_name']} ({code}) → {m['dest']}：{zone_count} 个区域的最便宜与最省心路线，"
            f"费用、耗时、末班车与深夜交通一网打尽。"
        )
    if lang == "zh-TW":
        return (
            f"{m['title_name']} ({code}) → {m['dest']}：{zone_count} 個區域的最便宜與最省心路線，"
            f"費用、耗時、末班車與深夜交通一網打盡。"
        )
    return (
        f"{m['title_name']} ({code}) → {m['dest']}: 最安ルートと楽なルートの料金・所要時間・終電・"
        f"深夜の移動手段を{zone_count}エリア別に比較。"
    )


def h1_for(code: str, lang: str) -> str:
    m = AIRPORTS[code][lang]
    if lang == "en":
        return f"{m['title_name']} ({code}) → {m['dest']} Transfer Guide"
    if lang == "ko":
        return f"{m['title_name']} ({code}) → {m['dest']} 이동 가이드"
    if lang == "zh-CN":
        return f"{m['title_name']} ({code}) → {m['dest']} 交通指南"
    if lang == "zh-TW":
        return f"{m['title_name']} ({code}) → {m['dest']} 交通指南"
    return f"{m['title_name']} ({code}) → {m['dest']} アクセスガイド"


def build_seo_meta(data: dict) -> dict:
    meta = {}
    for code, ap in data.items():
        n = len(ap["zones"])
        meta[code] = {
            lang: {
                "pageTitle": title_for(code, lang),
                "description": desc_for(code, lang, n),
                "h1": h1_for(code, lang),
            }
            for lang in ("en", "ko", "ja", "zh-CN", "zh-TW")
        }
    return meta


def public_url(code: str) -> str:
    return f"{SITE}/{code.lower()}/"


def ld_blocks(blocks: list[dict]) -> str:
    out = []
    for block in blocks:
        payload = json.dumps(block, ensure_ascii=False, indent=2).replace("<", "\\u003c")
        out.append(f'<script type="application/ld+json">\n{payload}\n</script>')
    return "\n".join(out)


def faq_ld(faqs: list[tuple[str, str]], page_url: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "@id": page_url + "#faq",
        "url": page_url,
        "inLanguage": "en",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }


def webapp_ld(name: str, url: str, description: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "@id": url + "#webapp",
        "name": name,
        "url": url,
        "applicationCategory": "TravelApplication",
        "operatingSystem": "Any (web browser)",
        "browserRequirements": "Requires JavaScript",
        "inLanguage": ["en", "ko", "ja"],
        "description": description,
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "publisher": {"@type": "Organization", "name": BRAND, "url": SITE + "/"},
    }


def airport_faqs(code: str, ap: dict) -> list[tuple[str, str]]:
    m = AIRPORTS[code]["en"]
    sym = ap["currency"]
    faqs: list[tuple[str, str]] = []
    zones = ap["zones"]
    for z in zones.values():
        q = f"How much does it cost to get from {m['full_name']} ({code}) to {z['name']}?"
        cheap, easy, taxi = z["cheap"], z["easy"], z["taxi"]
        a = (
            f"Cheapest: {cheap['name']} — {fmt_fare(sym, cheap['perPax'])} per person, {cheap['time']}, "
            f"last departure {cheap['last']} · {cheap['transfer']}. "
            f"Easiest: {easy['name']} — {fmt_fare(sym, easy['perPax'])} per person, {easy['time']}, "
            f"last departure {easy['last']} · {easy['transfer']}. "
            f"Taxi: about {fmt_fare(sym, taxi['perGroup'])} for the whole group, {taxi['time']}."
        )
        faqs.append((q, a))
    first = next(iter(zones.values()))
    word = "train" if AIRPORTS[code]["rail"] else "bus"
    q = f"What happens if I arrive at {m['title_name']} ({code}) after the last {word}?"
    a = (
        f"Late-night options vary by area. For {first['name']}: {first['night']} "
        f"The interactive app above lists late-night alternatives and taxi estimates for all {len(zones)} areas."
    )
    faqs.append((q, a))
    return faqs


def airport_landing_html(code: str, ap: dict) -> str:
    m = AIRPORTS[code]["en"]
    sym = ap["currency"]
    zones = ap["zones"]
    n = len(zones)
    faqs = airport_faqs(code, ap)
    route_words = "train, bus or taxi" if AIRPORTS[code]["rail"] else "bus, rideshare or taxi"

    rows = []
    for z in zones.values():
        cheap, easy, taxi = z["cheap"], z["easy"], z["taxi"]
        rows.append(
            "<tr>"
            f"<td>{esc(z['name'])}</td>"
            f"<td><strong>{esc(cheap['name'])}</strong><br>{esc(fmt_fare(sym, cheap['perPax']))} · {esc(cheap['time'])} · last {esc(cheap['last'])}</td>"
            f"<td><strong>{esc(easy['name'])}</strong><br>{esc(fmt_fare(sym, easy['perPax']))} · {esc(easy['time'])} · last {esc(easy['last'])}</td>"
            f"<td>{esc(fmt_fare(sym, taxi['perGroup']))}<br>{esc(taxi['time'])}</td>"
            "</tr>"
        )

    faq_html = "\n".join(
        f'      <details class="seo-faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
        for q, a in faqs
    )

    links = []
    for other_code, other in ap_all_zones_airports.items():
        if other_code == code:
            links.append(f'<a href="/{other_code.lower()}/" aria-current="page">{esc(other)}</a>')
        else:
            links.append(f'<a href="/{other_code.lower()}/">{esc(other)}</a>')

    return f"""  <section class="card seo-landing" id="seoLanding" lang="en">
    <p class="seo-kicker">Airport → City transfer guide</p>
    <h2 class="seo-heading">{esc(m['title_name'])} ({code}) to {esc(m['dest'])}: fares, travel times, last departures and taxi costs</h2>
    <p class="seo-intro">Compare the cheapest {route_words} from {esc(m['full_name'])} ({code}) to {n} {esc(m['city'])} areas — with fares, travel times, last departures and late-night options. Use the interactive app above to personalise the trip by travellers, luggage and currency.</p>
    <div class="seo-table-wrap">
      <table class="seo-table">
        <thead>
          <tr><th scope="col">Area</th><th scope="col">Cheapest route</th><th scope="col">Easiest route</th><th scope="col">Taxi (per group)</th></tr>
        </thead>
        <tbody>
          {''.join(rows)}
        </tbody>
      </table>
    </div>
    <p class="seo-note">Fares are one-way in the local currency and can change. “Last” is the last departure for that route; (T1) means Terminal 1. Confirm the latest timetable before travelling.</p>
    <h2>Frequently asked questions</h2>
    <div class="seo-faq">
{faq_html}
    </div>
    <h2>Other airport guides</h2>
    <nav class="seo-airport-links" aria-label="Airport transfer guides">
      <a href="/">Home</a>{' '.join(links)}
    </nav>
  </section>"""


def root_landing_html() -> str:
    links = " ".join(
        f'<a href="/{code.lower()}/">{esc(label)}</a>' for code, label in ap_all_zones_airports.items()
    )
    faq_html = "\n".join(
        f'      <details class="seo-faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
        for q, a in ROOT_FAQS
    )
    return f"""  <section class="card seo-landing" id="seoLanding" lang="en">
    <p class="seo-kicker">Airport → City transfer guides</p>
    <h2 class="seo-heading">Airport to city transit cheat sheet for 20 major airports</h2>
    <p class="seo-intro">Compare the cheapest train, bus and taxi options, travel times, last departures and late-night alternatives for 20 airports across Asia, Australia, Europe and North America. Pick an airport below to open its dedicated transfer guide.</p>
    <h2>Airport guides</h2>
    <nav class="seo-airport-links" aria-label="Airport transfer guides">
      {links}
    </nav>
    <h2>Frequently asked questions</h2>
    <div class="seo-faq">
{faq_html}
    </div>
  </section>"""


def replace_marked(source: str, start: str, end: str, inner: str) -> str:
    pattern = re.compile(re.escape(start) + r".*" + re.escape(end), re.S)
    if not pattern.search(source):
        raise SystemExit(f"markers not found: {start} .. {end}")
    return pattern.sub(lambda _m: start + "\n" + inner + "\n" + end, source, count=1)


def build_sitemap(codes: list[str]) -> str:
    rows = [
        "  <url>\n"
        f"    <loc>{SITE}/</loc>\n"
        f"    <lastmod>{LASTMOD}</lastmod>\n"
        "    <priority>1.0</priority>\n"
        "  </url>",
        # Hand-built K-Beauty guide (kbeauty/index.html), kept alongside the airports.
        "  <url>\n"
        f"    <loc>{SITE}/kbeauty/</loc>\n"
        f"    <lastmod>{KBEATY_LASTMOD}</lastmod>\n"
        "    <priority>0.9</priority>\n"
        "  </url>",
    ]
    for code in codes:
        rows.append(
            "  <url>\n"
            f"    <loc>{public_url(code)}</loc>\n"
            f"    <lastmod>{LASTMOD}</lastmod>\n"
            "    <priority>0.8</priority>\n"
            "  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )


# Short labels for the cross-links (filled in main()).
ap_all_zones_airports: dict[str, str] = {}


def main() -> None:
    index_path = ROOT / "index.html"
    source = index_path.read_text(encoding="utf-8")
    data = load_data(source)
    codes = list(data.keys())
    missing = [c for c in codes if c not in AIRPORTS]
    if missing:
        raise SystemExit(f"missing metadata for: {missing}")

    for code, ap in data.items():
        m = AIRPORTS[code]
        ap_all_zones_airports[code] = f"{code} · {m['en']['city']}"

    # 1) Refresh SEO_META + root JSON-LD + visible root SEO block inside index.html.
    seo_meta = build_seo_meta(data)
    meta_js = "const SEO_META = " + json.dumps(seo_meta, ensure_ascii=False, indent=2) + ";"
    source = replace_marked(source, "/* SEO_META_START */", "/* SEO_META_END */", meta_js)

    root_url = SITE + "/"
    root_desc = (
        "Airport to city transit cheat sheet for 20 major airports. Compare cheapest vs easiest routes, "
        "taxi breakeven, luggage tips, last trains, and local ride apps."
    )
    root_ld = ld_blocks(
        [
            webapp_ld(f"{BRAND} — Airport → City Cheat Sheet", root_url, root_desc),
            faq_ld(ROOT_FAQS, root_url),
        ]
    )
    source = replace_marked(source, "<!-- ROOT_JSONLD_START -->", "<!-- ROOT_JSONLD_END -->", root_ld)
    source = replace_marked(source, "<!-- SEO_LANDING_START -->", "<!-- SEO_LANDING_END -->", root_landing_html())
    index_path.write_text(source, encoding="utf-8")

    # 2) Generate each airport landing page from the refreshed root HTML.
    for code, ap in data.items():
        slug = code.lower()
        m_en = AIRPORTS[code]["en"]
        url = public_url(code)
        title = title_for(code, "en")
        desc = desc_for(code, "en", len(ap["zones"]))
        h1 = h1_for(code, "en")

        page = source
        page = re.sub(r"<title>.*?</title>", lambda _m: f"<title>{esc(title)}</title>", page, count=1)
        page = re.sub(
            r'<meta name="description" content=".*?">',
            lambda _m: f'<meta name="description" content="{esc(desc)}">',
            page,
            count=1,
        )
        page = page.replace(
            '<link rel="canonical" href="https://airtocity.com/">',
            f'<link rel="canonical" href="{url}">',
            1,
        )
        page = re.sub(
            r'<meta property="og:title" content=".*?">',
            lambda _m: f'<meta property="og:title" content="{esc(title)}">',
            page,
            count=1,
        )
        page = re.sub(
            r'<meta property="og:description" content=".*?">',
            lambda _m: f'<meta property="og:description" content="{esc(desc)}">',
            page,
            count=1,
        )
        page = page.replace(
            '<meta property="og:url" content="https://airtocity.com/">',
            f'<meta property="og:url" content="{url}">\n<meta property="og:site_name" content="{BRAND}">',
            1,
        )
        page = re.sub(
            r'<meta name="twitter:title" content=".*?">',
            lambda _m: f'<meta name="twitter:title" content="{esc(title)}">',
            page,
            count=1,
        )
        page = re.sub(
            r'<meta name="twitter:description" content=".*?">',
            lambda _m: f'<meta name="twitter:description" content="{esc(desc)}">',
            page,
            count=1,
        )

        faqs = airport_faqs(code, ap)
        page_ld = ld_blocks(
            [
                webapp_ld(f"{BRAND} — {m_en['title_name']} ({code}) to {m_en['dest']}", url, desc),
                faq_ld(faqs, url),
            ]
        )
        page = re.sub(
            r"<!-- ROOT_JSONLD_START -->.*?<!-- ROOT_JSONLD_END -->",
            lambda _m: page_ld,
            page,
            count=1,
            flags=re.S,
        )
        page = re.sub(
            r"<!-- SEO_LANDING_START -->.*?<!-- SEO_LANDING_END -->",
            lambda _m: airport_landing_html(code, ap),
            page,
            count=1,
            flags=re.S,
        )
        page = re.sub(
            r'<h1 data-i18n="h1" id="appH1">.*?</h1>',
            lambda _m: f'<h1 id="appH1">{esc(h1)}</h1>',
            page,
            count=1,
        )
        boot = json.dumps({"airport": code, "region": region_of(code)})
        # Insert the boot config right before the main app script.
        needle = "<script>\nconst SEOUL_CARD_TIPS = ["
        if needle not in page:
            raise SystemExit("main script anchor not found")
        page = page.replace(
            needle,
            f"<script>window.__ATC_BOOT = {boot};</script>\n" + needle,
            1,
        )

        out_dir = ROOT / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(page, encoding="utf-8")

    # 3) Refresh sitemap.xml.
    (ROOT / "sitemap.xml").write_text(build_sitemap(codes), encoding="utf-8")
    print(f"Generated {len(codes)} airport pages + sitemap.xml + root SEO blocks")


def region_of(code: str) -> str:
    # Matches REGIONS in index.html.
    regions = {
        "east_asia": ["ICN", "GMP", "NRT", "HND", "KIX", "FUK", "TPE"],
        "sea": ["BKK", "SIN", "DAD", "DPS"],
        "aus": ["MEL", "SYD"],
        "europe": ["LHR", "CDG", "FCO", "BCN"],
        "americas": ["JFK", "LAX", "YVR"],
    }
    for rk, items in regions.items():
        if code in items:
            return rk
    raise SystemExit(f"no region for {code}")


if __name__ == "__main__":
    main()
