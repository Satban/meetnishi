# Engineering task — asset fingerprinting + automated post-deploy verification

Status: **DEFERRED** (not started). Prerequisite: a reproducible build + a real staging environment
(see `docs/SITE_OPS.md` → Staging). We do not add this build complexity until we can validate it off
production.

## Why
GitHub Pages' Fastly layer occasionally serves a **0-byte 200** for a single file; Cloudflare then
caches that empty 200 for the asset's `max-age`. `main.css` loads on every page, so this renders the
whole site unstyled, and a no-change redeploy can reuse the poisoned URL. The Cloudflare response
rule in `docs/SITE_OPS.md` is partial prevention; this task is the durable fix.

## Goal
1. Each deploy serves critical assets at content-addressed URLs, so a poisoned cache entry is
   abandoned on the next deploy and returning visitors fetch a fresh URL.
2. A deploy whose public assets are empty/corrupt is detected automatically and surfaced to a
   monitored channel (not just a red workflow).

## Requirements (from the review; do not cut these)
### Fingerprinting (build step, after `jekyll build`, before upload)
- Fingerprint **CSS and JS and the image victims** (`styles/*.css`, `scripts/*.js`,
  `/blog/blog-engagement.js` loaded at `_layouts/post.html`, and `assets/nishi_wordmark.png` /
  `assets/nishi_logo.png`). The JS set must include blog-engagement.js; do not silently narrow it.
- Hash the **final built bytes** (after Jekyll and after any of our own rewrites), 8–10 hex, into
  `name.<hash>.ext`. **Keep the original files too** (non-breaking fallback + already-open tabs).
- Rewrite references across the built site in a **dependency-graph-aware** way, not a blanket string
  replace: HTML `<link>/<script>/<img>` (including **relative** refs like `assets/nishi_wordmark.png`
  at `index.html`, not only root-absolute `/assets/...`), CSS `@import`/`url(...)`, and JS
  `import`/dynamic `import()`.
- Emit `asset-manifest.json` (original → hashed) and upload it as a workflow artifact.
- **Recovery override:** a content hash does not change on a no-op redeploy, so provide an explicit
  `ASSET_CACHE_BUST` input that forces new hashes to abandon a poisoned *new* URL on demand.

### Post-deploy verification (new job, `needs: deploy`, keep the workflow concurrency group through it)
- Download **this run's** manifest + a release marker (deployment identity).
- Verify the **public HTML** of key pages (`/`, `/rewards/`, `/redeem/`, `/go/yogasix/`, plus the
  module-dependent sponsor/verify flows) contains the release marker and the expected asset
  references.
- Fetch the **actual asset URLs referenced by those pages** (including query strings and transitive
  deps), with GET, bounded timeouts and a defined retry window; **do not** use cache-busting params.
- Compare **decoded binary bytes** against the manifest's full digest (gzip/brotli is lossless, so a
  compressed `Content-Length` is not the decoded size); disable body-changing Cloudflare
  optimizations (e.g. image optimization) on verified asset paths.
- Record `status`, decoded length, expected/actual digest, `CF-Ray`, `CF-Cache-Status`, `Age`,
  `Content-Encoding` and cache headers; treat redirects explicitly (do not accept an unrelated final
  200). Sample multiple edge locations; a single runner proves limited coverage. Add a periodic
  (post-deploy) re-check to catch poisoning that happens after the deploy check.
- A failure must reach a **monitored notification destination** (a red workflow alone is not an
  alert).

## Non-goals / notes
- Fingerprinting abandons *existing* poisoned entries; it does not prevent the *new* URL's first
  response being poisoned (that's what verification + the Cloudflare response rule are for).
- Cached HTML still references old asset URLs until it expires; configure HTML freshness/revalidation
  and purge edge-cached HTML during recovery.
- Validate the fingerprint script against a built `_site` fixture and on staging before it ever runs
  against production.
