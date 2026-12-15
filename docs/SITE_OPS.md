# meetnishi.com — build, deploy, rollback, cache

Operational runbook for the static site (Jekyll → GitHub Actions → GitHub Pages → Cloudflare).

## Build & preview locally (do this before every deploy)

Never validate a change by deploying to production. Build and look at it locally first.

```bash
scripts/preview.sh build    # build _site/ + run the same checks CI runs
scripts/preview.sh serve    # live preview at http://localhost:4000
```

**Why a wrapper:** the default `ruby` on macOS is **system Ruby 2.6**, too old for Jekyll 4.4 and
unable to install the pinned bundler `4.0.3` (`bundle`/`jekyll` fail with
"Could not find 'bundler' (4.0.3)"). Homebrew Ruby builds fine. `scripts/preview.sh` forces Homebrew
Ruby onto PATH and installs gems into a gitignored `vendor/`, so a local build matches CI.

**Reproducibility (today vs. ideal):** CI pins **Ruby 3.3** (`.github/workflows/deploy.yml`); local
uses whatever Homebrew provides (currently 4.0.1). Both build this `Gemfile.lock` cleanly. For an
exact match, install a Ruby version manager and Ruby 3.3, then add a `.ruby-version` (3.3) that both
local and `ruby/setup-ruby` honor:
```bash
brew install rbenv && rbenv install 3.3.6 && rbenv local 3.3.6   # writes .ruby-version
gem install bundler:4.0.3 && bundle install
```
This is a nice-to-have, not required for correctness; the wrapper is enough to stop prod-validation.

## Deploy

Push to `main` → the **Build and deploy site** workflow builds with Jekyll and publishes to Pages.
There is no separate deploy step to run. The PR CI (`build` job) runs the same build + checks, so a
bad build goes red before merge.

## Rollback (establish BEFORE each deploy)

Pages serves the latest successful deploy; there is no one-click revert, so set a marker first.

1. **Before deploying**, tag the currently-live good commit:
   ```bash
   git tag -f pages-last-good origin/main && git push -f origin pages-last-good
   ```
2. **If the new deploy is bad** (see verification below), roll back one of two ways:
   - **Revert the commit** (preferred, auditable): `git revert <bad-sha> && git push` → redeploys the
     previous content automatically.
   - **Redeploy the known-good tag** (faster, for a broken build): `gh workflow run deploy.yml --ref pages-last-good`.
3. Rolling back the HTML does **not** clear Cloudflare or browser caches of a poisoned asset — also do
   the Cloudflare purge below.

## Verify a deploy (fresh AND cached — do both)

A corrupt CDN cache can make a page load blank even when the origin is fine, so check two ways:

```bash
# Fresh (what a brand-new visitor sees): full bytes, not a 0-byte body.
for u in / /rewards/ /go/yogasix/ /redeem/; do
  curl -sL "https://meetnishi.com$u" -o /tmp/p -w "$u  %{http_code}  %{size_download}b  "; tail -c 20 /tmp/p | grep -o '</html>' || echo "NO </html>"; done
# Critical shared assets must be non-zero:
for a in /styles/main.css /scripts/main.js /assets/nishi_wordmark.png; do curl -s -o /dev/null -w "$a %{size_download}b\n" "https://meetnishi.com$a"; done
```
- **Fresh session:** open the page in a private/incognito window (no prior cache). It must render
  styled.
- **Previously-cached session:** open in a normal window that visited the site before. If it is still
  broken after the Cloudflare purge, the fix for already-poisoned browsers is a hard refresh (the
  durable fix is asset fingerprinting — see `docs/eng-task-asset-fingerprinting.md`).

## Cloudflare cache hardening

Background: GitHub Pages' Fastly layer occasionally serves a **0-byte 200** for a single file;
Cloudflare then caches that empty 200 for the asset's `max-age` (CSS/images were 4h). Because
`main.css` loads on every page, that renders the whole site unstyled. Two mitigations:

### 1. Response rule: never cache an empty 200 (dashboard → Caching → Cache Rules → Response)
Match (use separate predicates — a `starts_with(path, "a" or "b")` expression is invalid):
```
http.response.code eq 200
and http.response.headers["content-length"][0] eq "0"
and (
  starts_with(http.request.uri.path, "/styles/")
  or starts_with(http.request.uri.path, "/scripts/")
  or starts_with(http.request.uri.path, "/assets/")
)
```
Action: **Modify cache-control directives → set `no-store`**, applied to **both edge and browser**
(do NOT limit to "Cloudflare only"). Caveat: this catches only an *explicit* `Content-Length: 0`; a
missing length or a compressed empty body can evade it, and it cannot repair already-cached
responses or a poisoned upstream. It is partial prevention, not a guarantee.

### 2. Lower Browser Cache TTL for critical mutable assets
For `/styles/*` and `/scripts/*`, set a short Browser Cache TTL (e.g. 5 min) so any future poisoning
self-heals quickly instead of persisting for hours. Note: Browser TTL does not shorten Cloudflare's
edge TTL or Fastly's lifetime — set those separately if needed.

### 3. Targeted purge (immediate recovery after a poisoning)
Dashboard → Caching → Configuration → **Purge by URL**:
```
https://meetnishi.com/styles/main.css
https://meetnishi.com/assets/nishi_wordmark.png
```
(or Purge Everything — safe for a static site). A purge clears Cloudflare edges only; it does **not**
clear visitors' browser caches, which expire on their own `max-age` or on a hard refresh.

## Staging (proposed next step)

Local preview (`scripts/preview.sh serve`) covers most validation. For a shareable pre-prod URL,
connect this repo to **Cloudflare Pages** or **Netlify** for per-PR preview deployments, so a change
can be seen on a real URL before it reaches `meetnishi.com`. Tracked in
`docs/eng-task-asset-fingerprinting.md` alongside the automated post-deploy verification.
