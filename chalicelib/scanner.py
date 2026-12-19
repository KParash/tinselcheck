"""TinselCheck scanner: scores a festive message, link or UPI payment request for scam
signs and explains every warning in plain English or Hindi.

The scanners return warning codes with weights. Text for each code lives in i18n.py.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit

from .brands import BRANDS, RISKY_TLDS, SHORTENERS, TWO_LEVEL_SUFFIXES
from .i18n import t
from .upi import analyse_upi, find_upi_links

try:  # Public Suffix List snapshot bundled with tldextract, used offline only
    import tldextract

    _EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
except Exception:  # pragma: no cover - fallback keeps the scanner dependency-free
    _EXTRACT = None

URL_RE = re.compile(
    r"(?i)\b((?:https?://|www\.)[^\s<>\"']+|(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>\"']*)?)"
)

BAIT_WORDS = (
    "gift", "free", "lucky", "winner", "claim", "reward", "cashback", "bonus", "prize",
    "christmas", "xmas", "santa", "newyear", "new-year", "festive", "offer", "sale",
    "kyc", "verify", "login", "signin", "update", "secure", "account", "refund", "redeem",
)

MESSAGE_SIGNALS: list[tuple[str, re.Pattern[str], float]] = [
    ("asks_secret", re.compile(r"\b(otp|one[- ]time password|upi pin|\bpin\b|cvv|card number|net ?banking password)\b"), 3.0),
    ("fake_kyc", re.compile(r"\b(kyc|re-?kyc)\b.*\b(update|expire|block|suspend)|\b(update|complete)\b.*\bkyc\b"), 2.5),
    ("pay_to_receive", re.compile(r"(pay|send|deposit)\s*(only\s*)?(rs\.?|inr|₹)\s*\d+.{0,40}(claim|receive|release|unlock|activate|deliver)"), 3.0),
    ("fee_first", re.compile(r"\b(registration|processing|delivery|customs|handling|activation)\s+(fee|charge)s?\b"), 2.0),
    ("upi_collect", re.compile(r"\b(collect request|approve the request|scan (the |this )?qr|enter (your )?pin to receive)\b"), 3.0),
    ("you_won", re.compile(r"\b(you('| ha)ve won|you are (the )?(lucky )?winner|congratulations.{0,30}(won|selected)|lucky draw|lucky winner)\b"), 2.5),
    ("free_gadget", re.compile(r"\b(free|win)\b.{0,25}\b(iphone|i-phone|airpods|ps5|smart ?watch|laptop|gold coin|scooter)\b"), 2.0),
    ("urgency", re.compile(r"\b(today only|only today|within \d+ ?(hours|hrs|minutes|mins)|expires? (today|tonight|in)|last chance|hurry|act now|immediately|urgent)\b"), 1.5),
    ("account_threat", re.compile(r"\b(account|card|sim|number)\b.{0,30}\b(blocked|suspended|deactivated|will be closed)\b"), 2.0),
    ("task_job", re.compile(r"\b(work from home|part[- ]time job|earn (rs\.?|₹)?\s*\d+.{0,15}(per|a) (day|hour)|like (youtube )?videos)\b"), 2.0),
    ("gift_card_claim", re.compile(r"\b(gift ?card|voucher|coupon)\b.{0,40}\b(code|claim|redeem)\b"), 1.0),
    ("secret_santa_pay", re.compile(r"\b(secret santa)\b.{0,60}\b(pay|fee|link|register|upi)\b"), 1.5),
    ("generic_greeting", re.compile(r"\b(dear (customer|user|sir|madam)|valued customer)\b"), 0.8),
    ("tap_link", re.compile(r"\b(click|tap|open)\b.{0,20}\b(link|below|here)\b"), 0.8),
]

FESTIVE_RE = re.compile(r"\b(christmas|xmas|santa|new ?year|festive|festival|holiday|winter sale|year[- ]end)\b")


@dataclass
class Signal:
    code: str
    weight: float
    where: str  # "link", "message", "upi" or "qr"
    params: dict = field(default_factory=dict)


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
    host = host.lower().strip(".")
    if _EXTRACT is not None and not re.fullmatch(r"[\d.]+", host):
        parts = _EXTRACT(host)
        if parts.domain and parts.suffix:
            return f"{parts.domain}.{parts.suffix}"
    labels = [p for p in host.split(".") if p]
    if len(labels) <= 2:
        return ".".join(labels)
    if ".".join(labels[-2:]) in TWO_LEVEL_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _levenshtein(a: str, b: str) -> int:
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


def is_brand_domain(host: str, domain: str) -> bool:
    host = host.lower()
    return any(domain in real or any(host == d or host.endswith("." + d) for d in real) for real in BRANDS.values())


def _brand_signals(host: str, domain: str) -> list[Signal]:
    if is_brand_domain(host, domain):
        return []
    host_l = host.lower()
    words = re.split(r"[.\-_]", host_l)
    domain_label = domain.split(".")[0]
    for brand, real_domains in BRANDS.items():
        if len(brand) < 4 and brand not in words:
            continue
        if brand in host_l:
            return [Signal("brand_on_wrong_site", 4.0, "link", {"brand": brand, "real": real_domains[0]})]
        norm = _normalise_label(domain_label)
        if len(brand) >= 5 and (norm == brand or _levenshtein(norm, brand) == 1 or brand in norm):
            return [Signal("lookalike", 4.0, "link", {"domain": domain, "brand": brand})]
    return []


def analyse_link(raw: str) -> LinkReport:
    url = raw.strip().rstrip(".,);!?")
    has_scheme = bool(re.match(r"(?i)^https?://", url))
    parts = urlsplit(url if has_scheme else "http://" + url)
    host = (parts.hostname or "").lower()
    domain = registrable_domain(host)
    rep = LinkReport(url=url, host=host, domain=domain)
    add = rep.signals.append

    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        add(Signal("ip_host", 3.0, "link"))
    if "xn--" in host:
        add(Signal("punycode", 3.0, "link"))
    if "@" in parts.netloc:
        add(Signal("at_sign", 3.0, "link"))
    if domain in SHORTENERS:
        add(Signal("shortener", 1.5, "link", {"domain": domain}))
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if tld in RISKY_TLDS:
        add(Signal("risky_tld", 1.5, "link", {"tld": tld}))
    if max(0, host.count(".") - domain.count(".")) >= 3:
        add(Signal("many_subdomains", 1.5, "link"))
    if domain.count("-") >= 2:
        add(Signal("hyphens", 1.0, "link"))
    if re.search(r"\d{3,}", domain.split(".")[0]):
        add(Signal("digits_in_domain", 0.8, "link"))
    if has_scheme and parts.scheme.lower() == "http":
        add(Signal("no_https", 0.8, "link"))
    if len(url) > 100:
        add(Signal("long_url", 0.5, "link"))

    brand = _brand_signals(host, domain)
    rep.signals.extend(brand)

    text = unquote(host + parts.path + "?" + parts.query).lower()
    found = sorted({w for w in BAIT_WORDS if w in text})
    if found and (brand or not is_brand_domain(host, domain)):
        add(Signal("bait_words", min(2.0, 0.6 * len(found)), "link", {"words": ", ".join(found[:5])}))
    if re.search(r"(?i)\.(apk|exe|scr|bat)(\?|$)", parts.path):
        add(Signal("app_download", 3.0, "link"))
    return rep


def extract_links(text: str) -> list[str]:
    seen: list[str] = []
    for m in URL_RE.finditer(text):
        cand = m.group(1)
        if cand.lower().startswith(("e.g", "i.e")) or re.fullmatch(r"(?i)[\w.]+\.(jpg|png|pdf|txt)", cand):
            continue
        start = m.start(1)
        if start >= 6 and text[max(0, start - 6):start].lower().endswith("upi://"):
            continue
        if "@" in text[max(0, start - 1):start + 1]:
            continue  # part of a UPI ID or email, not a web link
        if cand not in seen:
            seen.append(cand)
    return seen


def risk_from_points(points: float) -> int:
    """Turn summed signal points into a 0-100 risk score."""
    return int(round(100 / (1 + math.exp(-(points - 3.0) / 1.2)))) if points > 0 else 3


def verdict_for(risk: int) -> tuple[str, str]:
    if risk >= 70:
        return "scam", "Likely scam"
    if risk >= 35:
        return "careful", "Be careful"
    return "safe", "Looks safe"


def _localise(params: dict, lang: str) -> dict:
    return {k: (t("unknown_amount", lang) if v == "__any__" else v) for k, v in params.items()}


def render(signals: list[Signal], points: float, lang: str, extra: dict | None = None) -> dict:
    risk = risk_from_points(points)
    level, _ = verdict_for(risk)
    signals = sorted(signals, key=lambda s: -s.weight)
    result = {
        "risk": risk,
        "level": level,
        "verdict": t(f"verdict_{level}", lang),
        "advice": t(f"advice_{level}", lang),
        "lang": lang,
        "reasons": [{"code": s.code, "weight": round(s.weight, 1), "where": s.where,
                     "reason": t(s.code, lang, **_localise(s.params, lang))} for s in signals],
    }
    if extra:
        result.update(extra)
    return result


def analyse(text: str, lang: str = "en") -> dict:
    text = (text or "").strip()
    if not text:
        return {"error": "Paste a message or link to check."}
    lowered = text.lower()
    links = [analyse_link(u) for u in extract_links(text)]
    upis = [analyse_upi(u) for u in find_upi_links(text)]
    message_signals = [Signal(code, w, "message") for code, pat, w in MESSAGE_SIGNALS if pat.search(lowered)]

    worst = max([l.score for l in links] + [u.score for u in upis] + [0.0])
    points = worst + sum(s.weight for s in message_signals)
    festive = bool(FESTIVE_RE.search(lowered))
    if festive and points >= 2.0:
        points += 0.5  # festive bait plus other red flags is the season's classic pattern

    signals = [s for l in links for s in l.signals] + [s for u in upis for s in u.signals] + message_signals
    return render(signals, points, lang, {
        "festive": festive,
        "links": [{"url": l.url, "domain": l.domain, "risk": risk_from_points(l.score)} for l in links],
        "upi": [u.summary() for u in upis],
    })
