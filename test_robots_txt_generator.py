#!/usr/bin/env python3
"""Tests for robots_txt_generator.py (stdlib unittest only)."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from robots_txt_generator import build_robots_txt, main


class BuildRobotsTxtTests(unittest.TestCase):
    def test_default_allows_everything(self):
        self.assertEqual(
            build_robots_txt(), "User-agent: *\nDisallow:\n"
        )

    def test_disallow_allow_and_sitemap(self):
        content = build_robots_txt(
            allow=["/public/"],
            disallow=["/admin/", "/cart"],
            sitemaps=["https://example.com/sitemap.xml"],
        )
        self.assertIn("User-agent: *\n", content)
        self.assertIn("Allow: /public/\n", content)
        self.assertIn("Disallow: /admin/\n", content)
        self.assertIn("Disallow: /cart\n", content)
        self.assertIn("Sitemap: https://example.com/sitemap.xml\n", content)

    def test_multiple_user_agents_and_sitemaps_deduped(self):
        content = build_robots_txt(
            user_agents=["Googlebot", "Bingbot", "Googlebot"],
            disallow=["/private/", "/private/"],
            sitemaps=[
                "https://example.com/sitemap.xml",
                "https://example.com/sitemap.xml",
                "https://example.com/news-sitemap.xml",
            ],
        )
        self.assertEqual(content.count("User-agent: Googlebot"), 1)
        self.assertIn("User-agent: Bingbot\n", content)
        self.assertEqual(content.count("Disallow: /private/"), 1)
        self.assertEqual(
            content.count("Sitemap: https://example.com/sitemap.xml"), 1
        )
        self.assertIn(
            "Sitemap: https://example.com/news-sitemap.xml", content
        )

    def test_crawl_delay_whole_and_fractional(self):
        self.assertIn(
            "Crawl-delay: 10\n", build_robots_txt(crawl_delay=10)
        )
        self.assertIn(
            "Crawl-delay: 2.5\n", build_robots_txt(crawl_delay=2.5)
        )

    def test_wordpress_preset(self):
        content = build_robots_txt(preset="wordpress")
        self.assertIn("Allow: /wp-admin/admin-ajax.php\n", content)
        self.assertIn("Disallow: /wp-admin/\n", content)
        self.assertIn("Disallow: /wp-login.php\n", content)
        self.assertIn("Disallow: /xmlrpc.php\n", content)

    def test_shopify_preset(self):
        content = build_robots_txt(preset="shopify")
        for path in ("/admin", "/cart", "/checkout", "/account"):
            self.assertIn(f"Disallow: {path}\n", content)

    def test_static_preset(self):
        content = build_robots_txt(preset="static")
        self.assertIn("Disallow: /.git/\n", content)
        self.assertIn("Disallow: /private/\n", content)

    def test_block_ai_bots_adds_disallow_all_groups(self):
        content = build_robots_txt(block_ai_bots=True)
        for bot in ("GPTBot", "CCBot", "Google-Extended"):
            self.assertIn(f"User-agent: {bot}\nDisallow: /\n", content)

    def test_block_ai_bots_conflict_rejected(self):
        with self.assertRaises(ValueError):
            build_robots_txt(user_agents=["GPTBot"], block_ai_bots=True)

    def test_paths_must_start_with_slash(self):
        with self.assertRaises(ValueError):
            build_robots_txt(disallow=["admin/"])
        with self.assertRaises(ValueError):
            build_robots_txt(allow=["public/"])

    def test_sitemap_must_be_absolute_http_url(self):
        for bad in ("/sitemap.xml", "example.com/sitemap.xml",
                    "ftp://example.com/sitemap.xml"):
            with self.assertRaises(ValueError):
                build_robots_txt(sitemaps=[bad])

    def test_negative_crawl_delay_rejected(self):
        with self.assertRaises(ValueError):
            build_robots_txt(crawl_delay=-1)


class MainTests(unittest.TestCase):
    def test_cli_stdout(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(
                ["--preset", "wordpress",
                 "--sitemap", "https://example.com/sitemap.xml"]
            )
        self.assertEqual(code, 0)
        self.assertIn("Disallow: /wp-admin/", out.getvalue())

    def test_cli_invalid_path_exits(self):
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit):
            main(["--disallow", "admin/"])

    def test_output_file_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "robots.txt"
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(
                    main(["--output", str(target)]), 0
                )
            self.assertIn("User-agent: *", target.read_text())

            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(
                    main(["--output", str(target),
                          "--disallow", "/admin/"]),
                    2,
                )
            self.assertNotIn("/admin/", target.read_text())

            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main(["--output", str(target),
                          "--disallow", "/admin/", "--force"]),
                    0,
                )
            self.assertIn("Disallow: /admin/", target.read_text())


if __name__ == "__main__":
    unittest.main()
