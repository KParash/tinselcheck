"""Groups reported scam messages into campaigns, so people can see which scams are
spreading this week.

Each report is turned into a MinHash fingerprint of its words. Messages that differ only
in names, amounts, phone numbers or links get nearly the same fingerprint, so a
campaign that sends thousands of slightly different texts still shows up as one.

Only a redacted sample is stored: numbers, UPI IDs, emails and link paths are masked.
"""

from __future__ import annotations

import hashlib
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from .i18n import TEXT
from .scanner import URL_RE

PLAIN_CODES = {code for code, txt in TEXT.items() if "{" not in txt["en"]}

KEEP_DAYS = 30  # DynamoDB deletes a campaign this long after its last report (TTL)
MATCH_SIMILARITY = 0.45  # estimated word overlap needed for two messages to share a campaign
DOMAIN_MATCH_SIMILARITY = 0.2  # lower bar when both messages link to the same suspicious domain
NUM_HASHES = 64


# ---------------------------------------------------------------- fingerprints
def normalise(text: str) -> str:
    s = text.lower()
    s = re.sub(r"https?://([^/\s]+)\S*", r" link \1 ", s)  # keep the domain, drop the path
    s = re.sub(r"[\w.+-]+@[\w.-]+", " upiid ", s)
    s = re.sub(r"(rs\.?|inr|₹)\s*[\d,]+(\.\d+)?", " amount ", s)
    s = re.sub(r"\d+", " num ", s)
    s = re.sub(r"[^\w\s.-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def shingles(text: str) -> set[str]:
    words = normalise(text).split()
    return set(words) | {f"{words[i]} {words[i + 1]}" for i in range(len(words) - 1)}


def minhash(text: str) -> list[int]:
    """64-number MinHash signature: two signatures agree in about as many places as the
    two messages share words and word pairs."""
    grams = shingles(text) or {""}
    sig = []
    for seed in range(NUM_HASHES):
        salt = seed.to_bytes(2, "big")
        sig.append(min(int.from_bytes(hashlib.blake2b(g.encode(), digest_size=6, salt=salt).digest(), "big")
                       for g in grams))
    return sig


def similarity(a: list[int], b: list[int]) -> float:
    return sum(x == y for x, y in zip(a, b, strict=True)) / max(1, len(a))


def link_domains(text: str) -> list[str]:
    return sorted({m.group(1).lower() for m in re.finditer(r"https?://([^/\s?#]+)", text)})


def _defang(m: re.Match) -> str:
    url, s, e = m.group(0), m.start(), m.end()
    if "@" in m.string[max(0, s - 1):s] + m.string[e:e + 1]:
        return url  # part of an email or UPI ID, masked next
    scheme, sep, rest = url.partition("://")
    host = re.split(r"[/?#]", rest if sep else url, maxsplit=1)[0]
    if sep:
        return f"{'hxxps' if scheme.lower() == 'https' else 'hxxp'}://{host.replace('.', '[.]')}/…"
    return host.replace(".", "[.]") + ("/…" if len(host) < len(url) else "")


def redact(text: str) -> str:
    """Mask personal details and make links unclickable (e.g. hxxp://bad[.]site/…, also
    bare ones like www.bad[.]site), so a stored sample, warning card or forecast email
    can't send anyone to the scam."""
    s = URL_RE.sub(_defang, text)
    s = re.sub(r"[\w.+-]+@[\w.-]+", "[UPI ID or email]", s)
    s = re.sub(r"\d(?:[\s-]?\d){3,}", lambda m: re.sub(r"\d", "•", m.group(0)), s)  # also "987 654 3210"
    return s[:280]


# ---------------------------------------------------------------- storage
@dataclass
class Campaign:
    campaign_id: str
    fingerprint: list[int]
    sample: str
    domains: list[str] = field(default_factory=list)
    reports: int = 1
    risk: int = 0
    first_seen: int = field(default_factory=lambda: int(time.time()))
    last_seen: int = field(default_factory=lambda: int(time.time()))
    top_reasons: list[str] = field(default_factory=list)

    def public(self) -> dict:
        return {"campaign_id": self.campaign_id, "sample": self.sample, "reports": self.reports,
                "risk": self.risk, "first_seen": self.first_seen, "last_seen": self.last_seen,
                "top_reasons": self.top_reasons}


class MemoryStore:
    """Used by `chalice local` when no DynamoDB table is configured."""

    def __init__(self) -> None:
        self._items: dict[str, Campaign] = {}
        self._lock = threading.Lock()

    def all(self) -> list[Campaign]:
        return list(self._items.values())

    def put(self, c: Campaign) -> None:
        with self._lock:
            self._items[c.campaign_id] = c

    def bump(self, campaign_id: str, now: int) -> int:
        with self._lock:
            c = self._items[campaign_id]
            c.reports += 1
            c.last_seen = now
            return c.reports


class DynamoStore:
    """Amazon DynamoDB table with partition key `campaign_id` (string)."""

    def __init__(self, table_name: str, client=None) -> None:
        import boto3

        self.table = (client or boto3.resource("dynamodb")).Table(table_name)

    def all(self) -> list[Campaign]:
        items, kwargs = [], {}
        while True:
            page = self.table.scan(**kwargs)
            items += page.get("Items", [])
            if "LastEvaluatedKey" not in page or len(items) >= 2000:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        return [Campaign(campaign_id=i["campaign_id"], fingerprint=[int(x, 16) for x in i["fingerprint"].split(".")],
                         sample=i["sample"], domains=list(i.get("domains", [])),
                         reports=int(i["reports"]), risk=int(i["risk"]), first_seen=int(i["first_seen"]),
                         last_seen=int(i["last_seen"]), top_reasons=list(i.get("top_reasons", [])))
                for i in items]

    def put(self, c: Campaign) -> None:
        self.table.put_item(Item={"campaign_id": c.campaign_id, "fingerprint": ".".join(f"{x:x}" for x in c.fingerprint),
                                  "domains": c.domains,
                                  "sample": c.sample, "reports": c.reports, "risk": c.risk,
                                  "first_seen": c.first_seen, "last_seen": c.last_seen,
                                  "top_reasons": c.top_reasons,
                                  "expires_at": c.last_seen + KEEP_DAYS * 86400})

    def bump(self, campaign_id: str, now: int) -> int:
        resp = self.table.update_item(
            Key={"campaign_id": campaign_id},
            UpdateExpression="ADD reports :one SET last_seen = :now, expires_at = :exp",
            ExpressionAttributeValues={":one": 1, ":now": now, ":exp": now + KEEP_DAYS * 86400},
            ReturnValues="UPDATED_NEW",
        )
        return int(resp["Attributes"]["reports"])


_STORE = None


def get_store() -> "MemoryStore | DynamoStore":
    global _STORE
    if _STORE is None:
        table = os.environ.get("CAMPAIGNS_TABLE")
        _STORE = DynamoStore(table) if table else MemoryStore()
    return _STORE


def set_store(store) -> None:
    global _STORE
    _STORE = store


# ---------------------------------------------------------------- operations
def find_match(text: str, store: "MemoryStore | DynamoStore | None" = None) -> Campaign | None:
    store = store or get_store()
    sig, domains = minhash(text), set(link_domains(text))
    best, best_score = None, 0.0
    for c in store.all():
        score = similarity(sig, c.fingerprint)
        needed = DOMAIN_MATCH_SIMILARITY if domains & set(c.domains) else MATCH_SIMILARITY
        if score >= needed and score > best_score:
            best, best_score = c, score
    return best


def report(text: str, analysis: dict, store: "MemoryStore | DynamoStore | None" = None, now: int | None = None) -> dict:
    store = store or get_store()
    now = now or int(time.time())
    match = find_match(text, store)
    if match:
        count = store.bump(match.campaign_id, now)
        return {"campaign_id": match.campaign_id, "reports": count, "new_campaign": False,
                "first_seen": match.first_seen}
    c = Campaign(campaign_id=uuid.uuid4().hex[:10], fingerprint=minhash(text), sample=redact(text),
                 domains=link_domains(text),
                 risk=int(analysis.get("risk", 0)), first_seen=now, last_seen=now,
                 top_reasons=[r["code"] for r in analysis.get("reasons", []) if r["code"] in PLAIN_CODES][:3])
    store.put(c)
    return {"campaign_id": c.campaign_id, "reports": 1, "new_campaign": True, "first_seen": now}


def trending(store: "MemoryStore | DynamoStore | None" = None, days: int = 7, limit: int = 10, now: int | None = None) -> list[dict]:
    store = store or get_store()
    now = now or int(time.time())
    recent = [c for c in store.all() if c.last_seen >= now - days * 86400 and (c.risk >= 35 or c.reports >= 3)]
    recent.sort(key=lambda c: (-c.reports, -c.last_seen))
    return [c.public() for c in recent[:limit]]
