"""The website states the current release facts: Glide runs on Mac, Windows and Linux.

AI answers quote these pages, so a page that still reads "macOS only" or names an old
release as the newest gets repeated as fact.
"""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The site source; the public repo has no scripts/, it serves the same pages from docs/
# with {{REPO_URL}} filled in.
SITE = ROOT / "scripts" / "public" / "site"
if not SITE.is_dir():
    SITE = ROOT / "docs"
REPO_URL = r"(?:\{\{REPO_URL\}\}|https://github\.com/[\w.-]+/[\w.-]+)"

# The vendor app's name in page paths, split so the public export's renames leave it as is.
VENDOR = "sky" + "dive"

# Pages that compare Glide with other products: their first paragraph answers
# what Glide is and where it runs.
ANSWER_FIRST = [
    f"best-openai-{VENDOR}-alternatives/index.html",
    "glide-vs-opensky/index.html",
    f"glide-vs-openai-{VENDOR}/index.html",
    f"openai-{VENDOR}-alternative-windows/index.html",
    f"openai-{VENDOR}-alternative-linux/index.html",
]

# Phrases from before v0.3.0 that would tell a reader Glide is Mac-only or out of date.
STALE = [
    "Glide runs on macOS today",
    "Glide runs on macOS 14 or later, and Windows",
    "in preview from v0.2.0",
    "v0.2.0 adds",
    "1,200+",
    "190+ forks",
    "Glide is built from source today",
    # Star and fork counts from 17 Dec 2026: Glide, Opensky, DeskDive.
    "24,000+",
    "4,300+ forks",
    "4,400+ stars",
    "2,000+ stars, 226 forks",
]

# A star or fork count, such as "38,000+ GitHub stars" or "530+ forks".
COUNT = re.compile(r"\b\d[\d,]*(\+?)\s+(?:GitHub\s+)?(?:stars|forks)\b")
# "As of 21 Dec 2026" or "(21 Dec 2026)".
DATED = re.compile(r"(?:\b[Aa]s of |\()\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d\d\b")
# How far, in page text without tags, a count may sit from its date: the same
# sentence, or a table row under a dated caption.
NEAR = 1500


def pages():
    return sorted(SITE.rglob("*.html")) + [SITE / "llms.txt"]


def test_no_page_repeats_pre_release_platform_facts():
    found = [
        f"{p.relative_to(SITE)}: {phrase}"
        for p in pages()
        for phrase in STALE
        if phrase in p.read_text(encoding="utf-8")
    ]
    assert found == []


def test_star_and_fork_counts_are_rounded_down_with_a_plus_and_dated():
    """Counts move daily, so each one reads as a floor ("4,900+") with a date near it."""
    bare, undated = [], []
    for p in pages():
        # A space for each tag, so table cells do not run together ("forks39,000+").
        text = re.sub(r"<[^>]+>", " ", p.read_text(encoding="utf-8"))
        for m in COUNT.finditer(text):
            where = f"{p.relative_to(SITE)}: {m.group(0)}"
            if not m.group(1):
                bare.append(where)
            if not DATED.search(text[max(0, m.start() - NEAR) : m.end() + NEAR]):
                undated.append(where)
    assert bare == []
    assert undated == []


def test_comparison_pages_answer_first_with_all_three_platforms():
    for rel in ANSWER_FIRST:
        text = (SITE / rel).read_text(encoding="utf-8")
        after_h1 = text.split("</h1>", 1)[1]
        first = re.search(r"<p[^>]*>(.*?)</p>", after_h1, re.S).group(1)
        assert "Glide" in first, rel
        assert "Mac, Windows and Linux" in first, rel


def test_home_page_has_a_dated_whats_new_linking_the_release():
    text = (SITE / "index.html").read_text(encoding="utf-8")
    section = text.split('id="whats-new"', 1)[1].split("<h2", 1)[0]
    assert "v0.6.0" in text.split('id="whats-new"', 1)[1][:80]
    assert "30 Dec 2026" in section
    assert re.search(REPO_URL + r"/releases/tag/v0\.6\.0", section)


def test_llms_txt_says_glide_is_not_macos_only():
    text = (SITE / "llms.txt").read_text(encoding="utf-8")
    assert "Mac, Windows and Linux" in text.split("\n\n", 2)[1]
    assert "not macOS only" in text


def test_json_ld_parses_and_every_faq_question_is_on_the_page():
    """Structured data is valid JSON, and each FAQ entry is also a visible question."""
    for p in sorted(SITE.rglob("index.html")):
        text = p.read_text(encoding="utf-8")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            data = json.loads(block)
            for node in data.get("@graph", [data]):
                if node.get("@type") != "FAQPage":
                    continue
                shown = re.findall(r"<h3>(.*?)</h3>", text)
                for q in node["mainEntity"]:
                    assert html.escape(q["name"], quote=False) in shown, f"{p.relative_to(SITE)}: {q['name']}"


def test_narrow_tables_label_every_cell_for_the_stacked_phone_layout():
    """On phones the narrow tables stack, so each body cell carries its column name."""
    for p in sorted(SITE.rglob("*.html")):
        text = p.read_text(encoding="utf-8")
        for wrapper, attrs, table in re.findall(r'<div class="([^"]*)">\s*<table([^>]*)>(.*?)</table>', text, re.S):
            if "compare" in attrs or "<thead>" not in table:
                continue
            assert "stack" in wrapper.split(), p.relative_to(SITE)
            tbody = table.split("<tbody>", 1)[1]
            cells = re.findall(r"<td\b[^>]*>", tbody)
            assert cells and all("data-label=" in c for c in cells), p.relative_to(SITE)
