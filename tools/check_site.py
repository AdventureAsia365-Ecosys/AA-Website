#!/usr/bin/env python3
"""Site rules that a generic HTML validator does not know. Runs on the built output (dist/) and on the repo.

HTML pages (every *.html of the output):
  lang          <html lang="en"> (the site is English only)
  noindex       <meta name="robots" content="noindex, nofollow"> until the legal pages exist
  csp           no inline <script> or <style>, no style="" attribute, no on*="" handler: the Content-Security-Policy
                allows scripts and styles from the site itself only
  links         every src / href is a site path, a #fragment or a mailto: to the contact address; no third-party
                origin (no font, analytics or script host), no plain http
  currency      USD only: no other currency name or sign, and prices written "<n> USD", never "$<n>"
  claims        none of the claims the commercial advisory forbids before they are true and approved: certification,
                compliance, SLA or uptime figures, penetration tests, testimonials, customer counts, unshipped features
  ids           no Linear issue id and no 12-digit AWS account id in the page
  logo          the header shows the real Adventure Asia logo file (LOGO, the same PNG as the CIS, Booking and
                Partner apps) next to the word "Partner", never a drawn placeholder mark
  missing       every site path the page loads or links (src, href) is a file of the output ("/" is index.html)
  legal-links   every page links the four legal pages by their clean address (LEGAL_PAGES: /privacy, /terms, /cookies,
                /security), in the footer of each page
  clean-urls    every top-level page other than index.html and 404.html has its clean-address copy (privacy.html ->
                privacy, same bytes), which the deploy uploads as HTML
Stylesheets (every *.css of the output except the kit copy):
  css-imports   no @import and no url() to another origin
  kit-tokens    no --aa-* definition outside the kit copy (root ADR 0016: the kit is the only place they are defined)
  missing       every url() to a site path is a file of the output (the self-hosted fonts are copied by the build)
Scripts (every *.js of the output):
  storage       no localStorage, sessionStorage, indexedDB or document.cookie: the footer says the site keeps nothing
                about the visitor ("no cookies, no trackers"), so a theme or any other choice is never remembered
  network       no fetch, XMLHttpRequest, WebSocket, EventSource or sendBeacon, and no http(s):// origin
                (connect-src 'none'; no third-party origin; the SVG / XLink namespace names are identifiers, allowed)
  csp           no eval / new Function / string timers, and no style="" written from a script (style-src 'self'
                refuses it; set styles through classes or el.style)
  security-txt  /.well-known/security.txt (when present) names mailto:<contact.security_email> and an Expires date that
                has not passed (RFC 9116: an expired file is ignored by reporters)
Repo:
  kit-lock      every kit file kit.lock.json pins (site/assets/kit/tokens.css, required, and tools/kit/axe-gate.mjs)
                matches its SHA-256, with a full AA-CIS-App commit as its ref

Exit 0 clean, 1 at least one finding (one line each), 2 usage error. Stdlib only.
Usage: python3 tools/check_site.py [dist] [--repo .] [--pricing content/pricing.json]
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT_COPY = Path("assets/kit/tokens.css")

OTHER_CURRENCY = re.compile(r"\b(VND|EUR|GBP|SGD|AUD|THB|JPY|dong)\b|[₫€£¥฿]", re.IGNORECASE)
DOLLAR_PRICE = re.compile(r"(?:US)?\$\s?\d")
FORBIDDEN_CLAIMS = [
    (re.compile(r"\bcertif(ied|ication|icate)\b", re.I), "certification claim"),
    (re.compile(r"\b(ISO|IEC)\s*/?\s*(IEC\s*)?\d{4,5}\b", re.I), "ISO standard claim"),
    (re.compile(r"\bSOC\s?[123]\b", re.I), "SOC report claim"),
    (re.compile(r"\b(GDPR|PDPL|HIPAA|PCI)\b", re.I), "regulation compliance claim"),
    (re.compile(r"\bcompliant\b|\bcompliance\b", re.I), "compliance claim"),
    (re.compile(r"\bSLA\b|\buptime\b|\b99[.,]\d", re.I), "service level claim"),
    (re.compile(r"\bpen(etration)?[- ]?test", re.I), "penetration test claim"),
    (re.compile(r"\btestimonial|\btrusted by\b|\bour (customers|clients) (say|love)\b", re.I), "social proof claim"),
    (re.compile(r"\b(over|more than)\s+\d[\d,]*\s+(agencies|tours|customers|clients)\b|\b\d[\d,]*\+\s", re.I),
     "count claim"),
    (re.compile(r"\bbook with (AA|Adventure Asia)\b", re.I), "unshipped feature (Book with AA)"),
    (re.compile(r"\bembed(dable)?\b|\bopen API\b|\bpublic API\b", re.I), "off-roadmap feature (embed / API)"),
    (re.compile(r"\bself[- ]?(serve|service|upgrade)\b|\bsign up now\b|\bfree trial\b", re.I),
     "self sign-up is not offered"),
]
LOGO = "/assets/img/adventure-asia-logo.png"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JS_RULES = [
    (re.compile(r"\b(localStorage|sessionStorage|indexedDB)\b"), "storage", "browser storage"),
    (re.compile(r"\bdocument\s*\.\s*cookie\b"), "storage", "a cookie"),
    (re.compile(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource)\s*\(|\bnew\s+(XMLHttpRequest|WebSocket|EventSource)\b"
                r"|\bsendBeacon\b|\bimport\s*\(\s*['\"]https?:"), "network", "a network call"),
    # XML namespace names (document.createElementNS) are identifiers, never loaded.
    (re.compile(r"https?://(?!www\.w3\.org/(2000/svg|1999/xlink)\b)", re.I), "network", "another origin"),
    (re.compile(r"\beval\s*\(|\bnew\s+Function\b|\bset(Timeout|Interval)\s*\(\s*['\"`]"), "csp", "eval-like code"),
    (re.compile(r"""style\s*=\s*\\?['"]|setAttribute\(\s*['"]style['"]|\.style\s*\.\s*cssText\b|insertAdjacentHTML\([^)]*style="""),
     "csp", "an inline style attribute"),
]
ISSUE_ID = re.compile(r"\bAA-\d+\b")
ACCOUNT_ID = re.compile(r"(?<!\d)\d{12}(?!\d)")
LINK_ATTRS = {"href", "src", "action", "srcset", "poster", "data"}
# The legal pages (slice 5), linked from the footer of every page by their clean address (tools/build.py writes the
# copy without .html; the deploy uploads it as HTML).
LEGAL_PAGES = ("/privacy", "/terms", "/cookies", "/security")
NO_CLEAN_URL = ("index.html", "404.html")


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[str] = []
        self.html_lang: str | None = None
        self.robots: list[str] = []
        self.inline_script = 0
        self.inline_style_tags = 0
        self.style_attrs = 0
        self.handlers: list[str] = []
        self._in_script_without_src = False
        self._skip_text = 0
        self.logo_imgs: list[dict[str, str]] = []
        self.brand_suffix = False
        self._in_brand_suffix = False
        self._brand_suffix_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.html_lang = a.get("lang")
        if tag == "meta" and a.get("name", "").lower() == "robots":
            self.robots.append(a.get("content", ""))
        if tag == "script":
            self._skip_text += 1
            if not a.get("src"):
                self._in_script_without_src = True
                self.inline_script += 1
        if tag == "style":
            self._skip_text += 1
            self.inline_style_tags += 1
        if "style" in a:
            self.style_attrs += 1
        for key in a:
            if key.startswith("on"):
                self.handlers.append(f"{tag}[{key}]")
        for key in LINK_ATTRS & a.keys():
            self.links.append(a[key])
        if tag == "img" and a.get("src") == LOGO:
            self.logo_imgs.append(a)
        if "brand-suffix" in a.get("class", "").split():
            self._in_brand_suffix = True

    def handle_endtag(self, tag: str) -> None:
        if self._in_brand_suffix and tag == "span":
            self._in_brand_suffix = False
            self.brand_suffix = self.brand_suffix or "".join(self._brand_suffix_text).strip() == "Partner"
            self._brand_suffix_text = []
        if tag in ("script", "style") and self._skip_text:
            self._skip_text -= 1
            self._in_script_without_src = False

    def handle_data(self, data: str) -> None:
        if self._in_brand_suffix:
            self._brand_suffix_text.append(data)
        if not self._skip_text:
            self.text.append(data)


def _link_ok(link: str, email: str) -> bool:
    link = link.strip()
    if link.startswith("mailto:"):
        return link[len("mailto:"):].split("?", 1)[0] == email
    if link.startswith("#"):
        return True
    if re.match(r"^[a-z][a-z0-9+.-]*:", link, re.I) or link.startswith("//"):
        return False  # any scheme or protocol-relative URL: another origin
    return True


def site_path(link: str) -> str | None:
    """The output file a site link names ("/" -> index.html), or None for a fragment, mailto: or another origin."""
    link = link.strip().split("#", 1)[0].split("?", 1)[0]
    if not link.startswith("/") or link.startswith("//"):
        return None
    rel = link.lstrip("/")
    return "index.html" if rel == "" else rel


def missing_files(name: str, links: list[str], dist: Path | None) -> list[str]:
    if dist is None:
        return []
    out: list[str] = []
    for link in sorted(set(links)):
        rel = site_path(link)
        if rel is not None and not (dist / rel).is_file():
            out.append(f"{name}: missing: {link!r} has no file in the output")
    return out


def check_html(path: Path, text: str, email: str, dist: Path | None = None) -> list[str]:
    page = Page()
    page.feed(text)
    page.close()
    out: list[str] = []
    name = str(path)
    if page.html_lang != "en":
        out.append(f"{name}: lang: <html lang> is {page.html_lang!r}, expected 'en'")
    if not any(re.fullmatch(r"\s*noindex\s*,\s*nofollow\s*", r, re.I) for r in page.robots):
        out.append(f"{name}: noindex: missing <meta name=\"robots\" content=\"noindex, nofollow\">")
    if page.inline_script:
        out.append(f"{name}: csp: {page.inline_script} inline <script> (use a file under assets/js/)")
    if page.inline_style_tags or page.style_attrs:
        out.append(f"{name}: csp: inline style ({page.inline_style_tags} <style>, {page.style_attrs} style=\"\")")
    for handler in page.handlers:
        out.append(f"{name}: csp: inline event handler {handler}")
    for link in page.links:
        if not _link_ok(link, email):
            out.append(f"{name}: links: {link!r} leaves the site (only site paths and mailto:{email})")
    visible = " ".join(" ".join(page.text).split())
    for m in OTHER_CURRENCY.finditer(visible):
        out.append(f"{name}: currency: {m.group(0)!r} (the site shows USD only)")
    for m in DOLLAR_PRICE.finditer(visible):
        out.append(f"{name}: currency: {m.group(0)!r} (write prices as '<n> USD')")
    for pattern, label in FORBIDDEN_CLAIMS:
        for m in pattern.finditer(visible):
            out.append(f"{name}: claims: {label}: {m.group(0)!r}")
    for m in ISSUE_ID.finditer(text):
        out.append(f"{name}: ids: issue id {m.group(0)} in the page")
    if ACCOUNT_ID.search(text):
        out.append(f"{name}: ids: a 12-digit number (AWS account id?) in the page")
    if not page.logo_imgs:
        out.append(f"{name}: logo: no <img src=\"{LOGO}\"> (the real Adventure Asia logo, as in the other apps)")
    for img in page.logo_imgs:
        if img.get("alt", "").strip() != "Adventure Asia":
            out.append(f"{name}: logo: the logo needs alt=\"Adventure Asia\"")
    if page.logo_imgs and not page.brand_suffix:
        out.append(f"{name}: logo: no <span class=\"brand-suffix\">Partner</span> next to the logo")
    linked = {link.strip().split("#", 1)[0].split("?", 1)[0] for link in page.links}
    for legal in LEGAL_PAGES:
        if legal not in linked:
            out.append(f"{name}: legal-links: no link to {legal} (the footer links every legal page)")
    out += missing_files(name, page.links, dist)
    return out


def check_clean_urls(dist: Path) -> list[str]:
    """Each top-level page other than index / 404 needs its clean-address copy, byte for byte."""
    out: list[str] = []
    for page in sorted(dist.glob("*.html")):
        if page.name in NO_CLEAN_URL:
            continue
        clean = page.with_suffix("")
        if not clean.is_file():
            out.append(f"{page.name}: clean-urls: {clean.name} is missing (tools/build.py writes it)")
        elif clean.read_bytes() != page.read_bytes():
            out.append(f"{page.name}: clean-urls: {clean.name} differs from {page.name}")
    return out


def check_js(path: Path, text: str) -> list[str]:
    """Rules for a page script; comments are ignored (the rules may be named in them)."""
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    code = re.sub(r"(?m)(^|[^:\\'\"])//[^\n]*", r"\1", code)
    out: list[str] = []
    for pattern, rule, label in JS_RULES:
        for m in pattern.finditer(code):
            out.append(f"{path}: {rule}: {label}: {m.group(0)!r}")
    return out


def check_logo_file(dist: Path) -> list[str]:
    f = dist / LOGO.lstrip("/")
    if not f.is_file():
        return [f"{LOGO}: logo: the logo file is missing from the output"]
    if not f.read_bytes().startswith(PNG_MAGIC):
        return [f"{LOGO}: logo: not a PNG file"]
    return []


def check_css(path: Path, text: str, dist: Path | None = None) -> list[str]:
    out: list[str] = []
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    if re.search(r"@import\b", code):
        out.append(f"{path}: css-imports: @import (link the stylesheet from the page instead)")
    for m in re.finditer(r"url\(\s*['\"]?([^)'\"]+)", code):
        if re.match(r"^([a-z][a-z0-9+.-]*:|//)", m.group(1), re.I) and not m.group(1).startswith("data:"):
            out.append(f"{path}: css-imports: url({m.group(1)}) loads from another origin")
    for m in re.finditer(r"(--aa-[\w-]+)\s*:", code):
        out.append(f"{path}: kit-tokens: {m.group(1)} defined outside the kit copy (use a --web-* variable)")
    out += missing_files(str(path), [m.group(1) for m in re.finditer(r"url\(\s*['\"]?([^)'\"]+)", code)], dist)
    return out


KIT_SOURCE_DIR = "frontend/app/_kit/core/"


def _check_kit_entry(repo: Path, lock_path: Path, i: int, entry: object) -> list[str]:
    """One pinned file of kit.lock.json: its fields, its AA-CIS-App commit, and the copy's SHA-256."""
    if not isinstance(entry, dict):
        return [f"{lock_path}: kit-lock: files[{i}] must be an object"]
    out: list[str] = []
    rel = str(entry.get("dest", ""))
    want = str(entry.get("file_sha256", ""))
    label = rel or f"files[{i}]"
    if not rel or not re.fullmatch(r"[0-9a-f]{64}", want):
        return [f"{lock_path}: kit-lock: {label}: dest and file_sha256 (64 hex) are required"]
    src = str(entry.get("source_path", ""))
    if not src.startswith(KIT_SOURCE_DIR) or Path(src).name != Path(rel).name:
        out.append(f"{lock_path}: kit-lock: {label}: source_path must be {KIT_SOURCE_DIR}{Path(rel).name}")
    if not re.fullmatch(r"[0-9a-f]{40}", str(entry.get("ref", ""))):
        out.append(f"{lock_path}: kit-lock: {label}: ref must be a full AA-CIS-App commit SHA")
    f = repo / rel
    if not f.is_file():
        out.append(f"{lock_path}: kit-lock: {rel} is missing")
        return out
    got = hashlib.sha256(f.read_bytes()).hexdigest()
    if got != want:
        out.append(f"{rel}: kit-lock: SHA-256 {got} differs from kit.lock.json (edit the kit in AA-CIS-App, then copy)")
    return out


def check_kit_lock(repo: Path) -> list[str]:
    """Every file kit.lock.json pins (the token copy is required) matches its SHA-256."""
    lock_path = repo / "kit.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{lock_path}: kit-lock: unreadable ({exc})"]
    files = lock.get("files") if isinstance(lock, dict) else None
    if not isinstance(files, list) or not files:
        return [f"{lock_path}: kit-lock: files (the list of pinned kit files) is required"]
    out: list[str] = []
    dests = [str(e.get("dest", "")) for e in files if isinstance(e, dict)]
    for dup in sorted({d for d in dests if d and dests.count(d) > 1}):
        out.append(f"{lock_path}: kit-lock: {dup} is pinned twice")
    if f"site/{KIT_COPY.as_posix()}" not in dests:
        out.append(f"{lock_path}: kit-lock: site/{KIT_COPY.as_posix()} (the token copy) must be pinned")
    for i, entry in enumerate(files):
        out += _check_kit_entry(repo, lock_path, i, entry)
    return out


def check_security_txt(dist: Path, email: str, today: dt.date | None = None) -> list[str]:
    f = dist / ".well-known" / "security.txt"
    if not f.is_file():
        return []
    text = f.read_text(encoding="utf-8")
    out: list[str] = []
    contacts = re.findall(r"(?mi)^Contact:\s*(\S+)\s*$", text)
    if f"mailto:{email}" not in contacts:
        out.append(f".well-known/security.txt: security-txt: no 'Contact: mailto:{email}' line")
    m = re.search(r"(?mi)^Expires:\s*(\d{4}-\d{2}-\d{2})T", text)
    if not m:
        out.append(".well-known/security.txt: security-txt: no 'Expires: <ISO date>T...' line")
    elif dt.date.fromisoformat(m.group(1)) <= (today or dt.date.today()):
        out.append(f".well-known/security.txt: security-txt: Expires {m.group(1)} has passed (set a new date)")
    return out


def check(dist: Path, repo: Path, pricing: Path) -> list[str]:
    contact = json.loads(pricing.read_text(encoding="utf-8"))["contact"]
    email = contact["email"]
    findings: list[str] = []
    pages = sorted(dist.rglob("*.html"))
    if not pages:
        findings.append(f"{dist}: no HTML page (run tools/build.py first)")
    for page in pages:
        findings += check_html(page.relative_to(dist), page.read_text(encoding="utf-8"), email, dist)
    for css in sorted(dist.rglob("*.css")):
        rel = css.relative_to(dist)
        if rel == KIT_COPY:
            continue
        findings += check_css(rel, css.read_text(encoding="utf-8"), dist)
    for js in sorted(dist.rglob("*.js")):
        findings += check_js(js.relative_to(dist), js.read_text(encoding="utf-8"))
    if pages:
        findings += check_logo_file(dist)
        findings += check_clean_urls(dist)
        findings += check_security_txt(dist, contact.get("security_email", email))
    built_kit = dist / KIT_COPY
    src_kit = repo / "site" / KIT_COPY
    if built_kit.is_file() and src_kit.is_file() and built_kit.read_bytes() != src_kit.read_bytes():
        findings.append(f"{KIT_COPY}: kit-lock: the built copy differs from site/{KIT_COPY}")
    findings += check_kit_lock(repo)
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dist", nargs="?", default=str(ROOT / "dist"))
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--pricing", default=str(ROOT / "content" / "pricing.json"))
    args = ap.parse_args(argv)
    dist = Path(args.dist)
    if not dist.is_dir():
        print(f"check_site: {dist} is not a folder (run tools/build.py first)", file=sys.stderr)
        return 2
    findings = check(dist, Path(args.repo), Path(args.pricing))
    for line in findings:
        print(line)
    print(f"check_site: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
