"""Fetch the ECB euro reference rates and write them into index.html."""
import os, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import date

URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
src = os.environ.get("RATES_XML")  # local file, for testing
xml = open(src, "rb").read() if src else urllib.request.urlopen(URL, timeout=30).read()

ns = {"e": "http://www.ecb.int/vocabulary/2002-08-01/eurofxref"}
day = ET.fromstring(xml).find(".//e:Cube[@time]", ns)
if day is None:
    sys.exit("No rates found in ECB file")
d = day.get("time")
rates = {c.get("currency"): float(c.get("rate")) for c in day}
if len(rates) < 20:
    sys.exit(f"Only {len(rates)} rates found; not updating")

path = "index.html"
s = open(path, encoding="utf-8").read()
old = re.search(r"const BUILT=\{(.*?)\};", s).group(1)
order = [k.split(":")[0] for k in old.split(",")]
codes = [c for c in order if c in rates] + sorted(c for c in rates if c not in order and c != "EUR")
built = "EUR:1," + ",".join(f"{c}:{rates[c]:g}" for c in codes if c != "EUR")
pretty_short = date.fromisoformat(d).strftime("%-d %b %Y")
pretty_long = date.fromisoformat(d).strftime("%-d %B %Y")

s = re.sub(r"const BUILT=\{.*?\};", "const BUILT={" + built + "};", s, count=1)
s = re.sub(r"const BUILT_DATE='[\d-]+'", f"const BUILT_DATE='{d}'", s, count=1)
s = re.sub(r'(<span id="rDate">)[^<]*(</span>)', rf"\g<1>{pretty_short}\g<2>", s, count=1)
s = re.sub(r"(euro reference rates for )\d{1,2} \w+ \d{4}", rf"\g<1>{pretty_long}", s, count=1)
open(path, "w", encoding="utf-8").write(s)
print(f"Rates for {d}: {len(codes)} currencies")
