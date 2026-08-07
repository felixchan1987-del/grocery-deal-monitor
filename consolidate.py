"""Group Coles specials by category and merge same-product flavor/scent variants
into a single line (e.g. 4 wipe scents -> 1 row noting the flavours)."""
import re
import collections

_WORD_RE = re.compile(r"[A-Za-z0-9']+")
_STOPWORDS = {"the", "a", "an", "with", "and"}
# minimum fraction of the shorter name's words that must be shared to treat
# two products as flavour/size variants of the same base product, rather
# than genuinely different products that happen to share one generic word
MIN_OVERLAP_RATIO = 0.5


def _tokens(name):
    return _WORD_RE.findall(name or "")


def _words(name):
    return {t.lower() for t in _tokens(name)}


def _variant_label(name, common_words):
    extra = [t for t in _tokens(name) if t.lower() not in common_words]
    return " ".join(extra).strip() or "原味"


def merge_variants(items):
    """items: list of dicts from coles_fetcher (must include category, brand, size, name).
    Returns a list of merged product rows, one per distinct base product."""
    groups = collections.defaultdict(list)
    for it in items:
        key = (it["category"], it["brand"], it["size"])
        groups[key].append(it)

    merged = []
    for (category, brand, size), group in groups.items():
        if len(group) == 1:
            it = group[0]
            merged.append({
                "category": category,
                "brand": brand,
                "size": size,
                "display_name": it["name"],
                "variant_note": None,
                "discount_pct": it["discount_pct"],
                "now_range": (it["now"], it["now"]),
                "was_range": (it["was"], it["was"]),
                "product_url": it["product_url"],
                "count": 1,
            })
            continue

        common_words = set.intersection(*[_words(it["name"]) for it in group])
        # drop generic filler words that shouldn't count as a "shared product"
        common_words -= _STOPWORDS

        shortest_word_count = min(len(_tokens(it["name"])) for it in group)
        overlap_ratio = len(common_words) / shortest_word_count if shortest_word_count else 0

        if not common_words or overlap_ratio < MIN_OVERLAP_RATIO:
            # names don't actually share a base product; keep separate
            for it in group:
                merged.append({
                    "category": category,
                    "brand": brand,
                    "size": size,
                    "display_name": it["name"],
                    "variant_note": None,
                    "discount_pct": it["discount_pct"],
                    "now_range": (it["now"], it["now"]),
                    "was_range": (it["was"], it["was"]),
                    "product_url": it["product_url"],
                    "count": 1,
                })
            continue

        # base display name: words from the shortest item's name that are in common_words, in order
        shortest = min(group, key=lambda it: len(it["name"] or ""))
        base_tokens = [t for t in _WORD_RE.findall(shortest["name"] or "") if t.lower() in common_words]
        base_name = " ".join(base_tokens) if base_tokens else shortest["name"]

        variant_labels = sorted({_variant_label(it["name"], common_words) for it in group})
        nows = [it["now"] for it in group]
        wases = [it["was"] for it in group]

        merged.append({
            "category": category,
            "brand": brand,
            "size": size,
            "display_name": base_name,
            "variant_note": "、".join(variant_labels),
            "discount_pct": max(it["discount_pct"] for it in group),
            "now_range": (min(nows), max(nows)),
            "was_range": (min(wases), max(wases)),
            "product_url": group[0]["product_url"],
            "count": len(group),
        })

    merged.sort(key=lambda r: r["discount_pct"], reverse=True)
    return merged


def group_by_category(merged_rows):
    """Return an OrderedDict-like list of (category, rows) sorted by category's best discount."""
    by_cat = collections.defaultdict(list)
    for row in merged_rows:
        by_cat[row["category"]].append(row)
    for rows in by_cat.values():
        rows.sort(key=lambda r: r["discount_pct"], reverse=True)
    ordered = sorted(by_cat.items(), key=lambda kv: kv[1][0]["discount_pct"], reverse=True)
    return ordered
