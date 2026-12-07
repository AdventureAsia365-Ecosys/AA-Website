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
<body><header><a class="brand" href="#top"><img src="/assets/img/adventure-asia-logo.png" alt="Adventure Asia">
<span class="brand-suffix">Partner</span></a></header><main><h1>Lantern Bay Travel</h1><p>from 12 USD / month</p>
<a href="#pricing">Prices</a> <a href="mailto:hello@example.test?subject=Demo">Book a demo</a></main>
<footer><a href="/privacy">Privacy</a> <a href="/terms">Terms</a> <a href="/cookies">Cookies</a>
<a href="/security">Security</a></footer></body>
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


    def test_logo_required_with_alt_and_partner(self) -> None:
        cases = {
            "no logo": GOOD.replace('<img src="/assets/img/adventure-asia-logo.png" alt="Adventure Asia">',
                                    '<svg aria-hidden="true"></svg>'),
            "alt": GOOD.replace('alt="Adventure Asia"', 'alt=""'),
            "suffix": GOOD.replace('<span class="brand-suffix">Partner</span>', ""),
        }
        for label, html in cases.items():
            with self.subTest(case=label):
                out = findings(html)
                self.assertTrue(any(": logo:" in f for f in out), out)

    def test_site_paths_must_exist_in_the_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            (dist / "assets" / "css").mkdir(parents=True)
            (dist / "assets" / "css" / "site.css").write_text("", encoding="utf-8")
            (dist / "index.html").write_text("", encoding="utf-8")
            for legal in check_site.LEGAL_PAGES:
                (dist / legal.lstrip("/")).write_text("", encoding="utf-8")
            html = GOOD.replace("<main>", '<main><a href="/">home</a><a href="/#pricing">p</a>')
            out = check_site.check_html(Path("index.html"), html, EMAIL, dist)
            missing = sorted(f for f in out if ": missing:" in f)
            self.assertEqual(len(missing), 2, out)  # theme.js and the logo
            self.assertIn("theme.js", missing[1])
            self.assertIn("adventure-asia-logo.png", missing[0])


class LegalPagesTest(unittest.TestCase):
    def test_every_legal_link_required(self) -> None:
        for legal in check_site.LEGAL_PAGES:
            with self.subTest(page=legal):
                out = findings(GOOD.replace(f'<a href="{legal}">', '<a href="#x">'))
                self.assertEqual([f for f in out if ": legal-links:" in f],
                                 [f"index.html: legal-links: no link to {legal} (the footer links every legal page)"])

    def test_legal_link_with_fragment_counts(self) -> None:
        out = findings(GOOD.replace('<a href="/terms">', '<a href="/terms#t-use">'))
        self.assertEqual(out, [])

    def test_clean_url_copy_required_and_identical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            for name in ("index.html", "404.html", "privacy.html", "terms.html"):
                (dist / name).write_text(name, encoding="utf-8")
            (dist / "privacy").write_text("privacy.html", encoding="utf-8")
            (dist / "terms").write_text("stale", encoding="utf-8")
            out = check_site.check_clean_urls(dist)
            self.assertEqual(out, ["terms.html: clean-urls: terms differs from terms.html"])
            (dist / "terms").unlink()
            self.assertEqual(check_site.check_clean_urls(dist),
                             ["terms.html: clean-urls: terms is missing (tools/build.py writes it)"])

    def test_security_txt_contact_and_expiry(self) -> None:
        import datetime as dt

        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            self.assertEqual(check_site.check_security_txt(dist, EMAIL), [])  # optional file
            f = dist / ".well-known" / "security.txt"
            f.parent.mkdir()
            f.write_text(f"Contact: mailto:{EMAIL}\nExpires: 2027-06-01T00:00:00.000Z\n", encoding="utf-8")
            self.assertEqual(check_site.check_security_txt(dist, EMAIL, dt.date(2026, 12, 2)), [])
            out = check_site.check_security_txt(dist, EMAIL, dt.date(2027, 6, 1))
            self.assertTrue(any("has passed" in x for x in out), out)
            out = check_site.check_security_txt(dist, "other@example.test", dt.date(2026, 12, 2))
            self.assertTrue(any("no 'Contact: mailto:other@example.test'" in x for x in out), out)


class JsRulesTest(unittest.TestCase):
    def test_clean_script(self) -> None:
        js = (
            "// localStorage is never used here (comment only)\n"
            "/* fetch( in a comment */\n"
            'var NS = "http://www.w3.org/2000/svg"; el.style.setProperty("--i", "1");\n'
            "el.classList.add('on'); navigator.clipboard.writeText(addr);\n"
        )
        self.assertEqual(check_site.check_js(Path("a.js"), js), [])

    def test_refused_patterns(self) -> None:
        for js, rule in (
            ('localStorage.setItem("theme", "dark");', "storage"),
            ("sessionStorage.clear();", "storage"),
            ('document.cookie = "a=1";', "storage"),
            ('fetch("/api");', "network"),
            ("new XMLHttpRequest();", "network"),
            ("navigator.sendBeacon(u);", "network"),
            ('var u = "https://cdn.example.test/x.js";', "network"),
            ('eval("1");', "csp"),
            ('new Function("return 1");', "csp"),
            ('setTimeout("go()", 10);', "csp"),
            ("el.innerHTML = '<span style=\"color:red\">x</span>';", "csp"),
            ('el.setAttribute("style", "color:red");', "csp"),
        ):
            with self.subTest(js=js):
                out = check_site.check_js(Path("a.js"), js)
                self.assertTrue(any(f": {rule}:" in f for f in out), out)


class CssRulesTest(unittest.TestCase):
    def test_clean_css(self) -> None:
        self.assertEqual(check_site.check_css(Path("a.css"), ":root{--web-x:1px} body{color:var(--aa-ink)}"), [])

    def test_import_and_remote_url_refused(self) -> None:
        out = check_site.check_css(Path("a.css"), "@import 'x.css'; p{background:url(https://example.test/a.png)}")
        self.assertEqual(len(out), 2, out)

    def test_data_url_and_comments_allowed(self) -> None:
        css = "/* @import ignored, --aa-x: ignored */ p{background:url(data:image/svg+xml;base64,AA==)}"
        self.assertEqual(check_site.check_css(Path("a.css"), css), [])

    def test_url_to_a_missing_file_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            (dist / "assets" / "fonts").mkdir(parents=True)
            (dist / "assets" / "fonts" / "a.woff2").write_bytes(b"x")
            css = 'src:url(/assets/fonts/a.woff2) format("woff2");src:url("/assets/fonts/b.woff2")'
            out = check_site.check_css(Path("a.css"), css, dist)
            self.assertEqual(len(out), 1, out)
            self.assertIn("b.woff2", out[0])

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
        tools = self.repo / "tools" / "kit"
        tools.mkdir(parents=True)
        (tools / "axe-gate.mjs").write_text("export const AXE_TAGS = [];\n", encoding="utf-8")
        self.sha = hashlib.sha256((kit / "tokens.css").read_bytes()).hexdigest()
        self.axe_sha = hashlib.sha256((tools / "axe-gate.mjs").read_bytes()).hexdigest()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def entries(self) -> list[dict]:
        return [
            {"source_path": "frontend/app/_kit/core/tokens.css", "ref": "a" * 40,
             "dest": "site/assets/kit/tokens.css", "file_sha256": self.sha},
            {"source_path": "frontend/app/_kit/core/axe-gate.mjs", "ref": "b" * 40,
             "dest": "tools/kit/axe-gate.mjs", "file_sha256": self.axe_sha},
        ]

    def lock(self, files=None, **over) -> None:
        files = self.entries() if files is None else files
        if over:
            files[0].update(over)
        (self.repo / "kit.lock.json").write_text(json.dumps({"files": files}), encoding="utf-8")

    def test_matching_lock(self) -> None:
        self.lock()
        self.assertEqual(check_site.check_kit_lock(self.repo), [])

    def test_repo_lock_pins_both_kit_files(self) -> None:
        self.assertEqual(check_site.check_kit_lock(ROOT), [])
        lock = json.loads((ROOT / "kit.lock.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(e["dest"] for e in lock["files"]), ["site/assets/kit/tokens.css", "tools/kit/axe-gate.mjs"])

    def test_edited_copy_refused(self) -> None:
        self.lock()
        (self.repo / "site" / "assets" / "kit" / "tokens.css").write_text(":root{--aa-ink:#222}", encoding="utf-8")
        out = check_site.check_kit_lock(self.repo)
        self.assertTrue(any("differs" in f for f in out), out)

    def test_edited_axe_gate_copy_refused(self) -> None:
        self.lock()
        (self.repo / "tools" / "kit" / "axe-gate.mjs").write_text("export const AXE_TAGS = ['x'];\n", encoding="utf-8")
        out = check_site.check_kit_lock(self.repo)
        self.assertTrue(any(f.startswith("tools/kit/axe-gate.mjs:") and "differs" in f for f in out), out)

    def test_missing_pinned_file_refused(self) -> None:
        self.lock()
        (self.repo / "tools" / "kit" / "axe-gate.mjs").unlink()
        out = check_site.check_kit_lock(self.repo)
        self.assertTrue(any("tools/kit/axe-gate.mjs is missing" in f for f in out), out)

    def test_missing_hash_refused(self) -> None:
        self.lock(file_sha256="")
        self.assertTrue(any("required" in f for f in check_site.check_kit_lock(self.repo)))

    def test_short_ref_refused(self) -> None:
        self.lock(ref="main")
        self.assertTrue(any("ref must be" in f for f in check_site.check_kit_lock(self.repo)))

    def test_source_outside_the_kit_core_refused(self) -> None:
        self.lock(source_path="frontend/app/styles/tokens.css")
        self.assertTrue(any("source_path must be" in f for f in check_site.check_kit_lock(self.repo)))

    def test_token_copy_must_be_pinned(self) -> None:
        self.lock(files=self.entries()[1:])
        self.assertTrue(any("token copy" in f for f in check_site.check_kit_lock(self.repo)))

    def test_file_pinned_twice_refused(self) -> None:
        files = self.entries()
        self.lock(files=files + [dict(files[1])])
        self.assertTrue(any("pinned twice" in f for f in check_site.check_kit_lock(self.repo)))

    def test_lock_without_files_refused(self) -> None:
        (self.repo / "kit.lock.json").write_text(json.dumps({"dest": "site/assets/kit/tokens.css"}), encoding="utf-8")
        self.assertTrue(any("files" in f for f in check_site.check_kit_lock(self.repo)))


class LogoFileTest(unittest.TestCase):
    def test_logo_file_must_be_a_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            self.assertTrue(any("missing" in f for f in check_site.check_logo_file(dist)))
            logo = dist / "assets" / "img" / "adventure-asia-logo.png"
            logo.parent.mkdir(parents=True)
            logo.write_bytes(b"<svg/>")
            self.assertTrue(any("not a PNG" in f for f in check_site.check_logo_file(dist)))
            logo.write_bytes(check_site.PNG_MAGIC + b"rest")
            self.assertEqual(check_site.check_logo_file(dist), [])

    def test_repo_logo_is_the_apps_logo(self) -> None:
        """Same bytes as the CIS app logo when the workspace checkout is next to this repo (skipped in CI)."""
        cis = ROOT.parent / "AA-CIS-App" / "frontend" / "public" / "assets" / "adventure-asia-logo.png"
        if not cis.is_file():
            self.skipTest("AA-CIS-App checkout not next to this repo")
        self.assertEqual((ROOT / "site" / "assets" / "img" / "adventure-asia-logo.png").read_bytes(), cis.read_bytes())


def fake_fonts(tmp: Path) -> Path:
    """A node_modules stand-in with the font files the build copies (the unit tests run before `npm ci`)."""
    root = tmp / "node_modules"
    for package, name in build.FONT_FILES:
        f = root / package / "files" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"wOF2 test")
    return root


class RepoSiteTest(unittest.TestCase):
    def test_built_repo_site_passes(self) -> None:
        """The real site, built from the real price file, passes every rule (what CI and the deploy run)."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build.build(ROOT / "site", ROOT / "content" / "pricing.json", out, fake_fonts(Path(tmp)))
            self.assertEqual(check_site.check(out, ROOT, ROOT / "content" / "pricing.json"), [])

    def test_built_repo_site_without_fonts_is_refused(self) -> None:
        """fonts.css names files the build must copy: without them the missing rule fires."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
            found = check_site.check(out, ROOT, ROOT / "content" / "pricing.json")
            self.assertTrue(any("fonts.css: missing:" in f for f in found), found)
            self.assertTrue(all(": missing: '/assets/fonts/" in f for f in found), found)

    def test_built_legal_pages(self) -> None:
        """The four legal pages: clean-address copies, the entity line, the draft banner on the three legal texts,
        and the privacy notice states what the edge keeps (no access logs) and that the site sets no cookies."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
            texts = {}
            for legal in check_site.LEGAL_PAGES:
                name = legal.lstrip("/")
                self.assertEqual((out / name).read_bytes(), (out / f"{name}.html").read_bytes())
                page = check_site.Page()
                page.feed((out / name).read_text(encoding="utf-8"))
                texts[name] = " ".join(" ".join(page.text).split())
            self.assertFalse((out / "index").exists())
            self.assertFalse((out / "404").exists())
        for name, text in texts.items():
            with self.subTest(page=name):
                self.assertIn("Operated by Adventure Asia (legal entity being confirmed)", text)
                self.assertIn("Adventure Asia Partner", text)
                self.assertEqual("Draft – pending legal review." in text, name != "security")
        self.assertIn("We have not switched on CloudFront access logs or real-time logs", texts["privacy"])
        self.assertIn("This site sets no cookies", texts["cookies"])
        self.assertIn("draft v0.7", texts["terms"])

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
            self.assertIn(f'<span class="amt">{value}</span>', html)
        self.assertIn(f"<b>{pricing['content']['starter']} USD</b> a month", html)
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
        self.assertIn(f"Take {ctx['derived']['combo_products']} together.", text)


if __name__ == "__main__":
    unittest.main()
