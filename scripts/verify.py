"""Pre-deploy verification for bangalores-static (Cloudflare Pages Free Tier & static integrity)."""

import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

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
    served_paths = set()

    for dp, _, fns in os.walk(PUB):
        for fn in fns:
            p = os.path.join(dp, fn)
            sz = os.path.getsize(p)
            total_files += 1
            total_bytes += sz
            rel = os.path.relpath(p, PUB).replace("\\", "/")
            if rel == "index.html":
                served_paths.add("/")
            elif rel.endswith("/index.html"):
                served_paths.add("/" + rel[:-len("index.html")])
            else:
                served_paths.add("/" + rel)

            if sz > MAX_CF_FILE_BYTES:
                over_cf.append((rel, sz))
            if sz > MAX_GH_FILE_BYTES:
                over_gh.append((rel, sz))
            if fn.lower().endswith(".php"):
                php_files.append(rel)
            if fn.lower().endswith(".html"):
                html_files.append((rel, p))

    redir_exact = set()
    redir_prefixes = []
    with open(os.path.join(PUB, "_redirects"), "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                src = line.split()[0]
                if src.endswith("*"):
                    redir_prefixes.append(src[:-1])
                else:
                    redir_exact.add(src)

    def is_valid_route(href: str) -> bool:
        path = href.split("#")[0].split("?")[0]
        if not path or path == "/":
            return True
        if path in served_paths or (path.rstrip("/") + "/") in served_paths or path in redir_exact:
            return True
        return any(path.startswith(pref) for pref in redir_prefixes)

    required = ["index.html", "404.html", "robots.txt", "sitemap.xml", "_headers", "_redirects", "ads.txt", "llms.txt", "search-index.json"]
    missing_req = [r for r in required if not os.path.isfile(os.path.join(PUB, r))]

    broken_assets = []
    broken_links = []
    bad_patterns = []
    invalid_jsonld = []

    for rel, p in html_files:
        txt = open(p, "r", encoding="utf-8", errors="ignore").read()
        for pat_name, needle in [
            ("wayback_leak", "web.archive.org"),
            ("litespeed_js_type", "litespeed/javascript"),
            ("litespeed_event", "DOMContentLiteSpeedLoaded"),
            ("http_bangalores", "http://bangalores.in"),
            ("placeholder_domain", "yourwebsite.com"),
            ("wp_login", "wp-login.php"),
            ("wp_email_sub", "wordpress.com/email-subscriptions"),
            ("base_tag", "<base "),
        ]:
            if needle.lower() in txt.lower():
                bad_patterns.append((rel, pat_name))

        if rel != "404.html" and 'rel="canonical"' not in txt and "rel='canonical'" not in txt:
            bad_patterns.append((rel, "missing_canonical"))

        if len(re.findall(r"<title>", txt, re.I)) > 1:
            bad_patterns.append((rel, "multiple_titles"))
        if "data:image/svg+xml;base64" in txt and "data-src=" in txt:
            bad_patterns.append((rel, "lazy_svg_placeholder"))

        for ld_m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', txt, re.S | re.I):
            try:
                json.loads(ld_m.group(1).strip())
            except Exception as e:
                invalid_jsonld.append((rel, str(e)))

        for ref in re.findall(r'(?:src|href)=["\'](/(?:wp-content|wp-includes|assets)/[^"\'?#]+)', txt):
            disk = os.path.join(PUB, ref.lstrip("/").replace("/", os.sep))
            if not os.path.isfile(disk):
                broken_assets.append((rel, ref))

        for href in re.findall(r'<a\b[^>]*\bhref=["\']([^"\']+)["\']', txt, re.I):
            if href.startswith(("#", "mailto:", "tel:", "javascript:", "http://", "https://", "//")):
                continue
            if not href.startswith("/") or "?share=" in href or not is_valid_route(href):
                broken_links.append((rel, href))

    # Validate CSS url(...) references
    for dp, _, fns in os.walk(PUB):
        for fn in fns:
            if fn.endswith(".css"):
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, PUB).replace("\\", "/")
                base_dir = os.path.dirname(rel)
                css_txt = open(p, "r", encoding="utf-8", errors="ignore").read()
                for u in re.findall(r"url\(([^)]+)\)", css_txt):
                    u_clean = u.strip(" \"'").split("?")[0].split("#")[0]
                    if not u_clean or u_clean.startswith(("data:", "http:", "https:", "//")):
                        continue
                    resolved = os.path.normpath(os.path.join(base_dir, u_clean) if not u_clean.startswith("/") else u_clean.lstrip("/")).replace("\\", "/")
                    if not os.path.isfile(os.path.join(PUB, resolved)):
                        broken_assets.append((rel, u_clean))

    # Validate sitemap.xml
    tree = ET.parse(os.path.join(PUB, "sitemap.xml"))
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sitemap_locs = [el.text for el in tree.getroot().findall("s:url/s:loc", ns)]
    for loc in sitemap_locs:
        if not is_valid_route(urllib.parse.urlparse(loc).path):
            broken_links.append(("sitemap.xml", loc))

    print(f"Total files in public/: {total_files} (limit {MAX_CF_FILES})")
    print(f"Total size in public/: {total_bytes / (1024 * 1024):.2f} MB")
    print(f"HTML pages: {len(html_files)}, sitemap URLs: {len(sitemap_locs)}")
    print(f"PHP files: {len(php_files)}, Missing required: {missing_req}")
    print(f"Over CF 25MiB: {len(over_cf)}, Over GH 100MB: {len(over_gh)}")
    print(f"Bad patterns: {len(bad_patterns)}, Invalid JSON-LD: {len(invalid_jsonld)}")
    print(f"Broken assets: {len(broken_assets)}, Broken internal links: {len(broken_links)}")

    for item in (bad_patterns + invalid_jsonld + broken_assets + broken_links)[:20]:
        print("  ISSUE:", item)

    ok = (
        total_files <= MAX_CF_FILES
        and not over_cf
        and not over_gh
        and not php_files
        and not missing_req
        and not bad_patterns
        and not invalid_jsonld
        and not broken_assets
        and not broken_links
    )
    print("VERIFY RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
