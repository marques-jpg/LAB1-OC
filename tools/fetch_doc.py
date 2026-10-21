#!/usr/bin/env python3
"""Download the shared Google Doc (response document) as plain text.

Reads the document URL from google-docs-link.txt and fetches its public
"mobilebasic" view, which is served from docs.google.com itself (the /export
endpoint redirects to googleusercontent.com, which cloud sessions may block).
The doc must be shared as "Anyone with the link can view".

Images are shown as [IMAGE]; table cells are separated by " | ".

Usage:
    python3 tools/fetch_doc.py                 # writes .cache/response_doc.txt
    python3 tools/fetch_doc.py -o -            # print to stdout
"""
import argparse
import html
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK_FILE = ROOT / "google-docs-link.txt"
DEFAULT_OUT = ROOT / ".cache" / "response_doc.txt"


def doc_id(url):
    m = re.search(r"/document/d/([A-Za-z0-9_-]+)", url)
    if not m:
        sys.exit(f"No Google Docs id found in: {url!r}")
    return m.group(1)


def to_text(page):
    body = re.sub(r"(?is)<(script|style).*?</\1>", "", page)
    body = re.sub(r"(?i)<br\s*/?>|</p>|</h\d>|</li>|</tr>", "\n", body)
    body = re.sub(r"(?i)</td>", " | ", body)
    body = re.sub(r"(?i)<img[^>]*>", "[IMAGE]", body)
    body = html.unescape(re.sub(r"<[^>]+>", "", body))
    return re.sub(r"\n\s*\n+", "\n\n", body).strip() + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-o", "--output", default=str(DEFAULT_OUT),
                   help="output file, or - for stdout")
    p.add_argument("--url", help="override the URL in google-docs-link.txt")
    args = p.parse_args()

    url = args.url or LINK_FILE.read_text().strip()
    view = f"https://docs.google.com/document/d/{doc_id(url)}/mobilebasic"
    req = urllib.request.Request(view, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            page = resp.read().decode("utf-8", errors="replace")
    except Exception as exc:  # network policy, sharing settings, etc.
        sys.exit(f"Could not fetch {view}: {exc}\n"
                 "Check that docs.google.com is allowed and the doc is link-shared.")
    if "accounts.google.com" in page[:5000] and "ServiceLogin" in page:
        sys.exit("Google asked for a login: share the doc as 'Anyone with the link'.")

    text = to_text(page)
    if args.output == "-":
        sys.stdout.write(text)
    else:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out} ({len(text)} chars)")


if __name__ == "__main__":
    main()
