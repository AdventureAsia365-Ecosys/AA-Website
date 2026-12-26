"""Unit tests of tools/build.py (stdlib unittest; run: python3 -B -m unittest discover -s tests)."""

from __future__ import annotations

import json
import re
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
    "crm": {"core_per_seat": 4, "pro_per_seat": 6, "seats_min": 3, "seats_max": 40},
    "tripplanner": {"hosted": 7, "pro": 9},
    "terms": {
        "annual_months_paid": 10,
        "combo_discount_pct": 5,
        "founding_eligible_plans": ["content.growth", "content.business", "crm.*", "tripplanner.*"],
        "combo_products": ["content", "crm", "tripplanner"],
    },
    "contact": {
        "email": "hello@example.test",
        "security_email": "security@example.test",
        "legal_email": "legal@example.test",
        "demo_subject": "Demo please & thanks",
        "reply_within_days": None,
    },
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
        self.page("<p>{{content.starter}} USD, {{ crm.seats_min }} seats, {{derived.combo_products}}</p>")
        (self.site / "assets" / "a.css").write_text("body{}", encoding="utf-8")
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        self.assertEqual((out / "index.html").read_text(encoding="utf-8"), "<p>10 USD, 3 seats, Content Studio, the CRM and the TripPlanner</p>")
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
        self.page("<p>x</p>")
        for key in ("email", "security_email", "legal_email"):
            for bad in ("not-an-address", None):
                with self.subTest(key=key, bad=bad):
                    self.write_pricing({**PRICING, "contact": {**PRICING["contact"], key: bad}})
                    with self.assertRaisesRegex(build.BuildError, f"contact.{key} is not"):
                        build.build(self.site, self.pricing, self.dir / "dist")

    def test_seat_limits_checked(self) -> None:
        crm = {k: v for k, v in PRICING["crm"].items() if k != "seats_max"}
        for bad in (crm, {**crm, "seats_max": 2}):
            with self.subTest(crm=bad):
                self.write_pricing({**PRICING, "crm": bad})
                with self.assertRaisesRegex(build.BuildError, "crm.seats_max"):
                    build.load_pricing(self.pricing)

    def test_seats_min_line_shows_only_above_one(self) -> None:
        """AA-1371: one user is no minimum, so the page never says "at least 1 users"."""
        self.page("<p>4 USD per user a month<!-- seats-min -->, at least {{crm.seats_min}} users<!-- /seats-min --></p>")
        out = self.dir / "dist"
        for least, text in ((1, "4 USD per user a month"), (2, "4 USD per user a month, at least 2 users")):
            with self.subTest(seats_min=least):
                self.write_pricing({**PRICING, "crm": {**PRICING["crm"], "seats_min": least}})
                build.build(self.site, self.pricing, out)
                self.assertEqual((out / "index.html").read_text(encoding="utf-8"), f"<p>{text}</p>")

    def test_missing_seats_min_or_bad_block_fails(self) -> None:
        self.write_pricing({**PRICING, "crm": {k: v for k, v in PRICING["crm"].items() if k != "seats_min"}})
        with self.assertRaisesRegex(build.BuildError, "crm.seats_min must be set"):
            build.load_pricing(self.pricing)
        self.write_pricing(PRICING)
        self.page("<p><!-- seats-min -->x</p>")
        with self.assertRaisesRegex(build.BuildError, "seats-min block"):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_repo_site_prices_the_crm_per_user(self) -> None:
        """AA-1371: the real site is priced per user from 1 user; no page speaks of seats or of a minimum."""
        data = json.loads((ROOT / "content" / "pricing.json").read_text(encoding="utf-8"))
        self.assertEqual(data["crm"]["seats_min"], 1)
        out = self.dir / "real"
        build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
        page = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'<b>{data["crm"]["core_per_seat"]} USD</b> per user a month</p>', page)
        self.assertIn('min="1" max="500" step="1" value="1"', page)
        for path in sorted(out.glob("*.html")):
            with self.subTest(page=path.name):
                # Visible text and labels only: tags go, except the words of aria-label.
                html = path.read_text(encoding="utf-8")
                words = re.sub(r"<[^>]+>", " ", html) + " ".join(re.findall(r'aria-label="([^"]*)"', html))
                self.assertNotRegex(words, r"(?i)\bseats?\b")
                self.assertNotRegex(words, r"(?i)at least \S+ (seat|user)")

    def with_reply(self, days: object) -> None:
        self.write_pricing({**PRICING, "contact": {**PRICING["contact"], "reply_within_days": days}})

    def test_reply_promise_shows_only_when_set(self) -> None:
        """AA-1348: no reply time in the price file, no promise on the page."""
        self.page("<p>Hi.<!-- reply-within --> We reply within {{derived.reply_within}}.<!-- /reply-within --></p>")
        out = self.dir / "dist"
        for days, text in ((None, "Hi."), (1, "Hi. We reply within 1 working day."), (2, "Hi. We reply within 2 working days.")):
            with self.subTest(days=days):
                self.with_reply(days)
                build.build(self.site, self.pricing, out)
                self.assertEqual((out / "index.html").read_text(encoding="utf-8"), f"<p>{text}</p>")

    def test_bad_reply_time_or_block_fails(self) -> None:
        for bad in (0, -1, 1.5, "2", True):
            with self.subTest(bad=bad):
                self.with_reply(bad)
                with self.assertRaisesRegex(build.BuildError, "reply_within_days"):
                    build.load_pricing(self.pricing)
        self.with_reply(2)
        self.page("<p><!-- reply-within -->x</p>")
        with self.assertRaisesRegex(build.BuildError, "reply-within block"):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_empty_value_is_never_printed(self) -> None:
        self.page("<p>{{contact.reply_within_days}}</p>")
        with self.assertRaises(build.BuildError):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_repo_site_reply_promise_and_addresses(self) -> None:
        """The real site: the promise is in two places once set and nowhere before; each page names its address."""
        data = json.loads((ROOT / "content" / "pricing.json").read_text(encoding="utf-8"))
        contact = data["contact"]
        out = self.dir / "dist"
        self.assertEqual(contact["reply_within_days"], 2)  # the tech lead's promise of 26/12/2026
        for days, places in ((None, 0), (2, 2)):
            self.write_pricing({**data, "contact": {**contact, "reply_within_days": days}})
            build.build(ROOT / "site", self.pricing, out)
            page = (out / "index.html").read_text(encoding="utf-8")
            self.assertEqual(page.count("We reply within 2 working days."), places)
            self.assertNotIn("reply-within", page)
        security = (out / "security.html").read_text(encoding="utf-8")
        self.assertIn(f'<span class="mail-addr">{contact["security_email"]}</span>', security)
        for name in ("privacy.html", "terms.html", "cookies.html"):
            self.assertIn(contact["legal_email"], (out / name).read_text(encoding="utf-8"))
        self.assertNotIn(contact["legal_email"], page)

    def with_terms(self, **terms) -> None:
        self.write_pricing({**PRICING, "terms": {**PRICING["terms"], **terms}})

    def test_list_terms_render_through_derived_values(self) -> None:
        self.page("<p>{{derived.founding_plans}}{{derived.founding_not_on}} | {{derived.combo_products}}</p>")
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        self.assertEqual(
            (out / "index.html").read_text(encoding="utf-8"),
            "<p>Growth, Business, every CRM plan and every TripPlanner plan (not on Starter)"
            " | Content Studio, the CRM and the TripPlanner</p>",
        )

    def test_list_terms_follow_the_setting(self) -> None:
        """A plan that leaves the founding list is named as left out; the combo text follows its list."""
        self.with_terms(founding_eligible_plans=["content.business", "crm.pro"], combo_products=["content", "crm"])
        self.page("<p>{{derived.founding_plans}}{{derived.founding_not_on}} | {{derived.combo_products}}</p>")
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        self.assertEqual(
            (out / "index.html").read_text(encoding="utf-8"),
            "<p>Business and CRM Pro (not on Starter, Growth, CRM Core, TripPlanner Hosted or TripPlanner Pro)"
            " | Content Studio and the CRM</p>",
        )

    def test_founding_list_covering_every_listed_plan_names_none_left_out(self) -> None:
        self.with_terms(founding_eligible_plans=["content.*", "crm.*", "tripplanner.*"])
        ctx = build.context(build.load_pricing(self.pricing))
        self.assertEqual(ctx["derived"]["founding_not_on"], "")
        self.assertEqual(
            ctx["derived"]["founding_plans"],
            "every Content Studio plan, every CRM plan and every TripPlanner plan",
        )

    def test_bad_list_terms_fail(self) -> None:
        cases = {
            "empty founding list": {"founding_eligible_plans": []},
            "founding list missing": {"founding_eligible_plans": None},
            "unknown plan": {"founding_eligible_plans": ["content.platinum"]},
            "unknown product wildcard": {"founding_eligible_plans": ["hotels.*"]},
            "not a list": {"founding_eligible_plans": "content.growth"},
            "duplicate plan": {"founding_eligible_plans": ["crm.*", "crm.*"]},
            "empty combo list": {"combo_products": []},
            "unknown product": {"combo_products": ["content", "hotels"]},
            "plan key in combo list": {"combo_products": ["content.growth"]},
        }
        self.page("<p>x</p>")
        for label, terms in cases.items():
            with self.subTest(case=label):
                self.with_terms(**terms)
                with self.assertRaises(build.BuildError):
                    build.build(self.site, self.pricing, self.dir / "dist")

    def test_list_term_placeholder_fails(self) -> None:
        """A list term is never printed raw ("['crm.*', ...]"); only the derived text is."""
        self.page("<p>{{terms.founding_eligible_plans}}</p>")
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

    def test_pricing_json_is_attribute_safe_and_complete(self) -> None:
        """The page script reads every price from one data attribute: escaped quotes, no '{{' left for the
        placeholder check, and the derived plan / product wording included."""
        import html as html_mod

        self.page('<div data-pricing="{{derived.pricing_json}}"></div>')
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        text = (out / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("{", text)
        self.assertNotIn('"currency"', text)
        raw = text.split('data-pricing="', 1)[1].split('"', 1)[0]
        data = json.loads(html_mod.unescape(raw))
        self.assertEqual(data["currency"], "USD")
        self.assertEqual(data["content"]["growth"], 20)
        self.assertEqual(data["terms"]["combo_products"], ["content", "crm", "tripplanner"])
        self.assertEqual(set(data["text"]), {"founding_plans", "founding_not_on", "combo_products"})
        self.assertEqual(data["plan_fees_mode"], "charge")
        self.assertNotIn("contact", data)

    def test_plan_fees_mode_defaults_to_charge_and_is_checked(self) -> None:
        """AA-1370: plan_fees_mode copies the CIS setting cis.billing.plan_fees_mode; absent = charge."""
        self.assertEqual(build.load_pricing(self.pricing)["plan_fees_mode"], "charge")
        self.write_pricing({**PRICING, "plan_fees_mode": "free"})
        with self.assertRaisesRegex(build.BuildError, "plan_fees_mode must be one of charge, reference_only"):
            build.load_pricing(self.pricing)

    def test_plan_fees_blocks_follow_the_mode(self) -> None:
        body = ("<h2><!-- plan-fees:charge -->Public prices<!-- /plan-fees -->"
                "<!-- plan-fees:reference_only -->Reference prices<!-- /plan-fees --></h2><p>{{content.growth}} USD</p>")
        self.page(body)
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out)
        self.assertEqual((out / "index.html").read_text(encoding="utf-8"), "<h2>Public prices</h2><p>20 USD</p>")
        self.write_pricing({**PRICING, "plan_fees_mode": "reference_only"})
        build.build(self.site, self.pricing, out)
        self.assertEqual((out / "index.html").read_text(encoding="utf-8"), "<h2>Reference prices</h2><p>20 USD</p>")

    def test_bad_plan_fees_blocks_fail(self) -> None:
        self.page("<p><!-- plan-fees:free -->x<!-- /plan-fees --></p>")
        with self.assertRaisesRegex(build.BuildError, "unknown plan-fees block 'free'"):
            build.build(self.site, self.pricing, self.dir / "dist")
        self.page("<p><!-- plan-fees:charge -->x</p>")
        with self.assertRaisesRegex(build.BuildError, "unclosed or nested plan-fees block"):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_repo_site_labels_reference_prices_without_changing_them(self) -> None:
        """The real price file is launch-free (reference_only): the page says reference prices and free at launch,
        and every price is the same number as in charge mode."""
        data = json.loads((ROOT / "content" / "pricing.json").read_text(encoding="utf-8"))
        self.assertEqual(data["plan_fees_mode"], "reference_only")
        pages = {}
        for mode in build.PLAN_FEES_MODES:
            self.write_pricing({**data, "plan_fees_mode": mode})
            out = self.dir / mode
            build.build(ROOT / "site", self.pricing, out)
            pages[mode] = (out / "index.html").read_text(encoding="utf-8")
        launch, charge = pages["reference_only"], pages["charge"]
        self.assertIn("Reference prices, in USD", launch)
        self.assertIn("Free at launch.", launch)
        self.assertNotIn("Free at launch.", charge)
        self.assertNotIn("plan-fees", launch + charge)
        amounts = re.compile(r'<span class="amt">(\d+)</span>')
        self.assertEqual(amounts.findall(launch), amounts.findall(charge))
        self.assertEqual(amounts.findall(launch)[:1], [str(data["content"]["starter"])])

    def test_fonts_are_copied_from_the_packages(self) -> None:
        fonts = self.dir / "node_modules"
        for package, name in build.FONT_FILES:
            f = fonts / package / "files" / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"wOF2 test")
        self.page("<p>x</p>")
        out = self.dir / "dist"
        build.build(self.site, self.pricing, out, fonts)
        for _, name in build.FONT_FILES:
            self.assertEqual((out / "assets" / "fonts" / name).read_bytes(), b"wOF2 test")

    def test_missing_font_fails(self) -> None:
        self.page("<p>x</p>")
        with self.assertRaisesRegex(build.BuildError, "npm ci"):
            build.build(self.site, self.pricing, self.dir / "dist", self.dir / "no_modules")

    def test_clean_address_copies(self) -> None:
        """Every top-level page other than index / 404 is also written without .html (privacy.html -> privacy)."""
        self.page("<p>{{contact.email}}</p>")
        self.page("<p>404</p>", "404.html")
        self.page("<p>p {{contact.email}}</p>", "privacy.html")
        (self.site / "sub").mkdir()
        self.page("<p>deep</p>", "sub/page.html")
        out = self.dir / "dist"
        written = build.build(self.site, self.pricing, out)
        self.assertEqual((out / "privacy").read_text(encoding="utf-8"), "<p>p hello@example.test</p>")
        self.assertIn(out / "privacy", written)
        self.assertFalse((out / "index").exists())
        self.assertFalse((out / "404").exists())
        self.assertFalse((out / "sub" / "page").exists())

    def test_clean_address_clash_fails(self) -> None:
        self.page("<p>p</p>", "privacy.html")
        (self.site / "privacy").write_text("a file of the same name", encoding="utf-8")
        with self.assertRaisesRegex(build.BuildError, "already exists"):
            build.build(self.site, self.pricing, self.dir / "dist")

    def test_repo_site_builds(self) -> None:
        """The real site and price file build without an unknown placeholder."""
        out = self.dir / "real"
        written = build.build(ROOT / "site", ROOT / "content" / "pricing.json", out)
        self.assertTrue((out / "index.html").is_file())
        self.assertTrue((out / "404.html").is_file())
        self.assertGreaterEqual(len(written), 5)


if __name__ == "__main__":
    unittest.main()
