"""Brands that festive scams in India most often pretend to be, with their real domains.

A link that names one of these brands but lives on a different domain is a strong
warning sign. The list is short on purpose: it covers the shops, banks, couriers and
apps that people get "festive offer" messages about.
"""

# brand keyword -> registrable domains the brand really uses
BRANDS: dict[str, tuple[str, ...]] = {
    "amazon": ("amazon.in", "amazon.com", "amzn.to", "amzn.in", "amazonpay.in"),
    "flipkart": ("flipkart.com", "fkrt.it", "fkrt.co"),
    "myntra": ("myntra.com",),
    "meesho": ("meesho.com",),
    "ajio": ("ajio.com",),
    "nykaa": ("nykaa.com",),
    "tatacliq": ("tatacliq.com",),
    "jiomart": ("jiomart.com",),
    "bigbasket": ("bigbasket.com",),
    "blinkit": ("blinkit.com",),
    "swiggy": ("swiggy.com",),
    "zomato": ("zomato.com",),
    "bookmyshow": ("bookmyshow.com",),
    "irctc": ("irctc.co.in",),
    "makemytrip": ("makemytrip.com",),
    "paytm": ("paytm.com", "paytm.in"),
    "phonepe": ("phonepe.com",),
    "gpay": ("google.com", "pay.google.com"),
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "sbicard.com"),
    "hdfc": ("hdfcbank.com", "hdfc.com"),
    "icici": ("icicibank.com",),
    "axis": ("axisbank.com",),
    "kotak": ("kotak.com",),
    "indiapost": ("indiapost.gov.in",),
    "bluedart": ("bluedart.com",),
    "delhivery": ("delhivery.com",),
    "apple": ("apple.com",),
    "netflix": ("netflix.com",),
    "hotstar": ("hotstar.com",),
    "whatsapp": ("whatsapp.com", "wa.me"),
    "instagram": ("instagram.com",),
    "google": ("google.com", "goo.gl", "g.co"),
}

# Suffixes made of two labels, so that "shop.co.in" is read as the domain "shop.co.in".
TWO_LEVEL_SUFFIXES = {
    "co.in", "net.in", "org.in", "gov.in", "ac.in", "edu.in", "res.in", "firm.in", "gen.in", "ind.in",
    "co.uk", "org.uk", "ac.uk", "gov.uk",
    "com.au", "net.au", "org.au",
    "co.jp", "com.br", "com.cn", "com.sg", "com.my", "co.za", "com.mx",
}

# Link shorteners hide where a link really goes.
SHORTENERS = {
    "bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "t.ly", "rb.gy", "shorturl.at", "ow.ly",
    "tiny.cc", "buff.ly", "rebrand.ly", "s.id", "v.gd", "shorte.st", "t.co", "lnkd.in",
}

# Top-level domains that cost very little and show up often in scam campaigns.
RISKY_TLDS = {
    "top", "xyz", "shop", "click", "live", "buzz", "icu", "cyou", "rest", "monster", "sbs",
    "cfd", "online", "site", "club", "vip", "win", "loan", "work", "gq", "tk", "ml", "cf", "ga",
    "zip", "mov", "country", "kim", "fit", "bond", "lol", "store", "fun", "space",
}
