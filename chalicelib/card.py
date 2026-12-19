"""Shareable warning cards: a picture of a scam, with personal details masked, that people
can forward to their family or society WhatsApp group.

The scam's own channel (forwarded messages) is used to spread the warning. On AWS the
card is saved to Amazon S3 for 7 days and shared with a one-hour link. Under
`chalice local` it comes back inline as a data URL.
"""

from __future__ import annotations

import base64
import io
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

from . import cloud
from .campaigns import redact
from .i18n import t

FONTS = Path(__file__).parent / "fonts"
W, H = 1080, 1350
RED, DARK, INK, WHITE = (214, 48, 49), (18, 28, 45), (30, 30, 30), (255, 255, 255)


def _font(bold: bool, size: int):
    layout = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    return ImageFont.truetype(str(FONTS / ("FreeSansBold.ttf" if bold else "FreeSans.ttf")), size, layout_engine=layout)


def _wrap(draw, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def render_card(text: str, analysis: dict, lang: str = "en") -> bytes:
    if lang == "hi" and not features.check("raqm"):
        lang = "en"  # Hindi needs text shaping; fall back rather than draw broken letters
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 230], fill=RED)
    d.ellipse([70, 58, 160, 148], fill=WHITE)
    d.text((115, 103), "!", font=_font(True, 76), fill=RED, anchor="mm")
    d.text((185, 52), t("card_title", lang), font=_font(True, 92), fill=WHITE)
    d.text((72, 168), t("card_sub", lang, risk=analysis.get("risk", 0)), font=_font(False, 38), fill=WHITE)

    y = 280
    body = _font(False, 38)
    lines = _wrap(d, redact(text), body, W - 200)[:7]
    box_h = 60 + 46 * len(lines)
    d.rounded_rectangle([60, y, W - 60, y + box_h], radius=26, fill=(245, 246, 248), outline=(220, 223, 228), width=3)
    for i, line in enumerate(lines):
        d.text((100, y + 30 + i * 46), line + ("…" if i == 6 else ""), font=body, fill=INK)

    y += box_h + 50
    d.text((70, y), t("card_why", lang), font=_font(True, 46), fill=DARK)
    y += 72
    reason_font = _font(False, 36)
    for r in [r for r in analysis.get("reasons", []) if r["weight"] > 0][:4]:
        lines = _wrap(d, r["reason"], reason_font, W - 200)[:2]
        d.ellipse([78, y + 14, 96, y + 32], fill=RED)
        for line in lines:
            d.text((120, y), line, font=reason_font, fill=INK)
            y += 46
        y += 14
        if y > H - 230:
            break

    d.rectangle([0, H - 190, W, H], fill=DARK)
    tips = _wrap(d, t("card_tips", lang), _font(False, 34), W - 140)
    for i, line in enumerate(tips[:3]):
        d.text((70, H - 166 + i * 46), line, font=_font(False, 34), fill=WHITE)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_card(text: str, analysis: dict, lang: str = "en") -> dict:
    png = render_card(text, analysis, lang)
    bucket = cloud.env("CARDS_BUCKET")
    if bucket:
        key = f"cards/{uuid.uuid4().hex}.png"
        s3 = cloud.client("s3")
        s3.put_object(Bucket=bucket, Key=key, Body=png, ContentType="image/png")
        # Signed with the Lambda role's temporary keys, so the link dies when they do (hours,
        # not days). An hour is enough to save or forward the picture.
        url = s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=3600)
        return {"url": url, "stored": "s3", "expires_in_hours": 1}
    return {"url": "data:image/png;base64," + base64.b64encode(png).decode(), "stored": "inline"}
