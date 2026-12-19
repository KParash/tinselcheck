"""Finds QR codes in a photo or screenshot and checks what each one does.

Images are read in memory and never saved, so people's screenshots stay private.
"""

from __future__ import annotations

import base64
import binascii
import io

from .ocr import read_text
from .scanner import Signal, analyse, analyse_link, render
from .upi import analyse_upi

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 25_000_000  # a small PNG can hold far more, and decoding it would fill Lambda's memory


class ImageError(ValueError):
    pass


def decode_image(data: bytes) -> list[str]:
    try:
        import zxingcpp
        from PIL import Image, ImageOps
    except ImportError as exc:  # pragma: no cover
        raise ImageError("QR reading isn't installed on this server.") from exc
    try:
        img = Image.open(io.BytesIO(data))  # reads only the header, so the size check is cheap
        too_big = img.width * img.height > MAX_PIXELS
        if not too_big:
            img.load()
    except Exception as exc:
        raise ImageError("That file isn't an image I can read. Try a PNG or JPG screenshot.") from exc
    if too_big:
        raise ImageError("That image is too large. Try a normal screenshot.")
    img = ImageOps.exif_transpose(img).convert("RGB")
    if max(img.size) > 2400:
        img.thumbnail((2400, 2400))
    texts = [r.text for r in zxingcpp.read_barcodes(img) if r.text]
    if not texts:  # second try on a high-contrast greyscale copy
        texts = [r.text for r in zxingcpp.read_barcodes(ImageOps.autocontrast(img.convert("L"))) if r.text]
    return list(dict.fromkeys(texts))


def analyse_image_b64(image_b64: str, lang: str = "en") -> dict:
    if "," in image_b64[:100] and image_b64.lstrip().startswith("data:"):
        image_b64 = image_b64.split(",", 1)[1]
    try:
        data = base64.b64decode(image_b64, validate=False)
    except (binascii.Error, ValueError) as exc:
        raise ImageError("The image wasn't sent in a form I can read.") from exc
    if len(data) > MAX_IMAGE_BYTES:
        raise ImageError("Please send an image under 4 MB.")
    codes = decode_image(data)
    text = read_text(data)  # Amazon Textract, when switched on
    qr_result = analyse_codes(codes, lang) if codes else None
    text_result = analyse(text, lang) if text else None
    if qr_result and text_result:
        return merge(qr_result, text_result)
    if text_result:
        text_result["codes"] = []
        text_result["screenshot_text"] = True
        return text_result
    return analyse_codes(codes, lang)


def merge(qr_result: dict, text_result: dict) -> dict:
    """Combine the QR code's result with the result for the words around it."""
    main = qr_result if qr_result["risk"] >= text_result["risk"] else text_result
    seen, reasons = set(), []
    for r in sorted(qr_result["reasons"] + text_result["reasons"], key=lambda r: -r["weight"]):
        if r["code"] not in seen:
            seen.add(r["code"])
            reasons.append(r)
    merged = dict(main)
    merged.update({"reasons": reasons, "codes": qr_result.get("codes", []), "screenshot_text": True,
                   "upi": qr_result.get("upi", []) + text_result.get("upi", []),
                   "risk": max(qr_result["risk"], text_result["risk"])})
    return merged


def analyse_codes(codes: list[str], lang: str = "en") -> dict:
    if not codes:
        return {"error": "I couldn't find a QR code in that image. Try a clearer, closer screenshot.", "codes": []}
    signals: list[Signal] = []
    worst = 0.0
    upi, links = [], []
    for code in codes:
        if code.lower().startswith("upi://"):
            rep = analyse_upi(code)
            upi.append(rep.summary())
        elif code.lower().startswith(("http://", "https://", "www.")):
            rep = analyse_link(code)
            rep.signals.insert(0, Signal("qr_has_link", 0.0, "qr", {"url": code[:120]}))
            links.append({"url": rep.url, "domain": rep.domain})
        else:
            continue
        signals.extend(rep.signals)
        worst = max(worst, rep.score)
    return render(signals, worst, lang, {"codes": codes, "upi": upi, "links": links})
