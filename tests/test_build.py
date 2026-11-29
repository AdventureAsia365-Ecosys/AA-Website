"""Unit tests of tools/build.py (stdlib unittest; run: python3 -B -m unittest discover -s tests)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402

PRICING = {
    "_about": "test fixture",
    "currency": "USD",
    "content": {"starter": 10, "growth": 20, "business": 30, "enterprise_floor": 30},
    "crm": {"core_per_seat": 4, "pro_per_seat": 6, "seats_min": 3},
    "tripplanner": {"hosted": 7, "pro": 9},
    "terms": {"annual_months_paid": 10, "combo_discount_pct": 5},
    "contact": {"email": "hello@example.test", "demo_subject": "Demo please & thanks"},
}


class BuildTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.site = self.dir / "site"
        (self.site / "assets").mkdir(parents=True)
        self.pricing = self.dir / "pricing.json"
        self.write_pricing(PRICING)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_pricing(self, data: dict) -> None:
        self.pricing.write_text(json.dumps(data), encoding="utf-8")

    def page(self, body: str, name: str = "index.html") -> None:
        (self.site / name).write_text(body, encoding="utf-8")

    def test_fills_placeholders_and_copies_assets(self) -> None:
        self.page("<p>{{content.starter}} USD, {{ crm.seats_min }} seats, {{derived.crm_core_min}}</p>")
        (self.site / "assets" / "a.css").write_text("body{}", encoding="utf-8")
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        self.assertEqual((out / "index.html").read_text(encoding="utf-8"), "<p>10 USD, 3 seats, 12</p>")
        self.assertEqual((out / "assets" / "a.css").read_text(encoding="utf-8"), "body{}")

    def test_mailto_is_encoded(self) -> None:
        self.page('<a href="{{contact.demo_mailto}}">x</a>')
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        html = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="mailto:hello@example.test?subject=Demo%20please%20%26%20thanks"', html)

    def test_unknown_placeholder_fails(self) -> None:
        self.page("<p>{{content.platinum}}</p>")
        with self.assertRaises(build.BuildError) as ctx:
            build.build(self.site, self.pricing, self.dir / "dist")
        self.assertIn("content.platinum", str(ctx.exception))

    def test_group_placeholder_fails(self) -> None:
        self.page("<p>{{content}}</p>")
        with self.assertRaises(build.BuildError):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_malformed_placeholder_fails(self) -> None:
        self.page("<p>{{ Content-Starter }}</p>")
        with self.assertRaises(build.BuildError):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_currency_must_be_usd(self) -> None:
        self.write_pricing({**PRICING, "currency": "EUR"})
        self.page("<p>x</p>")
        with self.assertRaises(build.BuildError):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_price_must_be_whole_positive(self) -> None:
        for bad in (0, -5, 1.5, "149", True):
            with self.subTest(bad=bad):
                self.write_pricing({**PRICING, "content": {**PRICING["content"], "starter": bad}})
                self.page("<p>x</p>")
                with self.assertRaises(build.BuildError):
                    build.build(self.site, self.pricing, self.dir / "dist")

    def test_contact_email_checked(self) -> None:
        self.write_pricing({**PRICING, "contact": {"email": "not-an-address", "demo_subject": "x"}})
        self.page("<p>x</p>")
        with self.assertRaises(build.BuildError):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_stale_output_is_removed(self) -> None:
        out = self.dir / "dist"
        out.mkdir()
        (out / "old.html").write_text("old", encoding="utf-8")
        self.page("<p>x</p>")
        build.build(self.site, self.pricing, out)
        self.assertFalse((out / "old.html").exists())

    def test_main_returns_1_on_error(self) -> None:
        self.page("<p>{{nope.nope}}</p>")
        rc = build.main(["--site", str(self.site), "--pricing", str(self.pricing), "--out", str(self.dir / "d")])
        self.assertEqual(rc, 1)

    def test_repo_site_builds(self) -> None:
        """The real site and price file build without an unknown placeholder."""
        out = self.dir / "real"
        written = build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
        self.assertTrue((out / "index.html").is_file())
        self.assertTrue((out / "404.html").is_file())
        self.assertGreaterEqual(len(written), 5)


if __name__ == "__main__":
    unittest.main()
