"""Unit tests of tools/check_site.py (stdlib unittest; run: python3 -B -m unittest discover -s tests)."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import check_site  # noqa: E402

EMAIL = "hello@example.test"
GOOD = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow"><title>Lantern Bay Travel</title>
<link rel="stylesheet" href="/assets/css/site.css"><script src="/assets/js/theme.js"></script></head>
<body><main><h1>Lantern Bay Travel</h1><p>from 12 USD / month</p>
<a href="#pricing">Prices</a> <a href="mailto:hello@example.test?subject=Demo">Book a demo</a></main></body>
</html>
"""


def findings(html: str) -> list[str]:
    return check_site.check_html(Path("index.html"), html, EMAIL)


class HtmlRulesTest(unittest.TestCase):
    def test_good_page_is_clean(self) -> None:
        self.assertEqual(findings(GOOD), [])

    def test_lang_must_be_en(self) -> None:
        out = findings(GOOD.replace('lang="en"', 'lang="vi"'))
        self.assertTrue(any(": lang:" in f for f in out), out)

    def test_noindex_required(self) -> None:
        out = findings(GOOD.replace('<meta name="robots" content="noindex, nofollow">', ""))
        self.assertTrue(any(": noindex:" in f for f in out), out)

    def test_inline_script_style_and_handlers_refused(self) -> None:
        html = GOOD.replace("<main>", '<main><script>alert(1)</script><style>p{}</style><p style="x" onclick="y">z</p>')
        out = findings(html)
        self.assertTrue(any("inline <script>" in f for f in out), out)
        self.assertTrue(any("inline style" in f for f in out), out)
        self.assertTrue(any("p[onclick]" in f for f in out), out)

    def test_external_links_refused(self) -> None:
        for link in (
            '<script src="https://cdn.example.test/x.js"></script>',
            '<link rel="stylesheet" href="https://fonts.example.test/css">',
            '<a href="http://example.test/">x</a>',
            '<img src="//img.example.test/a.png" alt="">',
            '<a href="mailto:someone@else.test">x</a>',
            '<a href="javascript:void(0)">x</a>',
        ):
            with self.subTest(link=link):
                out = findings(GOOD.replace("<main>", "<main>" + link))
                self.assertTrue(any(": links:" in f for f in out), out)

    def test_other_currencies_refused(self) -> None:
        for text in ("from 3,900,000 VND", "from 12 EUR", "from 9 €", "₫ 1000", "from $12 a month", "US$ 12"):
            with self.subTest(text=text):
                out = findings(GOOD.replace("from 12 USD / month", text))
                self.assertTrue(any(": currency:" in f for f in out), out)

    def test_forbidden_claims_refused(self) -> None:
        for text in (
            "ISO 27001 certified",
            "SOC 2 report available",
            "GDPR compliant platform",
            "99.9% uptime guaranteed",
            "Our SLA covers you",
            "Pen-tested every year",
            "Trusted by over 500 agencies",
            "Read our testimonials",
            "Book with AA in one click",
            "Embed the planner on any site",
            "Start your free trial",
        ):
            with self.subTest(text=text):
                out = findings(GOOD.replace("<h1>Lantern Bay Travel</h1>", f"<h1>{text}</h1>"))
                self.assertTrue(any(": claims:" in f for f in out), out)

    def test_offer_counts_are_not_customer_claims(self) -> None:
        self.assertEqual(findings(GOOD.replace("<h1>Lantern Bay Travel</h1>", "<h1>One of our first 10 agencies</h1>")), [])

    def test_issue_and_account_ids_refused(self) -> None:
        html = GOOD.replace("</body>", "<!-- AA-1234 --></body>")
        self.assertTrue(any(": ids:" in f for f in findings(html)))
        html = GOOD.replace("</body>", "<p>Account 123456789012</p></body>")
        self.assertTrue(any("12-digit" in f for f in findings(html)))


class CssRulesTest(unittest.TestCase):
    def test_clean_css(self) -> None:
        self.assertEqual(check_site.check_css(Path("a.css"), ":root{--web-x:1px} body{color:var(--aa-ink)}"), [])

    def test_import_and_remote_url_refused(self) -> None:
        out = check_site.check_css(Path("a.css"), "@import 'x.css'; p{background:url(https://example.test/a.png)}")
        self.assertEqual(len(out), 2, out)

    def test_data_url_and_comments_allowed(self) -> None:
        css = "/* @import ignored, --aa-x: ignored */ p{background:url(data:image/svg+xml;base64,AA==)}"
        self.assertEqual(check_site.check_css(Path("a.css"), css), [])

    def test_kit_token_definition_refused(self) -> None:
        out = check_site.check_css(Path("a.css"), ":root{--aa-accent:#000}")
        self.assertTrue(any("kit-tokens" in f for f in out), out)


class KitLockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        kit = self.repo / "site" / "assets" / "kit"
        kit.mkdir(parents=True)
        (kit / "tokens.css").write_text(":root{--aa-ink:#111}", encoding="utf-8")
        self.sha = hashlib.sha256((kit / "tokens.css").read_bytes()).hexdigest()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def lock(self, **over) -> None:
        data = {"ref": "a" * 40, "dest": "site/assets/kit/tokens.css", "file_sha256": self.sha}
        data.update(over)
        (self.repo / "kit.lock.json").write_text(json.dumps(data), encoding="utf-8")

    def test_matching_lock(self) -> None:
        self.lock()
        self.assertEqual(check_site.check_kit_lock(self.repo), [])

    def test_edited_copy_refused(self) -> None:
        self.lock()
        (self.repo / "site" / "assets" / "kit" / "tokens.css").write_text(":root{--aa-ink:#222}", encoding="utf-8")
        out = check_site.check_kit_lock(self.repo)
        self.assertTrue(any("differs" in f for f in out), out)

    def test_missing_hash_refused(self) -> None:
        self.lock(file_sha256="")
        self.assertTrue(any("required" in f for f in check_site.check_kit_lock(self.repo)))

    def test_short_ref_refused(self) -> None:
        self.lock(ref="main")
        self.assertTrue(any("ref must be" in f for f in check_site.check_kit_lock(self.repo)))


class RepoSiteTest(unittest.TestCase):
    def test_built_repo_site_passes(self) -> None:
        """The real site, built from the real price file, passes every rule (what CI and the deploy run)."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
            self.assertEqual(check_site.check(out, ROOT, ROOT / "content" / "pricing.json"), [])

    def test_built_page_shows_the_launch_prices(self) -> None:
        pricing = json.loads((ROOT / "content" / "pricing.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
            html = (out / "index.html").read_text(encoding="utf-8")
        for value in (
            pricing["content"]["starter"],
            pricing["crm"]["core_per_seat"],
            pricing["tripplanner"]["hosted"],
            pricing["content"]["enterprise_floor"],
        ):
            self.assertIn(f"</span> {value} <span", html)
        self.assertIn("USD", html)

    def test_built_page_states_the_founding_terms(self) -> None:
        """The approved founding offer: demo data until the papers are signed, the onboarding fee waived only during
        the founding phase, and the plan / product lists written from the price file (the CIS list settings)."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
            html = (out / "index.html").read_text(encoding="utf-8")
        page = check_site.Page()
        page.feed(html)
        text = " ".join(" ".join(page.text).split())
        self.assertEqual(text.count("runs on demo data until our contracts are final and you have signed the pilot"
                                    " letter and the data processing agreement"), 2)
        self.assertIn("No onboarding fee during the founding phase.", text)
        self.assertEqual(text.count("onboarding fee"), 1)
        ctx = build.context(build.load_pricing(ROOT / "content" / "pricing.json"))
        self.assertIn(f"months on {ctx['derived']['founding_plans']}{ctx['derived']['founding_not_on']}.", text)
        self.assertIn(f"Take {ctx['derived']['combo_products']} together:", text)


if __name__ == "__main__":
    unittest.main()
