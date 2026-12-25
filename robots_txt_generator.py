#!/usr/bin/env python3
"""Generate a correct robots.txt file for technical SEO.

A small, dependency-free command line tool by SMM Ahsan. It builds
robots.txt rules for one or more user-agents, adds sensible preset
disallow rules for WordPress, Shopify or static sites, can block
named AI crawlers, and validates sitemap URLs and paths before
anything is written.
"""

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse

PRESETS = {
    "wordpress": {
        "allow": ["/wp-admin/admin-ajax.php"],
        "disallow": [
            "/wp-admin/",
            "/wp-includes/",
            "/wp-login.php",
            "/xmlrpc.php",
            "/wp-json/",
            "/?s=",
        ],
    },
    "shopify": {
        "allow": [],
        "disallow": [
            "/admin",
            "/cart",
            "/checkout",
            "/orders",
            "/account",
            "/search",
        ],
    },
    "static": {
        "allow": [],
        "disallow": [
            "/.git/",
            "/backup/",
            "/tmp/",
            "/private/",
        ],
    },
}

AI_BOTS = ("GPTBot", "CCBot", "Google-Extended")


def validate_path(path, option="--disallow"):
    """Return *path* if it is a valid robots.txt path, else raise."""
    if not path or not path.startswith("/"):
        raise ValueError(f"{option} path must start with '/': {path!r}")
    if any(ch.isspace() for ch in path):
        raise ValueError(f"{option} path must not contain whitespace: {path!r}")
    return path


def validate_sitemap(url):
    """Return *url* if it is an absolute http(s) URL, else raise."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            f"--sitemap must be an absolute http(s) URL: {url!r}"
        )
    if any(ch.isspace() for ch in url):
        raise ValueError(f"--sitemap must not contain whitespace: {url!r}")
    return url


def validate_user_agent(agent):
    """Return *agent* if it looks like a product token, else raise."""
    if not agent or any(ch.isspace() for ch in agent) or ":" in agent:
        raise ValueError(f"invalid --user-agent value: {agent!r}")
    return agent


def _dedupe(items):
    """De-duplicate while preserving first-seen order."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _format_delay(value):
    """Format a crawl-delay without a trailing '.0' for whole numbers."""
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def build_robots_txt(
    user_agents=None,
    allow=None,
    disallow=None,
    sitemaps=None,
    crawl_delay=None,
    preset=None,
    block_ai_bots=False,
):
    """Build robots.txt content as a string.

    Raises ValueError on invalid paths, sitemap URLs, user-agents,
    crawl-delay, or preset names.
    """
    agents = _dedupe(
        [validate_user_agent(a) for a in (user_agents or ["*"])]
    )

    allow_rules = [validate_path(p, "--allow") for p in (allow or [])]
    disallow_rules = [
        validate_path(p, "--disallow") for p in (disallow or [])
    ]

    if preset is not None:
        if preset not in PRESETS:
            raise ValueError(
                f"unknown preset {preset!r}; choose from: "
                + ", ".join(sorted(PRESETS))
            )
        allow_rules += PRESETS[preset]["allow"]
        disallow_rules += PRESETS[preset]["disallow"]

    allow_rules = _dedupe(allow_rules)
    disallow_rules = _dedupe(disallow_rules)
    sitemap_urls = _dedupe([validate_sitemap(u) for u in (sitemaps or [])])

    if crawl_delay is not None and crawl_delay < 0:
        raise ValueError("--crawl-delay must be zero or greater")

    if block_ai_bots:
        clash = [a for a in agents if a in AI_BOTS]
        if clash:
            raise ValueError(
                "--block-ai-bots conflicts with --user-agent "
                + ", ".join(clash)
                + "; remove that user-agent or drop --block-ai-bots"
            )

    lines = []
    for agent in agents:
        lines.append(f"User-agent: {agent}")
    for path in allow_rules:
        lines.append(f"Allow: {path}")
    if disallow_rules:
        for path in disallow_rules:
            lines.append(f"Disallow: {path}")
    else:
        # An empty Disallow means "allow everything" for this group.
        lines.append("Disallow:")
    if crawl_delay is not None:
        lines.append(f"Crawl-delay: {_format_delay(crawl_delay)}")

    if block_ai_bots:
        for bot in AI_BOTS:
            lines.append("")
            lines.append(f"User-agent: {bot}")
            lines.append("Disallow: /")

    if sitemap_urls:
        lines.append("")
        for url in sitemap_urls:
            lines.append(f"Sitemap: {url}")

    return "\n".join(lines) + "\n"


def _crawl_delay_type(value):
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"crawl-delay must be a number: {value!r}"
        )
    if number < 0:
        raise argparse.ArgumentTypeError("crawl-delay must be zero or greater")
    return number


def build_parser():
    parser = argparse.ArgumentParser(
        prog="robots_txt_generator.py",
        description=(
            "Generate a correct robots.txt for technical SEO: user-agent "
            "groups, Allow and Disallow rules, crawl-delay, sitemap URLs, "
            "WordPress, Shopify and static site presets, and optional "
            "blocking of AI crawlers such as GPTBot."
        ),
        epilog=(
            "Example: python3 robots_txt_generator.py --preset wordpress "
            "--sitemap https://example.com/sitemap.xml --block-ai-bots"
        ),
    )
    parser.add_argument(
        "--user-agent",
        action="append",
        dest="user_agents",
        metavar="NAME",
        help="user-agent product token for the main group; repeatable "
        "(default: *)",
    )
    parser.add_argument(
        "--allow",
        action="append",
        default=[],
        metavar="PATH",
        help="path to allow, must start with /; repeatable",
    )
    parser.add_argument(
        "--disallow",
        action="append",
        default=[],
        metavar="PATH",
        help="path to disallow, must start with /; repeatable",
    )
    parser.add_argument(
        "--sitemap",
        action="append",
        default=[],
        metavar="URL",
        help="absolute http(s) sitemap URL; repeatable",
    )
    parser.add_argument(
        "--crawl-delay",
        type=_crawl_delay_type,
        default=None,
        metavar="SECONDS",
        help="crawl-delay in seconds for the main group (zero or greater)",
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default=None,
        help="add sensible disallow rules for this kind of site",
    )
    parser.add_argument(
        "--block-ai-bots",
        action="store_true",
        help="add Disallow: / groups for GPTBot, CCBot and Google-Extended",
    )
    parser.add_argument(
        "--output",
        metavar="FILE",
        default=None,
        help="write to FILE instead of stdout",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="allow --output to overwrite an existing file",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        content = build_robots_txt(
            user_agents=args.user_agents,
            allow=args.allow,
            disallow=args.disallow,
            sitemaps=args.sitemap,
            crawl_delay=args.crawl_delay,
            preset=args.preset,
            block_ai_bots=args.block_ai_bots,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if args.output:
        target = Path(args.output)
        if target.exists() and not args.force:
            print(
                f"error: {target} already exists; "
                "use --force to overwrite it",
                file=sys.stderr,
            )
            return 2
        try:
            target.write_text(content, encoding="utf-8")
        except OSError as exc:
            print(f"error: could not write {target}: {exc}", file=sys.stderr)
            return 2
        print(f"Wrote {target}")
    else:
        sys.stdout.write(content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
