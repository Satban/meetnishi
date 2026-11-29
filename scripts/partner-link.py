#!/usr/bin/env python3
"""Generate a partner flyer short-link + a free, permanent QR code.

A yoga studio / gym partner gets a clean printable URL like
    meetnishi.com/go/<slug>
that forwards to the Nishi redeem page pre-filled with their promo code, plus a
STATIC QR (SVG) encoding that same URL. The QR is just an image we own — no
third-party "dynamic QR" service, nothing to pay for, nothing anyone can
deactivate. Because the destination is OUR URL, we can change what /go/<slug>
points at later (swap the code, retire it) WITHOUT reprinting the QR.

Usage:
    python3 scripts/partner-link.py <slug> <CODE> [--name "Studio Name"]
    python3 scripts/partner-link.py flowyoga NISHIYOGA6 --name "Flow Yoga"

Writes (relative to the repo root):
    go/<slug>/index.html     redirect → /redeem?code=<CODE> (via _layouts/redirect.html)
    assets/qr/<slug>.svg     static QR of https://meetnishi.com/go/<slug>

Requires: pip install segno   (pure-Python, no system deps)

The redirect page is front-matter only; the proven _layouts/redirect.html does the
forwarding (site-internal target, preserves the query string, noindex).
"""
import argparse
import os
import re
import sys

SITE = "https://meetnishi.com"
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")  # 2–40, no leading/trailing dash
CODE_RE = re.compile(r"^[A-Z0-9]{6,20}$")  # mirrors the admin custom-code rules

# Slugs that would collide with real site routes — refuse them.
RESERVED = {
    "redeem", "admin", "orgs", "creators", "visit-prep", "nexus", "blog",
    "assets", "scripts", "styles", "images", "videos", "r", "go", "account",
    "pricing", "how-it-works", "story", "rc-return",
}


def die(msg: str) -> "NoReturn":  # type: ignore[name-defined]
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def repo_root() -> str:
    # scripts/ lives at the repo root
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a partner flyer short-link + QR.")
    ap.add_argument("slug", help="lowercase url slug, e.g. flowyoga")
    ap.add_argument("code", help="the promo code, e.g. NISHIYOGA6")
    ap.add_argument("--name", default="", help="studio name (comment only)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing link")
    args = ap.parse_args()

    slug = args.slug.strip().lower()
    code = args.code.strip().upper()
    # Collapse any line breaks / control chars in --name: it is written into a
    # front-matter comment, and an embedded newline could escape the comment and
    # inject YAML (e.g. a conflicting `permalink:`) into the generated page.
    name = re.sub(r"[\x00-\x1f\x7f]", " ", args.name).strip()

    if not SLUG_RE.match(slug):
        die(f"slug {slug!r} must be 2–40 chars of a-z, 0-9, hyphen (no leading/trailing hyphen)")
    if slug in RESERVED:
        die(f"slug {slug!r} collides with a real site route — pick another")
    if not CODE_RE.match(code):
        die(f"code {code!r} must be 6–20 chars of A–Z, 0–9 (the admin stores codes uppercase)")

    try:
        import segno
    except ImportError:
        die("segno not installed — run: pip install segno")

    root = repo_root()
    page_dir = os.path.join(root, "go", slug)
    page_path = os.path.join(page_dir, "index.html")
    qr_dir = os.path.join(root, "assets", "qr")
    qr_path = os.path.join(qr_dir, f"{slug}.svg")

    if os.path.exists(page_path) and not args.force:
        die(f"{os.path.relpath(page_path, root)} already exists — pass --force to overwrite")

    url = f"{SITE}/go/{slug}"
    name_comment = f"  # {name}" if name else ""

    os.makedirs(page_dir, exist_ok=True)
    with open(page_path, "w") as f:
        f.write(
            "---\n"
            "layout: redirect\n"
            f"redirect_to: /redeem?code={code}\n"
            f"# Partner flyer link{name_comment}\n"
            f"# Printed URL: {url}  →  QR: assets/qr/{slug}.svg\n"
            "sitemap: false\n"
            "---\n"
        )

    os.makedirs(qr_dir, exist_ok=True)
    # Error-correction H (~30%): robust on textured walls and leaves room to drop a
    # logo in the centre later. scale/border tuned for print.
    qr = segno.make(url, error="h")
    qr.save(qr_path, kind="svg", scale=8, border=4, dark="#1F2E3D")

    rel_page = os.path.relpath(page_path, root)
    rel_qr = os.path.relpath(qr_path, root)
    print(f"✓ short-link : {url}")
    print(f"  forwards to: /redeem?code={code}")
    print(f"✓ wrote      : {rel_page}")
    print(f"✓ wrote QR   : {rel_qr}   (encodes exactly: {url})")
    print("\nNext: commit both files; the link goes live on the next Pages deploy.")


if __name__ == "__main__":
    main()
