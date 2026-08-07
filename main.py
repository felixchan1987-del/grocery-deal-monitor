"""Weekly grocery specials monitor: fetch Coles + OzBargain(Woolworths), email digest."""
import argparse
import datetime
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from coles_fetcher import fetch_specials
from ozbargain_fetcher import fetch_woolworths_posts
from digest import build_summary_email_html, build_full_digest_html
from emailer import send_digest_email


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-discount", type=int, default=50)
    parser.add_argument("--dry-run", action="store_true", help="Build the digest but don't send email; write to digest_preview.html")
    args = parser.parse_args()

    print("Fetching Coles specials...")
    try:
        coles_deals = fetch_specials(min_discount_pct=args.min_discount)
        print(f"  {len(coles_deals)} Coles deals >= {args.min_discount}% off")
    except Exception as e:
        print(f"  Coles fetch failed, continuing without it: {e}")
        coles_deals = []

    print("Fetching OzBargain Woolworths posts...")
    try:
        ozb_posts = fetch_woolworths_posts()
        print(f"  {len(ozb_posts)} OzBargain posts")
    except Exception as e:
        print(f"  OzBargain fetch failed, continuing without it: {e}")
        ozb_posts = []

    summary_html = build_summary_email_html(coles_deals, ozb_posts)
    full_html = build_full_digest_html(coles_deals, ozb_posts)

    if args.dry_run:
        with open("digest_preview.html", "w", encoding="utf-8") as f:
            f.write(summary_html)
        with open("full_digest_preview.html", "w", encoding="utf-8") as f:
            f.write(full_html)
        print("Dry run: wrote digest_preview.html + full_digest_preview.html (no email sent)")
        return

    today = datetime.date.today().strftime("%Y-%m-%d")
    subject = f"每周超市特价汇总 - {today}"
    send_digest_email(subject, summary_html, attachment_html=full_html)
    print(f"Email sent: {subject}")


if __name__ == "__main__":
    main()
