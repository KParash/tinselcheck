import json
from pathlib import Path

from chalicelib.scanner import analyse, analyse_link, registrable_domain


def codes(result):
    return {r["code"] for r in result["reasons"]}


def test_registrable_domain_handles_indian_suffixes():
    assert registrable_domain("www.irctc.co.in") == "irctc.co.in"
    assert registrable_domain("deals.flipkart.com") == "flipkart.com"


def test_real_brand_site_is_not_flagged():
    assert analyse_link("https://www.amazon.in/your-orders").score == 0


def test_brand_name_on_other_domain_is_flagged():
    rep = analyse_link("http://flipkart-xmas-offer.shop/claim")
    assert "brand_on_wrong_site" in {s.code for s in rep.signals}


def test_lookalike_domain_is_flagged():
    assert analyse_link("https://amaz0n-newyear.xyz/reward").score >= 4


def test_upi_collect_trick_is_likely_scam():
    res = analyse("You are the lucky winner! Approve the collect request and enter your PIN to receive Rs 5000.")
    assert res["level"] == "scam" and "upi_collect" in codes(res)


def test_upi_link_inside_message_is_read():
    res = analyse("Get your refund: upi://pay?pa=9876543210@ybl&pn=Amazon%20Refund&am=1")
    assert res["level"] == "scam"
    assert res["upi"][0]["payee_vpa"] == "9876543210@ybl"
    assert res["links"] == []  # the UPI ID is not mistaken for a web link


def test_hindi_explanations():
    res = analyse("Your SBI account will be blocked today. Update KYC: http://sbi-kyc-update.online", "hi")
    assert res["verdict"] == "संभावित धोखा"
    assert any("KYC" in r["reason"] for r in res["reasons"])


def test_empty_input_gives_error():
    assert "error" in analyse("   ")


def test_all_examples_are_classified():
    rows = [json.loads(l) for l in Path("examples/festive_examples.jsonl").read_text().splitlines() if l.strip()]
    for row in rows:
        flagged = analyse(row["text"])["risk"] >= 35
        assert flagged == (row["label"] == "scam"), row["text"]


def test_brand_inside_an_ordinary_word_is_not_flagged():
    for msg in ("Recipes at pineapple.com", "Your taxis.in ride receipt", "https://storage.googleapis.com/x"):
        assert analyse(msg)["level"] == "safe", msg
    assert analyse_link("http://app1e-gift.top").score >= 4  # a real Apple lookalike is still caught


def test_postal_pin_code_is_not_a_secret():
    assert "asks_secret" not in codes(analyse("Please confirm your PIN code for delivery."))
    assert "asks_secret" in codes(analyse("Share your PIN to receive the refund."))
