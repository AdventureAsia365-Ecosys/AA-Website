#!/usr/bin/env python3
"""Build the static site: copy site/ to the output folder and fill the {{...}} placeholders of every HTML file.

The page text lives in site/*.html. Values that are data, not copy, come from content/pricing.json: the prices, the
commercial terms and the contact address (they are kept by an administrator in the CIS admin; the JSON file is a
reviewed snapshot until the pricing page reads the public CIS plan endpoint at build time). A placeholder is a dotted
path into that JSON, for example {{content.starter}}, or one of the derived values below ({{derived.*}},
{{contact.demo_mailto}}).

The build fails (exit 1) on an unknown placeholder, on a placeholder left in the output, and on a price that is not a
whole positive number, so a typo never reaches the live site.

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


class BuildError(Exception):
    """A content or template problem that must stop the build."""


def load_pricing(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("currency") != "USD":
        raise BuildError(f"{path}: currency must be USD (the site shows USD only)")
    for group in ("content", "crm", "tripplanner", "terms"):
        values = data.get(group)
        if not isinstance(values, dict) or not values:
            raise BuildError(f"{path}: missing group '{group}'")
        for key, value in values.items():
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise BuildError(f"{path}: {group}.{key} must be a whole positive number, got {value!r}")
    contact = data.get("contact") or {}
    if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", str(contact.get("email", ""))):
        raise BuildError(f"{path}: contact.email is not an e-mail address")
    if not str(contact.get("demo_subject", "")).strip():
        raise BuildError(f"{path}: contact.demo_subject is empty")
    return data


def context(pricing: dict) -> dict:
    """The placeholder values: the JSON groups plus the derived values."""
    ctx = {k: v for k, v in pricing.items() if not k.startswith("_")}
    contact = dict(ctx["contact"])
    contact["demo_mailto"] = f"mailto:{contact['email']}?subject={quote(contact['demo_subject'])}"
    ctx["contact"] = contact
    ctx["derived"] = {
        "crm_core_min": pricing["crm"]["core_per_seat"] * pricing["crm"]["seats_min"],
    }
    return ctx


def lookup(ctx: dict, dotted: str):
    node = ctx
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted)
        node = node[part]
    if isinstance(node, dict):
        raise KeyError(dotted)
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
