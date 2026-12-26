#!/usr/bin/env python3
"""Generate K-Beauty SEO landing pages under /kbeauty/<slug>/.

Reads the 41-item K-Beauty dataset and translations embedded in kbeauty/index.html
(window.__KB_DATA__, __KB_I18N__, __KB_CATS__, ...), pre-filters the matching cards
for each long-tail search (area or category), and writes a standalone page with:

  - own <title>, meta description, canonical, hreflang alternates, Open Graph/Twitter
  - JSON-LD CollectionPage + BreadcrumbList + ItemList + FAQPage
  - 5 languages (?lang=ko|en|ja|zh-CN|zh-TW, synced with localStorage 'lang'/'kb_lang')
  - 6 currencies incl. HKD (?cur=, synced with localStorage 'kb_cur'/'cur')
  - the same Klook / Creatrip / KKday 3-platform compare bar per card
  - Share / Copy Link button per card
  - links back to /kbeauty/ (full guide + matcher) and /

Run from the repository root (kbeauty pages first, then the airport + sitemap generator):
  python3 scripts/generate_kbeauty_pages.py
  python3 scripts/generate_seo_pages.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
KB_DIR = ROOT / "kbeauty"
SITE = "https://airtocity.com"
LASTMOD = "2026-12-26"
LANGS = ["en", "ko", "ja", "zh-CN", "zh-TW"]
OG_LOCALES = {"en": "en_US", "ko": "ko_KR", "ja": "ja_JP", "zh-CN": "zh_CN", "zh-TW": "zh_TW"}

CR_CODE = "AFF-imq7e4g"
KK_SHORT = "https://kkday.tpm.li/bIZa54Uz"
CR_LOC = {"en": "en", "ko": "en", "ja": "ja", "zh-CN": "zh-cn", "zh-TW": "zh-tw"}
KK_LOC = {"en": "en", "ko": "ko", "ja": "ja", "zh-CN": "zh-cn", "zh-TW": "zh-tw"}

# ---------------------------------------------------------------------------
# Shared landing-page copy (keys merged into __KB_I18N__ on every landing page)
# ---------------------------------------------------------------------------
LP_SHARED = {
    "navKb": {"en": "← K-Beauty guide", "ko": "← K-뷰티 가이드", "ja": "← Kビューティーガイド", "zh-CN": "← K-Beauty 指南", "zh-TW": "← K-Beauty 指南"},
    "crumbKb": {"en": "Seoul K-Beauty Guide", "ko": "서울 K-뷰티 가이드", "ja": "ソウル Kビューティーガイド", "zh-CN": "首尔 K-Beauty 指南", "zh-TW": "首爾 K-Beauty 指南"},
    "lpFaqTitle": {"en": "Frequently asked questions", "ko": "자주 묻는 질문", "ja": "よくある質問", "zh-CN": "常见问题", "zh-TW": "常見問題"},
    "lpRelatedTitle": {"en": "More Seoul K-beauty guides", "ko": "다른 서울 K-뷰티 가이드", "ja": "他のソウル Kビューティーガイド", "zh-CN": "更多首尔 K-Beauty 指南", "zh-TW": "更多首爾 K-Beauty 指南"},
    "lpCompareKb": {"en": "Full guide + 1-minute matcher (41 shops)", "ko": "전체 가이드 + 1분 매처 (41곳)", "ja": "全ガイド＋1分マッチャー（41店）", "zh-CN": "完整指南 + 1 分钟匹配器（41 家）", "zh-TW": "完整指南 + 1 分鐘匹配器（41 家）"},
    "reportErr": {"en": "Report a price / info error", "ko": "가격·정보 오류 제보", "ja": "料金・情報の誤りを報告", "zh-CN": "报告价格/信息错误", "zh-TW": "回報價格/資訊錯誤"},
    "lpStats": {"en": "{n} verified experiences · {area}", "ko": "인증 체험 {n}개 · {area}", "ja": "確認済み{n}件 · {area}", "zh-CN": "已核实 {n} 个体验 · {area}", "zh-TW": "已核實 {n} 個體驗 · {area}"},
    "topPick": {"en": "Top pick", "ko": "추천", "ja": "おすすめ", "zh-CN": "推荐", "zh-TW": "推薦"},
    "lpCostQ": {
        "en": "How much does a {topic} cost in {area}?",
        "ko": "{area} {topic} 비용은 얼마예요?",
        "ja": "{area}の{topic}の料金はいくら？",
        "zh-CN": "{area}的{topic}多少钱？",
        "zh-TW": "{area}的{topic}多少錢？",
    },
    "lpCostA": {
        "en": "In {area}, the {n} verified {topic} listings we checked run from {min} to {max}; the cheapest checked from-price is {cheap} at {cheapPrice}. Prices are read from Klook, Creatrip and KKday and change with date, option and platform.",
        "ko": "{area}에서 확인한 {topic} {n}곳의 가격은 {min}~{max}이고, 확인된 최저 시작가는 {cheap} {cheapPrice}예요. 가격은 Klook·Creatrip·KKday 상품 페이지에서 확인한 시작가로 날짜·옵션·플랫폼에 따라 달라요.",
        "ja": "{area}で確認済みの{topic}は{n}件、{min}〜{max}です。確認できた最安の開始価格は{cheap}の{cheapPrice}。価格はKlook・Creatrip・KKdayの商品ページで確認した開始価格で、日付・オプション・プラットフォームによって変わります。",
        "zh-CN": "{area}已核实的{topic}共 {n} 个，价格从 {min} 到 {max}；已确认的最低起价为 {cheap} {cheapPrice}。价格取自 Klook、Creatrip、KKday 商品页，会随日期、选项和平台变化。",
        "zh-TW": "{area}已核實的{topic}共 {n} 個，價格從 {min} 到 {max}；已確認的最低起價為 {cheap} {cheapPrice}。價格取自 Klook、Creatrip、KKday 商品頁，會隨日期、選項和平臺變化。",
    },
    "lpBookQ": {
        "en": "Which {topic} in {area} is the most popular?",
        "ko": "{area}에서 가장 인기 있는 {topic}은?",
        "ja": "{area}で一番人気の{topic}は？",
        "zh-CN": "{area}最受欢迎的{topic}是哪个？",
        "zh-TW": "{area}最受歡迎的{topic}是哪個？",
    },
    "lpBookA": {
        "en": "{top} is the most-booked option ({rating}, {booked}). Weekend slots at popular studios fill 1–3 weeks ahead, so book early — and compare Klook, Creatrip and KKday for the same shop before you pay. English support is standard; choose your language option at checkout.",
        "ko": "예약이 가장 많은 곳은 {top} ({rating}, {booked})이에요. 인기 스튜디오는 주말 기준 1~3주 전에 마감되니 미리 예약하고, 같은 업체의 Klook·Creatrip·KKday 가격을 비교해 보세요. 영어 응대가 기본이고 결제 시 언어 옵션을 고르면 돼요.",
        "ja": "予約数が最も多いのは{top}（{rating}、{booked}）です。人気スタジオは週末を中心に1〜3週間前に埋まるので早めに予約を。同じ店舗のKlook・Creatrip・KKdayの価格を比べてから支払いましょう。英語対応が基本で、予約時に言語オプションを選べます。",
        "zh-CN": "预订最多的是 {top}（{rating}，{booked}）。热门工作室周末通常要提前 1–3 周预约；付款前对比同一家店在 Klook、Creatrip、KKday 的价格。普遍支持英语，下单时选择语言选项即可。",
        "zh-TW": "預訂最多的是 {top}（{rating}，{booked}）。熱門工作室週末通常要提前 1–3 週預約；付款前對比同一家店在 Klook、Creatrip、KKday 的價格。普遍支持英語，下單時選擇語言選項即可。",
    },
}

# ---------------------------------------------------------------------------
# The 7 landing pages: filter + per-language copy
# ---------------------------------------------------------------------------
PAGES = [
    {
        "slug": "myeongdong",
        "kind": "area",
        "key": "md",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · K-BEAUTY · MYEONGDONG",
                "title": "Myeongdong K-Beauty Guide 2026 (Seoul): Skin Clinic, Head Spa, Makeup & Personal Color | AirToCity",
                "desc": "17 verified K-beauty experiences in Myeongdong, Seoul — skin clinics, K-pop hair & makeup, personal color and head spa, with Klook, Creatrip and KKday prices side by side.",
                "h1": "Myeongdong K-Beauty Guide",
                "sub": "Skin clinics, K-pop hair & makeup, personal color and head spa around Myeongdong Station — 17 verified shops compared across Klook, Creatrip and KKday.",
                "intro1": "Myeongdong is Seoul's densest K-beauty district: most of the studios and clinics here sit within a 10-minute walk of Myeongdong Station (Line 4) or Euljiro 1-ga, between the main shopping street and the side streets behind it. You can do a personal color session in the morning, a facial in the afternoon and still make an Olive Young tax-refund run on the way back.",
                "intro2": "Every card below is a real listing we checked: the from-price on Klook, Creatrip and KKday sits side by side, the lowest checked price is marked, and ratings and booking counts come from Klook. Tap Share on any card to send the exact shop link — language and currency included — to a friend.",
                "topic": "K-beauty experience",
                "areaLabel": "Myeongdong",
                "listTitle": "Myeongdong K-beauty picks (17)",
                "listSub": "Tap a shop to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · K-뷰티 · 명동",
                "title": "명동 K-뷰티 가이드 2026: 피부 클리닉·두피 스파·메이크업·퍼스널 컬러 | AirToCity",
                "desc": "서울 명동의 K-뷰티 체험 17곳 — 피부 클리닉, K-Pop 헤어·메이크업, 퍼스널 컬러, 두피 스파를 Klook·Creatrip·KKday 가격과 함께 비교하세요.",
                "h1": "명동 K-뷰티 가이드",
                "sub": "명동역 주변 피부 클리닉·K-Pop 헤어·메이크업·퍼스널 컬러·두피 스파 17곳을 Klook·Creatrip·KKday 세 플랫폼 가격으로 비교해요.",
                "intro1": "명동은 서울에서 K-뷰티 매장이 가장 밀집한 동네예요. 대부분의 스튜디오와 클리닉이 명동역(4호선)이나 을지로입구역에서 걸어서 10분 안에 있고, 메인 쇼핑 거리 뒤 골목에도 매장이 많아요. 오전에 퍼스널 컬러를 보고 오후에 페이셜을 받은 뒤 돌아가는 길에 올리브영 세금 환급까지 받을 수 있어요.",
                "intro2": "아래 카드는 직접 확인한 실제 상품이에요. Klook·Creatrip·KKday의 시작가를 나란히 보여 주고, 확인된 최저가는 표시해 두었으며 평점과 예약 수는 Klook 기준이에요. 카드의 공유 버튼을 누르면 언어·통화 설정까지 포함한 정확한 링크를 친구에게 보낼 수 있어요.",
                "topic": "K-뷰티 체험",
                "areaLabel": "명동",
                "listTitle": "명동 K-뷰티 추천 17곳",
                "listSub": "매장을 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · Kビューティー · 明洞",
                "title": "明洞 Kビューティーガイド2026：スキンクリニック・ヘッドスパ・メイク・パーソナルカラー | AirToCity",
                "desc": "ソウル・明洞のKビューティー体験17件 — スキンクリニック、K-POPヘア・メイク、パーソナルカラー、ヘッドスパをKlook・Creatrip・KKdayの価格で比較。",
                "h1": "明洞 Kビューティーガイド",
                "sub": "明洞駅周辺のスキンクリニック・K-POPヘア・メイク・パーソナルカラー・ヘッドスパ17店を、Klook・Creatrip・KKdayの3プラットフォームで比較。",
                "intro1": "明洞はソウルでKビューティーの店舗が最も集まるエリアです。ほとんどのスタジオとクリニックは明洞駅（4号線）や乙支路入口駅から徒歩10分以内、メイン通り裏の路地にも店が並びます。午前にパーソナルカラー、午後にフェイシャル、帰りにオリーブヤングで免税という回り方もできます。",
                "intro2": "下のカードは実際に確認した商品です。Klook・Creatrip・KKdayの開始価格を並べ、確認できた最安値には印を付けています。評価と予約数はKlookの表示です。カードの共有ボタンから、言語と通貨の設定も含んだリンクをそのまま友だちに送れます。",
                "topic": "Kビューティー体験",
                "areaLabel": "明洞",
                "listTitle": "明洞のKビューティーおすすめ17件",
                "listSub": "店舗をタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · K-Beauty · 明洞",
                "title": "明洞 K-Beauty 指南 2026：皮肤诊所、头皮SPA、妆容与个人色彩 | AirToCity",
                "desc": "首尔明洞 17 个已核实的 K-Beauty 体验：皮肤诊所、K-Pop 发型与妆容、个人色彩和头皮SPA，Klook、Creatrip、KKday 价格同屏对比。",
                "h1": "明洞 K-Beauty 指南",
                "sub": "明洞站周边的皮肤诊所、K-Pop 发型与妆容、个人色彩和头皮SPA 17 家店，在 Klook、Creatrip、KKday 三个平台比价。",
                "intro1": "明洞是首尔 K-Beauty 店铺最密集的区域。大部分工作室和诊所都在明洞站（4 号线）或乙支路入口站步行 10 分钟以内，主街后面的小巷里也有很多店。可以上午做个人色彩，下午做面部护理，回程顺路在 Olive Young 办退税。",
                "intro2": "下方每张卡片都是我们核对过的真实商品：Klook、Creatrip、KKday 的起价并排显示，已确认的最低价会标出，评分和预订数来自 Klook。点卡片上的分享按钮，可以把带语言和货币设置的准确链接发给朋友。",
                "topic": "K-Beauty 体验",
                "areaLabel": "明洞",
                "listTitle": "明洞 K-Beauty 推荐 17 家",
                "listSub": "点店铺即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · K-Beauty · 明洞",
                "title": "明洞 K-Beauty 指南 2026：皮膚診所、頭皮SPA、妝容與個人色彩 | AirToCity",
                "desc": "首爾明洞 17 個已核實的 K-Beauty 體驗：皮膚診所、K-Pop 髮型與妝容、個人色彩和頭皮SPA，Klook、Creatrip、KKday 價格同屏對比。",
                "h1": "明洞 K-Beauty 指南",
                "sub": "明洞站周邊的皮膚診所、K-Pop 髮型與妝容、個人色彩和頭皮SPA 17 家店，在 Klook、Creatrip、KKday 三個平臺比價。",
                "intro1": "明洞是首爾 K-Beauty 店鋪最密集的區域。大部分工作室和診所都在明洞站（4 號線）或乙支路入口站步行 10 分鐘以內，主街後面的小巷裡也有很多店。可以上午做個人色彩，下午做面部護理，回程順路在 Olive Young 辦退稅。",
                "intro2": "下方每張卡片都是我們核對過的真實商品：Klook、Creatrip、KKday 的起價並排顯示，已確認的最低价會標出，評分和預訂數來自 Klook。點卡片上的分享按鈕，可以把帶語言和貨幣設定的準確連結發給朋友。",
                "topic": "K-Beauty 體驗",
                "areaLabel": "明洞",
                "listTitle": "明洞 K-Beauty 推薦 17 家",
                "listSub": "點店鋪即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
    {
        "slug": "hongdae",
        "kind": "area",
        "key": "hd",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · K-BEAUTY · HONGDAE",
                "title": "Hongdae K-Beauty Guide 2026 (Seoul): Head Spa, Hair, Makeup & Personal Color | AirToCity",
                "desc": "11 verified K-beauty experiences in Hongdae, Seoul — personal color studios, head spas, K-pop hair & makeup and skin clinics, compared on Klook, Creatrip and KKday.",
                "h1": "Hongdae K-Beauty Guide",
                "sub": "Personal color, head spa, K-pop hair & makeup and skin clinics around Hongik Univ. Station and Hapjeong — 11 verified shops compared across Klook, Creatrip and KKday.",
                "intro1": "Hongdae is where locals and students go for K-beauty: the side streets between Hongik Univ. Station Exit 9 and Hapjeong are packed with personal color studios, head spas and hair salons, usually at lower prices than Myeongdong or Gangnam. Many studios here are open late and offer the same English support.",
                "intro2": "Each card lists the from-price on Klook, Creatrip and KKday side by side, marks the lowest checked price, and keeps the Klook rating and booking count. Use Share on a card to send the exact shop link with your language and currency.",
                "topic": "K-beauty experience",
                "areaLabel": "Hongdae",
                "listTitle": "Hongdae K-beauty picks (11)",
                "listSub": "Tap a shop to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · K-뷰티 · 홍대",
                "title": "홍대 K-뷰티 가이드 2026: 두피 스파·헤어·메이크업·퍼스널 컬러·피부 클리닉 | AirToCity",
                "desc": "서울 홍대의 K-뷰티 체험 11곳 — 퍼스널 컬러 스튜디오, 두피 스파, K-Pop 헤어·메이크업, 피부 클리닉을 Klook·Creatrip·KKday에서 비교하세요.",
                "h1": "홍대 K-뷰티 가이드",
                "sub": "홍대입구역·합정 주변 퍼스널 컬러·두피 스파·K-Pop 헤어·메이크업·피부 클리닉 11곳을 Klook·Creatrip·KKday 세 플랫폼으로 비교해요.",
                "intro1": "홍대는 현지인과 학생들이 K-뷰티를 받으러 가는 동네예요. 홍대입구역 9번 출구와 합정 사이 골목에 퍼스널 컬러 스튜디오, 두피 스파, 헤어살롱이 몰려 있고 가격은 보통 명동·강남보다 낮아요. 늦게까지 여는 스튜디오가 많고 영어 응대도 대부분 가능해요.",
                "intro2": "각 카드에는 Klook·Creatrip·KKday 시작가가 나란히 표시되고, 확인된 최저가와 Klook 평점·예약 수가 함께 있어요. 카드의 공유 버튼으로 언어·통화 설정이 담긴 정확한 매장 링크를 보낼 수 있어요.",
                "topic": "K-뷰티 체험",
                "areaLabel": "홍대",
                "listTitle": "홍대 K-뷰티 추천 11곳",
                "listSub": "매장을 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · Kビューティー · 弘大",
                "title": "弘大 Kビューティーガイド2026：ヘッドスパ・ヘア・メイク・パーソナルカラー・スキンクリニック | AirToCity",
                "desc": "ソウル・弘大のKビューティー体験11件 — パーソナルカラースタジオ、ヘッドスパ、K-POPヘア・メイク、スキンクリニックをKlook・Creatrip・KKdayで比較。",
                "h1": "弘大 Kビューティーガイド",
                "sub": "弘大入口駅・合井周辺のパーソナルカラー、ヘッドスパ、K-POPヘア・メイク、スキンクリニック11店を3プラットフォームで比較。",
                "intro1": "弘大は地元の人や学生がKビューティーに通うエリア。弘大入口駅9番出口と合井の間の路地にパーソナルカラースタジオ、ヘッドスパ、ヘアサロンが集まり、価格は明洞や江南より安めです。遅くまで営業する店が多く、英語対応もほぼ可能です。",
                "intro2": "各カードにKlook・Creatrip・KKdayの開始価格を並べ、確認できた最安値とKlookの評価・予約数を表示しています。共有ボタンから言語と通貨設定を含む正確な店舗リンクを送れます。",
                "topic": "Kビューティー体験",
                "areaLabel": "弘大",
                "listTitle": "弘大のKビューティーおすすめ11件",
                "listSub": "店舗をタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · K-Beauty · 弘大",
                "title": "弘大 K-Beauty 指南 2026：头皮SPA、美发、妆容、个人色彩与皮肤诊所 | AirToCity",
                "desc": "首尔弘大 11 个已核实的 K-Beauty 体验：个人色彩工作室、头皮SPA、K-Pop 发型与妆容和皮肤诊所，在 Klook、Creatrip、KKday 比价。",
                "h1": "弘大 K-Beauty 指南",
                "sub": "弘大入口站和合井周边 11 家个人色彩、头皮SPA、K-Pop 发型与妆容和皮肤诊所，在三个平台比价。",
                "intro1": "弘大是当地人和学生做 K-Beauty 的地方。弘大入口站 9 号出口与合井之间的小巷里集中了个人色彩工作室、头皮SPA 和美发店，价格通常比明洞、江南低。很多工作室营业到很晚，也普遍支持英语。",
                "intro2": "每张卡片并排显示 Klook、Creatrip、KKday 的起价，标出已确认的最低价，并保留 Klook 评分和预订数。用卡片上的分享按钮可以发送带语言和货币设置的准确店铺链接。",
                "topic": "K-Beauty 体验",
                "areaLabel": "弘大",
                "listTitle": "弘大 K-Beauty 推荐 11 家",
                "listSub": "点店铺即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · K-Beauty · 弘大",
                "title": "弘大 K-Beauty 指南 2026：頭皮SPA、美髮、妝容、個人色彩與皮膚診所 | AirToCity",
                "desc": "首爾弘大 11 個已核實的 K-Beauty 體驗：個人色彩工作室、頭皮SPA、K-Pop 髮型與妝容和皮膚診所，在 Klook、Creatrip、KKday 比價。",
                "h1": "弘大 K-Beauty 指南",
                "sub": "弘大入口站與合井周邊 11 家個人色彩、頭皮SPA、K-Pop 髮型與妝容和皮膚診所，在三個平臺比價。",
                "intro1": "弘大是當地人和學生做 K-Beauty 的地方。弘大入口站 9 號出口與合井之間的小巷裡集中了個人色彩工作室、頭皮SPA 和美髮店，價格通常比明洞、江南低。很多工作室營業到很晚，也普遍支持英語。",
                "intro2": "每張卡片並排顯示 Klook、Creatrip、KKday 的起價，標出已確認的最低价，並保留 Klook 評分和預訂數。用卡片上的分享按鈕可以發送帶語言和貨幣設定的準確店鋪連結。",
                "topic": "K-Beauty 體驗",
                "areaLabel": "弘大",
                "listTitle": "弘大 K-Beauty 推薦 11 家",
                "listSub": "點店鋪即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
    {
        "slug": "gangnam",
        "kind": "area",
        "key": "gn",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · K-BEAUTY · GANGNAM",
                "title": "Gangnam K-Beauty Guide 2026 (Seoul): Skin Clinic, Personal Color & Head Spa | AirToCity",
                "desc": "13 verified K-beauty experiences in Gangnam, Seoul — skin clinics in Gangnam and Sinsa, personal color studios in Yeoksam, and celebrity head spas in Cheongdam.",
                "h1": "Gangnam K-Beauty Guide",
                "sub": "Skin clinics, personal color studios and head spas across Gangnam, Sinsa, Yeoksam and Cheongdam — 13 verified shops compared on Klook, Creatrip and KKday.",
                "intro1": "Gangnam is Seoul's premium K-beauty belt: dermatologist-led skin clinics around Gangnam Station, personal color studios in Yeoksam and Sinsa, and celebrity hair and head-spa salons in Cheongdam and Apgujeong Rodeo. Prices run higher than Myeongdong and Hongdae, so comparing platforms pays off most here.",
                "intro2": "Every card shows the from-price on Klook, Creatrip and KKday side by side, marks the lowest checked price, and keeps Klook's rating and booking count. Share sends the exact listing with your language and currency settings.",
                "topic": "K-beauty experience",
                "areaLabel": "Gangnam",
                "listTitle": "Gangnam K-beauty picks (13)",
                "listSub": "Tap a shop to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · K-뷰티 · 강남",
                "title": "강남 K-뷰티 가이드 2026: 강남·신사 피부 클리닉·역삼 퍼스널 컬러·청담 두피 스파 | AirToCity",
                "desc": "서울 강남의 K-뷰티 체험 13곳 — 강남·신사 피부 클리닉, 역삼 퍼스널 컬러 스튜디오, 청담 두피 스파를 Klook·Creatrip·KKday에서 비교하세요.",
                "h1": "강남 K-뷰티 가이드",
                "sub": "강남·신사·역삼·청담의 피부 클리닉, 퍼스널 컬러 스튜디오, 두피 스파 13곳을 Klook·Creatrip·KKday 세 플랫폼으로 비교해요.",
                "intro1": "강남은 서울의 프리미엄 K-뷰티 벨트예요. 강남역 주변은 피부과 의원이 많고, 역삼·신사에는 퍼스널 컬러 스튜디오, 청담·압구정로데오에는 셀럽 헤어·두피 스파 살롱이 있어요. 가격이 명동·홍대보다 높은 편이라 플랫폼 비교가 특히 중요해요.",
                "intro2": "모든 카드에 Klook·Creatrip·KKday 시작가를 나란히 보여 주고 확인된 최저가를 표시하며, Klook 평점과 예약 수도 함께 담았어요. 공유 버튼을 누르면 언어·통화 설정이 포함된 정확한 상품 링크가 복사돼요.",
                "topic": "K-뷰티 체험",
                "areaLabel": "강남",
                "listTitle": "강남 K-뷰티 추천 13곳",
                "listSub": "매장을 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · Kビューティー · 江南",
                "title": "江南 Kビューティーガイド2026：スキンクリニック・パーソナルカラー・ヘッドスパ（新沙・清潭） | AirToCity",
                "desc": "ソウル・江南のKビューティー体験13件 — 江南・新沙のスキンクリニック、駅三のパーソナルカラースタジオ、清潭のヘッドスパをKlook・Creatrip・KKdayで比較。",
                "h1": "江南 Kビューティーガイド",
                "sub": "江南・新沙・駅三・清潭のスキンクリニック、パーソナルカラースタジオ、ヘッドスパ13店を3プラットフォームで比較。",
                "intro1": "江南はソウルのプレミアムKビューティーエリア。江南駅周辺には皮膚科クリニックが多く、駅三・新沙にはパーソナルカラースタジオ、清潭・狎鴎亭ロデオにはセレブ御用達のヘア・ヘッドスパサロンがあります。価格は明洞や弘大より高めなので、プラットフォームの比較が特に効きます。",
                "intro2": "全カードにKlook・Creatrip・KKdayの開始価格を並べて確認できた最安値に印を付け、Klookの評価と予約数も掲載。共有ボタンで言語・通貨設定込みの正確なリンクをコピーできます。",
                "topic": "Kビューティー体験",
                "areaLabel": "江南",
                "listTitle": "江南のKビューティーおすすめ13件",
                "listSub": "店舗をタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · K-Beauty · 江南",
                "title": "江南 K-Beauty 指南 2026：皮肤诊所、个人色彩与头皮SPA | AirToCity",
                "desc": "首尔江南 13 个已核实的 K-Beauty 体验：江南、新沙的皮肤诊所，驿三的个人色彩工作室，清潭的头皮SPA，在 Klook、Creatrip、KKday 比价。",
                "h1": "江南 K-Beauty 指南",
                "sub": "江南、新沙、驿三、清潭的皮肤诊所、个人色彩工作室和头皮SPA 13 家店，在三个平台比价。",
                "intro1": "江南是首尔高端 K-Beauty 地带：江南站周边多皮肤科诊所，驿三、新沙有个人色彩工作室，清潭、狎鸥亭罗德奥有明星常去的发型和头皮SPA 沙龙。价格比明洞、弘大高，所以比价在这里尤其重要。",
                "intro2": "每张卡片都并排显示 Klook、Creatrip、KKday 的起价，标出已确认的最低价，并附上 Klook 评分和预订数。点分享即可复制带语言和货币设置的准确链接。",
                "topic": "K-Beauty 体验",
                "areaLabel": "江南",
                "listTitle": "江南 K-Beauty 推荐 13 家",
                "listSub": "点店铺即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · K-Beauty · 江南",
                "title": "江南 K-Beauty 指南 2026：皮膚診所、個人色彩與頭皮SPA | AirToCity",
                "desc": "首爾江南 13 個已核實的 K-Beauty 體驗：江南、新沙的皮膚診所，驛三的個人色彩工作室，清潭的頭皮SPA，在 Klook、Creatrip、KKday 比價。",
                "h1": "江南 K-Beauty 指南",
                "sub": "江南、新沙、驛三、清潭的皮膚診所、個人色彩工作室和頭皮SPA 13 家店，在三個平臺比價。",
                "intro1": "江南是首爾高端 K-Beauty 地帶：江南站周邊多皮膚科診所，驛三、新沙有個人色彩工作室，清潭、狎鷗亭羅德奧有明星常去的髮型與頭皮SPA 沙龍。價格比明洞、弘大高，所以比價在這裡尤其重要。",
                "intro2": "每張卡片都並排顯示 Klook、Creatrip、KKday 的起價，標出已確認的最低价，並附上 Klook 評分和預訂數。點分享即可複製帶語言和貨幣設定的準確連結。",
                "topic": "K-Beauty 體驗",
                "areaLabel": "江南",
                "listTitle": "江南 K-Beauty 推薦 13 家",
                "listSub": "點店鋪即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
    {
        "slug": "personal-color",
        "kind": "cat",
        "key": "personal",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · PERSONAL COLOR ANALYSIS · MYEONGDONG · HONGDAE · GANGNAM",
                "title": "Personal Color Analysis in Seoul 2026: Prices, Best K-Beauty Studios & Booking Tips | AirToCity",
                "desc": "8 verified personal color studios in Seoul — Myeongdong, Hongdae and Gangnam — with prices from US$45, 3-platform comparison (Klook, Creatrip, KKday) and booking tips.",
                "h1": "Personal Color Analysis in Seoul",
                "sub": "8 verified studios in Myeongdong, Hongdae and Gangnam — compare drapes, prices and Klook · Creatrip · KKday ratings before you book.",
                "intro1": "Personal color analysis tells you which tones and shades suit your skin — most Seoul studios drape you in 100–200 fabrics, take you through your best colors and send you home with a palette or report. Sessions run about 45–120 minutes and cost roughly US$45–120, depending on group size and whether makeup or a take-home report is included.",
                "intro2": "Below are the studios we checked, with the from-price on Klook, Creatrip and KKday side by side and the lowest checked price marked. Book 1–3 weeks ahead for weekend slots, and go bare-faced with no colored contacts and a neckline that shows your collarbone.",
                "topic": "personal color studio",
                "areaLabel": "Seoul",
                "listTitle": "Personal color studios in Seoul (8)",
                "listSub": "Tap a studio to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · 퍼스널 컬러 진단 · 명동 · 홍대 · 강남",
                "title": "서울 퍼스널 컬러 진단 2026: 가격·추천 스튜디오·예약 팁 | AirToCity",
                "desc": "서울 퍼스널 컬러 스튜디오 8곳(명동·홍대·강남) — US$45부터, Klook·Creatrip·KKday 3사 비교와 예약 팁을 한눈에.",
                "h1": "서울 퍼스널 컬러 진단",
                "sub": "명동·홍대·강남 퍼스널 컬러 스튜디오 8곳을 드레이프 수, 가격, Klook·Creatrip·KKday 평점으로 비교해요.",
                "intro1": "퍼스널 컬러 진단은 내 피부톤에 맞는 컬러를 찾아 주는 서비스예요. 서울 스튜디오 대부분은 100~200색 드레이프를 얼굴에 대 보며 베스트 컬러를 찾아 주고, 팔레트나 결과지를 받아 갈 수 있어요. 진단은 45~120분, 가격은 1인 US$45~120 정도이고 단체 여부와 메이크업·결과지 포함 여부에 따라 달라요.",
                "intro2": "아래는 직접 확인한 스튜디오예요. Klook·Creatrip·KKday 시작가를 나란히 보여 주고 확인된 최저가를 표시했어요. 주말은 1~3주 전에 예약하고, 당일엔 선크림만 바른 노메이크업에 컬러렌즈·속눈썹 연장은 피하고 쇄골이 보이는 옷을 입으세요.",
                "topic": "퍼스널 컬러 스튜디오",
                "areaLabel": "서울",
                "listTitle": "서울 퍼스널 컬러 스튜디오 8곳",
                "listSub": "스튜디오를 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · パーソナルカラー診断 · 明洞・弘大・江南",
                "title": "ソウルのパーソナルカラー診断2026：料金・おすすめスタジオ・予約のコツ | AirToCity",
                "desc": "ソウルのパーソナルカラースタジオ8店（明洞・弘大・江南）— US$45から、Klook・Creatrip・KKdayの3社比較と予約のコツ。",
                "h1": "ソウルのパーソナルカラー診断",
                "sub": "明洞・弘大・江南のパーソナルカラースタジオ8店を、ドレープ数・料金・Klook・Creatrip・KKdayの評価で比較。",
                "intro1": "パーソナルカラー診断は肌に似合う色を見つけるサービス。ソウルのスタジオの多くは100〜200色のドレープを顔に当ててベストカラーを見つけ、パレットやレポートを持ち帰れます。所要45〜120分、料金は一人あたりUS$45〜120ほどで、グループかどうか、メイクやレポート付きかで変わります。",
                "intro2": "下は実際に確認したスタジオです。Klook・Creatrip・KKdayの開始価格を並べ、確認できた最安値に印を付けています。週末は1〜3週間前に予約し、当日は日焼け止めだけのすっぴん、カラコン・まつげエクステは避け、鎖骨が見える服を選びましょう。",
                "topic": "パーソナルカラースタジオ",
                "areaLabel": "ソウル",
                "listTitle": "ソウルのパーソナルカラースタジオ8店",
                "listSub": "スタジオをタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · 个人色彩诊断 · 明洞 · 弘大 · 江南",
                "title": "首尔个人色彩诊断 2026：价格、推荐工作室与预约技巧 | AirToCity",
                "desc": "首尔 8 家已核实的个人色彩工作室（明洞、弘大、江南）——US$45 起，Klook、Creatrip、KKday 三平台对比与预约技巧。",
                "h1": "首尔个人色彩诊断",
                "sub": "明洞、弘大、江南 8 家个人色彩工作室，对比色布数量、价格和 Klook·Creatrip·KKday 评分。",
                "intro1": "个人色彩诊断帮你找到适合自己肤色的颜色。首尔大部分工作室会用 100–200 色诊断布逐一比色，给出最适合的颜色，并提供色卡或报告。一次约 45–120 分钟，价格大致在每人 US$45–120，取决于团体与否以及是否含妆容、报告。",
                "intro2": "下方是我们核对过的工作室：Klook、Creatrip、KKday 起价并排显示，已确认的最低价已标出。周末请提前 1–3 周预约；当天素颜（只涂防晒），不戴彩色隐形眼镜、不接睫毛，穿露出锁骨的领口。",
                "topic": "个人色彩工作室",
                "areaLabel": "首尔",
                "listTitle": "首尔个人色彩工作室 8 家",
                "listSub": "点工作室即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · 個人色彩診斷 · 明洞 · 弘大 · 江南",
                "title": "首爾個人色彩診斷 2026：價格、推薦工作室與預約技巧 | AirToCity",
                "desc": "首爾 8 家已核實的個人色彩工作室（明洞、弘大、江南）——US$45 起，Klook、Creatrip、KKday 三平臺對比與預約技巧。",
                "h1": "首爾個人色彩診斷",
                "sub": "明洞、弘大、江南 8 家個人色彩工作室，對比色布數量、價格和 Klook·Creatrip·KKday 評分。",
                "intro1": "個人色彩診斷幫你找到適合自己膚色的顏色。首爾大部分工作室會用 100–200 色診斷布逐一比色，給出最適合的顏色，並提供色卡或報告。一次約 45–120 分鐘，價格大致在每人 US$45–120，取決於團體與否以及是否含妝容、報告。",
                "intro2": "下方是我們核對過的工作室：Klook、Creatrip、KKday 起價並排顯示，已確認的最低价已標出。週末請提前 1–3 週預約；當天素顏（只塗防曬），不戴彩色隱形眼鏡、不接睫毛，穿露出鎖骨的領口。",
                "topic": "個人色彩工作室",
                "areaLabel": "首爾",
                "listTitle": "首爾個人色彩工作室 8 家",
                "listSub": "點工作室即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
    {
        "slug": "head-spa",
        "kind": "cat",
        "key": "headspa",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · KOREAN HEAD SPA · MYEONGDONG · HONGDAE · GANGNAM",
                "title": "Korean Head Spa in Seoul 2026: Prices, Best Spots & What to Expect | AirToCity",
                "desc": "10 verified Korean head spas in Seoul — Myeongdong, Hongdae and Gangnam — from US$16, with scalp diagnosis, treatment times and Klook · Creatrip · KKday prices.",
                "h1": "Korean Head Spa in Seoul",
                "sub": "10 verified head spas in Myeongdong, Hongdae and Gangnam — from a quick US$16 scalp wash to a 90-minute Korean-medicine treatment.",
                "intro1": "A Korean head spa is a scalp treatment rather than a haircut: most sessions start with a scalp or AI diagnosis, then deep cleansing, a peeling or scaling step, a hydrating mask and a long neck-and-shoulder massage. Expect 40–120 minutes and US$16–110 depending on the course; many places are open from 8–10 AM and have next-day or same-day slots.",
                "intro2": "We checked each spot on Klook, Creatrip and KKday and show the three from-prices side by side with the lowest checked price marked. Book head spas after sightseeing — hair may stay damp after wet treatments.",
                "topic": "head spa",
                "areaLabel": "Seoul",
                "listTitle": "Korean head spas in Seoul (10)",
                "listSub": "Tap a spa to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · 한국 두피 스파 · 명동 · 홍대 · 강남",
                "title": "서울 한국 헤드 스파 2026: 가격·추천 매장·후기 팁 | AirToCity",
                "desc": "서울의 한국 헤드 스파 10곳(명동·홍대·강남) — US$16부터, 두피 진단과 코스 시간, Klook·Creatrip·KKday 가격을 비교하세요.",
                "h1": "서울 한국 헤드 스파",
                "sub": "명동·홍대·강남 헤드 스파 10곳 — US$16 두피 세정부터 90분 한방 두피 케어까지.",
                "intro1": "한국 헤드 스파는 커트가 아니라 두피 케어예요. 대부분 두피 또는 AI 진단으로 시작해 딥클렌징, 각질 제거, 수분 마스크, 목·어깨 마사지까지 이어져요. 코스에 따라 40~120분, US$16~110 정도이고, 오전 8~10시에 문을 여는 곳이 많고 당일·익일 예약도 가능해요.",
                "intro2": "매장마다 Klook·Creatrip·KKday 세 플랫폼의 시작가를 확인해 나란히 보여 주고 확인된 최저가를 표시했어요. 헤드 스파는 관광 후에 잡으면 좋고, 웻 시술 후엔 머리가 젖어 있을 수 있어요.",
                "topic": "헤드 스파",
                "areaLabel": "서울",
                "listTitle": "서울 헤드 스파 10곳",
                "listSub": "매장을 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · 韓国ヘッドスパ · 明洞・弘大・江南",
                "title": "ソウルの韓国ヘッドスパ2026：料金・おすすめ店・流れ | AirToCity",
                "desc": "ソウルのヘッドスパ10店（明洞・弘大・江南）— US$16から、頭皮診断・コース時間・Klook・Creatrip・KKdayの価格を比較。",
                "h1": "ソウルの韓国ヘッドスパ",
                "sub": "明洞・弘大・江南のヘッドスパ10店 — US$16の頭皮洗浄から90分の韓方ケアまで。",
                "intro1": "韓国ヘッドスパはカットではなく頭皮ケアです。多くは頭皮またはAI診断から始まり、ディープクレンジング、角質除去、保湿マスク、首・肩のマッサージへと続きます。コースにより40〜120分、US$16〜110ほど。朝8〜10時開店の店が多く、当日・翌日予約も取りやすいです。",
                "intro2": "各店のKlook・Creatrip・KKdayの開始価格を確認して並べ、確認できた最安値に印を付けています。ヘッドスパは観光の後に予約するのがおすすめ。ウェット施術後は髪が濡れていることがあります。",
                "topic": "ヘッドスパ",
                "areaLabel": "ソウル",
                "listTitle": "ソウルのヘッドスパ10店",
                "listSub": "店舗をタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · 韩式头皮SPA · 明洞 · 弘大 · 江南",
                "title": "首尔韩式头皮SPA 2026：价格、推荐门店与体验流程 | AirToCity",
                "desc": "首尔 10 家已核实的韩式头皮SPA（明洞、弘大、江南）——US$16 起，含头皮检测、时长与 Klook、Creatrip、KKday 价格对比。",
                "h1": "首尔韩式头皮SPA",
                "sub": "明洞、弘大、江南 10 家头皮SPA —— 从 US$16 的头皮清洁到 90 分钟韩医护理。",
                "intro1": "韩式头皮SPA不是剪发，而是头皮护理。多数从头皮或 AI 检测开始，接着深层清洁、去角质、补水发膜和长时间颈肩按摩。按疗程约 40–120 分钟，价格 US$16–110；不少店早上 8–10 点开门，常有当天或次日时段。",
                "intro2": "我们在 Klook、Creatrip、KKday 逐一核对了每家店，并排显示三个平台的起价，标出已确认的最低价。头皮SPA建议安排在观光之后——湿式护理后头发可能还是湿的。",
                "topic": "头皮SPA",
                "areaLabel": "首尔",
                "listTitle": "首尔头皮SPA 10 家",
                "listSub": "点门店即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · 韓式頭皮SPA · 明洞 · 弘大 · 江南",
                "title": "首爾韓式頭皮SPA 2026：價格、推薦門店與體驗流程 | AirToCity",
                "desc": "首爾 10 家已核實的韓式頭皮SPA（明洞、弘大、江南）——US$16 起，含頭皮檢測、時長與 Klook、Creatrip、KKday 價格對比。",
                "h1": "首爾韓式頭皮SPA",
                "sub": "明洞、弘大、江南 10 家頭皮SPA —— 從 US$16 的頭皮清潔到 90 分鐘韓醫護理。",
                "intro1": "韓式頭皮SPA不是剪髮，而是頭皮護理。多數從頭皮或 AI 檢測開始，接著深層清潔、去角質、補水髮膜和長時間頸肩按摩。按療程約 40–120 分鐘，價格 US$16–110；不少店早上 8–10 點開門，常有當天或次日時段。",
                "intro2": "我們在 Klook、Creatrip、KKday 逐一核對了每家店，並排顯示三個平臺的起價，標出已確認的最低价。頭皮SPA建議安排在觀光之後——溼式護理後頭髮可能還是溼的。",
                "topic": "頭皮SPA",
                "areaLabel": "首爾",
                "listTitle": "首爾頭皮SPA 10 家",
                "listSub": "點門店即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
    {
        "slug": "skin-clinic",
        "kind": "cat",
        "key": "skin",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · SKIN CLINIC & FACIAL · MYEONGDONG · HONGDAE · GANGNAM",
                "title": "Skin Clinic & Facial in Seoul 2026: Prices, Best K-Beauty Clinics & Booking Tips | AirToCity",
                "desc": "15 verified skin clinics and facial studios in Seoul — Myeongdong, Hongdae and Gangnam — from US$23, HIFU, hydrafacial and lifting options compared on Klook, Creatrip and KKday.",
                "h1": "Skin Clinic & Facial in Seoul",
                "sub": "15 verified skin clinics and facial studios in Myeongdong, Hongdae and Gangnam — from a US$24 skin analysis to HIFU, Hydrafacial and lifting courses.",
                "intro1": "Seoul skin clinics range from budget facials at estheticians to dermatologist-led programs with Ultherapy, Thermage and ONDA. Klook lists both, so check whether the product page says doctor or esthetician, read recent reviews, and ask for the full price list before you start. Most facials run 60–90 minutes; avoid aggressive laser or injection treatments the day before a flight.",
                "intro2": "Each clinic card shows the from-price on Klook, Creatrip and KKday side by side, marks the lowest checked price, and keeps Klook's rating and booking count. Skin goals (lifting, hydration, brightening) are tagged on every card.",
                "topic": "skin clinic",
                "areaLabel": "Seoul",
                "listTitle": "Skin clinics & facials in Seoul (15)",
                "listSub": "Tap a clinic to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · 피부 클리닉·페이셜 · 명동 · 홍대 · 강남",
                "title": "서울 피부 클리닉·페이셜 2026: 가격·추천 클리닉·예약 팁 | AirToCity",
                "desc": "서울 피부 클리닉·페이셜 15곳(명동·홍대·강남) — US$23부터, HIFU·아쿠아필·리프팅 코스를 Klook·Creatrip·KKday에서 비교하세요.",
                "h1": "서울 피부 클리닉·페이셜",
                "sub": "명동·홍대·강남 피부 클리닉·페이셜 스튜디오 15곳 — US$24 피부 분석부터 HIFU·아쿠아필·리프팅 코스까지.",
                "intro1": "서울 피부 클리닉은 가성비 페이셜부터 울쎄라·써마지·온다를 다루는 피부과 프로그램까지 다양해요. Klook에는 의원과 일반 에스테틱이 함께 있으니 상품 페이지에서 ‘의사’인지 ‘에스테티션’인지 확인하고, 최근 후기와 전체 가격표를 먼저 물어보세요. 페이셜은 보통 60~90분이며, 비행기 전날에는 레이저·주사 시술을 피하는 게 안전해요.",
                "intro2": "클리닉 카드마다 Klook·Creatrip·KKday 시작가를 나란히 보여 주고 확인된 최저가를 표시하며, Klook 평점과 예약 수도 함께 담았어요. 리프팅·수분·미백 같은 피부 고민 태그도 카드에 붙어 있어요.",
                "topic": "피부 클리닉",
                "areaLabel": "서울",
                "listTitle": "서울 피부 클리닉·페이셜 15곳",
                "listSub": "클리닉을 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · スキンクリニック・フェイシャル · 明洞・弘大・江南",
                "title": "ソウルのスキンクリニック・フェイシャル2026：料金・おすすめ・予約のコツ | AirToCity",
                "desc": "ソウルのスキンクリニック・フェイシャル15店（明洞・弘大・江南）— US$23から、HIFU・アクアピール・リフティングをKlook・Creatrip・KKdayで比較。",
                "h1": "ソウルのスキンクリニック・フェイシャル",
                "sub": "明洞・弘大・江南のスキンクリニック・フェイシャルスタジオ15店 — US$24の肌診断からHIFU・アクアピール・リフティングまで。",
                "intro1": "ソウルのスキンクリニックは、お手頃なフェイシャルからウルセラ・サーマージュ・オンダを扱う皮膚科プログラムまで幅広いです。Klookには医療クリニックと一般エステが混在しているので、「医師」か「エステティシャン」かをページで確認し、最近の口コミと料金表を事前に確認しましょう。フェイシャルは通常60〜90分。フライト前日はレーザーや注射は避けてください。",
                "intro2": "各カードにKlook・Creatrip・KKdayの開始価格を並べて確認できた最安値に印を付け、Klookの評価と予約数も表示。リフティング・保湿・美白などの肌悩みタグも付いています。",
                "topic": "スキンクリニック",
                "areaLabel": "ソウル",
                "listTitle": "ソウルのスキンクリニック・フェイシャル15店",
                "listSub": "クリニックをタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · 皮肤诊所与面部护理 · 明洞 · 弘大 · 江南",
                "title": "首尔皮肤诊所与面部护理 2026：价格、推荐诊所与预约技巧 | AirToCity",
                "desc": "首尔 15 家已核实的皮肤诊所和面部护理工作室（明洞、弘大、江南）——US$23 起，HIFU、小气泡、提拉疗程在 Klook、Creatrip、KKday 比价。",
                "h1": "首尔皮肤诊所与面部护理",
                "sub": "明洞、弘大、江南 15 家皮肤诊所和面部护理工作室 —— 从 US$24 的皮肤检测到 HIFU、小气泡和提拉疗程。",
                "intro1": "首尔皮肤诊所既有平价美容院的面部护理，也有做超声刀、热玛吉、ONDA 的皮肤科项目。Klook 上两类都有，请看商品页写的是“医生”还是“美容师”，翻看近期评价，开始前先要完整价目表。面部护理通常 60–90 分钟；乘机前一天避免刺激性激光或注射项目。",
                "intro2": "每张诊所卡片都并排显示 Klook、Creatrip、KKday 的起价，标出已确认的最低价，并附上 Klook 评分和预订数。每张卡片还标有提拉、补水、美白等肌肤需求标签。",
                "topic": "皮肤诊所",
                "areaLabel": "首尔",
                "listTitle": "首尔皮肤诊所与面部护理 15 家",
                "listSub": "点诊所即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · 皮膚診所與面部護理 · 明洞 · 弘大 · 江南",
                "title": "首爾皮膚診所與面部護理 2026：價格、推薦診所與預約技巧 | AirToCity",
                "desc": "首爾 15 家已核實的皮膚診所和面部護理工作室（明洞、弘大、江南）——US$23 起，HIFU、小氣泡、提拉療程在 Klook、Creatrip、KKday 比價。",
                "h1": "首爾皮膚診所與面部護理",
                "sub": "明洞、弘大、江南 15 家皮膚診所和面部護理工作室 —— 從 US$24 的皮膚檢測到 HIFU、小氣泡和提拉療程。",
                "intro1": "首爾皮膚診所既有平價美容院的面部護理，也有做超聲刀、熱瑪吉、ONDA 的皮膚科項目。Klook 上兩類都有，請看商品頁寫的是「醫生」還是「美容師」，翻看近期評價，開始前先要完整價目表。面部護理通常 60–90 分鐘；乘機前一天避免刺激性雷射或注射項目。",
                "intro2": "每張診所卡片都並排顯示 Klook、Creatrip、KKday 的起價，標出已確認的最低价，並附上 Klook 評分和預訂數。每張卡片還標有提拉、補水、美白等肌膚需求標籤。",
                "topic": "皮膚診所",
                "areaLabel": "首爾",
                "listTitle": "首爾皮膚診所與面部護理 15 家",
                "listSub": "點診所即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
    {
        "slug": "kpop-makeup",
        "kind": "cat",
        "key": "kpop",
        "copy": {
            "en": {
                "eyebrow": "SEOUL · K-POP HAIR & MAKEUP · MYEONGDONG · HONGDAE · GANGNAM",
                "title": "K-Pop Hair & Makeup Experience in Seoul 2026: Idol Makeup Prices & Best Studios | AirToCity",
                "desc": "8 verified K-pop hair & makeup studios in Seoul — Myeongdong, Hongdae and Gangnam — from US$27, with idol makeovers and photo shoots compared on Klook, Creatrip and KKday.",
                "h1": "K-Pop Hair & Makeup in Seoul",
                "sub": "8 verified K-pop hair & makeup studios in Myeongdong, Hongdae and Gangnam — from a US$27 idol haircut to a full idol makeover with studio photo shoot.",
                "intro1": "K-pop hair & makeup sessions are the fastest way to look like your bias: a stylist copies an idol's look — glass-skin or matte base, sharp brows, glossy lips — and finishes with hair to match. Sessions run 30–120 minutes and usually cost US$27–150; the premium option adds a studio photo shoot with a personal manager. English is common, but some studios schedule interpreters in advance.",
                "intro2": "We checked each studio on Klook, Creatrip and KKday and show the three from-prices side by side with the lowest checked price marked. Book 2–5 days ahead for makeup, and 1–3 weeks for photo-shoot packages on weekends.",
                "topic": "K-pop hair & makeup studio",
                "areaLabel": "Seoul",
                "listTitle": "K-pop hair & makeup studios in Seoul (8)",
                "listSub": "Tap a studio to open all three platforms. Prices convert to your currency above; “Est.” means estimated, not a checked price.",
            },
            "ko": {
                "eyebrow": "서울 · K-Pop 헤어·메이크업 · 명동 · 홍대 · 강남",
                "title": "서울 K-Pop 헤어·메이크업 2026: 아이돌 메이크업·가격·추천 스튜디오 | AirToCity",
                "desc": "서울 K-Pop 헤어·메이크업 스튜디오 8곳(명동·홍대·강남) — US$27부터, 아이돌 메이크업과 화보 촬영을 Klook·Creatrip·KKday에서 비교하세요.",
                "h1": "서울 K-Pop 헤어·메이크업",
                "sub": "명동·홍대·강남 K-Pop 헤어·메이크업 스튜디오 8곳 — US$27 아이돌 헤어부터 스튜디오 화보 촬영 포함 메이크업까지.",
                "intro1": "K-Pop 헤어·메이크업은 아이돌 스타일을 그대로 받아 볼 수 있는 코스예요. 스타일리스트가 글래스 스킨이나 매트 베이스, 또렷한 눈썹, 글로시 립으로 아이돌 메이크업을 재현하고 어울리는 헤어까지 마무리해요. 30~120분, 보통 US$27~150이고, 프리미엄 옵션은 퍼스널 매니저가 붙는 스튜디오 화보 촬영이 포함돼요. 영어 응대가 많지만 통역을 미리 잡아야 하는 곳도 있어요.",
                "intro2": "스튜디오마다 Klook·Creatrip·KKday의 시작가를 확인해 나란히 보여 주고 확인된 최저가를 표시했어요. 메이크업은 2~5일 전, 주말 화보 패키지는 1~3주 전에 예약하세요.",
                "topic": "K-Pop 헤어·메이크업 스튜디오",
                "areaLabel": "서울",
                "listTitle": "서울 K-Pop 헤어·메이크업 스튜디오 8곳",
                "listSub": "스튜디오를 누르면 세 플랫폼 링크가 열려요. 가격은 위에서 고른 통화로 환산되고, ‘예상’은 확인된 가격이 아닌 추정치예요.",
            },
            "ja": {
                "eyebrow": "ソウル · K-POPヘア・メイク · 明洞・弘大・江南",
                "title": "ソウルのK-POPヘア・メイク2026：アイドルメイク・料金・おすすめスタジオ | AirToCity",
                "desc": "ソウルのK-POPヘア・メイクスタジオ8店（明洞・弘大・江南）— US$27から、アイドルメイクと撮影付きプランをKlook・Creatrip・KKdayで比較。",
                "h1": "ソウルのK-POPヘア・メイク",
                "sub": "明洞・弘大・江南のK-POPヘア・メイクスタジオ8店 — US$27のアイドルヘアからスタジオ撮影付きメイクまで。",
                "intro1": "K-POPヘア・メイクはアイドルのスタイルをそのまま体験できるコース。スタイリストがグラススキンやマットベース、くっきりした眉、ツヤ唇でアイドルメイクを再現し、似合うヘアまで仕上げます。30〜120分、料金はおおむねUS$27〜150。プレミアムプランには専任マネージャー付きのスタジオ撮影も含まれます。英語対応が多く、通訳を事前手配する店もあります。",
                "intro2": "各スタジオのKlook・Creatrip・KKdayの開始価格を確認して並べ、確認できた最安値に印を付けています。メイクは2〜5日前、週末の撮影パックは1〜3週間前に予約しましょう。",
                "topic": "K-POPヘア・メイクスタジオ",
                "areaLabel": "ソウル",
                "listTitle": "ソウルのK-POPヘア・メイクスタジオ8店",
                "listSub": "スタジオをタップすると3プラットフォームのリンクが開きます。価格は上の通貨に換算され、「目安」は確認済みの価格ではなく推定値です。",
            },
            "zh-CN": {
                "eyebrow": "首尔 · K-Pop 发型与妆容 · 明洞 · 弘大 · 江南",
                "title": "首尔 K-Pop 发型与妆容体验 2026：偶像妆容、价格与推荐工作室 | AirToCity",
                "desc": "首尔 8 家已核实的 K-Pop 发型与妆容工作室（明洞、弘大、江南）——US$27 起，偶像妆容与写真拍摄在 Klook、Creatrip、KKday 比价。",
                "h1": "首尔 K-Pop 发型与妆容",
                "sub": "明洞、弘大、江南 8 家 K-Pop 发型与妆容工作室 —— 从 US$27 的偶像美发到含工作室写真拍摄的完整造型。",
                "intro1": "K-Pop 发型与妆容是最快体验偶像造型的方式：造型师复刻偶像妆容——水光或雾面底妆、利落眉形、水润唇妆——再配上合适的发型。一次 30–120 分钟，价格约 US$27–150；高端套餐还含专属管家陪同的工作室写真拍摄。普遍可用英语，但部分工作室需要提前安排翻译。",
                "intro2": "我们在 Klook、Creatrip、KKday 逐一核对每家工作室，并排显示三个平台的起价，标出已确认的最低价。妆容请提前 2–5 天预约，周末写真套餐提前 1–3 周。",
                "topic": "K-Pop 发型与妆容工作室",
                "areaLabel": "首尔",
                "listTitle": "首尔 K-Pop 发型与妆容工作室 8 家",
                "listSub": "点工作室即可打开三个平台的链接。价格按上方所选货币换算；“预估”是估算，不是已确认价格。",
            },
            "zh-TW": {
                "eyebrow": "首爾 · K-Pop 髮型與妝容 · 明洞 · 弘大 · 江南",
                "title": "首爾 K-Pop 髮型與妝容體驗 2026：偶像妝容、價格與推薦工作室 | AirToCity",
                "desc": "首爾 8 家已核實的 K-Pop 髮型與妝容工作室（明洞、弘大、江南）——US$27 起，偶像妝容與寫真拍攝在 Klook、Creatrip、KKday 比價。",
                "h1": "首爾 K-Pop 髮型與妝容",
                "sub": "明洞、弘大、江南 8 家 K-Pop 髮型與妝容工作室 —— 從 US$27 的偶像美髮到含工作室寫真拍攝的完整造型。",
                "intro1": "K-Pop 髮型與妝容是最快體驗偶像造型的方式：造型師複刻偶像妝容——水光或霧面底妝、俐落眉形、水潤唇妝——再配上合適的髮型。一次 30–120 分鐘，價格約 US$27–150；高端套餐還含專屬管家陪同的工作室寫真拍攝。普遍可用英語，但部分工作室需要提前安排翻譯。",
                "intro2": "我們在 Klook、Creatrip、KKday 逐一核對每家工作室，並排顯示三個平臺的起價，標出已確認的最低价。妝容請提前 2–5 天預約，週末寫真套餐提前 1–3 週。",
                "topic": "K-Pop 髮型與妝容工作室",
                "areaLabel": "首爾",
                "listTitle": "首爾 K-Pop 髮型與妝容工作室 8 家",
                "listSub": "點工作室即可打開三個平臺的連結。價格按上方所選貨幣換算；「預估」是估算，不是已確認價格。",
            },
        },
    },
]

# Related-guide links (label key in I18N for each landing page).
RELATED = [
    ("myeongdong", "lpMyeongdong"),
    ("hongdae", "lpHongdae"),
    ("gangnam", "lpGangnam"),
    ("personal-color", "lpPersonalColor"),
    ("head-spa", "lpHeadSpa"),
    ("skin-clinic", "lpSkinClinic"),
    ("kpop-makeup", "lpKpopMakeup"),
]

LP_CSS = """
  .crumbs { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 12px; color: var(--quiet); margin: 0 2px 10px; }
  .crumbs a { text-decoration: none; color: var(--quiet); }
  .crumbs span[aria-current] { color: var(--text); font-weight: 600; }
  .lp-intro { margin: 0 0 10px; font-size: 14px; line-height: 1.65; color: var(--text); }
  .lp-intro:last-child { margin-bottom: 0; }
  .exp.top { border: 1.5px solid var(--pink); }
  .exp .rank { display: inline-flex; align-items: center; font-size: 11.5px; font-weight: 800; border-radius: 999px; padding: 4px 9px; background: var(--pink-bg); color: var(--pink); }
  .lp-links { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  .lp-links a { flex: 1 1 140px; text-align: center; text-decoration: none; font-size: 12.5px; font-weight: 600; color: var(--text); background: var(--fill); border-radius: 12px; padding: 11px 8px; }
  .lp-links a[aria-current] { background: var(--key); color: var(--on-key); }
  .lp-cta { margin-top: 12px; }
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def esc(value) -> str:
    return html.escape(str(value), quote=True)


def load_kb_globals(src: str) -> dict:
    out = {}
    for name in ["__KB_DATA__", "__KB_I18N__", "__KB_CATS__", "__KB_AREAS__", "__KB_TIERS__", "__KB_STATIONS__", "__KB_SKIN_GOALS__"]:
        m = re.search(r"window\." + re.escape(name) + r" = (.*?);\n", src)
        if not m:
            raise SystemExit(f"missing window.{name} in kbeauty/index.html")
        out[name] = json.loads(m.group(1))
    m = re.search(r"window\.__KB_VERIFIED__ = (.*?);\n", src)
    out["__KB_VERIFIED__"] = json.loads(m.group(1)) if m else ""
    m = re.search(r"<style>(.*?)</style>", src, re.S)
    out["__KB_CSS__"] = m.group(1)
    return out


def booked_num(b) -> int:
    if not b:
        return 0
    m = re.search(r"([0-9.]+)(K)?", str(b).replace(",", ""))
    if not m:
        return 0
    return round(float(m.group(1)) * (1000 if m.group(2) else 1))


def rev_num(r) -> int:
    if not r:
        return 0
    m = re.search(r"([0-9.]+)(K)?", str(r).replace(",", ""))
    if not m:
        return 0
    return round(float(m.group(1)) * (1000 if m.group(2) else 1))


def usd_money(n: float) -> str:
    r = round(float(n) * 100) / 100
    cents = round(r * 100) % 100
    return "US$" + (f"{r:,.2f}" if cents else f"{r:,.0f}")


def est_money(n: float) -> str:
    return "Est. " + usd_money(n) + "~"


def cr_url(l: dict, lang: str = "en") -> str:
    loc = CR_LOC[lang]
    sep = "&" if "?" in l["cr"] else "?"
    return "https://creatrip.com/" + loc + "/" + l["cr"] + sep + "utm_source=" + CR_CODE + "&aff_id=" + CR_CODE


def kk_url(l: dict, lang: str = "en") -> str:
    loc = KK_LOC[lang]
    target = "https://www.kkday.com/" + loc + "/" + l["kk"]
    return KK_SHORT + "?u=" + quote(target, safe="-_.!~*'()")


def best_platform(l: dict):
    ver = {}
    if l.get("price") is not None and l.get("price") != "":
        ver["klook"] = float(l["price"])
    if l.get("crPrice") is not None:
        ver["cr"] = float(l["crPrice"])
    if l.get("kkPrice") is not None:
        ver["kk"] = float(l["kkPrice"])
    keys = sorted(ver, key=lambda k: ver[k])
    if len(keys) >= 2 and ver[keys[0]] <= ver[keys[1]] * 0.99:
        return keys[0]
    return None


def save_vs_next(l: dict):
    """(saving amount USD, saving %) of the cheapest checked platform vs the next-lowest."""
    best = best_platform(l)
    if not best:
        return 0.0, 0
    ver = {}
    if l.get("price") is not None and l.get("price") != "":
        ver["klook"] = float(l["price"])
    if l.get("crPrice") is not None:
        ver["cr"] = float(l["crPrice"])
    if l.get("kkPrice") is not None:
        ver["kk"] = float(l["kkPrice"])
    nxt = min(v for k, v in ver.items() if k != best)
    amt = nxt - ver[best]
    return amt, max(1, round(amt / nxt * 100))


def cmp_bar_html(l: dict) -> str:
    """Static (EN/USD) 3-platform compare bar; mirrors cmpBarHTML() in the page JS."""
    best = best_platform(l)
    amt, pct = save_vs_next(l)
    save_html = f'<span class="psave">Save {esc(usd_money(amt))} ({pct}%)</span>' if best else ""

    def cell(href, cls, brand, val_html, is_best, aria):
        return (
            f'<a class="pcell {cls}{" best" if is_best else ""}" href="{esc(href)}" target="_blank" rel="sponsored noopener" aria-label="{esc(aria)}">'
            + ('<span class="pbest">BEST</span>' if is_best else "")
            + f'<span class="ptop"><span class="pbrand">{esc(brand)}</span><span class="parr" aria-hidden="true">→</span></span>{val_html}'
            + (save_html if is_best else "")
            + '</a>'
        )

    if l.get("price") is not None and l.get("price") != "":
        k_val = f'<span class="pval">{esc(usd_money(float(l["price"])))}</span>'
    else:
        k_val = f'<span class="pval quiet">{esc(est_money(l["sortPriceUsd"]))}</span>'
    cr_val = f'<span class="pval">{esc(usd_money(l["crPrice"]))}</span>' if l.get("crPrice") is not None else '<span class="pval chk">Check price</span>'
    kk_val = f'<span class="pval">{esc(usd_money(l["kkPrice"]))}</span>' if l.get("kkPrice") is not None else '<span class="pval chk">Check price</span>'
    return (
        '<div class="cmp-bar">'
        + cell(l["url"], "klook", "Klook", k_val, best == "klook", "View on Klook")
        + cell(cr_url(l), "cr", "Creatrip", cr_val, best == "cr", "View on Creatrip")
        + cell(kk_url(l), "kk", "KKday", kk_val, best == "kk", "View on KKday")
        + '</div><p class="cmp-trust">✓ Official partner · Instant confirmation · Free cancellation</p>'
    )


def rating_meta_en(l: dict) -> list[str]:
    out = []
    if l.get("rating") is not None:
        out.append(f"★ {float(l['rating']):.1f} · {l['reviews']} reviews")
    elif l.get("reviews"):
        out.append(f"NEW · {l['reviews']} reviews")
    else:
        out.append("New · few reviews yet")
    if l.get("booked"):
        out.append(f"{l['booked']} booked")
    return out


def static_card(l: dict, idx: int, g: dict) -> str:
    top = idx < 3
    area = g["__KB_AREAS__"][l["area"]]["en"]
    station = g["__KB_STATIONS__"][l["st"]]["en"]
    meta = ["📍 " + area + " · " + station] + rating_meta_en(l)
    meta_html = "".join(f"<span>{esc(m)}</span>" for m in meta)
    return (
        f'<article class="exp{" top" if top else ""}" id="exp-{esc(l["id"])}" data-cat="{esc(l["cat"])}" data-area="{esc(l["area"])}" '
        f'data-skin="{esc(",".join(l.get("skin") or []))}" data-price="{l["sortPriceUsd"]}">'
        + (f'<div class="exp-top"><span class="rank">Top pick {idx + 1}</span></div>' if top else "")
        + f'<h3 class="exp-name">{esc(l["name"]["en"])}</h3>'
        + f'<p class="exp-meta">{meta_html}</p>'
        + f'<p class="exp-blurb">{esc(l["blurb"]["en"])}</p>'
        + cmp_bar_html(l)
        + f'<div class="exp-foot"><button class="share-btn" type="button" data-share-item="{esc(l["id"])}">🔗 Share</button></div>'
        + "</article>"
    )


def select_items(data: list[dict], page: dict) -> list[dict]:
    if page["kind"] == "area":
        items = [l for l in data if l["area"] == page["key"]]
    else:
        items = [l for l in data if l["cat"] == page["key"]]
    return sorted(items, key=lambda l: (-booked_num(l.get("booked")), -(l.get("rating") or -1), -rev_num(l.get("reviews"))))


def faq_facts(subset: list[dict], copy_en: dict) -> dict:
    cheap = min(subset, key=lambda l: l["sortPriceUsd"])
    top = max(subset, key=lambda l: (booked_num(l.get("booked")), l.get("rating") or -1, rev_num(l.get("reviews"))))
    rated = top.get("rating")
    return {
        "topic": copy_en["topic"],
        "area": copy_en["areaLabel"],
        "n": str(len(subset)),
        "min": usd_money(min(l["sortPriceUsd"] for l in subset)),
        "max": usd_money(max(l["sortPriceUsd"] for l in subset)),
        "cheap": cheap["name"]["en"],
        "cheapPrice": usd_money(cheap["sortPriceUsd"]),
        "top": top["name"]["en"],
        "rating": f"{float(rated):.1f}★" if rated is not None else "",
        "booked": f"{top['booked']} booked" if top.get("booked") else "",
    }


def fill(template: str, facts: dict) -> str:
    out = template
    for k, v in facts.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def statics_en_faq(subset: list[dict], copy_en: dict) -> list[tuple[str, str]]:
    facts = faq_facts(subset, copy_en)
    return [
        (fill(LP_SHARED["lpCostQ"]["en"], facts), fill(LP_SHARED["lpCostA"]["en"], facts)),
        (fill(LP_SHARED["lpBookQ"]["en"], facts), fill(LP_SHARED["lpBookA"]["en"], facts)),
    ]


def jsonld_blocks(blocks: list[dict]) -> str:
    out = []
    for block in blocks:
        payload = json.dumps(block, ensure_ascii=False, indent=2).replace("<", "\\u003c")
        out.append(f'<script type="application/ld+json">\n{payload}\n</script>')
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Client script for a landing page (card rendering, i18n, currency, share)
# ---------------------------------------------------------------------------
LP_JS = r"""
(function () {
  var DATA = window.__KB_DATA__;
  var I18N = window.__KB_I18N__;
  var CATS = window.__KB_CATS__;
  var AREAS = window.__KB_AREAS__;
  var STATIONS = window.__KB_STATIONS__;
  var VERIFIED = window.__KB_VERIFIED__;
  var $ = function (s) { return document.querySelector(s); };
  var state = { lang: 'en', cur: 'USD' };
  var RATES = { USD: 1, KRW: 1342.84, JPY: 161.71, TWD: 33.12, CNY: 7.12, HKD: 7.78 };
  var CUR_SYM = { USD: 'US$', KRW: '₩', JPY: '¥', TWD: 'NT$', CNY: '¥', HKD: 'HK$' };
  function normLang(v) {
    var p = String(v || '').toLowerCase();
    if (p === 'zh-tw' || p === 'zh-hk' || p === 'zh-mo' || p.indexOf('zh-hant') === 0) return 'zh-TW';
    if (p.indexOf('zh') === 0) return 'zh-CN';
    if (p.indexOf('ko') === 0) return 'ko';
    if (p.indexOf('ja') === 0) return 'ja';
    if (p.indexOf('en') === 0) return 'en';
    return p;
  }
  function detectLang() {
    var q = '';
    try { q = new URLSearchParams(window.location.search).get('lang') || ''; } catch (err) {}
    var p = normLang(q);
    if (I18N[p]) return p;
    try {
      var ls = normLang(localStorage.getItem('lang') || '');
      if (I18N[ls]) return ls;
    } catch (err) {}
    try {
      var kb = normLang(localStorage.getItem('kb_lang') || '');
      if (I18N[kb]) return kb;
    } catch (err) {}
    var nav = normLang(navigator.language || 'en');
    if (I18N[nav]) return nav;
    return 'en';
  }
  function persistLang(lg) {
    try {
      localStorage.setItem('lang', lg);
      localStorage.setItem('kb_lang', lg);
    } catch (err) {}
  }
  function detectCur() {
    var q = '';
    try { q = (new URLSearchParams(window.location.search).get('cur') || '').toUpperCase(); } catch (err) {}
    if (RATES[q]) return q;
    try {
      var saved = (localStorage.getItem('kb_cur') || '').toUpperCase();
      if (RATES[saved]) return saved;
      var shared = (localStorage.getItem('cur') || '').toUpperCase();
      if (RATES[shared]) return shared;
    } catch (err) {}
    return 'USD';
  }
  function persistCur(c) {
    try {
      localStorage.setItem('kb_cur', c);
      localStorage.setItem('cur', c);
    } catch (err) {}
  }
  function syncUrl() {
    try {
      var u = new URL(window.location.href);
      u.searchParams.set('lang', state.lang);
      u.searchParams.set('cur', state.cur);
      history.replaceState(null, '', u.pathname + u.search + u.hash);
    } catch (err) {}
  }
  state.lang = detectLang();
  persistLang(state.lang);
  state.cur = detectCur();
  try {
    var qc = (new URLSearchParams(window.location.search).get('cur') || '').toUpperCase();
    if (RATES[qc]) persistCur(qc);
  } catch (err) {}

  function money(usd) {
    var n = Number(usd) || 0;
    var c = state.cur;
    if (c === 'USD') {
      var r2 = Math.round(n * 100) / 100;
      return 'US$' + r2.toLocaleString('en-US', { minimumFractionDigits: (Math.round(r2 * 100) % 100 === 0 ? 0 : 2), maximumFractionDigits: 2 });
    }
    var v = n * (RATES[c] || 1);
    if (c === 'KRW' || c === 'JPY') {
      var r = v >= 1000 ? Math.round(v / 100) * 100 : Math.round(v / 10) * 10;
      return CUR_SYM[c] + r.toLocaleString('en-US');
    }
    return CUR_SYM[c] + Math.round(v).toLocaleString('en-US');
  }
  function estMoney(usd) { return t('estShort') + ' ' + money(usd) + '~'; }
  function t(k) { return I18N[state.lang][k]; }
  function tl(o) { return o ? (o[state.lang] || o.en) : ''; }
  function fmt(s, map) {
    Object.keys(map).forEach(function (k) { s = s.split('{' + k + '}').join(map[k]); });
    return s;
  }
  function esc(x) {
    return String(x == null ? '' : x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function bookedNum(b) {
    if (!b) return 0;
    var m = String(b).replace(/,/g, '').match(/([0-9.]+)(K)?/);
    if (!m) return 0;
    return Math.round(parseFloat(m[1]) * (m[2] ? 1000 : 1));
  }
  function revNum(r) {
    if (!r) return 0;
    var m = String(r).replace(/,/g, '').match(/([0-9.]+)(K)?/);
    if (!m) return 0;
    return Math.round(parseFloat(m[1]) * (m[2] ? 1000 : 1));
  }

  var CR_CODE = 'AFF-imq7e4g';
  var KK_SHORT = 'https://kkday.tpm.li/bIZa54Uz';
  var CR_LOC = { 'en': 'en', 'ko': 'en', 'ja': 'ja', 'zh-CN': 'zh-cn', 'zh-TW': 'zh-tw' };
  var KK_LOC = { 'en': 'en', 'ko': 'ko', 'ja': 'ja', 'zh-CN': 'zh-cn', 'zh-TW': 'zh-tw' };
  function crUrl(path) {
    var loc = CR_LOC[state.lang] || 'en';
    var sep = path.indexOf('?') >= 0 ? '&' : '?';
    return 'https://creatrip.com/' + loc + '/' + path + sep + 'utm_source=' + CR_CODE + '&aff_id=' + CR_CODE;
  }
  function kkUrl(path) {
    var loc = KK_LOC[state.lang] || 'en';
    var target = 'https://www.kkday.com/' + loc + '/' + path;
    return KK_SHORT + '?u=' + encodeURIComponent(target);
  }
  function cmpBarHTML(l) {
    var ver = {};
    if (l.price != null && l.price !== '') ver.klook = parseFloat(l.price);
    if (l.crPrice != null) ver.cr = l.crPrice;
    if (l.kkPrice != null) ver.kk = l.kkPrice;
    var keys = Object.keys(ver);
    var best = null, saveAmt = 0, savePct = 0;
    if (keys.length >= 2) {
      keys.sort(function (a, b) { return ver[a] - ver[b]; });
      if (ver[keys[0]] <= ver[keys[1]] * 0.99) {
        best = keys[0];
        saveAmt = ver[keys[1]] - ver[keys[0]];
        savePct = Math.max(1, Math.round(saveAmt / ver[keys[1]] * 100));
      }
    }
    var saveHTML = best
      ? '<span class="psave">' + esc(fmt(t('saveFmt'), { amt: money(saveAmt), pct: savePct })) + '</span>'
      : '';
    function cell(href, cls, brand, valHTML, isBest, aria) {
      return '<a class="pcell ' + cls + (isBest ? ' best' : '') + '" href="' + esc(href) + '" target="_blank" rel="sponsored noopener" aria-label="' + esc(aria) + '">' +
        (isBest ? '<span class="pbest">' + esc(t('lowestBadge')) + '</span>' : '') +
        '<span class="ptop"><span class="pbrand">' + esc(brand) + '</span><span class="parr" aria-hidden="true">→</span></span>' + valHTML +
        (isBest ? saveHTML : '') + '</a>';
    }
    var kVal = ver.klook != null
      ? '<span class="pval">' + esc(money(ver.klook)) + '</span>'
      : '<span class="pval quiet">' + esc(estMoney(l.sortPriceUsd)) + '</span>';
    function chkHTML(txt) {
      return '<span class="pval chk">' + esc(String(txt).replace(/\s*→\s*$/, '')) + '</span>';
    }
    var crVal = ver.cr != null ? '<span class="pval">' + esc(money(ver.cr)) + '</span>' : chkHTML(t('checkPrice'));
    var kkVal = ver.kk != null ? '<span class="pval">' + esc(money(ver.kk)) + '</span>' : chkHTML(t('checkPrice'));
    return '<div class="cmp-bar">' +
      cell(l.url, 'klook', 'Klook', kVal, best === 'klook', t('cmpAriaKlook')) +
      cell(crUrl(l.cr), 'cr', 'Creatrip', crVal, best === 'cr', t('cmpAriaCr')) +
      cell(kkUrl(l.kk), 'kk', 'KKday', kkVal, best === 'kk', t('cmpAriaKk')) +
      '</div>' +
      '<p class="cmp-trust">' + esc(t('cmpTrust')) + '</p>';
  }

  function ratingMeta(l) {
    var out = [];
    if (l.rating != null) out.push('★ ' + l.rating.toFixed(1) + ' · ' + fmt(t('reviews'), { n: l.reviews }));
    else if (l.reviews) out.push(t('newLabel') + ' · ' + fmt(t('reviews'), { n: l.reviews }));
    else out.push(t('newFew'));
    if (l.booked) out.push(fmt(t('booked'), { n: l.booked }));
    return out;
  }

  function cardHTML(l, i) {
    var top = i < 3;
    var meta = ['📍 ' + tl(AREAS[l.area]) + ' · ' + tl(STATIONS[l.st])].concat(ratingMeta(l));
    return '<article class="exp' + (top ? ' top' : '') + '" id="exp-' + esc(l.id) + '" data-cat="' + l.cat + '" data-area="' + l.area + '" data-skin="' + (l.skin || []).join(',') + '" data-price="' + l.sortPriceUsd + '">' +
      (top ? '<div class="exp-top"><span class="rank">' + esc(t('topPick')) + ' ' + (i + 1) + '</span></div>' : '') +
      '<h3 class="exp-name">' + esc(tl(l.name)) + '</h3>' +
      '<p class="exp-meta">' + meta.map(function (m) { return '<span>' + esc(m) + '</span>'; }).join('') + '</p>' +
      '<p class="exp-blurb">' + esc(tl(l.blurb)) + '</p>' +
      cmpBarHTML(l) +
      '<div class="exp-foot"><button class="share-btn" type="button" data-share-item="' + esc(l.id) + '">🔗 ' + esc(t('share')) + '</button></div>' +
      '</article>';
  }

  function faqItems() {
    var cheap = DATA[0], top = DATA[0];
    var min = DATA[0].sortPriceUsd, max = DATA[0].sortPriceUsd;
    DATA.forEach(function (l) {
      if (l.sortPriceUsd < min) { min = l.sortPriceUsd; cheap = l; }
      if (l.sortPriceUsd > max) max = l.sortPriceUsd;
      if (bookedNum(l.booked) > bookedNum(top.booked) ||
        (bookedNum(l.booked) === bookedNum(top.booked) && (l.rating || 0) > (top.rating || 0))) top = l;
    });
    var d = {
      topic: t('lpTopic'), area: t('lpAreaLabel'), n: DATA.length,
      min: money(min), max: money(max),
      cheap: tl(cheap.name), cheapPrice: money(cheap.sortPriceUsd),
      top: tl(top.name), rating: top.rating != null ? top.rating.toFixed(1) + '★' : '',
      booked: top.booked ? fmt(t('booked'), { n: top.booked }) : ''
    };
    return [[fmt(t('lpCostQ'), d), fmt(t('lpCostA'), d)], [fmt(t('lpBookQ'), d), fmt(t('lpBookA'), d)]];
  }

  function renderTexts() {
    document.documentElement.lang = state.lang;
    document.title = t('lpTitle');
    var md = document.querySelector('meta[name="description"]');
    if (md) md.setAttribute('content', t('lpDesc'));
    var og = document.querySelector('meta[property="og:title"]');
    if (og) og.setAttribute('content', t('lpTitle'));
    var ogd = document.querySelector('meta[property="og:description"]');
    if (ogd) ogd.setAttribute('content', t('lpDesc'));
    var tw = document.querySelector('meta[name="twitter:title"]');
    if (tw) tw.setAttribute('content', t('lpTitle'));
    var twd = document.querySelector('meta[name="twitter:description"]');
    if (twd) twd.setAttribute('content', t('lpDesc'));
    Array.prototype.forEach.call(document.querySelectorAll('[data-i18n]'), function (el) {
      var k = el.getAttribute('data-i18n');
      if (I18N[state.lang][k] != null) el.textContent = t(k);
    });
    $('#statsLine').textContent = fmt(t('lpStats'), { n: DATA.length, area: t('lpAreaLabel') });
    $('#verifiedLine').textContent = fmt(t('verified'), { date: VERIFIED });
    var curSeg = $('#curSeg');
    if (curSeg) curSeg.setAttribute('aria-label', t('curLabel'));
    Array.prototype.forEach.call(document.querySelectorAll('#langSeg .seg'), function (b) {
      var on = b.getAttribute('data-lang') === state.lang;
      b.classList.toggle('active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    Array.prototype.forEach.call(document.querySelectorAll('#curSeg .seg'), function (b) {
      var on = b.getAttribute('data-cur') === state.cur;
      b.classList.toggle('active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function renderCards() {
    $('#dirGrid').innerHTML = DATA.map(cardHTML).join('');
    $('#dirCount').textContent = fmt(t('count'), { n: DATA.length });
  }

  function renderFaq() {
    $('#faqList').innerHTML = faqItems().map(function (it) {
      return '<details class="faq-item"><summary>' + esc(it[0]) + '</summary><p>' + esc(it[1]) + '</p></details>';
    }).join('');
  }

  function renderAll() {
    renderTexts();
    renderCards();
    renderFaq();
  }

  /* ---- Share / copy link ---- */
  function toast(msg) {
    var el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(window._kbtt);
    window._kbtt = setTimeout(function () { el.classList.remove('show'); }, 2000);
  }
  function copyText(text) {
    var legacy = function () {
      try {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-9999px';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        ta.setSelectionRange(0, text.length);
        var ok = document.execCommand('copy');
        document.body.removeChild(ta);
        toast(t(ok ? 'linkCopied' : 'copyFail'));
      } catch (err) { toast(t('copyFail')); }
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(t('linkCopied')); }, legacy);
    } else legacy();
  }
  function shareLink(url, title) {
    var isMobile = /Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent || '');
    if (isMobile && navigator.share) {
      navigator.share({ title: title || document.title, url: url }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        copyText(url);
      });
    } else copyText(url);
  }
  function itemShareUrl(id) {
    var u = new URL(window.location.href);
    u.search = '?lang=' + encodeURIComponent(state.lang) + '&cur=' + encodeURIComponent(state.cur);
    u.hash = id ? ('#exp-' + id) : '';
    return u.toString();
  }
  document.addEventListener('click', function (ev) {
    var b = ev.target && ev.target.closest ? ev.target.closest('[data-share-item]') : null;
    if (!b) return;
    var id = b.getAttribute('data-share-item');
    var item = null;
    for (var i = 0; i < DATA.length; i++) { if (DATA[i].id === id) { item = DATA[i]; break; } }
    shareLink(itemShareUrl(id), item ? tl(item.name) : document.title);
  });

  function focusHash() {
    var h = window.location.hash || '';
    if (h.indexOf('#exp-') !== 0) return;
    var el = document.getElementById(h.slice(1));
    if (!el) return;
    el.classList.add('flash');
    clearTimeout(window._kbfh);
    window._kbfh = setTimeout(function () {
      var e2 = document.getElementById(h.slice(1));
      if (e2) e2.classList.remove('flash');
    }, 3200);
    setTimeout(function () { try { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (err) { el.scrollIntoView(); } }, 60);
  }

  Array.prototype.forEach.call(document.querySelectorAll('#langSeg .seg'), function (b) {
    b.addEventListener('click', function () {
      var lg = b.getAttribute('data-lang');
      if (!I18N[lg] || lg === state.lang) return;
      state.lang = lg;
      persistLang(lg);
      syncUrl();
      renderAll();
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll('#curSeg .seg'), function (b) {
    b.addEventListener('click', function () {
      var c = b.getAttribute('data-cur');
      if (!RATES[c] || c === state.cur) return;
      state.cur = c;
      persistCur(c);
      syncUrl();
      renderAll();
    });
  });

  function loadRates() {
    try {
      if (typeof fetch !== 'function') return;
      fetch('https://open.er-api.com/v6/latest/USD', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
        if (!d || d.result !== 'success' || !d.rates) return;
        var changed = false;
        Object.keys(RATES).forEach(function (k) {
          var v = d.rates[k];
          if (typeof v === 'number' && v > 0 && Math.abs(v - RATES[k]) / RATES[k] > 0.0005) { RATES[k] = v; changed = true; }
        });
        if (changed) { renderCards(); renderFaq(); focusHash(); }
      }).catch(function () {});
    } catch (err) {}
  }

  renderAll();
  focusHash();
  loadRates();
})();
"""


def build_page(page: dict, subset: list[dict], g: dict) -> str:
    slug = page["slug"]
    url = f"{SITE}/kbeauty/{slug}/"
    copy = page["copy"]
    c_en = copy["en"]

    # I18N = shared K-Beauty strings + landing-page strings + this page's copy.
    i18n = {}
    for lang in LANGS:
        d = dict(g["__KB_I18N__"][lang])
        for k, v in LP_SHARED.items():
            d[k] = v[lang]
        pc = copy[lang]
        d.update({
            "lpTitle": pc["title"],
            "lpDesc": pc["desc"],
            "lpEyebrow": pc["eyebrow"],
            "lpH1": pc["h1"],
            "lpSub": pc["sub"],
            "lpIntro1": pc["intro1"],
            "lpIntro2": pc["intro2"],
            "lpTopic": pc["topic"],
            "lpAreaLabel": pc["areaLabel"],
            "lpListTitle": pc["listTitle"],
            "lpListSub": pc["listSub"],
        })
        i18n[lang] = d

    # Head meta
    crumb_key = "lpAreaLabel" if page["kind"] == "area" else "lpH1"
    crumb_en = c_en["areaLabel"] if page["kind"] == "area" else c_en["h1"]
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{lg}" href="{url}?lang={lg}">' for lg in LANGS
    ) + f'\n<link rel="alternate" hreflang="x-default" href="{url}">'
    og_alt = "\n".join(
        f'<meta property="og:locale:alternate" content="{OG_LOCALES[lg]}">' for lg in LANGS if lg != "en"
    )

    # JSON-LD
    faqs_en = statics_en_faq(subset, c_en)
    facts = faq_facts(subset, c_en)
    blocks = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "@id": url + "#webpage",
            "url": url,
            "name": c_en["title"],
            "description": c_en["desc"],
            "inLanguage": LANGS,
            "isPartOf": {"@type": "WebSite", "name": "AirToCity", "url": SITE + "/"},
            "publisher": {"@type": "Organization", "name": "AirToCity", "url": SITE + "/"},
            "about": [c_en["topic"], "Seoul K-Beauty", "K-beauty prices", "Klook Creatrip KKday comparison"],
            "dateModified": LASTMOD,
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "AirToCity", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Seoul K-Beauty Guide", "item": SITE + "/kbeauty/"},
                {"@type": "ListItem", "position": 3, "name": c_en["h1"], "item": url},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "@id": url + "#list",
            "name": c_en["listTitle"],
            "numberOfItems": len(subset),
            "itemListOrder": "https://schema.org/ItemListOrderDescending",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": l["name"]["en"], "url": l["url"]}
                for i, l in enumerate(subset)
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "@id": url + "#faq",
            "url": url,
            "inLanguage": "en",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs_en
            ],
        },
    ]

    # Static (EN) HTML
    cards_static = "\n".join(static_card(l, i, g) for i, l in enumerate(subset))
    faq_static = "\n".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faqs_en
    )
    related_links = []
    for rslug, rkey in RELATED:
        href = f"/kbeauty/{rslug}/"
        if rslug == slug:
            related_links.append(f'<a href="{href}" aria-current="page" data-i18n="{rkey}">EN</a>')
        else:
            related_links.append(f'<a href="{href}" data-i18n="{rkey}">EN</a>')

    lang_btns = "\n".join(
        f'        <button class="seg{" active" if lg == "en" else ""}" type="button" data-lang="{lg}" aria-pressed="{"true" if lg == "en" else "false"}">{lbl}</button>'
        for lg, lbl in [("en", "EN"), ("ko", "한국어"), ("ja", "日本語"), ("zh-CN", "简体中文"), ("zh-TW", "繁體中文")]
    )
    cur_btns = "\n".join(
        f'        <button class="seg{" active" if cc == "USD" else ""}" type="button" data-cur="{cc}" aria-pressed="{"true" if cc == "USD" else "false"}">{sym} {cc}</button>'
        for cc, sym in [("USD", "US$"), ("KRW", "₩"), ("JPY", "¥"), ("TWD", "NT$"), ("CNY", "¥"), ("HKD", "HK$")]
    )

    embedded = {
        "__KB_DATA__": subset,
        "__KB_I18N__": i18n,
        "__KB_CATS__": {k: g["__KB_CATS__"][k] for k in g["__KB_CATS__"]},
        "__KB_AREAS__": g["__KB_AREAS__"],
        "__KB_STATIONS__": g["__KB_STATIONS__"],
    }
    globals_js = "\n".join(
        f"window.{k} = {json.dumps(v, ensure_ascii=True)};" for k, v in embedded.items()
    )
    globals_js += f"\nwindow.__KB_VERIFIED__ = {json.dumps(g['__KB_VERIFIED__'])};"

    css = g["__KB_CSS__"] + LP_CSS

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>{esc(c_en['title'])}</title>
<meta name="description" content="{esc(c_en['desc'])}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:site_name" content="AirToCity">
<meta property="og:title" content="{esc(c_en['title'])}">
<meta property="og:description" content="{esc(c_en['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{OG_LOCALES['en']}">
{og_alt}
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(c_en['title'])}">
<meta name="twitter:description" content="{esc(c_en['desc'])}">
<meta name="theme-color" content="#F6F7F9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#101114" media="(prefers-color-scheme: dark)">
{jsonld_blocks(blocks)}
<style>{css}
</style>
</head>
<body>

<div class="wrap">
  <header class="header">
    <div class="pref-bar">
      <div class="seg-group lang-seg" id="langSeg" role="group" aria-label="Language">
{lang_btns}
      </div>
      <a class="home-link" href="/kbeauty/" data-i18n="navKb">← K-Beauty guide</a>
    </div>
    <div class="pref-bar cur-bar">
      <div class="seg-group cur-seg" id="curSeg" role="group" aria-label="Currency">
{cur_btns}
      </div>
    </div>
    <nav class="crumbs" aria-label="Breadcrumb">
      <a href="/">AirToCity</a>
      <span aria-hidden="true">›</span>
      <a href="/kbeauty/" data-i18n="crumbKb">Seoul K-Beauty Guide</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page" data-i18n="{crumb_key}">{esc(crumb_en)}</span>
    </nav>
    <p class="eyebrow" data-i18n="lpEyebrow">{esc(c_en['eyebrow'])}</p>
    <h1 data-i18n="lpH1">{esc(c_en['h1'])}</h1>
    <p class="sub" data-i18n="lpSub">{esc(c_en['sub'])}</p>
    <p class="stats" id="statsLine">{len(subset)} verified experiences · {esc(c_en['areaLabel'])}</p>
  </header>

  <section class="card" id="intro">
    <p class="lp-intro" data-i18n="lpIntro1">{esc(c_en['intro1'])}</p>
    <p class="lp-intro" data-i18n="lpIntro2">{esc(c_en['intro2'])}</p>
  </section>

  <section class="dir-section" id="listings" aria-labelledby="listTitle">
    <div class="dir-head">
      <h2 id="listTitle" data-i18n="lpListTitle">{esc(c_en['listTitle'])}</h2>
      <p class="sec-sub" data-i18n="lpListSub">{esc(c_en['listSub'])}</p>
      <div class="cmp-banner">
        <b data-i18n="cmpHead">Compare before you book</b>
        <span data-i18n="cmpNote">From-prices read on each platform&#x27;s product page on 23–25 Dec 2026. “BEST” = cheapest checked from-price, with the saving vs the next-lowest platform; “Est.” = estimate, not counted. Prices change with dates and options.</span>
        <span class="cmp-legend"><span class="lg-klook">Klook</span><span class="lg-cr">Creatrip</span><span class="lg-kk">KKday</span></span>
        <p class="cmp-trust" data-i18n="cmpTrust">✓ Official partner · Instant confirmation · Free cancellation</p>
      </div>
    </div>
    <p class="count" id="dirCount">{len(subset)} experiences</p>
    <div class="dir-grid" id="dirGrid">
{cards_static}
    </div>
    <p class="budget-note" data-i18n="priceNote">“Est.” = estimated from category &amp; tier, not a checked price. Checked from-prices are the cheapest course on each platform&#x27;s page.</p>
  </section>

  <section class="card" id="faq" aria-labelledby="faqTitle">
    <h2 id="faqTitle" data-i18n="lpFaqTitle">Frequently asked questions</h2>
    <div class="faq-list" id="faqList">
{faq_static}
    </div>
  </section>

  <section class="card" id="related" aria-labelledby="relTitle">
    <h2 id="relTitle" data-i18n="lpRelatedTitle">More Seoul K-beauty guides</h2>
    <div class="lp-links">
      {' '.join(related_links)}
    </div>
    <a class="home-cta lp-cta" href="/kbeauty/" data-i18n="lpCompareKb">Full guide + 1-minute matcher (41 shops)</a>
  </section>

  <footer class="footer">
    <a class="home-cta" href="/" data-i18n="homeCta">✈️ Back to AirToCity — Airport → City Cheat Sheet</a>
    <div class="footer-links">
      <a href="/icn/" data-i18n="footerIc">Incheon Airport (ICN) → Seoul</a>
      <a href="/gmp/" data-i18n="footerGmp">Gimpo Airport (GMP) → Seoul</a>
      <a href="mailto:surak0900@gmail.com?subject=%5Bairtocity.com%5D%20Error%20Report" data-i18n="reportErr">Report a price / info error</a>
    </div>
    <p class="disclosure" data-i18n="disclosure">Affiliate disclosure: booking through links on this page may earn AirToCity a small commission at no extra cost to you. Prices, availability and terms are set by Klook, Creatrip, KKday and the operator.</p>
    <p class="verified" id="verifiedLine">Klook links checked {esc(g['__KB_VERIFIED__'])}</p>
  </footer>
</div>

<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
{globals_js}
</script>
<script>
{LP_JS}
</script>
</body>
</html>
"""


def main() -> None:
    kb_src = (KB_DIR / "index.html").read_text(encoding="utf-8")
    g = load_kb_globals(kb_src)
    data = g["__KB_DATA__"]
    written = []
    for page in PAGES:
        subset = select_items(data, page)
        if not subset:
            raise SystemExit(f"no items matched for {page['slug']}")
        html_out = build_page(page, subset, g)
        out_dir = KB_DIR / page["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html_out, encoding="utf-8")
        written.append((page["slug"], len(subset)))
    for slug, n in written:
        print(f"  /kbeauty/{slug}/  ({n} listings)")
    print(f"Generated {len(written)} K-Beauty landing pages")


if __name__ == "__main__":
    main()
