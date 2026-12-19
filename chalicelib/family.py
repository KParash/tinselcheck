"""Family guardian alerts.

A parent or grandparent sets up a family circle and adds a guardian (a son, daughter or
friend) by email or phone. When they later check something that TinselCheck calls a
likely scam, the guardian gets a short alert to call them. The alert names only the kind
of scam, never the message itself.

On AWS each circle is an Amazon SNS topic: the guardian subscribes to it (SNS asks them
to confirm by email), and alerts are published to it. Circles are kept in Amazon DynamoDB.
Under `chalice local`, alerts go to an on-screen outbox instead.
"""

from __future__ import annotations

import re
import secrets
import threading
import time

from . import cloud
from .i18n import short_signs, t

CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I/L, easy to read aloud
ALERT_GAP_SECONDS = 600  # at most one alert per circle every 10 minutes
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
PHONE_RE = re.compile(r"^\+[1-9]\d{9,14}$")


class FamilyError(ValueError):
    pass


def mask_contact(contact: str) -> str:
    if "@" in contact:
        user, domain = contact.split("@", 1)
        return f"{user[:2]}•••@{domain}"
    return contact[:3] + "•" * max(0, len(contact) - 5) + contact[-2:]


def _clean_name(name: str) -> str:
    name = re.sub(r"[^\w .'-]", "", (name or "").strip(), flags=re.UNICODE)[:30]
    if not name:
        raise FamilyError("Please give a name, like Maa or Dadaji.")
    return name


def _contact(contact: str) -> tuple[str, str]:
    contact = (contact or "").strip().replace(" ", "")
    if EMAIL_RE.match(contact):
        return "email", contact.lower()
    if PHONE_RE.match(contact):
        return "sms", contact
    raise FamilyError("Give the guardian's email, or phone number with country code like +91XXXXXXXXXX.")


# ------------------------------------------------------------------ storage
class MemoryCircles:
    def __init__(self) -> None:
        self.items: dict[str, dict] = {}
        self._lock = threading.Lock()

    def get(self, code: str) -> dict | None:
        return self.items.get(code)

    def put(self, item: dict) -> None:
        with self._lock:
            self.items[item["family_code"]] = dict(item)

    def try_mark_alert(self, code: str, now: int) -> bool:
        with self._lock:
            item = self.items[code]
            if now - item.get("last_alert", 0) < ALERT_GAP_SECONDS:
                return False
            item["last_alert"] = now
            return True


class DynamoCircles:
    def __init__(self, table_name: str, resource=None) -> None:
        import boto3

        self.table = (resource or boto3.resource("dynamodb")).Table(table_name)

    def get(self, code: str) -> dict | None:
        return self.table.get_item(Key={"family_code": code}).get("Item")

    def put(self, item: dict) -> None:
        self.table.put_item(Item=item, ConditionExpression="attribute_not_exists(family_code)")

    def try_mark_alert(self, code: str, now: int) -> bool:
        from botocore.exceptions import ClientError

        try:  # conditional write, so two checks at once can't both send an alert
            self.table.update_item(
                Key={"family_code": code}, UpdateExpression="SET last_alert = :now",
                ConditionExpression="attribute_not_exists(last_alert) OR last_alert < :cutoff",
                ExpressionAttributeValues={":now": now, ":cutoff": now - ALERT_GAP_SECONDS})
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise


_CIRCLES = None


def circles():
    global _CIRCLES
    if _CIRCLES is None:
        table = cloud.env("FAMILIES_TABLE")
        _CIRCLES = DynamoCircles(table) if table else MemoryCircles()
    return _CIRCLES


def set_circles(store) -> None:
    global _CIRCLES
    _CIRCLES = store


# ------------------------------------------------------------------ sending
def _use_sns() -> bool:
    return bool(cloud.env("FAMILIES_TABLE"))


def _send(item: dict, subject: str, body: str) -> None:
    if _use_sns():
        cloud.client("sns").publish(TopicArn=item["topic_arn"], Subject=subject[:100], Message=body)
    else:
        cloud.OUTBOX.add(item["channel"], item["guardian"], subject, body)


def create_circle(elder_name: str, guardian_contact: str, lang: str = "en") -> dict:
    name = _clean_name(elder_name)
    channel, contact = _contact(guardian_contact)
    code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
    item = {"family_code": code, "elder_name": name, "channel": channel, "guardian": mask_contact(contact),
            "lang": lang, "created": int(time.time())}
    if _use_sns():
        sns = cloud.client("sns")
        item["topic_arn"] = sns.create_topic(Name=f"tinselcheck-family-{code}")["TopicArn"]
        sns.subscribe(TopicArn=item["topic_arn"], Protocol=channel, Endpoint=contact)
    circles().put(item)
    _send(item, t("welcome_subject", lang, name=name),
          f"{name} added you as their TinselCheck guardian. If they check something that looks like a scam, "
          f"you'll get a short alert here so you can call them." if lang == "en" else
          f"{name} ने आपको अपना TinselCheck संरक्षक बनाया है। अगर वे कोई धोखे जैसा मैसेज जाँचेंगे, तो आपको यहाँ छोटा अलर्ट मिलेगा ताकि आप उन्हें फ़ोन कर सकें।")
    return {"family_code": code, "elder_name": name, "guardian": item["guardian"], "channel": channel,
            "confirm_needed": _use_sns() and channel == "email"}


def maybe_alert(code: str | None, analysis: dict, now: int | None = None) -> dict | None:
    """Send an alert if this check is a likely scam. Returns what happened, or None."""
    if not code or analysis.get("level") != "scam":
        return None
    item = circles().get(code.strip().upper())
    if not item:
        return None
    now = now or int(time.time())
    if not circles().try_mark_alert(item["family_code"], now):
        return {"sent": False, "reason": "recently_alerted", "guardian": item["guardian"]}
    lang = item.get("lang", "en")
    codes = [r["code"] for r in analysis.get("reasons", [])]
    body = t("alert_body", lang, name=item["elder_name"], risk=analysis["risk"], signs=short_signs(codes, lang))
    _send(item, t("alert_subject", lang, name=item["elder_name"]), body)
    return {"sent": True, "guardian": item["guardian"]}
