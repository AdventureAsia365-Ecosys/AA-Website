#!/usr/bin/env python3
"""Build the static site: copy site/ to the output folder and fill the {{...}} placeholders of every HTML file.

The page text lives in site/*.html. Values that are data, not copy, come from content/pricing.json: the prices, the
commercial terms and the contact address (they are kept by an administrator in the CIS admin; the JSON file is a
reviewed snapshot until the pricing page reads the public CIS plan endpoint at build time). A placeholder is a dotted
path into that JSON, for example {{content.starter}}, or one of the derived values below ({{derived.*}},
{{contact.demo_mailto}}).

Two terms are lists, copies of CIS list settings: terms.founding_eligible_plans (cis.billing.founding_eligible_plans:
plan keys, a "<product>.*" entry covers every plan of a product) and terms.combo_products (cis.billing.combo_products:
product keys). The page never names those plans or products itself: {{derived.founding_plans}},
{{derived.founding_not_on}} and {{derived.combo_products}} are written from the lists, so a change in the CIS admin is a
change of this file only.

The build fails (exit 1) on an unknown placeholder, on a placeholder left in the output, on a price that is not a
whole positive number and on a list term that is empty or names an unknown plan or product, so a typo never reaches
the live site.

Stdlib only, Python 3.9+. Usage:
  python3 tools/build.py [--out dist] [--site site] [--pricing content/pricing.json]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r"\{\{\s*([a-z0-9_.]+)\s*\}\}")
HTML_SUFFIX = ".html"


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
    terms = data["terms"]
    _check_list(path, "founding_eligible_plans", terms.get("founding_eligible_plans"), _plan_entry_ok)
    _check_list(path, "combo_products", terms.get("combo_products"), lambda v: isinstance(v, str) and v in PRODUCTS)
    contact = data.get("contact") or {}
    if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", str(contact.get("email", ""))):
        raise BuildError(f"{path}: contact.email is not an e-mail address")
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
    ctx["derived"] = {
        "crm_core_min": pricing["crm"]["core_per_seat"] * pricing["crm"]["seats_min"],
        "founding_plans": founding_plans(terms["founding_eligible_plans"]),
        "founding_not_on": founding_not_on(terms["founding_eligible_plans"]),
        "combo_products": combo_products(terms["combo_products"]),
    }
    return ctx


def lookup(ctx: dict, dotted: str):
    node = ctx
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted)
        node = node[part]
    if isinstance(node, (dict, list)):
        raise KeyError(dotted)  # a group or a list term is never printed as is; lists go through derived.*
    return node


def render(text: str, ctx: dict, name: str = "<template>") -> str:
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


def build(site: Path, pricing_path: Path, out: Path) -> list[Path]:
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
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default=str(ROOT / "site"))
    ap.add_argument("--pricing", default=str(ROOT / "content" / "pricing.json"))
    ap.add_argument("--out", default=str(ROOT / "dist"))
    args = ap.parse_args(argv)
    try:
        written = build(Path(args.site), Path(args.pricing), Path(args.out))
    except (BuildError, json.JSONDecodeError, OSError) as exc:
        print(f"build: {exc}", file=sys.stderr)
        return 1
    print(f"build: {len(written)} files written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
