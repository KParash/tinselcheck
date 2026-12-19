"""Reads UPI payment requests (upi://pay links and the QR codes that carry them).

The key fact people miss: a UPI QR code or payment link can only take money out of
your account. Scammers say "scan to receive your prize" because many people don't know.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, unquote_plus, urlsplit

from .brands import BRANDS, WORD_ONLY

UPI_RE = re.compile(r"(?i)\bupi://pay\?[^\s<>\"']+")

# Words in a payee name or note that pretend you'll get money.
RECEIVE_WORDS = re.compile(
    r"(?i)\b(refund|cashback|cash back|prize|reward|gift|won|winner|lottery|lucky|claim|receive|bonus|kyc|verification|santa)\b"
)

# Handles that belong to apps and banks; an ID made of a phone number or a nickname on
# these is a personal account, not a shop.
PERSONAL_ID = re.compile(r"^(\d{10}|[a-z][a-z0-9._-]{2,})@(ybl|ibl|axl|okaxis|oksbi|okhdfcbank|okicici|paytm|ptyes|ptsbi|apl|upi|yapl|naviaxis|fbl|jupiteraxis)$")


@dataclass
class UpiReport:
    payee_vpa: str
    payee_name: str
    amount: str
    note: str
    signals: list = field(default_factory=list)

    @property
    def score(self) -> float:
        return sum(s.weight for s in self.signals)

    def summary(self) -> dict:
        return {"payee_vpa": self.payee_vpa, "payee_name": self.payee_name, "amount": self.amount,
                "note": self.note, "sends_money": True}


def find_upi_links(text: str) -> list[str]:
    return list(dict.fromkeys(m.group(0).rstrip(".,);!") for m in UPI_RE.finditer(text or "")))


def _brand_in(name: str) -> str | None:
    low, words = name.lower().replace(" ", ""), re.findall(r"\w+", name.lower())
    for brand in BRANDS:
        if brand in words if brand in WORD_ONLY else (len(brand) >= 4 and brand in low):
            return brand
    return None


def analyse_upi(uri: str) -> UpiReport:
    from .scanner import Signal  # local import to avoid a cycle

    q = {k.lower(): unquote_plus(v[0]) for k, v in parse_qs(urlsplit(uri).query, keep_blank_values=True).items()}
    vpa = q.get("pa", "").strip().lower()
    name = q.get("pn", "").strip()
    amount = q.get("am", "").strip()
    note = q.get("tn", "").strip()
    rep = UpiReport(payee_vpa=vpa, payee_name=name, amount=amount, note=note)

    amount_text = f"₹{amount}" if amount else None
    payee_text = f"{name} ({vpa})" if name else vpa
    # Always explain what a UPI request does; it carries weight only alongside other signs.
    rep.signals.append(Signal("upi_sends_money", 1.0, "upi",
                              {"amount": amount_text or "__any__", "payee": payee_text}))
    if amount_text:
        rep.signals.append(Signal("upi_preset_amount", 0.5, "upi", {"amount": amount_text}))
    bait = RECEIVE_WORDS.search(f"{name} {note}")
    if bait:
        rep.signals.append(Signal("upi_receive_words", 3.0, "upi", {"note": (note or name)[:60]}))
    brand = _brand_in(name)
    if brand and brand not in vpa.split("@")[0]:
        rep.signals.append(Signal("upi_brand_name", 3.0, "upi", {"name": name[:40], "vpa": vpa}))
    elif brand and PERSONAL_ID.match(vpa):
        rep.signals.append(Signal("upi_brand_name", 2.5, "upi", {"name": name[:40], "vpa": vpa}))
    if PERSONAL_ID.match(vpa) and (bait or brand):
        rep.signals.append(Signal("upi_personal_id", 1.0, "upi", {"vpa": vpa}))
    return rep
