#!/usr/bin/env python3
"""Draw the sitemap from sitemap.md as a tree inside architecture.html.

sitemap.md stays the source of truth: groups, screens, files, jobs, personas
come from the screen registry table, screen types from «3. Типи екранів».
States are not repeated here: they live in the registry table on the same page.

The tree replaces whatever sits between the markers
<!-- sitemap-tree --> and <!-- /sitemap-tree --> in architecture.html.

Usage:
    python3 scripts/sitemap_tree.py
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOB_RE = r"(Main|R\d|E\d|S\d)"


def strip_md(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s.replace("**", "").replace("`", "").strip()


def table_rows(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        if not line.startswith("|") or re.match(r"\|\s*-", line):
            continue
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def section(md: str, start: str, end: str) -> str:
    i = md.index(start)
    return md[i:md.index(end, i + len(start))]


def job_titles(md: str) -> dict[str, str]:
    """Short job titles from the traceability matrix rows: «[R1](…). Графік ліків не в голові»."""
    out = {}
    for m in re.finditer(r"^\| \[" + JOB_RE + r"\]\([^)]*\)\.\s*([^|]+)\|", md, re.M):
        out.setdefault(m.group(1), strip_md(m.group(2)))
    return out


def parse(md: str):
    screens, group = [], ""
    for row in table_rows(section(md, "| Група | Екран", "**Сироти:**"))[1:]:
        g, scr, file, jobs, who, _states = row
        group = strip_md(g) or group
        screens.append({
            "group": group,
            "name": re.split(r"[:·.]", strip_md(scr), maxsplit=1)[0].strip(),
            "main": "головний" in scr,
            "file": strip_md(file),
            "jobs": re.findall(r"\[" + JOB_RE + r"\]", jobs),
            "who": strip_md(who),
        })
    types, kind = {}, ""
    for row in table_rows(section(md, "### 3. Типи екранів", "### Перемикач"))[1:]:
        kind = strip_md(row[0]).split("—")[0].strip() or kind
        for f in re.findall(r"`(\w+\.html)`", row[1]):
            types[f] = kind
    return screens, types


def tree_html(screens, types, titles) -> str:
    esc = html.escape
    groups: dict[str, list] = {}
    for s in screens:
        groups.setdefault(s["group"], []).append(s)
    out = ['<ul class="sm-tree"><li><span class="sm-root">Kid Chart · PWA</span><ul>']
    for g, items in groups.items():
        out.append(f'<li><span class="sm-group">{esc(g)}</span><ul>')
        for s in items:
            kind = types.get(s["file"], "")
            chips = "".join(
                f'<span class="sm-job" title="{esc(titles.get(j, ""), quote=True)}"><b>{j}</b> {esc(titles.get(j, ""))}</span>'
                for j in s["jobs"])
            out.append(
                f'<li><div class="sm-screen{" main" if s["main"] else ""}"><div class="sm-head">'
                f'<strong>{esc(s["name"])}</strong> <code>{esc(s["file"])}</code>'
                + (' <span class="sm-tag primary">головний</span>' if s["main"] else "")
                + (f' <span class="sm-tag">{esc(kind.lower())}</span>' if kind else "")
                + f' <span class="sm-tag">{esc(s["who"])}</span></div>'
                f'<div class="sm-jobs">{chips}</div></div></li>')
        out.append("</ul></li>")
    out.append("</ul></li></ul>")
    return "".join(out)


def main():
    md = (ROOT / "sitemap.md").read_text(encoding="utf-8")
    screens, types = parse(md)
    tree = tree_html(screens, types, job_titles(md))
    page = ROOT / "architecture.html"
    src = page.read_text(encoding="utf-8")
    pat = re.compile(r"(<!-- sitemap-tree -->).*?(<!-- /sitemap-tree -->)", re.S)
    if not pat.search(src):
        sys.exit("architecture.html: markers <!-- sitemap-tree --> … <!-- /sitemap-tree --> not found")
    page.write_text(pat.sub(lambda m: f"{m.group(1)}\n{tree}\n{m.group(2)}", src), encoding="utf-8")
    print(f"sitemap tree: {len(screens)} screens in {len({s['group'] for s in screens})} groups")


if __name__ == "__main__":
    main()
