#!/usr/bin/env python3
"""Generate a co-branded partner welcome page + a free, permanent QR code.

A yoga studio / gym partner gets a clean printable URL like
    meetnishi.com/go/<slug>
plus a STATIC QR (SVG) encoding that same URL. Scanning it lands the member on a
Nishi-styled, co-branded welcome page ("Welcome, <Studio> members") with a single
button into the redeem page pre-filled with their promo code. The QR is just an
image we own - no third-party "dynamic QR" service, nothing to pay for, nothing
anyone can deactivate. Because the destination is OUR URL, we can change what
/go/<slug> shows later (swap the code, restyle, retire it) WITHOUT reprinting the QR.

Usage:
    python3 scripts/partner-link.py <slug> <CODE> --name "Studio Name" [--duration "3 months"] [--logo /assets/partners/<slug>.svg]
    python3 scripts/partner-link.py yogasix YOGASIX --name "YogaSix" --duration "3 months"

Writes (relative to the repo root):
    go/<slug>/index.html     co-branded welcome page (via _layouts/partner-welcome.html)
    assets/qr/<slug>.svg     static QR of https://meetnishi.com/go/<slug>

Requires: pip install segno   (pure-Python, no system deps)

The welcome page is front-matter only; _layouts/partner-welcome.html renders it.
The "Claim" button target is a fixed /redeem?code=<CODE> built from the front
matter here, never from the URL, so it cannot become an open redirect.

Logos: if --logo is omitted, the page shows the studio NAME as a text wordmark.
A real logo asset at assets/partners/<slug>.(svg|png|webp) is picked up
automatically. Never scrape a partner's logo off the web - use the asset the
partner sends, with their OK to display it.
"""
import argparse
import os
import re
import sys

SITE = "https://meetnishi.com"
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")  # 2–40, no leading/trailing dash
CODE_RE = re.compile(r"^[A-Z0-9]{6,20}$")  # mirrors the admin custom-code rules

# Slugs that would collide with real site routes - refuse them.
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
    ap.add_argument("slug", help="lowercase url slug, e.g. yogasix")
    ap.add_argument("code", help="the promo code, e.g. YOGASIX")
    ap.add_argument("--name", default="", help="studio display name, e.g. 'YogaSix' (defaults to the slug)")
    ap.add_argument("--duration", default="", help="offer length shown as a badge, e.g. '3 months' (optional)")
    ap.add_argument("--logo", default="", help="site-absolute path to the partner logo, e.g. /assets/partners/<slug>.svg (optional)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing link")
    args = ap.parse_args()

    slug = args.slug.strip().lower()
    code = args.code.strip().upper()

    # These values are written into the page's YAML front matter. Strip control
    # chars (an embedded newline could escape a value and inject YAML such as a
    # conflicting `permalink:`), drop double-quotes and backslashes so the
    # double-quoted YAML scalars we emit can't be broken out of, and collapse
    # runs of whitespace. The studio name defaults to the slug when not given.
    def yaml_safe(s: str) -> str:
        s = re.sub(r"[\x00-\x1f\x7f]", " ", s)
        s = s.replace('"', "").replace("\\", "")
        return re.sub(r"\s+", " ", s).strip()

    studio = yaml_safe(args.name) or slug
    duration = yaml_safe(args.duration)
    logo = yaml_safe(args.logo)

    if not SLUG_RE.match(slug):
        die(f"slug {slug!r} must be 2–40 chars of a-z, 0-9, hyphen (no leading/trailing hyphen)")
    if slug in RESERVED:
        die(f"slug {slug!r} collides with a real site route - pick another")
    if not CODE_RE.match(code):
        die(f"code {code!r} must be 6–20 chars of A–Z, 0–9 (the admin stores codes uppercase)")
    if logo and not logo.startswith("/"):
        die(f"--logo {logo!r} must be a site-absolute path starting with '/', e.g. /assets/partners/{slug}.svg")

    try:
        import segno
    except ImportError:
        die("segno not installed - run: pip install segno")

    root = repo_root()
    page_dir = os.path.join(root, "go", slug)
    page_path = os.path.join(page_dir, "index.html")
    qr_dir = os.path.join(root, "assets", "qr")
    qr_path = os.path.join(qr_dir, f"{slug}.svg")

    if os.path.exists(page_path) and not args.force:
        die(f"{os.path.relpath(page_path, root)} already exists - pass --force to overwrite")

    url = f"{SITE}/go/{slug}"

    # Auto-pick a partner logo asset if one has been added and --logo wasn't given.
    if not logo:
        for ext in ("svg", "png", "webp"):
            if os.path.exists(os.path.join(root, "assets", "partners", f"{slug}.{ext}")):
                logo = f"/assets/partners/{slug}.{ext}"
                break

    fm = [
        "---",
        "layout: partner-welcome",
        f'studio: "{studio}"',
        f"code: {code}",
    ]
    if duration:
        fm.append(f'duration: "{duration}"')
    if logo:
        fm.append(f'logo: "{logo}"')
    fm += [
        f"# Partner welcome page - printed URL: {url}  ->  QR: assets/qr/{slug}.svg",
        "sitemap: false",
        "---",
        "",
    ]

    os.makedirs(page_dir, exist_ok=True)
    with open(page_path, "w") as f:
        f.write("\n".join(fm))

    os.makedirs(qr_dir, exist_ok=True)
    # Error-correction H (~30%): robust on textured walls and leaves room to drop a
    # logo in the centre later. scale/border tuned for print.
    qr = segno.make(url, error="h")
    qr.save(qr_path, kind="svg", scale=8, border=4, dark="#1F2E3D")

    rel_page = os.path.relpath(page_path, root)
    rel_qr = os.path.relpath(qr_path, root)
    print(f"✓ short-link : {url}")
    print(f"  welcome for: {studio}  ->  button: /redeem?code={code}")
    print(f"  logo       : {logo if logo else '(text wordmark - no asset yet)'}")
    print(f"✓ wrote      : {rel_page}")
    print(f"✓ wrote QR   : {rel_qr}   (encodes exactly: {url})")
    print("\nNext: commit both files; the link goes live on the next Pages deploy.")


if __name__ == "__main__":
    main()
