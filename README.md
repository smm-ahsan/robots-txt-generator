# Robots.txt Generator — Free Technical SEO Tool for Crawl Budget Control

A free, dependency-free **robots.txt generator** written in Python. It builds a correct `robots.txt` file for technical SEO work: user-agent groups, `Allow` and `Disallow` rules, crawl-delay, sitemap URLs, ready-made WordPress, Shopify and static site presets, and optional blocking of AI crawlers such as GPTBot.

Good robots.txt rules protect your **crawl budget** by keeping search engine crawlers out of admin pages, checkout flows, internal search results and other low-value URLs, while pointing them at your XML sitemap.

## What it does

- Generates a valid `robots.txt` for one or more user-agents (default `*`, meaning all crawlers)
- Repeatable `--allow`, `--disallow`, `--sitemap` and `--user-agent` options
- Site presets with sensible disallow rules:
  - `--preset wordpress` blocks `/wp-admin/`, `/wp-includes/`, `/wp-login.php`, `/xmlrpc.php`, `/wp-json/` and internal search (`/?s=`), while still allowing `/wp-admin/admin-ajax.php`
  - `--preset shopify` blocks `/admin`, `/cart`, `/checkout`, `/orders`, `/account` and `/search`
  - `--preset static` blocks `/.git/`, `/backup/`, `/tmp/` and `/private/`
- `--block-ai-bots` adds `Disallow: /` groups for GPTBot, CCBot and Google-Extended
- `--crawl-delay` adds a crawl-delay rule for the main group
- Validates input before writing: paths must start with `/`, and sitemap URLs must be absolute `http://` or `https://` URLs
- De-duplicates repeated rules, user-agents and sitemaps
- Prints to stdout, or writes with `--output FILE` and refuses to overwrite an existing file unless you pass `--force`

## Install

No installation and no dependencies — only Python 3.8 or newer, standard library only.

```bash
git clone https://github.com/smm-ahsan/robots-txt-generator.git
cd robots-txt-generator
python3 robots_txt_generator.py --help
```

## Usage

Generate a WordPress robots.txt that also blocks AI crawlers and declares the sitemap:

```bash
python3 robots_txt_generator.py --preset wordpress --disallow /thank-you/ --sitemap https://example.com/sitemap.xml --block-ai-bots
```

Real output:

```text
User-agent: *
Allow: /wp-admin/admin-ajax.php
Disallow: /thank-you/
Disallow: /wp-admin/
Disallow: /wp-includes/
Disallow: /wp-login.php
Disallow: /xmlrpc.php
Disallow: /wp-json/
Disallow: /?s=

User-agent: GPTBot
Disallow: /

User-agent: CCBot
Disallow: /

User-agent: Google-Extended
Disallow: /

Sitemap: https://example.com/sitemap.xml
```

The same output is saved in [`examples/example-robots.txt`](examples/example-robots.txt).

More examples:

```bash
# Shopify store, written straight to a file
python3 robots_txt_generator.py --preset shopify --sitemap https://mystore.example/sitemap.xml --output robots.txt

# Rules for specific crawlers, with a crawl-delay
python3 robots_txt_generator.py --user-agent Googlebot --user-agent Bingbot --disallow /private/ --allow /private/public-page.html --crawl-delay 10

# Allow everything (the default) with just a sitemap
python3 robots_txt_generator.py --sitemap https://example.com/sitemap.xml
```

If the output file already exists, the tool stops with an error instead of overwriting it. Add `--force` when you really want to replace it:

```bash
python3 robots_txt_generator.py --preset static --output robots.txt --force
```

## Features

- Correct robots.txt group formatting, including an empty `Disallow:` (allow everything) when no rules are given
- Technical SEO presets for the three most common site setups
- AI crawler blocking for GPTBot, CCBot and Google-Extended
- Input validation for paths, sitemap URLs, user-agents and crawl-delay
- Safe file writing: no silent overwrites
- Single file, Python standard library only, works offline

## Tests

```bash
python3 -m unittest -v
```

15 tests cover the default allow-all output, allow and disallow rules, multiple user-agents, de-duplication, crawl-delay formatting, all three presets, AI bot blocking, path and sitemap validation, and safe `--output` file handling.

## Notes

- `robots.txt` controls crawling, not indexing. A disallowed page can still appear in search results without a snippet; use a `noindex` meta tag or header to remove a page from the index.
- Not every crawler honours `Crawl-delay` or AI bot rules; well-behaved crawlers do.
- After publishing your robots.txt at `https://yourdomain.example/robots.txt`, test it in Google Search Console before relying on it.

## License

MIT — see [LICENSE](LICENSE).

Built by [SMM Ahsan](https://smmahsan.com), a social media marketing agency in Malta helping small businesses with SEO and social media.
