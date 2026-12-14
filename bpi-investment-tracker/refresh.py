"""Build the public PHP quote snapshot from BPI's dated fund monitor."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from lxml import html

URL = "https://www.bpi.com.ph/group/bpiwealth/analyst-insights/investment-funds-monitor"
DEST = Path(__file__).with_name("prices.json")
def parse(raw):
    soup = html.fromstring(raw.decode("utf-8"))
    match = re.search(r"absolute returns as of\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})", " ".join(soup.itertext()), re.I)
    if not match:
        raise ValueError("Missing report date")
    day = datetime.strptime(match[1], "%B %d, %Y").date().isoformat()
    quotes = {}
    for table in soup.xpath("//table"):
        if not re.search(r"\bNAVP[US]\b"," ".join(table.itertext()),re.I):
            continue
        for row in table.xpath(".//tr"):
            cells = row.xpath("./td|./th")
            if len(cells) < 2:
                continue
            # Footnoted prices can have different effective dates. Keep the report date explicit.
            for note in cells[0].xpath(".//sup"):
                note.drop_tree()
            name = " ".join(cells[0].itertext())
            name = " ".join(name.split())
            price = cells[1].text_content().strip().replace(",", "")
            if not re.fullmatch(r"\d+(?:\.\d+)?", price) or float(price)<=0:
                continue
            if not re.match(r"^(BPI |ALFM |Odyssey |Philippine Stock Index Fund|ABF Philippines Bond Index Fund)",name):
                continue
            # Only verified peso series. Unknown and currency-ambiguous classes stay manual.
            if not (name in PHP_NAMES or re.search(r"\((?:PHP(?: Class)?|Class P)\)$",name,re.I)):
                continue
            if name in quotes and quotes[name]!=float(price):
                raise ValueError("Ambiguous quote for "+name)
            quotes[name]=float(price)
    if len(quotes)<5:
        raise ValueError("Incomplete price table")
    return {"reportDate":day,"source":URL,"quotes":quotes}

PHP_NAMES=set("""BPI Short Term Fund
BPI Money Market Fund
BPI Premium Bond Fund
BPI Balanced Fund
BPI Bayanihan Balanced Fund
BPI Equity Value Fund
BPI Philippine High Dividend Equity Fund
BPI Philippine Equity Index Fund
BPI Philippine Consumer Equity Index Fund
BPI Philippine Infrastructure Equity Index Fund
ABF Philippines Bond Index Fund
ALFM Money Market Fund
ALFM Money Market Fund (Units)
ALFM Peso Bond Fund
ALFM Growth Fund
Philippine Stock Index Fund
Philippine Stock Index Fund (Units)
BPI Wealth Builder Multi-Asset Mutual Fund - Units
Odyssey Peso Bond Fund
Odyssey Diversified Capital Fund
Odyssey Philippine High Conviction Equity Fund
BPI PERA Money Market
BPI PERA Government Bond Fund
BPI PERA Corporate Income Fund
BPI PERA Equity Fund""".splitlines())

if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urlopen(Request(URL,headers={"User-Agent":"PocketPortfolio/1.0 fund monitor reader"}),timeout=45).read()
    snapshot=parse(raw)
    if DEST.exists() and snapshot["reportDate"]<json.loads(DEST.read_text())["reportDate"]:
        raise ValueError("Older report received")
    DEST.write_text(json.dumps(snapshot,indent=2,sort_keys=True)+"\n")
