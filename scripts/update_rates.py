"""Write the latest Bank of Canada daily exchange rates into index.html.

The app stores every rate as units per 1 EUR, so Bank of Canada rates
(CAD per 1 unit) are converted with the Bank of Canada EUR/CAD rate.
Currencies the Bank of Canada does not publish are filled from the ECB.
"""
import json, os, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import date

BOC = "https://www.bankofcanada.ca/valet/observations/group/FX_RATES_DAILY/json?recent=10"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"

def get(url, env):
    p = os.environ.get(env)  # local file, for testing
    return open(p, "rb").read() if p else urllib.request.urlopen(url, timeout=30).read()

# Bank of Canada: keep only series published on the latest date
obs = json.loads(get(BOC, "BOC_JSON"))["observations"]
latest = max(o["d"] for o in obs)
cad = {}
for o in obs:
    if o["d"] != latest:
        continue
    for k, v in o.items():
        m = re.fullmatch(r"FX([A-Z]{3})CAD", k)
        if m and v.get("v"):
            cad[m.group(1)] = float(v["v"])
if "EUR" not in cad or len(cad) < 15:
    sys.exit(f"Bank of Canada data incomplete for {latest}; not updating")
eurcad = cad["EUR"]
per_eur = {c: eurcad / v for c, v in cad.items() if c != "EUR"}
per_eur["CAD"] = eurcad

# ECB fill-in for currencies the Bank of Canada doesn't publish
try:
    ns = {"e": "http://www.ecb.int/vocabulary/2002-08-01/eurofxref"}
    day = ET.fromstring(get(ECB, "ECB_XML")).find(".//e:Cube[@time]", ns)
    for c in day:
        per_eur.setdefault(c.get("currency"), float(c.get("rate")))
except Exception as e:
    print("ECB fill-in skipped:", e)

path = "index.html"
s = open(path, encoding="utf-8").read()
old = re.search(r"const BUILT=\{(.*?)\};", s).group(1)
order = [k.split(":")[0] for k in old.split(",")]
codes = [c for c in order if c in per_eur or c == "EUR"] + sorted(c for c in per_eur if c not in order)
fmt = lambda v: f"{v:.6g}"
built = ",".join("EUR:1" if c == "EUR" else f"{c}:{fmt(per_eur[c])}" for c in codes)

d = date.fromisoformat(latest)
s = re.sub(r"const BUILT=\{.*?\};", "const BUILT={" + built + "};", s, count=1)
s = re.sub(r"const BUILT_DATE='[\d-]+'", f"const BUILT_DATE='{latest}'", s, count=1)
s = re.sub(r'(<span id="rDate">)[^<]*(</span>)', rf"\g<1>{d.strftime('%-d %b %Y')}\g<2>", s, count=1)
s = re.sub(r"<p>Built-in rates:.*?</p>",
           f"<p>Built-in rates: Bank of Canada daily exchange rates for {d.strftime('%-d %B %Y')}; "
           "currencies the Bank of Canada doesn't publish use the latest ECB euro reference rates. "
           "Indicative mid-market rates only; banks, cards and exchange counters add a margin.</p>",
           s, count=1, flags=re.S)
open(path, "w", encoding="utf-8").write(s)
print(f"Bank of Canada rates for {latest}: {len(cad)} from BoC, {len(codes) - len(cad)} filled from ECB")
