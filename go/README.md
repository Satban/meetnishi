# Partner flyer short-links (`/go/<slug>`)

Clean, printable links for offline partners (yoga studios, gyms) to put on flyers:

```
meetnishi.com/go/<slug>   →   /redeem?code=<CODE>
```

Scanning the QR or typing the URL lands the member on the normal redeem page with
the partner's promo code pre-filled. They sign in with Apple/Google (same account
they'll use in the app) and Premium is granted to that account.

## Why this instead of a paid "dynamic QR" service

The QR is a **static** image we generate and own — it encodes our own URL
(`meetnishi.com/go/<slug>`). Nobody can deactivate it and there's nothing to pay
for. We still get the one real benefit of "dynamic" QRs — an **editable
destination** — because `/go/<slug>` is our page: we can repoint it (swap the code,
retire it) by editing `go/<slug>/index.html`, with **no reprint**. Per-partner scan
interest is visible in our own analytics (the redeem page / PostHog), not a vendor's.

## How a link works

`go/<slug>/index.html` is front-matter only; the proven `_layouts/redirect.html`
forwards it (site-internal target, preserves the `?code=` query, `noindex`):

```yaml
---
layout: redirect
redirect_to: /redeem?code=NISHIYOGA6
sitemap: false
---
```

## Generating a new partner link + QR

```bash
pip install segno            # one-time (pure-Python, no system deps)
python3 scripts/partner-link.py <slug> <CODE> --name "Studio Name"
# e.g.
python3 scripts/partner-link.py flowyoga NISHIYOGA6 --name "Flow Yoga"
```

Writes:
- `go/<slug>/index.html` — the redirect (commit it; live on the next Pages deploy)
- `assets/qr/<slug>.svg` — the static QR of `meetnishi.com/go/<slug>` (vector, scales
  to any poster size; error-correction H so a logo can sit in the centre later)

Guardrails: slug is `a-z0-9-` (2–40, no reserved route like `redeem`/`orgs`); code is
`A-Z0-9` 6–20 (matches the admin's stored format). Re-running needs `--force`.

## Checklist before printing a flyer

1. The `<CODE>` exists in `/admin` and has enough **Max Uses** for the studio's
   audience (set it high or Unlimited — the default is single-use).
2. Commit `go/<slug>/` + `assets/qr/<slug>.svg`; confirm `meetnishi.com/go/<slug>`
   forwards to the redeem page after the deploy.
3. Flyer copy: the value ("3 months of Nishi Premium, free"), the QR, and the printed
   URL `meetnishi.com/go/<slug>`. Tell members to **use the same Apple/Google sign-in
   in the app** so Premium lands on the account they actually use.
