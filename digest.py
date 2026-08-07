"""Build the HTML email digest from Coles specials + OzBargain Woolworths posts."""
import datetime
import html

from consolidate import merge_variants, group_by_category

STYLE = """
body { font-family: -apple-system, Segoe UI, Arial, sans-serif; color: #1a1a1a; max-width: 720px; margin: 0 auto; }
h1 { font-size: 20px; }
h2 { font-size: 16px; margin-top: 28px; border-bottom: 2px solid #e5e5e5; padding-bottom: 4px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
td, th { padding: 5px 6px; text-align: left; border-bottom: 1px solid #eee; }
th { color: #666; font-weight: 600; }
.discount { color: #c0392b; font-weight: 700; }
.was { color: #999; text-decoration: line-through; font-size: 12px; }
.now { color: #1a1a1a; font-weight: 600; }
.variant { color: #888; font-size: 12px; }
a { color: #0066cc; text-decoration: none; }
.meta { color: #777; font-size: 12px; }
.ozb-item { margin: 8px 0; padding-bottom: 8px; border-bottom: 1px solid #eee; }
"""


def _price_str(lo, hi):
    if lo == hi:
        return f"${lo:.2f}"
    return f"${lo:.2f}–${hi:.2f}"


def _rows_table(rows):
    out = []
    for r in rows:
        name = html.escape(f"{r['brand']} {r['display_name']}")
        variant = f"<div class='variant'>口味/款式: {html.escape(r['variant_note'])}</div>" if r["variant_note"] else ""
        size = html.escape(r["size"] or "")
        link = html.escape(r.get("product_url") or "#")
        now_lo, now_hi = r["now_range"]
        was_lo, was_hi = r["was_range"]
        out.append(
            f"<tr>"
            f"<td><a href='{link}'>{name}</a><div class='meta'>{size}</div>{variant}</td>"
            f"<td class='discount'>{r['discount_pct']}%</td>"
            f"<td><span class='now'>{_price_str(now_lo, now_hi)}</span><br>"
            f"<span class='was'>{_price_str(was_lo, was_hi)}</span></td>"
            f"</tr>"
        )
    return (
        "<table><tr><th>Product</th><th>Off</th><th>Price</th></tr>"
        + "".join(out)
        + "</table>"
    )


def _ozbargain_section(ozbargain_posts):
    parts = ["<h1>Woolworths 相关（来自 OzBargain 社区）</h1>"]
    if not ozbargain_posts:
        parts.append("<p class='meta'>本周没有匹配的帖子。</p>")
    for p in ozbargain_posts:
        title = html.escape(p["title"] or "")
        link = html.escape(p["link"] or "#")
        published = html.escape(p.get("published") or "")
        parts.append(
            f"<div class='ozb-item'><a href='{link}'>{title}</a>"
            f"<div class='meta'>{published}</div></div>"
        )
    return "".join(parts)


def build_full_digest_html(coles_deals, ozbargain_posts):
    """Full digest: every merged product, grouped by category. Sent as an
    attachment since it can exceed Gmail's ~102KB inline-body clip limit."""
    today = datetime.date.today().strftime("%Y-%m-%d")
    merged = merge_variants(coles_deals)
    by_category = group_by_category(merged)

    parts = [f"<html><head><meta charset='utf-8'><style>{STYLE}</style></head><body>"]
    parts.append(f"<h1>每周超市特价完整清单 — {today}</h1>")
    parts.append(
        f"<p class='meta'>Coles 半价及以上商品合并同类口味后共 {len(merged)} 项（原始 {len(coles_deals)} 个），"
        f"OzBargain 收录 Woolworths 相关帖子 {len(ozbargain_posts)} 条。</p>"
    )

    parts.append("<h1>Coles 特价（按类别）</h1>")
    for category, rows in by_category:
        parts.append(f"<h2>{html.escape(category)} ({len(rows)} 项)</h2>")
        parts.append(_rows_table(rows))

    parts.append(_ozbargain_section(ozbargain_posts))
    parts.append("</body></html>")
    return "".join(parts)


def build_summary_email_html(coles_deals, ozbargain_posts, top_n_per_category=5):
    """Short digest for the email body: each category's top N merged items by discount."""
    today = datetime.date.today().strftime("%Y-%m-%d")
    merged = merge_variants(coles_deals)
    by_category = group_by_category(merged)

    parts = [f"<html><head><meta charset='utf-8'><style>{STYLE}</style></head><body>"]
    parts.append(f"<h1>每周超市特价汇总 — {today}</h1>")
    parts.append(
        f"<p class='meta'>Coles 半价及以上商品合并同类口味后共 {len(merged)} 项（原始 {len(coles_deals)} 个），"
        f"OzBargain 收录 Woolworths 相关帖子 {len(ozbargain_posts)} 条。"
        f"完整清单见附件 <b>full_digest.html</b>。</p>"
    )

    parts.append("<h1>Coles 特价精选（每类别 Top {}）</h1>".format(top_n_per_category))
    for category, rows in by_category:
        shown = rows[:top_n_per_category]
        parts.append(f"<h2>{html.escape(category)} — 共 {len(rows)} 项，以下为前 {len(shown)} 项</h2>")
        parts.append(_rows_table(shown))

    parts.append(_ozbargain_section(ozbargain_posts))
    parts.append("</body></html>")
    return "".join(parts)
