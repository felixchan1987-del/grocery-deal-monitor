"""Fetch current specials from Coles' unofficial Next.js data API."""
import re
import time
import urllib.parse
import requests

BASE = "https://www.coles.com.au"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-AU,en;q=0.9",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}
PAGE_SIZE = 48
MAX_PAGES = 40  # safety cap (~1900 items)


def _get_build_id(session, retries=5):
    last_error = None
    for attempt in range(retries):
        if attempt > 0:
            # Bot-protection interstitials seem tied to the session/cookies —
            # start clean rather than retrying with the flagged session.
            session.cookies.clear()
        resp = session.get(f"{BASE}/on-special", headers=HEADERS, timeout=20)
        resp.raise_for_status()
        match = re.search(r'"buildId":"([^"]+)"', resp.text)
        if match:
            return match.group(1)
        last_error = "buildId not found (likely bot-protection interstitial page)"
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Could not fetch Coles specials page after {retries} attempts: {last_error}")


def _image_url(item):
    uris = item.get("imageUris") or []
    if not uris:
        return None
    uri = uris[0].get("uri", "")
    return f"https://cdn.productimages.coles.com.au/productimages{uri}"


CATEGORY_ZH = {
    "Chips, Chocolates & Snacks": "零食/薯片/巧克力",
    "Pantry": "干货杂粮",
    "Health & Beauty": "个人护理美妆",
    "Cleaning & Laundry": "清洁洗护",
    "Drinks": "饮料",
    "Fruit & Vegetables": "蔬菜水果",
    "Dairy, Eggs & Fridge": "蛋奶及冷藏",
    "Meat & Seafood": "肉类海鲜",
    "Bakery": "烘焙面包",
    "Frozen": "冷冻食品",
    "Baby": "婴儿用品",
    "Lunchbox": "午餐盒/儿童便当",
    "Home & Garden": "家居园艺",
    "Liquor": "酒类",
    "Pet": "宠物用品",
}


def _category(item):
    online_heirs = item.get("onlineHeirs") or [{}]
    raw = online_heirs[0].get("subCategory") or online_heirs[0].get("category")
    if not raw:
        return "其他"
    return CATEGORY_ZH.get(raw, raw)


def _product_url(item):
    # Coles' specials JSON doesn't include a direct product-page slug, so
    # link to a site search for the product name/brand as a reliable fallback.
    query = " ".join(filter(None, [item.get("brand"), item.get("name")]))
    if not query:
        return f"{BASE}/on-special"
    return f"{BASE}/search/products?q={urllib.parse.quote(query)}"


def fetch_specials(min_discount_pct=50, max_items=None):
    """Return a list of dicts for Coles items on special with discount >= min_discount_pct."""
    session = requests.Session()
    build_id = _get_build_id(session)

    results = []
    seen_ids = set()
    page = 1
    total_results = None

    while page <= MAX_PAGES:
        url = f"{BASE}/_next/data/{build_id}/en/on-special.json"
        params = {"page": page}
        resp = session.get(url, headers=HEADERS, params=params, timeout=20)
        if resp.status_code != 200:
            break
        data = resp.json()
        search = data.get("pageProps", {}).get("searchResults", {})
        if total_results is None:
            total_results = search.get("noOfResults", 0)
        items = search.get("results", [])
        if not items:
            break

        for item in items:
            item_id = item.get("id")
            if item_id in seen_ids:
                continue
            seen_ids.add(item_id)

            if not item.get("name") or not item.get("brand"):
                continue  # skip ad/placeholder slots with no real product data

            pricing = item.get("pricing") or {}
            if pricing.get("promotionType") != "SPECIAL":
                continue

            now = pricing.get("now")
            was = pricing.get("was")
            if not now or not was or was <= 0:
                continue

            discount_pct = round((1 - now / was) * 100)
            if discount_pct < min_discount_pct:
                continue

            results.append({
                "name": item.get("name"),
                "brand": item.get("brand"),
                "size": item.get("size"),
                "category": _category(item),
                "now": now,
                "was": was,
                "discount_pct": discount_pct,
                "unit_price": pricing.get("comparable"),
                "image_url": _image_url(item),
                "product_url": _product_url(item),
            })

        page += 1
        if len(seen_ids) >= (total_results or 0):
            break
        if max_items and len(results) >= max_items:
            break
        time.sleep(0.3)  # be polite

    results.sort(key=lambda x: x["discount_pct"], reverse=True)
    return results


if __name__ == "__main__":
    deals = fetch_specials(min_discount_pct=50)
    print(f"Found {len(deals)} Coles deals at 50%+ off")
    for d in deals[:10]:
        print(f"  {d['discount_pct']}% off  {d['name']} ({d['size']})  ${d['now']} was ${d['was']}")
