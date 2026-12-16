"""Verify every order link. 'direct' survives only if the page loads AND shows the SKU."""
import datetime
import re
import time
import urllib.error
import urllib.request

UA = "teardown3d/0.1 (generic research client)"


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=45) as r:
            return r.status, r.read(5 * 2 ** 20).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def check(o, get, stamp):
    """Return the order entry (maybe demoted to 'search'), or None when the link is dead."""
    if o["type"] != "direct":
        return o
    o = {k: v for k, v in o.items() if k != "verified"}
    try:
        status, body = get(o["url"])
    except OSError:
        status, body = 0, ""
    if status in (404, 410):
        return None
    found = re.search(rf"(?<![A-Za-z0-9]){re.escape(str(o['sku']))}(?![A-Za-z0-9])", body) is not None
    if status == 200 and found:
        text = re.sub(r"(?is)<(script|style|nav|header|footer|a)\b.*?</\1>", " ", body)
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).lower()
        if o.get("fit", "\0").lower() not in text:
            return None                       # right number, wrong product: worse than no link
        low = body.lower()
        out = "schema.org/outofstock" in low.replace("\\/", "/") or "currently out of stock" in text
        stock = False if out else True if "schema.org/instock" in low.replace("\\/", "/") else None
        return {**o, "verified": {"status": 200, "sku_found": True, "fit_found": True, "in_stock": stock, "checked_at": stamp}}
    return {**o, "type": "search", "note": ((o.get("note") or "") + f" (unverified: HTTP {status or 'error'}, SKU {'' if found else 'not '}seen)").strip()}


def verify_bom(bom):
    stamp, cache = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), {}

    def get(u):
        if u not in cache:
            time.sleep(1)
            cache[u] = fetch(u)
        return cache[u]
    for p in [{"id": "product", "o": bom["product"]}, *bom["parts"]]:
        p = p.get("o", p)
        if "order" not in p:
            continue
        kept = []
        for o in p["order"]:
            r = check(o, get, stamp)
            print(f"  {p.get('id', 'product')} {o['vendor']} {o.get('sku')}: {r['type'] if r else 'DEAD, dropped'}")
            if r:
                kept.append(r)
        p["order"] = kept
