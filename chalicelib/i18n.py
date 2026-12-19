"""Plain-language explanations in English and Hindi.

Every warning the scanners raise has a code. The text for each code lives here, so a
result can be shown in either language without changing the scanners.
"""

from __future__ import annotations

LANGS = ("en", "hi")

TEXT: dict[str, dict[str, str]] = {
    # ---- link signals ----
    "ip_host": {
        "en": "Points to a bare IP address instead of a website name.",
        "hi": "लिंक किसी वेबसाइट के नाम की जगह सिर्फ़ एक IP नंबर पर ले जाता है।",
    },
    "punycode": {
        "en": "Uses special lookalike characters in the address (punycode).",
        "hi": "पते में असली जैसे दिखने वाले नकली अक्षर हैं (punycode)।",
    },
    "at_sign": {
        "en": "Has an '@' in the address, which hides the real destination.",
        "hi": "पते में '@' है, जिससे असली मंज़िल छिप जाती है।",
    },
    "shortener": {
        "en": "Is a shortened link ({domain}), so you can't see where it really goes.",
        "hi": "यह छोटा किया हुआ लिंक ({domain}) है, इसलिए पता नहीं चलता कि यह असल में कहाँ ले जाएगा।",
    },
    "risky_tld": {
        "en": "Ends in '.{tld}', a cheap domain ending often used by scam sites.",
        "hi": "पता '.{tld}' पर ख़त्म होता है, जो सस्ता होता है और धोखेबाज़ साइटें अक्सर इसे इस्तेमाल करती हैं।",
    },
    "many_subdomains": {
        "en": "Has many parts before the real domain, a way to look official.",
        "hi": "असली डोमेन से पहले बहुत सारे हिस्से जोड़े गए हैं, ताकि पता सरकारी या असली लगे।",
    },
    "hyphens": {
        "en": "Domain is stitched together with several hyphens.",
        "hi": "डोमेन कई हाइफ़न (-) जोड़कर बनाया गया है।",
    },
    "digits_in_domain": {
        "en": "Domain name contains a string of numbers.",
        "hi": "डोमेन के नाम में कई अंक हैं।",
    },
    "no_https": {
        "en": "Isn't a secure (https) link.",
        "hi": "यह सुरक्षित (https) लिंक नहीं है।",
    },
    "long_url": {
        "en": "Is unusually long.",
        "hi": "लिंक असामान्य रूप से लंबा है।",
    },
    "brand_on_wrong_site": {
        "en": "Uses the name '{brand}' but isn't on {brand}'s real website ({real}).",
        "hi": "इसमें '{brand}' का नाम है, लेकिन यह {brand} की असली वेबसाइट ({real}) नहीं है।",
    },
    "lookalike": {
        "en": "The address '{domain}' looks like '{brand}' with letters swapped or changed, a lookalike trick.",
        "hi": "पता '{domain}' अक्षर बदलकर '{brand}' जैसा दिखाया गया है। यह नकल की चाल है।",
    },
    "bait_words": {
        "en": "Carries bait words in the link: {words}.",
        "hi": "लिंक में लालच देने वाले शब्द हैं: {words}।",
    },
    "app_download": {
        "en": "Downloads an app or program file. Install apps only from the Play Store or App Store.",
        "hi": "यह लिंक कोई ऐप या प्रोग्राम फ़ाइल डाउनलोड करता है। ऐप सिर्फ़ Play Store या App Store से ही लें।",
    },
    # ---- message signals ----
    "asks_secret": {
        "en": "Asks for an OTP, PIN, CVV or password. No real shop or bank asks for these.",
        "hi": "यह OTP, PIN, CVV या पासवर्ड माँगता है। कोई असली दुकान या बैंक ये कभी नहीं माँगता।",
    },
    "fake_kyc": {
        "en": "Says your KYC must be updated or your account will be blocked, a common bank scam.",
        "hi": "कहता है कि KYC अपडेट करें वरना खाता बंद हो जाएगा। यह बैंक के नाम पर आम धोखा है।",
    },
    "pay_to_receive": {
        "en": "Asks you to pay a small amount to receive a prize, refund or parcel.",
        "hi": "इनाम, रिफ़ंड या पार्सल पाने के लिए पहले थोड़े पैसे भेजने को कहता है।",
    },
    "fee_first": {
        "en": "Mentions a fee you must pay before you get something.",
        "hi": "कुछ पाने से पहले कोई फ़ीस भरने की बात करता है।",
    },
    "upi_collect": {
        "en": "Asks you to approve a UPI request or scan a QR code to receive money. Approving one sends money out.",
        "hi": "पैसे पाने के लिए UPI रिक्वेस्ट मंज़ूर करने या QR स्कैन करने को कहता है। ऐसा करने से पैसे आपके खाते से जाते हैं।",
    },
    "you_won": {
        "en": "Says you've won a prize or lucky draw you didn't enter.",
        "hi": "कहता है कि आपने कोई इनाम या लकी ड्रॉ जीता है, जिसमें आपने हिस्सा ही नहीं लिया।",
    },
    "free_gadget": {
        "en": "Promises an expensive free gadget, a classic festive bait.",
        "hi": "महँगा गैजेट मुफ़्त देने का वादा करता है। त्योहारों में यह पुराना लालच है।",
    },
    "urgency": {
        "en": "Pushes you to act fast, so you don't stop to check.",
        "hi": "जल्दी करने का दबाव डालता है, ताकि आप रुककर जाँच न करें।",
    },
    "account_threat": {
        "en": "Threatens that your account, card or SIM will be blocked.",
        "hi": "धमकी देता है कि आपका खाता, कार्ड या SIM बंद हो जाएगा।",
    },
    "task_job": {
        "en": "Offers easy money for simple online tasks, a common task scam.",
        "hi": "आसान ऑनलाइन काम के बदले पैसे का वादा करता है। यह आम 'टास्क' धोखा है।",
    },
    "gift_card_claim": {
        "en": "Talks about claiming a gift card or voucher.",
        "hi": "गिफ़्ट कार्ड या वाउचर क्लेम करने की बात करता है।",
    },
    "secret_santa_pay": {
        "en": "A Secret Santa that needs payment or sign-up through a link. Real ones are set up by people you know.",
        "hi": "ऐसा सीक्रेट सांता जिसमें लिंक से पैसे या रजिस्ट्रेशन माँगा जाए। असली सीक्रेट सांता आपके जानने वाले ही बनाते हैं।",
    },
    "generic_greeting": {
        "en": "Uses a generic greeting instead of your name.",
        "hi": "आपके नाम की जगह 'प्रिय ग्राहक' जैसा आम संबोधन है।",
    },
    "tap_link": {
        "en": "Pushes you to tap a link.",
        "hi": "लिंक पर टैप करने के लिए उकसाता है।",
    },
    # ---- UPI payment codes and links ----
    "upi_sends_money": {
        "en": "This is a UPI payment request. Paying it sends {amount} from your account to {payee}. A QR code or UPI link can never put money into your account.",
        "hi": "यह UPI से पैसे भेजने का अनुरोध है। इसे पूरा करने पर आपके खाते से {amount} {payee} को चला जाएगा। QR कोड या UPI लिंक से आपके खाते में कभी पैसे नहीं आते।",
    },
    "upi_receive_words": {
        "en": "The payment note says '{note}', as if you'll receive something. Paying never makes you receive money.",
        "hi": "भुगतान के नोट में लिखा है '{note}', मानो आपको कुछ मिलेगा। भुगतान करने से कभी पैसे नहीं मिलते।",
    },
    "upi_brand_name": {
        "en": "The payee calls itself '{name}', but the UPI ID {vpa} doesn't look like that company's.",
        "hi": "पाने वाले का नाम '{name}' लिखा है, लेकिन UPI ID {vpa} उस कंपनी की नहीं लगती।",
    },
    "upi_personal_id": {
        "en": "The UPI ID {vpa} looks like a person's account, not a company's.",
        "hi": "UPI ID {vpa} किसी व्यक्ति का खाता लगता है, किसी कंपनी का नहीं।",
    },
    "upi_preset_amount": {
        "en": "The amount ({amount}) is already filled in for you.",
        "hi": "रकम ({amount}) पहले से भरी हुई है।",
    },
    "qr_has_link": {
        "en": "The QR code opens a web link: {url}",
        "hi": "यह QR कोड एक वेब लिंक खोलता है: {url}",
    },
    # ---- verdicts and advice ----
    "verdict_scam": {"en": "Likely scam", "hi": "संभावित धोखा"},
    "verdict_careful": {"en": "Be careful", "hi": "सावधान रहें"},
    "verdict_safe": {"en": "Looks safe", "hi": "सुरक्षित लगता है"},
    "advice_scam": {
        "en": "Don't tap the link, pay, scan or share any code. If it claims to be a shop or bank, open their official app yourself to check. Report it on sancharsaathi.gov.in (Chakshu), or call 1930 if money was taken.",
        "hi": "लिंक न खोलें, भुगतान न करें, QR स्कैन न करें और कोई कोड न बताएँ। अगर यह किसी दुकान या बैंक के नाम से है, तो उनका असली ऐप खुद खोलकर जाँचें। sancharsaathi.gov.in (चक्षु) पर शिकायत करें, और पैसे कट गए हों तो 1930 पर कॉल करें।",
    },
    "advice_careful": {
        "en": "Something looks off. Check the offer on the brand's official app or website instead of using this link.",
        "hi": "कुछ गड़बड़ लग रहा है। इस लिंक की जगह कंपनी के असली ऐप या वेबसाइट पर ऑफ़र जाँचें।",
    },
    "advice_safe": {
        "en": "No common scam signs found. Still, never share an OTP or PIN, and check big offers on the official app.",
        "hi": "धोखे के आम निशान नहीं मिले। फिर भी OTP या PIN कभी न बताएँ, और बड़े ऑफ़र असली ऐप पर ही जाँचें।",
    },
    "no_signs": {"en": "No scam signs found.", "hi": "धोखे का कोई निशान नहीं मिला।"},
    "unknown_amount": {"en": "any amount you type", "hi": "आप जो भी रकम डालें"},
    # ---- family alerts, cards, forecast ----
    "alert_subject": {"en": "TinselCheck: {name} may be looking at a scam", "hi": "TinselCheck: {name} शायद किसी धोखे वाला मैसेज देख रहे हैं"},
    "alert_body": {
        "en": "{name} just checked a message on TinselCheck that looks like a scam (risk {risk}/100). Warning signs: {signs}. Please give them a call before they reply, pay or scan anything. TinselCheck doesn't share the message itself.",
        "hi": "{name} ने अभी TinselCheck पर एक मैसेज जाँचा जो धोखा लगता है (जोखिम {risk}/100)। निशान: {signs}। कृपया उन्हें फ़ोन करें, इससे पहले कि वे जवाब दें, भुगतान करें या कुछ स्कैन करें। TinselCheck मैसेज खुद साझा नहीं करता।",
    },
    "welcome_subject": {"en": "You're now {name}'s TinselCheck guardian", "hi": "अब आप {name} के TinselCheck संरक्षक हैं"},
    "card_title": {"en": "SCAM ALERT", "hi": "धोखे से सावधान"},
    "card_sub": {"en": "Checked with TinselCheck · risk {risk}/100", "hi": "TinselCheck से जाँचा गया · जोखिम {risk}/100"},
    "card_why": {"en": "Why it's a scam", "hi": "यह धोखा क्यों है"},
    "card_tips": {
        "en": "Never share an OTP or PIN. A QR code can only send money. Report at sancharsaathi.gov.in or call 1930.",
        "hi": "OTP या PIN कभी न बताएँ। QR कोड से सिर्फ़ पैसे जाते हैं। sancharsaathi.gov.in पर शिकायत करें या 1930 पर कॉल करें।",
    },
    "forecast_subject": {"en": "TinselCheck scam forecast for {date}", "hi": "TinselCheck धोखा पूर्वानुमान, {date}"},
    "forecast_intro": {
        "en": "Scams people reported most in the last 7 days. Share this with your family, class or housing society.",
        "hi": "पिछले 7 दिनों में सबसे ज़्यादा शिकायत किए गए धोखे। इसे अपने परिवार, क्लास या सोसाइटी के साथ साझा करें।",
    },
    "forecast_none": {"en": "No scams were reported in the last 7 days.", "hi": "पिछले 7 दिनों में किसी धोखे की शिकायत नहीं हुई।"},
    "forecast_item": {"en": "{n}. Reported {reports} times: {sample}", "hi": "{n}. {reports} बार शिकायत: {sample}"},
    "short_brand": {"en": "fake brand website", "hi": "नकली ब्रांड वेबसाइट"},
}


def t(code: str, lang: str = "en", **params) -> str:
    entry = TEXT[code]
    template = entry.get(lang) or entry["en"]
    return template.format(**params)


# Short names for warning signs, used in family alerts where space is tight.
SHORT: dict[str, dict[str, str]] = {
    "brand_on_wrong_site": {"en": "fake brand website", "hi": "नकली ब्रांड वेबसाइट"},
    "lookalike": {"en": "lookalike website", "hi": "नकली मिलती-जुलती वेबसाइट"},
    "asks_secret": {"en": "asks for OTP or PIN", "hi": "OTP या PIN माँगता है"},
    "fake_kyc": {"en": "fake KYC warning", "hi": "नकली KYC चेतावनी"},
    "pay_to_receive": {"en": "pay to receive", "hi": "पाने के लिए भुगतान"},
    "fee_first": {"en": "fee before delivery", "hi": "पहले फ़ीस"},
    "upi_collect": {"en": "UPI request trick", "hi": "UPI रिक्वेस्ट की चाल"},
    "you_won": {"en": "fake prize", "hi": "नकली इनाम"},
    "free_gadget": {"en": "free gadget bait", "hi": "मुफ़्त गैजेट का लालच"},
    "urgency": {"en": "pressure to act fast", "hi": "जल्दी का दबाव"},
    "account_threat": {"en": "account block threat", "hi": "खाता बंद होने की धमकी"},
    "task_job": {"en": "task job offer", "hi": "टास्क जॉब का झाँसा"},
    "upi_receive_words": {"en": "QR says you'll receive money", "hi": "QR से पैसे मिलने का झूठ"},
    "upi_brand_name": {"en": "payee pretends to be a company", "hi": "पाने वाला कंपनी होने का दिखावा करता है"},
    "app_download": {"en": "app download link", "hi": "ऐप डाउनलोड लिंक"},
    "ip_host": {"en": "suspicious link", "hi": "संदिग्ध लिंक"},
    "risky_tld": {"en": "suspicious link", "hi": "संदिग्ध लिंक"},
    "shortener": {"en": "hidden link", "hi": "छिपा हुआ लिंक"},
}


def short_signs(codes: list[str], lang: str = "en", limit: int = 3) -> str:
    seen: list[str] = []
    for code in codes:
        label = SHORT.get(code, {}).get(lang)
        if label and label not in seen:
            seen.append(label)
    return ", ".join(seen[:limit]) or ("suspicious message" if lang == "en" else "संदिग्ध मैसेज")
