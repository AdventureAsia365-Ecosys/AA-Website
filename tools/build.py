#!/usr/bin/env python3
"""Build the static site: copy site/ to the output folder and fill the {{...}} placeholders of every HTML file.

The page text lives in site/*.html. Values that are data, not copy, come from content/pricing.json: the prices, the
commercial terms, the CRM user limits (crm.seats_min, crm.seats_max) and the contact addresses (prices and terms are kept by an administrator in the CIS admin; the JSON file is a
reviewed snapshot until the pricing page reads the public CIS plan endpoint at build time). A placeholder is a dotted
path into that JSON, for example {{content.starter}}, or one of the derived values below ({{derived.*}},
{{contact.demo_mailto}}).

Two terms are lists, copies of CIS list settings: terms.founding_eligible_plans (cis.billing.founding_eligible_plans:
plan keys, a "<product>.*" entry covers every plan of a product) and terms.combo_products (cis.billing.combo_products:
product keys). The page never names those plans or products itself: {{derived.founding_plans}},
{{derived.founding_not_on}} and {{derived.combo_products}} are written from the lists, so a change in the CIS admin is a
change of this file only.

Launch pricing (AA-1370): plan_fees_mode copies the CIS setting cis.billing.plan_fees_mode (charge | reference_only;
absent = charge). Under reference_only the list prices are reference prices and the plan fees are free at launch. The
page keeps both wordings as copy in the HTML, each between <!-- plan-fees:<mode> --> and <!-- /plan-fees -->; the build
keeps the blocks of the file's mode and drops the others (an unknown mode or an unclosed block fails the build). The
prices themselves never change with the mode.

{{derived.pricing_json}} is the whole price file (numbers, the two lists and the derived plan / product wording) as
HTML-escaped JSON for a data attribute: the page script (assets/js/site.js) reads every price and term from it, so the
pricing configurator never carries a number of their own.

Contact (AA-1348, AA-1445): contact.email is the agency address, security_email the one of /security and security.txt,
legal_email the one of the draft legal pages. contact.reply_within_days is the promise "We reply within N working days": while it
is null, every <!-- reply-within --> ... <!-- /reply-within --> block is left out of the page.

CRM users (AA-1371): the CRM is priced per user. While crm.seats_min is 1 there is no minimum to state, so every
<!-- seats-min --> ... <!-- /seats-min --> block ("at least N users") is left out of the page.

Clean addresses: every top-level page other than index.html and 404.html (the legal pages: privacy, terms, cookies,
security) is also written without its .html suffix (<out>/privacy next to <out>/privacy.html), so /privacy answers
from the private bucket without a CloudFront function. The deploy uploads those files with an HTML content type, and
the pages link the clean address.

Fonts: the woff2 files are not in git. The build copies FONT_FILES from the pinned @fontsource packages
(node_modules, `npm ci`) into <out>/assets/fonts/; a missing file stops the build.

The build fails (exit 1) on an unknown placeholder, on a placeholder left in the output, on a price that is not a
whole positive number and on a list term that is empty or names an unknown plan or product, so a typo never reaches
the live site.

Stdlib only, Python 3.9+. Usage:
  python3 tools/build.py [--out dist] [--site site] [--pricing content/pricing.json] [--fonts node_modules]
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r"\{\{\s*([a-z0-9_.]+)\s*\}\}")
HTML_SUFFIX = ".html"
# Top-level pages that keep only their .html address (the root object and the edge's error page).
NO_CLEAN_URL = ("index.html", "404.html")
# AA-1370: the CIS setting cis.billing.plan_fees_mode, copied into content/pricing.json (absent = charge).
PLAN_FEES_MODES = ("charge", "reference_only")
PLAN_FEES_BLOCK = re.compile(r"<!-- plan-fees:([a-z_]+) -->(.*?)<!-- /plan-fees -->", re.S)
PLAN_FEES_MARK = re.compile(r"<!-- /?plan-fees")
# AA-1348: the reply promise is on the page only when contact.reply_within_days is set.
REPLY_BLOCK = re.compile(r"<!-- reply-within -->(.*?)<!-- /reply-within -->", re.S)
REPLY_MARK = re.compile(r"<!-- /?reply-within")
# AA-1371: "at least N users" is on the page only when crm.seats_min is above 1.
SEATS_MIN_BLOCK = re.compile(r"<!-- seats-min -->(.*?)<!-- /seats-min -->", re.S)
SEATS_MIN_MARK = re.compile(r"<!-- /?seats-min")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


# Display names of the CIS products and plans (CIS shared.plan, migration 355; plan_key = "<product>.<tier>").
PRODUCTS = {"content": "Content Studio", "crm": "the CRM", "tripplanner": "the TripPlanner"}
PLANS = {
    "content.starter": "Starter",
    "content.growth": "Growth",
    "content.business": "Business",
    "content.enterprise": "Enterprise",
    "crm.core": "CRM Core",
    "crm.pro": "CRM Pro",
    "tripplanner.hosted": "TripPlanner Hosted",
    "tripplanner.pro": "TripPlanner Pro",
}
# "every <name> plan" for a "<product>.*" entry.
PRODUCT_PLAN_NAMES = {"content": "Content Studio", "crm": "CRM", "tripplanner": "TripPlanner"}
# The plans the page shows with a list price: the founding line names those the offer leaves out ("not on Starter").
# Enterprise is a negotiated contract, so it is not listed as left out.
LIST_PRICE_PLANS = ("content.starter", "content.growth", "content.business", "crm.core", "crm.pro",
                    "tripplanner.hosted", "tripplanner.pro")
LIST_TERMS = ("founding_eligible_plans", "combo_products")

# Self-hosted fonts (CSP font-src 'self'): (package under node_modules, file) copied to <out>/assets/fonts/<file>.
# site/assets/css/fonts.css names the same files; tools/check_site.py fails on a url() with no file behind it.
FONT_DIR = Path("assets/fonts")
FONT_FILES = (
    ("@fontsource/fahkwang", "fahkwang-latin-500-normal.woff2"),
    ("@fontsource/fahkwang", "fahkwang-latin-600-normal.woff2"),
    ("@fontsource/fahkwang", "fahkwang-latin-700-normal.woff2"),
    ("@fontsource/poppins", "poppins-latin-400-normal.woff2"),
    ("@fontsource/poppins", "poppins-latin-400-italic.woff2"),
    ("@fontsource/poppins", "poppins-latin-500-normal.woff2"),
    ("@fontsource/poppins", "poppins-latin-600-normal.woff2"),
    ("@fontsource/poppins", "poppins-latin-700-normal.woff2"),
    ("@fontsource/ibm-plex-mono", "ibm-plex-mono-latin-400-normal.woff2"),
    ("@fontsource/ibm-plex-mono", "ibm-plex-mono-latin-500-normal.woff2"),
)


class BuildError(Exception):
    """A content or template problem that must stop the build."""


def _plan_entry_ok(entry: object) -> bool:
    if not isinstance(entry, str):
        return False
    if entry.endswith(".*"):
        return entry[:-2] in PRODUCTS
    return entry in PLANS


def _check_list(path: Path, key: str, value: object, ok) -> None:
    if not isinstance(value, list) or not value:
        raise BuildError(f"{path}: terms.{key} must be a non-empty list, got {value!r}")
    if len(set(map(str, value))) != len(value):
        raise BuildError(f"{path}: terms.{key} lists an entry twice: {value!r}")
    bad = [v for v in value if not ok(v)]
    if bad:
        raise BuildError(f"{path}: terms.{key} has unknown entries: {bad!r}")


def load_pricing(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("currency") != "USD":
        raise BuildError(f"{path}: currency must be USD (the site shows USD only)")
    for group in ("content", "crm", "tripplanner", "terms"):
        values = data.get(group)
        if not isinstance(values, dict) or not values:
            raise BuildError(f"{path}: missing group '{group}'")
        for key, value in values.items():
            if group == "terms" and key in LIST_TERMS:
                continue
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise BuildError(f"{path}: {group}.{key} must be a whole positive number, got {value!r}")
    mode = data.setdefault("plan_fees_mode", "charge")
    if mode not in PLAN_FEES_MODES:
        raise BuildError(f"{path}: plan_fees_mode must be one of {', '.join(PLAN_FEES_MODES)}, got {mode!r}")
    terms = data["terms"]
    _check_list(path, "founding_eligible_plans", terms.get("founding_eligible_plans"), _plan_entry_ok)
    _check_list(path, "combo_products", terms.get("combo_products"), lambda v: isinstance(v, str) and v in PRODUCTS)
    crm = data["crm"]
    if "seats_min" not in crm:
        raise BuildError(f"{path}: crm.seats_min must be set (1 = no minimum)")
    if not crm["seats_min"] <= crm.get("seats_max", 0):
        raise BuildError(f"{path}: crm.seats_max must be set and not below crm.seats_min")
    contact = data.get("contact") or {}
    for key in ("email", "security_email", "legal_email"):
        if not EMAIL.fullmatch(str(contact.get(key, ""))):
            raise BuildError(f"{path}: contact.{key} is not an e-mail address")
    days = contact.get("reply_within_days")
    if days is not None and (isinstance(days, bool) or not isinstance(days, int) or days <= 0):
        raise BuildError(f"{path}: contact.reply_within_days must be a whole positive number or null, got {days!r}")
    if not str(contact.get("demo_subject", "")).strip():
        raise BuildError(f"{path}: contact.demo_subject is empty")
    return data


def _join(names: list[str], word: str = "and") -> str:
    if len(names) <= 1:
        return "".join(names)
    return f"{', '.join(names[:-1])} {word} {names[-1]}"


def _covered(plan_key: str, patterns: list[str]) -> bool:
    """The CIS rule (services/tenant_account/quote.py eligible()): exact key, or every plan of a product."""
    return any(p == plan_key or (p.endswith(".*") and plan_key.split(".")[0] == p[:-2]) for p in patterns)


def founding_plans(patterns: list[str]) -> str:
    """'Growth, Business, every CRM plan and every TripPlanner plan' from the eligible plan list, in list order."""
    names = [f"every {PRODUCT_PLAN_NAMES[p[:-2]]} plan" if p.endswith(".*") else PLANS[p] for p in patterns]
    return _join(names)


def founding_not_on(patterns: list[str]) -> str:
    """' (not on Starter)': the list-priced plans the founding offer leaves out, or '' when it covers them all."""
    left_out = [PLANS[k] for k in LIST_PRICE_PLANS if not _covered(k, patterns)]
    return f" (not on {_join(left_out, 'or')})" if left_out else ""


def combo_products(products: list[str]) -> str:
    """'Content Studio, the CRM and the TripPlanner' from the combo product list, in list order."""
    return _join([PRODUCTS[p] for p in products])


def context(pricing: dict) -> dict:
    """The placeholder values: the JSON groups plus the derived values."""
    ctx = {k: v for k, v in pricing.items() if not k.startswith("_")}
    contact = dict(ctx["contact"])
    contact["demo_mailto"] = f"mailto:{contact['email']}?subject={quote(contact['demo_subject'])}"
    ctx["contact"] = contact
    terms = pricing["terms"]
    derived = {
        "founding_plans": founding_plans(terms["founding_eligible_plans"]),
        "founding_not_on": founding_not_on(terms["founding_eligible_plans"]),
        "combo_products": combo_products(terms["combo_products"]),
    }
    derived["pricing_json"] = pricing_json(pricing, derived)
    days = contact.get("reply_within_days")
    if days is not None:
        derived["reply_within"] = f"{days} working day" if days == 1 else f"{days} working days"
    ctx["derived"] = derived
    return ctx


def pricing_json(pricing: dict, derived: dict) -> str:
    """The price file for the page script, HTML-escaped for a double-quoted data attribute.

    Braces are written as character references too, so the output never holds "{{" or "}}" (the placeholder check
    reads the rendered page); the browser decodes them in getAttribute().
    """
    data = {k: pricing[k] for k in ("currency", "content", "crm", "tripplanner", "terms", "plan_fees_mode")}
    data["text"] = {k: derived[k] for k in ("founding_plans", "founding_not_on", "combo_products")}
    text = html.escape(json.dumps(data, separators=(",", ":"), sort_keys=True), quote=True)
    return text.replace("{", "&#123;").replace("}", "&#125;")


def copy_fonts(fonts_root: Path, out: Path) -> list[Path]:
    """Copy FONT_FILES from the @fontsource packages into <out>/assets/fonts/."""
    written: list[Path] = []
    for package, name in FONT_FILES:
        src = fonts_root / package / "files" / name
        if not src.is_file():
            raise BuildError(f"font {package}/files/{name} is missing under {fonts_root} (run `npm ci` first)")
        dst = out / FONT_DIR / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        written.append(dst)
    return written


def lookup(ctx: dict, dotted: str):
    node = ctx
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted)
        node = node[part]
    if node is None or isinstance(node, (dict, list)):
        raise KeyError(dotted)  # an empty value, a group or a list term is never printed; lists go through derived.*
    return node


def plan_fees_blocks(text: str, mode: str, name: str = "<template>") -> str:
    """Keep the <!-- plan-fees:<mode> --> blocks of ``mode`` (their content), drop the other modes' blocks."""

    def keep(match: re.Match) -> str:
        if match.group(1) not in PLAN_FEES_MODES:
            raise BuildError(f"{name}: unknown plan-fees block {match.group(1)!r}")
        return match.group(2) if match.group(1) == mode else ""

    out = PLAN_FEES_BLOCK.sub(keep, text)
    if PLAN_FEES_MARK.search(out):
        raise BuildError(f"{name}: an unclosed or nested plan-fees block is left in the output")
    return out


def reply_blocks(text: str, days: int | None, name: str = "<template>") -> str:
    """Keep the content of the <!-- reply-within --> blocks when a reply time is set, drop the blocks when it is not."""
    out = REPLY_BLOCK.sub(lambda m: "" if days is None else m.group(1), text)
    if REPLY_MARK.search(out):
        raise BuildError(f"{name}: an unclosed or nested reply-within block is left in the output")
    return out


def seats_min_blocks(text: str, seats_min: int, name: str = "<template>") -> str:
    """Keep the content of the <!-- seats-min --> blocks when the CRM has a minimum above 1, drop the blocks at 1."""
    out = SEATS_MIN_BLOCK.sub(lambda m: m.group(1) if seats_min > 1 else "", text)
    if SEATS_MIN_MARK.search(out):
        raise BuildError(f"{name}: an unclosed or nested seats-min block is left in the output")
    return out


def render(text: str, ctx: dict, name: str = "<template>") -> str:
    text = plan_fees_blocks(text, ctx.get("plan_fees_mode", "charge"), name)
    text = reply_blocks(text, ctx["contact"].get("reply_within_days"), name)
    text = seats_min_blocks(text, ctx["crm"]["seats_min"], name)
    missing: list[str] = []

    def sub(match: re.Match) -> str:
        try:
            return str(lookup(ctx, match.group(1)))
        except KeyError:
            missing.append(match.group(1))
            return match.group(0)

    out = PLACEHOLDER.sub(sub, text)
    if missing:
        raise BuildError(f"{name}: unknown placeholder(s): {', '.join(sorted(set(missing)))}")
    if "{{" in out or "}}" in out:
        raise BuildError(f"{name}: a malformed placeholder is left in the output")
    return out


def clean_url_pages(out: Path) -> list[Path]:
    """The top-level pages of <out> that are also served without their .html suffix."""
    return sorted(p for p in out.glob(f"*{HTML_SUFFIX}") if p.is_file() and p.name not in NO_CLEAN_URL)


def write_clean_urls(out: Path) -> list[Path]:
    """Write <out>/<name> as a byte copy of <out>/<name>.html for every clean-address page."""
    written: list[Path] = []
    for page in clean_url_pages(out):
        dst = page.with_suffix("")
        if dst.exists():
            raise BuildError(f"{dst.name}: a file of that name already exists next to {page.name}")
        shutil.copyfile(page, dst)
        written.append(dst)
    return written


def build(site: Path, pricing_path: Path, out: Path, fonts_root: Path | None = None) -> list[Path]:
    """Build <out> from <site>. fonts_root None skips the fonts (unit tests); the CLI always passes node_modules."""
    ctx = context(load_pricing(pricing_path))
    if out.exists():
        shutil.rmtree(out)
    written: list[Path] = []
    for src in sorted(p for p in site.rglob("*") if p.is_file()):
        rel = src.relative_to(site)
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix == HTML_SUFFIX:
            dst.write_text(render(src.read_text(encoding="utf-8"), ctx, str(rel)), encoding="utf-8")
        else:
            shutil.copyfile(src, dst)
        written.append(dst)
    written += write_clean_urls(out)
    if fonts_root is not None:
        written += copy_fonts(fonts_root, out)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default=str(ROOT / "site"))
    ap.add_argument("--pricing", default=str(ROOT / "content" / "pricing.json"))
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--fonts", default=str(ROOT / "node_modules"), help="node_modules folder with the @fontsource packages")
    args = ap.parse_args(argv)
    try:
        written = build(Path(args.site), Path(args.pricing), Path(args.out), Path(args.fonts))
    except (BuildError, json.JSONDecodeError, OSError) as exc:
        print(f"build: {exc}", file=sys.stderr)
        return 1
    print(f"build: {len(written)} files written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
