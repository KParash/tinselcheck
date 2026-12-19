import base64
import io

import qrcode
from PIL import Image

from chalicelib.qr import analyse_codes, analyse_image_b64


def qr_b64(payload: str, size: int = 8) -> str:
    img = qrcode.make(payload, box_size=size).convert("RGB")
    # put the code inside a bigger "screenshot" so the reader has to find it
    canvas = Image.new("RGB", (img.width + 300, img.height + 400), "white")
    canvas.paste(img, (150, 250))
    buf = io.BytesIO(); canvas.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def test_scam_upi_qr_is_flagged():
    res = analyse_image_b64(qr_b64("upi://pay?pa=santa.gift@ybl&pn=Flipkart%20Rewards&am=499&tn=Claim%20Xmas%20gift"))
    assert res["level"] == "scam"
    assert res["upi"][0]["amount"] == "499"
    assert {"upi_receive_words", "upi_brand_name"} <= {r["code"] for r in res["reasons"]}


def test_shop_qr_is_not_called_a_scam():
    res = analyse_codes(["upi://pay?pa=sharmakirana@okaxis&pn=Sharma%20Kirana%20Store&am=250"])
    assert res["level"] == "safe"
    assert res["reasons"][0]["code"] == "upi_sends_money"  # still explains that it sends money


def test_qr_with_scam_link():
    res = analyse_image_b64(qr_b64("http://sbi-kyc-update.online/login"))
    assert res["level"] in ("careful", "scam")
    assert res["reasons"][0]["code"] in ("brand_on_wrong_site", "qr_has_link")


def test_image_without_qr():
    buf = io.BytesIO(); Image.new("RGB", (300, 300), "white").save(buf, format="PNG")
    assert "error" in analyse_image_b64(base64.b64encode(buf.getvalue()).decode())


def test_huge_image_is_refused_before_decoding():
    import pytest
    from chalicelib.qr import ImageError
    buf = io.BytesIO(); Image.new("1", (6000, 6000)).save(buf, format="PNG")  # 36M pixels, tiny file
    with pytest.raises(ImageError, match="too large"):
        analyse_image_b64(base64.b64encode(buf.getvalue()).decode())
