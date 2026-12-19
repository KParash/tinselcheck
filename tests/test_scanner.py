import json
from pathlib import Path

from chalicelib.scanner import analyse, analyse_link, registrable_domain


def test_registrable_domain_handles_indian_suffixes():
    assert registrable_domain("www.irctc.co.in") == "irctc.co.in"
    assert registrable_domain("deals.flipkart.com") == "flipkart.com"


def test_real_brand_site_is_not_flagged():
    assert analyse_link("https://www.amazon.in/your-orders").score == 0


def test_brand_name_on_other_domain_is_flagged():
    rep = analyse_link("http://flipkart-xmas-offer.shop/claim")
    assert any("flipkart" in s.reason for s in rep.signals)


def test_lookalike_domain_is_flagged():
    rep = analyse_link("https://amaz0n-newyear.xyz/reward")
    assert rep.score >= 4


def test_upi_collect_trick_is_likely_scam():
    res = analyse("You are the lucky winner! Approve the collect request and enter your PIN to receive Rs 5000.")
    assert res["verdict"] == "Likely scam"


def test_empty_input_gives_error():
    assert "error" in analyse("   ")


def test_all_examples_are_classified():
    rows = [json.loads(l) for l in Path("examples/festive_examples.jsonl").read_text().splitlines() if l.strip()]
    for row in rows:
        flagged = analyse(row["text"])["risk"] >= 35
        assert flagged == (row["label"] == "scam"), row["text"]
