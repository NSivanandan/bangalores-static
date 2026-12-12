"""Pre-deploy verification for bangalores-static (Cloudflare Pages Free Tier & static integrity)."""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")

MAX_CF_FILES = 20000
MAX_CF_FILE_BYTES = 25 * 1024 * 1024  # 25 MiB
MAX_GH_FILE_BYTES = 100 * 1024 * 1024  # 100 MB


def main() -> int:
    total_files = 0
    total_bytes = 0
    over_cf = []
    over_gh = []
    php_files = []
    html_files = []

    for dp, _, fns in os.walk(PUB):
        for fn in fns:
            p = os.path.join(dp, fn)
            sz = os.path.getsize(p)
            total_files += 1
            total_bytes += sz
            rel = os.path.relpath(p, PUB).replace("\\", "/")
            if sz > MAX_CF_FILE_BYTES:
                over_cf.append((rel, sz))
            if sz > MAX_GH_FILE_BYTES:
                over_gh.append((rel, sz))
            if fn.lower().endswith(".php"):
                php_files.append(rel)
            if fn.lower().endswith(".html"):
                html_files.append((rel, p))

    print(f"Total files in public/: {total_files} (limit {MAX_CF_FILES})")
    print(f"Total size in public/: {total_bytes / (1024 * 1024):.2f} MB")
    print(f"HTML pages: {len(html_files)}")
    print(f"PHP files in public/: {len(php_files)}")

    required = ["index.html", "404.html", "robots.txt", "sitemap.xml", "_headers", "_redirects", "ads.txt", "llms.txt", "search-index.json"]
    missing_req = [r for r in required if not os.path.isfile(os.path.join(PUB, r))]

    broken_assets = []
    leftover_litespeed_type = []
    leftover_lazy_imgs = []
    wayback_leaks = []

    for rel, p in html_files:
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        if "web.archive.org" in txt or "archive.org/_static" in txt:
            wayback_leaks.append(rel)
        if 'type="litespeed/javascript"' in txt or "type='litespeed/javascript'" in txt:
            leftover_litespeed_type.append(rel)
        if "data:image/svg+xml;base64" in txt and "data-src=" in txt:
            leftover_lazy_imgs.append(rel)

        # Check local src/href to /wp-content/, /wp-includes/, /assets/
        for ref in re.findall(r'(?:src|href)=["\'](/(?:wp-content|wp-includes|assets)/[^"\'?#]+)', txt):
            disk = os.path.join(PUB, ref.lstrip("/").replace("/", os.sep))
            if not os.path.isfile(disk):
                broken_assets.append((rel, ref))

    print(f"Missing required root files: {missing_req}")
    print(f"Files >25 MiB (CF limit): {len(over_cf)}")
    print(f"Files >100 MB (GH limit): {len(over_gh)}")
    print(f"Wayback leaks: {len(wayback_leaks)}")
    print(f"Leftover litespeed/javascript tags: {len(leftover_litespeed_type)}")
    print(f"Leftover lazy SVG placeholders: {len(leftover_lazy_imgs)}")
    print(f"Broken local asset refs: {len(broken_assets)}")
    for b in broken_assets[:20]:
        print("  BROKEN:", b)

    ok = (
        total_files <= MAX_CF_FILES
        and not over_cf
        and not over_gh
        and not php_files
        and not missing_req
        and not wayback_leaks
        and not leftover_litespeed_type
        and not leftover_lazy_imgs
        and not broken_assets
    )
    print("VERIFY RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
