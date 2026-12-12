# Bangalores.in — Static Edition (GitHub + Cloudflare Pages Free Tier)

Recovered static build of **Bangalore Vibe (`bangalores.in`)** converted from the Hostinger file backup (`wp-content/uploads`, `wp-content/litespeed`, `wp-content/themes`, `ads.txt`, `llms.txt`) combined with Wayback Machine HTML snapshots (`id_` raw captures).

## Repository Structure

```text
bangalores-static/
├── .gitignore
├── README.md
├── scripts/
│   └── verify.py          # Pre-deploy verification (Cloudflare limits, links, assets)
└── public/                # Deployable static root for Cloudflare Pages
    ├── _headers           # Security & long-lived immutable asset cache headers
    ├── _redirects         # Legacy /category/*, /home, /tag/*, /feed/ 301 rules
    ├── 404.html
    ├── ads.txt
    ├── llms.txt
    ├── robots.txt
    ├── search-index.json  # Client-side static search index
    ├── sitemap.xml
    ├── index.html
    └── ...                # 130+ static HTML routes + wp-content/ assets
```

## Deploy to Cloudflare Pages (Free Tier)

1. **Push this repository to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "feat: initial static build for bangalores.in"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
   *(Note: The entire `public/` directory is ~154 MB across ~758 files; all individual files are under 5 MB, well within GitHub's 100 MB file limit and Cloudflare Pages' 25 MiB per-file and 20,000-file limits.)*

2. **Create Cloudflare Pages Project:**
   - Go to **Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git**.
   - Select your GitHub repository.
   - **Build settings:**
     - **Framework preset:** `None`
     - **Build command:** *(leave empty)*
     - **Build output directory:** `public`
   - Click **Save and Deploy**.

3. **Custom Domain:**
   - Under **Custom domains**, add `bangalores.in` (and `www.bangalores.in` redirected to `bangalores.in`).

## Local Verification

```bash
python scripts/verify.py
```
