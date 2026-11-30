// Guards the co-branded partner welcome page (/go/<slug>) and the layout it uses.
// Run by CI via `node --test scripts/*.test.mjs`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (p) => readFileSync(new URL("../" + p, import.meta.url), "utf8");

test("partner-welcome layout: Claim button target comes from front matter, never the URL", () => {
  const layout = read("_layouts/partner-welcome.html");

  // The button links to a fixed site path built from this page's own front
  // matter (page.code), so it cannot be turned into an open redirect.
  assert.match(
    layout,
    /href="\/redeem\?code=\{\{\s*page\.code\s*\}\}"/,
    "Claim button must link to /redeem?code={{ page.code }}",
  );

  // Nothing on this page may read its destination from the URL.
  assert.doesNotMatch(
    layout,
    /URLSearchParams|searchParams|location\.search|location\.href\s*=|document\.referrer|window\.location\s*=/,
    "welcome page target never comes from the URL",
  );
});

test("partner-welcome layout: co-brands on the Nishi default layout with a logo-or-wordmark slot", () => {
  const layout = read("_layouts/partner-welcome.html");

  assert.match(layout, /^layout:\s*default$/m, "must ride the shared default layout (nav + footer)");

  // Logo asset when present, studio name as a text wordmark when not.
  assert.match(layout, /\{%\s*if\s+page\.logo\s*%\}/, "renders the partner logo when page.logo is set");
  assert.match(layout, /\{%\s*else\s*%\}/, "falls back to a text wordmark when no logo asset");
  assert.match(layout, /pw-partner-wordmark[\s\S]*page\.studio/, "wordmark fallback shows the studio name");
  assert.match(layout, /Welcome,\s*\{\{\s*page\.studio\s*\|\s*escape\s*\}\}\s*members/, "welcomes the studio's members");

  // Studio name is escaped wherever it is printed (defense against odd names).
  assert.doesNotMatch(
    layout,
    /\{\{\s*page\.studio\s*\}\}/,
    "page.studio must always be printed with | escape",
  );
});

test("go/yogasix: generated welcome page has the expected front matter", () => {
  const fm = read("go/yogasix/index.html");
  assert.match(fm, /^layout:\s*partner-welcome$/m, "uses the partner-welcome layout");
  assert.match(fm, /^studio:\s*"YogaSix"$/m, "studio is YogaSix");
  assert.match(fm, /^code:\s*YOGASIX$/m, "code is YOGASIX");
  assert.match(fm, /^sitemap:\s*false$/m, "stays out of the sitemap");
  // No stray redirect front matter left over from the old forwarder.
  assert.doesNotMatch(fm, /redirect_to|layout:\s*redirect/, "no leftover redirect front matter");
});
