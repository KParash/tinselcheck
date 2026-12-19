"""TinselCheck scanner: scores a festive message or link for scam signs and explains why.

Everything here is plain Python with no outside packages, so it runs the same on a
laptop, under `chalice local`, and inside an AWS Lambda function.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit

from .brands import BRANDS, RISKY_TLDS, SHORTENERS, TWO_LEVEL_SUFFIXES

URL_RE = re.compile(
    r"(?i)\b((?:https?://|www\.)[^\s<>\"']+|(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>\"']*)?)"
)

# Words that festive scam links like to carry in the domain or path.
BAIT_WORDS = (
    "gift", "free", "lucky", "winner", "claim", "reward", "cashback", "bonus", "prize",
    "christmas", "xmas", "santa", "newyear", "new-year", "festive", "offer", "sale",
    "kyc", "verify", "login", "signin", "update", "secure", "account", "refund", "redeem",
)

# (pattern, weight, plain-English reason). Patterns are matched on lower-case text.
MESSAGE_SIGNALS: list[tuple[re.Pattern[str], float, str]] = [
    (re.compile(r"\b(otp|one[- ]time password|upi pin|\bpin\b|cvv|card number|net ?banking password)\b"),
     3.0, "Asks for an OTP, PIN, CVV or password. No real shop or bank asks for these."),
    (re.compile(r"\b(kyc|re-?kyc)\b.*\b(update|expire|block|suspend)|\b(update|complete)\b.*\bkyc\b"),
     2.5, "Says your KYC must be updated or your account will be blocked, a common bank scam."),
    (re.compile(r"(pay|send|deposit)\s*(only\s*)?(rs\.?|inr|₹)\s*\d+.{0,40}(claim|receive|release|unlock|activate|deliver)"),
     3.0, "Asks you to pay a small amount to receive a prize, refund or parcel."),
    (re.compile(r"\b(registration|processing|delivery|customs|handling|activation)\s+(fee|charge)s?\b"),
     2.0, "Mentions a fee you must pay before you get something."),
    (re.compile(r"\b(collect request|approve the request|scan (the )?qr|enter (your )?pin to receive)\b"),
     3.0, "Asks you to approve a UPI request or scan a QR code to receive money. Approving one sends money out."),
    (re.compile(r"\b(you('| ha)ve won|you are (the )?(lucky )?winner|congratulations.{0,30}(won|selected)|lucky draw|lucky winner)\b"),
     2.5, "Says you've won a prize or lucky draw you didn't enter."),
    (re.compile(r"\b(free|win)\b.{0,25}\b(iphone|i-phone|airpods|ps5|smart ?watch|laptop|gold coin|scooter)\b"),
     2.0, "Promises an expensive free gadget, a classic festive bait."),
    (re.compile(r"\b(today only|only today|within \d+ ?(hours|hrs|minutes|mins)|expires? (today|tonight|in)|last chance|hurry|act now|immediately|urgent)\b"),
     1.5, "Pushes you to act fast, so you don't stop to check."),
    (re.compile(r"\b(account|card|sim|number)\b.{0,30}\b(blocked|suspended|deactivated|will be closed)\b"),
     2.0, "Threatens that your account, card or SIM will be blocked."),
    (re.compile(r"\b(work from home|part[- ]time job|earn (rs\.?|₹)?\s*\d+.{0,15}(per|a) (day|hour)|like (youtube )?videos)\b"),
     2.0, "Offers easy money for simple online tasks, a common task scam."),
    (re.compile(r"\b(gift ?card|voucher|coupon)\b.{0,40}\b(code|claim|redeem)\b"),
     1.0, "Talks about claiming a gift card or voucher."),
    (re.compile(r"\b(secret santa)\b.{0,60}\b(pay|fee|link|register|upi)\b"),
     1.5, "A Secret Santa that needs payment or sign-up through a link. Real ones are set up by people you know."),
    (re.compile(r"\b(dear (customer|user|sir|madam)|valued customer)\b"),
     0.8, "Uses a generic greeting instead of your name."),
    (re.compile(r"\b(click|tap|open)\b.{0,20}\b(link|below|here)\b"),
     0.8, "Pushes you to tap a link."),
]

FESTIVE_RE = re.compile(r"\b(christmas|xmas|santa|new ?year|festive|festival|holiday|winter sale|year[- ]end)\b")


@dataclass
class Signal:
    weight: float
    reason: str
    where: str  # "link" or "message"


@dataclass
class LinkReport:
    url: str
    host: str
    domain: str
    signals: list[Signal] = field(default_factory=list)

    @property
    def score(self) -> float:
        return sum(s.weight for s in self.signals)


def registrable_domain(host: str) -> str:
    """Return the part of a host name that someone actually registered, e.g. 'amazon.in'."""
    labels = [p for p in host.lower().strip(".").split(".") if p]
    if len(labels) <= 2:
        return ".".join(labels)
    if ".".join(labels[-2:]) in TWO_LEVEL_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


_HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def _normalise_label(label: str) -> str:
    return label.translate(_HOMOGLYPHS).replace("rn", "m").replace("vv", "w")


def _brand_signals(host: str, domain: str) -> list[Signal]:
    signals: list[Signal] = []
    host_l = host.lower()
    for brand, real_domains in BRANDS.items():
        if domain in real_domains or any(host_l == d or host_l.endswith("." + d) for d in real_domains):
            return []  # it really is the brand's own site
    words = re.split(r"[.\-_]", host_l)
    domain_label = domain.split(".")[0]
    for brand, real_domains in BRANDS.items():
        if len(brand) < 4 and brand not in words:
            continue  # short names like "sbi" must appear as a whole word
        if brand in host_l:
            signals.append(Signal(4.0, f"Uses the name '{brand}' but isn't on {brand}'s real website "
                                       f"({real_domains[0]}).", "link"))
            break
        norm = _normalise_label(domain_label)
        if len(brand) >= 5 and (norm == brand or _levenshtein(norm, brand) == 1 or brand in norm):
            signals.append(Signal(4.0, f"The address '{domain}' looks like '{brand}' with letters swapped "
                                       f"or changed, a lookalike trick.", "link"))
            break
    return signals


def analyse_link(raw: str) -> LinkReport:
    url = raw.strip().rstrip(".,);!?")
    has_scheme = bool(re.match(r"(?i)^https?://", url))
    parts = urlsplit(url if has_scheme else "http://" + url)
    host = (parts.hostname or "").lower()
    domain = registrable_domain(host)
    rep = LinkReport(url=url, host=host, domain=domain)
    add = rep.signals.append

    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        add(Signal(3.0, "Points to a bare IP address instead of a website name.", "link"))
    if "xn--" in host:
        add(Signal(3.0, "Uses special lookalike characters in the address (punycode).", "link"))
    if "@" in parts.netloc:
        add(Signal(3.0, "Has an '@' in the address, which hides the real destination.", "link"))
    if domain in SHORTENERS:
        add(Signal(1.5, f"Is a shortened link ({domain}), so you can't see where it really goes.", "link"))
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if tld in RISKY_TLDS:
        add(Signal(1.5, f"Ends in '.{tld}', a cheap domain ending often used by scam sites.", "link"))
    sub_count = max(0, host.count(".") - domain.count("."))
    if sub_count >= 3:
        add(Signal(1.5, "Has many parts before the real domain, a way to look official.", "link"))
    if domain.count("-") >= 2:
        add(Signal(1.0, "Domain is stitched together with several hyphens.", "link"))
    if re.search(r"\d{3,}", domain.split(".")[0]):
        add(Signal(0.8, "Domain name contains a string of numbers.", "link"))
    if has_scheme and parts.scheme.lower() == "http":
        add(Signal(0.8, "Isn't a secure (https) link.", "link"))
    if len(url) > 100:
        add(Signal(0.5, "Is unusually long.", "link"))

    rep.signals.extend(_brand_signals(host, domain))

    text = unquote(host + parts.path + "?" + parts.query).lower()
    found = sorted({w for w in BAIT_WORDS if w in text})
    if found:
        is_brand_site = not any(s.reason.startswith(("Uses the name", "The address")) for s in rep.signals) and any(
            domain in d for d in BRANDS.values())
        if not is_brand_site:
            weight = min(2.0, 0.6 * len(found))
            add(Signal(weight, f"Carries bait words in the link: {', '.join(found[:5])}.", "link"))
    if re.search(r"(?i)\.(apk|exe|scr|bat)(\?|$)", parts.path):
        add(Signal(3.0, "Downloads an app or program file. Install apps only from the Play Store or App Store.", "link"))
    return rep


def extract_links(text: str) -> list[str]:
    seen: list[str] = []
    for m in URL_RE.finditer(text):
        cand = m.group(1)
        if "." not in cand or cand.lower().startswith(("e.g", "i.e")):
            continue
        if re.fullmatch(r"(?i)[\w.]+\.(jpg|png|pdf|txt)", cand):
            continue
        if cand not in seen:
            seen.append(cand)
    return seen


def _risk(points: float) -> int:
    """Turn summed signal points into a 0-100 risk score."""
    return int(round(100 / (1 + math.exp(-(points - 3.0) / 1.2))))


def analyse(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        return {"error": "Paste a message or link to check."}
    lowered = text.lower()
    links = [analyse_link(u) for u in extract_links(text)]
    message_signals: list[Signal] = []
    for pattern, weight, reason in MESSAGE_SIGNALS:
        if pattern.search(lowered):
            message_signals.append(Signal(weight, reason, "message"))

    worst_link = max((l.score for l in links), default=0.0)
    msg_points = sum(s.weight for s in message_signals)
    points = worst_link + msg_points
    festive = bool(FESTIVE_RE.search(lowered))
    if festive and points >= 2.0:
        points += 0.5  # festive bait plus other red flags is the season's classic pattern

    risk = _risk(points) if points > 0 else 3
    if risk >= 70:
        verdict, advice = "Likely scam", ("Don't tap the link, pay, or share any code. If it claims to be a shop or "
                                          "bank, open their official app yourself to check. You can report it at "
                                          "sancharsaathi.gov.in (Chakshu) or call 1930 if money was taken.")
    elif risk >= 35:
        verdict, advice = "Be careful", ("Something looks off. Check the offer on the brand's official app or "
                                         "website instead of using this link.")
    else:
        verdict, advice = "Looks safe", ("No common scam signs found. Still, never share an OTP or PIN, and "
                                         "check big offers on the official app.")

    reasons = [s for l in links for s in l.signals] + message_signals
    reasons.sort(key=lambda s: -s.weight)
    return {
        "risk": risk,
        "verdict": verdict,
        "advice": advice,
        "festive": festive,
        "reasons": [{"weight": round(s.weight, 1), "reason": s.reason, "where": s.where} for s in reasons],
        "links": [
            {"url": l.url, "domain": l.domain, "risk": _risk(l.score) if l.score else 3,
             "reasons": [s.reason for s in l.signals]}
            for l in links
        ],
    }
