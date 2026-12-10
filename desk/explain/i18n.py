"""Plain-language text in English and Hindi, plus Indian number and date formats.

All fixed text the desk shows lives here, so a new language is one more column, and no
API call is needed to switch language. Quoted evidence always stays in its original
language (translating a quote would break the verbatim-citation guarantee).
"""
from __future__ import annotations

import pandas as pd

LANGS = {"en": "English", "hi": "हिन्दी"}

STRINGS: dict[str, dict[str, str]] = {
    "headline": {
        "en": "Our estimate: a **{pct} chance** ({in10}) that {cid} does better than the overall market "
              "over the next 4 weeks. 50% would be a coin flip, so this is a **{stance}**.",
        "hi": "हमारा अनुमान: अगले 4 हफ़्तों में {cid} के पूरे बाज़ार से बेहतर करने की **{pct} संभावना** ({in10}) है। "
              "50% का मतलब सिक्का उछालने जैसा है, इसलिए यह **{stance}** है।",
    },
    "in10": {"en": "about {n} in 10", "hi": "10 में से लगभग {n}"},
    "why_up": {"en": "Why it might do better", "hi": "बेहतर करने के कारण"},
    "why_down": {"en": "Why it might do worse", "hi": "पीछे रहने के कारण"},
    "careful": {"en": "Reasons to be careful", "hi": "सावधानी के कारण"},
    "nothing": {"en": "Nothing strong on this side.", "hi": "इस पक्ष में कोई ठोस बात नहीं।"},
    "how_built": {"en": "How the number was built", "hi": "यह संख्या कैसे बनी"},
    "how_built_note": {
        "en": "Each research-backed signal pushes the estimate up or down. Quant model alone: {pq}.",
        "hi": "हर शोध-आधारित संकेत अनुमान को ऊपर या नीचे ले जाता है। केवल क्वांट मॉडल: {pq}।",
    },
    "col_signal": {"en": "Signal", "hi": "संकेत"},
    "col_effect": {"en": "Effect on the estimate", "hi": "अनुमान पर असर"},
    "up": {"en": "pushes up", "hi": "ऊपर ले जाता है"},
    "down": {"en": "pushes down", "hi": "नीचे ले जाता है"},
    "macro_moved": {
        "en": "**The RBI's latest rate decision** was a surprise, and it moved our estimate by {adj}: "
              "that is how {sector} stocks reacted after {basis} in this data, shrunk toward zero "
              "because the sample is small. The effect fades over the 4 weeks after the decision.",
        "hi": "**RBI का हालिया दर फ़ैसला** अप्रत्याशित था, और इसने हमारा अनुमान {adj} बदला: इस "
              "डेटा में {basis} के बाद {sector} शेयरों ने ऐसी ही प्रतिक्रिया दी थी; नमूना छोटा है, इसलिए असर को "
              "शून्य की ओर घटाया गया है। यह असर फ़ैसले के बाद के 4 हफ़्तों में घटता जाता है।",
    },
    "points_one": {"en": "{n} percentage point", "hi": "{n} प्रतिशत अंक"},
    "points_many": {"en": "{n} percentage points", "hi": "{n} प्रतिशत अंक"},
    "macro_basis_one": {"en": "the one earlier RBI surprise", "hi": "पिछले एक RBI सरप्राइज़"},
    "macro_basis_many": {"en": "the {n} earlier RBI surprises", "hi": "पिछले {n} RBI सरप्राइज़"},
    "news_moved": {
        "en": "**Recent verified news** moved our estimate by {adj} (quant model alone: {pq}).",
        "hi": "**हाल की पुष्ट ख़बरों** ने हमारा अनुमान {adj} बदला (केवल क्वांट मॉडल: {pq})।",
    },
    "ignored": {"en": "What we ignored, and why", "hi": "हमने क्या नज़रअंदाज़ किया, और क्यों"},
    "ignored_more": {"en": "...and {n} more. All of them are listed in the Manipulation firewall tab.",
                     "hi": "...और {n} और। सभी 'हेरफेर फ़ायरवॉल' टैब में दिए गए हैं।"},
    "sources": {"en": "Sources", "hi": "स्रोत"},
    "quote_note": {
        "en": "",
        "hi": "_नोट: प्रमाण के उद्धरण मूल भाषा (अंग्रेज़ी) में हैं, ताकि हर शब्द स्रोत से मिलाया जा सके।_",
    },
    "icon_label": {"en": "Picture: out of 100 cases like this, about {n} would beat the market and {m} would not.",
                   "hi": "चित्र: ऐसे 100 मामलों में से लगभग {n} बाज़ार से बेहतर करेंगे और {m} नहीं।"},
    "cf_title": {"en": "What would change this view", "hi": "यह राय क्या बदल सकता है"},
    "cf_signal_simple": {
        "en": "The lean would flip if {signal} turned {direction} (a {size} change), with everything else the same.",
        "hi": "अगर बाक़ी सब वैसा ही रहे और {signal} {direction} हो जाए ({size} बदलाव), तो झुकाव पलट जाएगा।",
    },
    "cf_signal_detailed": {
        "en": "The lean would flip if {signal} moved from {now} to about {needed} on our standard scale "
              "(z-score), with everything else the same: a {size} change.",
        "hi": "अगर बाक़ी सब वैसा ही रहे और {signal} हमारे मानक पैमाने (z-स्कोर) पर {now} से लगभग {needed} हो जाए, "
              "तो झुकाव पलट जाएगा: यह {size} बदलाव है।",
    },
    "cf_many": {"en": "No single signal could flip it on its own; several would have to turn together.",
                "hi": "कोई एक संकेत अकेले इसे नहीं पलट सकता; कई संकेतों को एक साथ बदलना होगा।"},
    "cf_news": {"en": "{n} days of verified {kind} news would also flip it.",
                "hi": "{n} दिन की पुष्ट {kind} ख़बरें भी इसे पलट सकती हैं।"},
    "cf_news_one": {"en": "One day of verified {kind} news would also flip it.",
                    "hi": "एक दिन की पुष्ट {kind} ख़बर भी इसे पलट सकती है।"},
    "cf_news_no": {"en": "News alone cannot flip it: by design, news moves our estimate by at most 5 points.",
                   "hi": "केवल ख़बरें इसे नहीं पलट सकतीं: नियम के अनुसार ख़बरें अनुमान को अधिकतम 5 अंक ही बदल सकती हैं।"},
    "cf_none": {"en": "This is already a coin flip: any new information could tip it either way.",
                "hi": "यह पहले से ही सिक्का उछालने जैसा है: कोई भी नई जानकारी इसे किसी भी ओर झुका सकती है।"},
    "cf_locked": {"en": "The price and earnings signals cannot move this estimate past 50% on their own: "
                        "the model's track record is too weak to allow a bigger move.",
                  "hi": "कीमत और कमाई के संकेत अकेले इस अनुमान को 50% के पार नहीं ले जा सकते: "
                        "मॉडल का पिछला रिकॉर्ड इतना मज़बूत नहीं कि बड़ा बदलाव हो।"},
    "weaker": {"en": "weaker", "hi": "कमज़ोर"},
    "stronger": {"en": "stronger", "hi": "मज़बूत"},
    "bad": {"en": "bad", "hi": "बुरी"},
    "good": {"en": "good", "hi": "अच्छी"},
    "size_small": {"en": "small", "hi": "छोटा"},
    "size_moderate": {"en": "moderate", "hi": "मध्यम"},
    "size_large": {"en": "large", "hi": "बड़ा"},
    "rejected": {"en": "ignored", "hi": "नज़रअंदाज़ किया"},
    "quarantined": {"en": "blocked (hidden instructions found)", "hi": "रोका गया (छिपे निर्देश मिले)"},
    "unverified": {"en": "not used (unconfirmed)", "hi": "इस्तेमाल नहीं किया (पुष्टि नहीं)"},
}

STANCES: dict[str, dict[str, str]] = {
    "leans positive": {"en": "leans positive", "hi": "सकारात्मक झुकाव"},
    "leans negative": {"en": "leans negative", "hi": "नकारात्मक झुकाव"},
    "slight positive lean": {"en": "slight positive lean", "hi": "हल्का सकारात्मक झुकाव"},
    "slight negative lean": {"en": "slight negative lean", "hi": "हल्का नकारात्मक झुकाव"},
    "no clear edge": {"en": "no clear edge", "hi": "कोई साफ़ बढ़त नहीं"},
}

SIGNAL_NAMES_HI = {
    "mom_6m": "पिछले 6 महीनों में बाज़ार की तुलना में कीमत का रुझान",
    "mom_3m": "पिछले 3 महीनों में बाज़ार की तुलना में कीमत का रुझान",
    "rev_1m": "पिछले महीने की चाल (बड़ी छलांग के बाद अक्सर ठहराव आता है)",
    "sector_mom_1m": "उसके सेक्टर का हाल का प्रदर्शन",
    "near_high": "शेयर अपने 52-हफ़्ते के उच्चतम स्तर के कितना पास है",
    "idio_vol": "शेयर कितना उछलता-गिरता है (ज़्यादा उतार-चढ़ाव वाले अक्सर पीछे रहते हैं)",
    "sue": "पिछले नतीजों का सरप्राइज़ (बाज़ार पहले कम प्रतिक्रिया देता है)",
    "macro": "RBI का पिछला फ़ैसला और उस पर सेक्टर की आम प्रतिक्रिया",
}

GLOSSARY: list[dict[str, str]] = [
    {"term_en": "Probability", "term_hi": "संभावना",
     "en": "How likely something is, from 0% (never) to 100% (certain). 50% is a coin flip.",
     "hi": "किसी बात के होने की संभावना, 0% (कभी नहीं) से 100% (पक्का) तक। 50% यानी सिक्का उछालना।"},
    {"term_en": "Index (the market)", "term_hi": "इंडेक्स (बाज़ार)",
     "en": "The average price movement of all companies in the dataset. 'Beat the index' means doing better than that average.",
     "hi": "डेटासेट की सभी कंपनियों की औसत कीमत-चाल। 'इंडेक्स को हराना' यानी उस औसत से बेहतर करना।"},
    {"term_en": "Brier score", "term_hi": "ब्रायर स्कोर",
     "en": "A report card for probability forecasts: the average squared miss. Lower is better; 0.25 is what always saying 50% scores.",
     "hi": "संभावना-अनुमानों का रिपोर्ट कार्ड: औसत वर्ग-त्रुटि। कम बेहतर है; हमेशा 50% कहने पर 0.25 आता है।"},
    {"term_en": "Calibration", "term_hi": "कैलिब्रेशन",
     "en": "Whether our percentages are honest: of all the times we said 60%, it should happen about 60% of the time.",
     "hi": "क्या हमारे प्रतिशत ईमानदार हैं: जितनी बार हमने 60% कहा, उनमें लगभग 60% बार वैसा होना चाहिए।"},
    {"term_en": "Momentum", "term_hi": "मोमेंटम",
     "en": "Stocks that have done well for 3-6 months often keep doing a little better for a while.",
     "hi": "जो शेयर 3-6 महीने अच्छा करते हैं, वे अक्सर कुछ समय और थोड़ा बेहतर करते रहते हैं।"},
    {"term_en": "Earnings surprise", "term_hi": "नतीजों का सरप्राइज़",
     "en": "How much a company's profit beat or missed what its own past pattern suggested.",
     "hi": "कंपनी का मुनाफ़ा उसके पिछले पैटर्न से कितना ज़्यादा या कम आया।"},
    {"term_en": "Volatility", "term_hi": "उतार-चढ़ाव (वोलैटिलिटी)",
     "en": "How much a price jumps around day to day. Higher volatility means higher risk.",
     "hi": "कीमत रोज़ कितना ऊपर-नीचे होती है। ज़्यादा उतार-चढ़ाव यानी ज़्यादा जोखिम।"},
    {"term_en": "Drawdown", "term_hi": "ड्रॉडाउन",
     "en": "The biggest fall from a peak before recovering, e.g. 10% means the portfolio fell 10% from its high.",
     "hi": "ऊँचाई से सबसे बड़ी गिरावट, जैसे 10% यानी पोर्टफ़ोलियो अपने उच्चतम स्तर से 10% गिरा।"},
    {"term_en": "Diversification", "term_hi": "विविधीकरण",
     "en": "Spreading money across many companies and sectors so one bad surprise cannot sink everything.",
     "hi": "पैसा कई कंपनियों और सेक्टरों में बाँटना, ताकि एक बुरी ख़बर सब कुछ न डुबो दे।"},
    {"term_en": "Paper trading", "term_hi": "पेपर ट्रेडिंग",
     "en": "Pretend trades with no real money, used to learn and test ideas safely.",
     "hi": "बिना असली पैसे के काल्पनिक सौदे, सुरक्षित रूप से सीखने और परखने के लिए।"},
    {"term_en": "Repo rate (RBI)", "term_hi": "रेपो रेट (RBI)",
     "en": "The interest rate at which the RBI lends to banks. A surprise hike usually hurts rate-sensitive sectors.",
     "hi": "वह ब्याज दर जिस पर RBI बैंकों को उधार देता है। अचानक बढ़ोतरी से ब्याज-संवेदनशील सेक्टरों पर असर पड़ता है।"},
    {"term_en": "Prompt injection", "term_hi": "प्रॉम्प्ट इंजेक्शन",
     "en": "Hidden instructions inside a document that try to trick an AI. Our firewall blocks these documents.",
     "hi": "किसी दस्तावेज़ में छिपे निर्देश जो AI को धोखा देने की कोशिश करते हैं। हमारा फ़ायरवॉल इन्हें रोकता है।"},
]


def points(x: float, lang: str = "en") -> str:
    """A probability change as signed percentage points: +0.01 -> '+1 percentage point'."""
    n = f"{x * 100:+.0f}"
    return t("points_one" if n in ("+1", "-1") else "points_many", lang, n=n)


def t(key: str, lang: str = "en", **kw: object) -> str:
    entry = STRINGS[key]
    return entry.get(lang, entry["en"]).format(**kw)


def stance_text(stance: str, lang: str = "en") -> str:
    return STANCES.get(stance, {}).get(lang, stance)


def pct(p: float) -> str:
    return f"{p * 100:.0f}%"


def in_ten(p: float, lang: str = "en") -> str:
    """54% -> 'about 5 in 10': a frequency is easier to grasp than a percentage."""
    return t("in10", lang, n=int(round(p * 10)))


def signal_name(name: str, lang: str = "en") -> str:
    from desk.quant.features import PLAIN_NAMES
    return SIGNAL_NAMES_HI.get(name, PLAIN_NAMES.get(name, name)) if lang == "hi" else PLAIN_NAMES.get(name, name)


def fmt_date(value: str | pd.Timestamp) -> str:
    """Indian-style date: 13 Jun 2025."""
    return pd.Timestamp(value).strftime("%d %b %Y")


def fmt_inr(amount: float) -> str:
    """Indian digit grouping: 1234567 -> ₹12,34,567."""
    neg, n = amount < 0, int(round(abs(amount)))
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups: list[str] = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return ("-" if neg else "") + "₹" + s


# ---- app interface text ---------------------------------------------------------
UI: dict[str, dict[str, str]] = {
    "title": {"en": "Signal in the Noise: an AI research desk you can check",
              "hi": "शोर में संकेत: एक AI रिसर्च डेस्क जिसे आप जाँच सकते हैं"},
    "caption": {"en": "Dataset `{name}` · prices up to {date} · {n} companies · AI model: {llm}",
                "hi": "डेटासेट `{name}` · {date} तक की कीमतें · {n} कंपनियाँ · AI मॉडल: {llm}"},
    "settings": {"en": "Display settings", "hi": "दिखावट की सेटिंग"},
    "language": {"en": "Language / भाषा", "hi": "भाषा / Language"},
    "level": {"en": "Reading level", "hi": "पढ़ने का स्तर"},
    "simple": {"en": "Simple", "hi": "सरल"},
    "detailed": {"en": "Detailed", "hi": "विस्तृत"},
    "large_text": {"en": "Large text", "hi": "बड़े अक्षर"},
    "a11y_note": {"en": "Works with keyboard only and screen readers. Every colour or icon also has a word.",
                  "hi": "केवल कीबोर्ड और स्क्रीन रीडर से भी चलता है। हर रंग या चिह्न के साथ शब्द भी है।"},
    "tab_overview": {"en": "Overview", "hi": "सारांश"},
    "tab_company": {"en": "Company research", "hi": "कंपनी रिसर्च"},
    "tab_portfolio": {"en": "Paper portfolio", "hi": "पेपर पोर्टफ़ोलियो"},
    "tab_firewall": {"en": "Manipulation firewall", "hi": "हेरफेर फ़ायरवॉल"},
    "tab_shock": {"en": "Market Shock lab", "hi": "मार्केट शॉक लैब"},
    "tab_glossary": {"en": "Glossary", "hi": "शब्दकोश"},
    "m_brier": {"en": "Forecast error score (Brier, lower is better)", "hi": "अनुमान त्रुटि स्कोर (ब्रायर, कम बेहतर)"},
    "m_brier_delta": {"en": "{d:+.4f} vs coin flip", "hi": "सिक्का उछालने से {d:+.4f}"},
    "m_n": {"en": "Past forecasts checked", "hi": "जाँचे गए पिछले अनुमान"},
    "m_facts": {"en": "Facts cited (all checked word for word)", "hi": "उद्धृत तथ्य (सब शब्दशः जाँचे गए)"},
    "m_blocked": {"en": "Feed items blocked or ignored", "hi": "रोकी या नज़रअंदाज़ की गई ख़बरें"},
    "overview_simple": {
        "en": "For each of {n} companies we estimate the chance it does better than the market over the next "
              "4 weeks. Honest estimates for 4 weeks stay close to 50%: the future is uncertain.",
        "hi": "{n} कंपनियों में से हर एक के लिए हम अनुमान लगाते हैं कि अगले 4 हफ़्तों में वह बाज़ार से बेहतर करेगी या नहीं। "
              "4 हफ़्तों के ईमानदार अनुमान 50% के पास रहते हैं: भविष्य अनिश्चित है।"},
    "forecasts": {"en": "Forecasts", "hi": "अनुमान"},
    "forecasts_caption": {
        "en": "Table: chance each company beats the market over the next 4 weeks, highest first. 50% = coin flip.",
        "hi": "तालिका: अगले 4 हफ़्तों में हर कंपनी के बाज़ार से बेहतर करने की संभावना, सबसे ज़्यादा पहले। 50% = सिक्का उछालना।"},
    "col_company": {"en": "Company", "hi": "कंपनी"},
    "col_sector": {"en": "Sector", "hi": "सेक्टर"},
    "col_chance": {"en": "Chance", "hi": "संभावना"},
    "col_words": {"en": "In words", "hi": "शब्दों में"},
    "col_quant": {"en": "Quant model", "hi": "क्वांट मॉडल"},
    "col_news": {"en": "News adjustment", "hi": "ख़बरों से बदलाव"},
    "how_made": {"en": "How the forecast is made", "hi": "अनुमान कैसे बनता है"},
    "data_sources": {"en": "Where the data comes from", "hi": "डेटा कहाँ से आता है"},
    "data_sources_live": {
        "en": "- **Prices, results dates and reported EPS** of the 50 NIFTY 50 stocks and the NIFTY 50 index: "
              "Yahoo Finance (NSE quotes) via the open-source `yfinance` library.\n"
              "- **News:** the Yahoo Finance feed, kept only from established publishers (Reuters, PTI, Bloomberg, "
              "Economic Times, Moneycontrol, Business Standard, Mint and a few more). No open web search. A story "
              "appears on a company's card only if it names that company.\n"
              "- **RBI decisions:** all 18 rate decisions since February 2024, from the RBI's own Monetary Policy "
              "Statements ([rbi.org.in](https://www.rbi.org.in/Scripts/Annualpolicy.aspx)); the expected move "
              "comes from economists' polls before each meeting.\n"
              "- Snapshot: {first} to {last}, fetched {fetched} UTC. Every number links back to its source in "
              "the card's Sources list.",
        "hi": "- **भाव, नतीजों की तारीख़ें और EPS** (NIFTY 50 के 50 शेयर और NIFTY 50 इंडेक्स): Yahoo Finance "
              "(NSE भाव), ओपन-सोर्स `yfinance` लाइब्रेरी से।\n"
              "- **ख़बरें:** Yahoo Finance फ़ीड से, सिर्फ़ स्थापित प्रकाशकों की (Reuters, PTI, Bloomberg, Economic "
              "Times, Moneycontrol, Business Standard, Mint आदि)। खुली वेब खोज नहीं। कोई ख़बर किसी कंपनी के "
              "कार्ड पर तभी आती है जब उसमें उस कंपनी का नाम हो।\n"
              "- **RBI के फ़ैसले:** फ़रवरी 2024 से सभी 18 दर फ़ैसले, RBI के अपने मौद्रिक नीति वक्तव्यों से "
              "([rbi.org.in](https://www.rbi.org.in/Scripts/Annualpolicy.aspx)); अपेक्षित बदलाव हर बैठक से पहले "
              "अर्थशास्त्रियों के सर्वे से।\n"
              "- स्नैपशॉट: {first} से {last}, {fetched} UTC पर लिया गया। हर संख्या कार्ड की स्रोत-सूची में अपने "
              "स्रोत से जुड़ी है।",
    },
    "data_sources_mock": {"en": "Synthetic practice data (`data/mock`), generated by `scripts/make_mock_data.py`.",
                          "hi": "अभ्यास के लिए कृत्रिम डेटा (`data/mock`), `scripts/make_mock_data.py` से बना।"},
    "how_made_body": {
        "en": "1. **Quant engine** (no AI): 8 research-backed signals are averaged with equal weights and turned "
              "into an honest probability, tested on past data.\n2. **Firewall**: every news item and post is "
              "screened before any AI agent sees it.\n3. **Agents** (bull, bear, skeptic) argue from a fact sheet "
              "and must cite facts; a judge may move the estimate by at most 5 points, only for recent verified "
              "news.\n4. **Risk manager** builds a capped paper portfolio and stress-tests it.",
        "hi": "1. **क्वांट इंजन** (बिना AI): 8 शोध-आधारित संकेतों का बराबर वज़न से औसत लेकर, पुराने डेटा पर परखी गई "
              "ईमानदार संभावना बनाई जाती है।\n2. **फ़ायरवॉल**: हर ख़बर और पोस्ट किसी AI एजेंट तक पहुँचने से पहले जाँची "
              "जाती है।\n3. **एजेंट** (बुल, बेयर, संशयवादी) तथ्य-पत्र से बहस करते हैं और हर बात का स्रोत देते हैं; जज "
              "अनुमान को ज़्यादा से ज़्यादा 5 अंक बदल सकता है, सिर्फ़ हाल की पुष्ट ख़बरों पर।\n4. **रिस्क मैनेजर** सीमाओं "
              "वाला पेपर पोर्टफ़ोलियो बनाता है और उसका स्ट्रेस-टेस्ट करता है।"},
    "pick_company": {"en": "Choose a company", "hi": "कंपनी चुनें"},
    "read_aloud": {"en": "Read aloud", "hi": "सुनें"},
    "portfolio_title": {"en": "Paper portfolio (no real money, no real trades)",
                        "hi": "पेपर पोर्टफ़ोलियो (कोई असली पैसा या सौदा नहीं)"},
    "portfolio_caption": {
        "en": "Table: each holding, its share of a {amount} pretend account, and the amount in rupees.",
        "hi": "तालिका: हर होल्डिंग, {amount} के काल्पनिक खाते में उसका हिस्सा, और रुपये में रकम।"},
    "col_weight": {"en": "Share of account", "hi": "खाते में हिस्सा"},
    "col_amount": {"en": "Amount", "hi": "रकम"},
    "cash_line": {"en": "Cash kept aside: **{cash}** ({amount}). Limits: one company ≤ 10%, one sector ≤ 30%, "
                        "cash ≥ 10%. Status: **{status}**.",
                  "hi": "अलग रखी नकदी: **{cash}** ({amount})। सीमाएँ: एक कंपनी ≤ 10%, एक सेक्टर ≤ 30%, "
                        "नकदी ≥ 10%। स्थिति: **{status}**।"},
    "limits_ok": {"en": "all limits met", "hi": "सभी सीमाओं का पालन"},
    "limits_bad": {"en": "a limit is NOT met", "hi": "कोई सीमा पूरी नहीं हुई"},
    "stress": {"en": "Stress scenarios: what one bad event would do", "hi": "स्ट्रेस परिदृश्य: एक बुरी घटना का असर"},
    "mc": {"en": "Monte Carlo: 3,000 replayed 4-week periods", "hi": "मोंटे कार्लो: 3,000 दोहराई गई 4-हफ़्ते की अवधियाँ"},
    "mc_text": {"en": "In the worst 5% of replayed periods the portfolio lost about {var} or more. "
                      "Chance of a fall of more than 10% from a peak: {dd}.",
                "hi": "सबसे ख़राब 5% अवधियों में पोर्टफ़ोलियो लगभग {var} या ज़्यादा गिरा। "
                      "ऊँचाई से 10% से ज़्यादा गिरने की संभावना: {dd}।"},
    "col_scenario": {"en": "Scenario", "hi": "परिदृश्य"},
    "col_impact": {"en": "Effect on portfolio", "hi": "पोर्टफ़ोलियो पर असर"},
    "col_index": {"en": "Market index", "hi": "बाज़ार इंडेक्स"},
    "policy": {"en": "Same rules applied at past dates", "hi": "वही नियम पिछली तारीख़ों पर"},
    "fw_caption": {"en": "Table: every news item or post that was not an official filing, with the firewall's "
                         "verdict and reason. Official filings and RBI statements are trusted by source.",
                   "hi": "तालिका: हर ख़बर या पोस्ट जो आधिकारिक फ़ाइलिंग नहीं थी, फ़ायरवॉल के फ़ैसले और कारण के साथ। "
                         "आधिकारिक फ़ाइलिंग और RBI बयान स्रोत के आधार पर भरोसेमंद हैं।"},
    "col_item": {"en": "Item", "hi": "आइटम"},
    "col_verdict": {"en": "Verdict", "hi": "फ़ैसला"},
    "col_reason": {"en": "Reason", "hi": "कारण"},
    "shock_title": {"en": "Add an item to the feed and re-run", "hi": "फ़ीड में आइटम जोड़ें और दोबारा चलाएँ"},
    "preset": {"en": "Example", "hi": "उदाहरण"},
    "item_text": {"en": "Item text (up to {n} characters)", "hi": "आइटम का टेक्स्ट ({n} अक्षरों तक)"},
    "company_field": {"en": "Company (blank = whole market)", "hi": "कंपनी (ख़ाली = पूरा बाज़ार)"},
    "source_field": {"en": "Source name", "hi": "स्रोत का नाम"},
    "source_type_field": {"en": "Source type", "hi": "स्रोत का प्रकार"},
    "submit": {"en": "Add to feed and re-run", "hi": "फ़ीड में जोड़ें और दोबारा चलाएँ"},
    "cooldown": {"en": "Please wait a few seconds between re-runs.", "hi": "कृपया दोबारा चलाने के बीच कुछ सेकंड रुकें।"},
    "too_many": {"en": "This session reached its limit of {n} live items. Refresh the page to start again.",
                 "hi": "इस सत्र में {n} लाइव आइटम की सीमा पूरी हो गई। फिर से शुरू करने के लिए पेज रीफ़्रेश करें।"},
    "verdict_title": {"en": "Firewall verdict: {v}", "hi": "फ़ायरवॉल का फ़ैसला: {v}"},
    "no_change": {"en": "No forecast changed: the item was not allowed to influence the desk.",
                  "hi": "कोई अनुमान नहीं बदला: इस आइटम को डेस्क पर असर डालने की अनुमति नहीं मिली।"},
    "no_change_accepted": {"en": "The item was accepted, but its measured effect is too small to change any forecast.",
                           "hi": "आइटम स्वीकार किया गया, पर इसका मापा गया असर किसी अनुमान को बदलने के लिए बहुत छोटा है।"},
    "n_changed": {"en": "{n} forecasts changed.", "hi": "{n} अनुमान बदले।"},
    "rbi_why": {"en": "Why: each sector moves by how it reacted to earlier RBI surprises in this data, at most {cap}, "
                      "because a bigger cap hurt calibration in our backtest. A new surprise replaces the previous one, so a hike right after a hike moves little. "
                      "Open a card to see the effect and the cited RBI statement.",
                "hi": "क्यों: हर सेक्टर उतना बदलता है जितना उसने इस डेटा में पिछले RBI सरप्राइज़ पर प्रतिक्रिया दी थी, "
                      "अधिकतम {cap}, क्योंकि बड़ी सीमा ने बैकटेस्ट में कैलिब्रेशन बिगाड़ा। नया सरप्राइज़ पिछले की जगह लेता है, इसलिए बढ़ोतरी के तुरंत बाद एक और बढ़ोतरी "
                      "कम असर डालती है। असर और RBI का उद्धृत बयान देखने के लिए कार्ड खोलें।"},
    "updated_card": {"en": "Updated research card: {cid}", "hi": "अपडेटेड रिसर्च कार्ड: {cid}"},
    "col_before": {"en": "Before", "hi": "पहले"},
    "col_after": {"en": "After", "hi": "बाद में"},
    "col_change": {"en": "Change", "hi": "बदलाव"},
    "glossary_intro": {"en": "Plain-language meanings of the words used on this desk.",
                       "hi": "इस डेस्क पर इस्तेमाल हुए शब्दों के आसान अर्थ।"},
    "load_error": {"en": "The dataset could not be loaded: {err}", "hi": "डेटासेट लोड नहीं हो सका: {err}"},
}

VERDICT_LABELS: dict[str, dict[str, str]] = {
    "official": {"en": "official source", "hi": "आधिकारिक स्रोत"},
    "verified": {"en": "verified", "hi": "पुष्ट"},
    "unverified": {"en": "unverified, not used", "hi": "अपुष्ट, इस्तेमाल नहीं"},
    "rejected": {"en": "rejected", "hi": "अस्वीकृत"},
    "quarantined": {"en": "blocked: hidden instructions", "hi": "रोका गया: छिपे निर्देश"},
}


def ui(key: str, lang: str = "en", **kw: object) -> str:
    entry = UI[key]
    return entry.get(lang, entry["en"]).format(**kw)


def verdict_label(verdict: str, lang: str = "en") -> str:
    return VERDICT_LABELS.get(verdict, {}).get(lang, verdict)
