#!/usr/bin/env bash
# Local build / preview for meetnishi.com — validate changes WITHOUT deploying to production.
#
# WHY THIS EXISTS: the default `ruby` on macOS is system Ruby 2.6, which is too old for Jekyll 4.4
# and cannot install the pinned bundler 4.0.3, so a bare `bundle`/`jekyll` fails with
# "Could not find 'bundler' (4.0.3)". Homebrew Ruby builds the site fine. This wrapper forces
# Homebrew Ruby onto PATH (never system Ruby) and installs gems into a gitignored vendor/ dir, so
# local builds match what GitHub Actions builds and deploys. Use this instead of a bare `jekyll`.
#
#   scripts/preview.sh build   # build _site + run the same built-site checks CI runs
#   scripts/preview.sh serve   # build + live-reload preview at http://localhost:4000
#
# CI uses Ruby 3.3 (see .github/workflows/deploy.yml); local uses whatever Homebrew provides. Both
# build this Gemfile.lock cleanly today. For an exact CI match, see docs/SITE_OPS.md (install a
# Ruby version manager + ruby 3.3). The point of this script is: never validate on prod again.
set -euo pipefail
cd "$(dirname "$0")/.."

RUBY_PREFIX="$(brew --prefix ruby 2>/dev/null || echo /opt/homebrew/opt/ruby)"
if [ ! -x "$RUBY_PREFIX/bin/ruby" ]; then
  echo "error: Homebrew Ruby not found at $RUBY_PREFIX/bin/ruby — run: brew install ruby" >&2
  exit 1
fi
export PATH="$RUBY_PREFIX/bin:$PATH"
echo "using $(ruby -v)"

gem list -i bundler -v 4.0.3 >/dev/null 2>&1 || gem install bundler:4.0.3
bundle config set --local path 'vendor/bundle' >/dev/null
bundle install --quiet

cmd="${1:-build}"
case "$cmd" in
  build)
    JEKYLL_ENV=production bundle exec jekyll build --strict_front_matter
    node scripts/check-built-site.mjs
    echo "built _site/ and checks passed. Inspect _site/ or run: scripts/preview.sh serve"
    ;;
  serve)
    JEKYLL_ENV=production bundle exec jekyll serve --strict_front_matter
    ;;
  *)
    echo "usage: scripts/preview.sh [build|serve]" >&2
    exit 2
    ;;
esac
