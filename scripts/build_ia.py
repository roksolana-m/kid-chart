#!/usr/bin/env python3
"""Build ia.html — a read-only snapshot of the IA from sitemap.md and flows.md.

The markdown files stay the source of truth. This page shows:
  1. the sitemap as a tree, each screen with its file and jobs;
  2. every flow from flows.md rendered by Mermaid (dark theme, happy path in green);
  3. the traceability matrix with orphans highlighted.

Usage:
    python3 scripts/build_ia.py
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from flows_svg import FLOWS, parse_blocks  # noqa: E402  (happy paths live there)

JOB_RE = r"(Main|R\d|E\d|S\d)"


# ---------------------------------------------------------------- inline markdown
def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)

    def link(m):
        text, href = m.group(1), m.group(2)
        if href.startswith("sitemap.md") or href.startswith("flows.md"):
            href = "./" + href
        elif not re.match(r"(https?:|#|\./)", href):
            href = "./" + href
        return f'<a href="{html.escape(href, quote=True)}">{text}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, s)
    return s.replace("[?]", '<span class="q">[?]</span>')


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
    j = md.index(end, i + len(start))
    return md[i:j]


# ---------------------------------------------------------------- sitemap
def parse_sitemap(md: str):
    screens = []
    group = ""
    for row in table_rows(section(md, "| Група | Екран", "**Сироти:**"))[1:]:
        g, scr, file, jobs, who, states = row
        group = strip_md(g) or group
        name = re.split(r"[:·.]", strip_md(scr), maxsplit=1)[0].strip()
        screens.append({
            "group": group,
            "name": name,
            "main": "головний" in scr,
            "desc": strip_md(scr.split(":", 1)[1]) if ":" in scr else "",
            "file": strip_md(file),
            "jobs": re.findall(r"\[" + JOB_RE + r"\]", jobs),
            "who": strip_md(who),
            "states": [inline(x.strip()) for x in states.split(" · ") if x.strip()],
        })

    types = {}
    kind = ""
    for row in table_rows(section(md, "### 3. Типи екранів", "### Перемикач"))[1:]:
        k = strip_md(row[0]).split("—")[0].strip()
        kind = k or kind
        for f in re.findall(r"`(\w+\.html)`", row[1]):
            types[f] = kind

    def matrix(block):
        rows = table_rows(block)
        cols = rows[0][1:]
        out = []
        for r in rows[1:]:
            m = re.match(r"\[" + JOB_RE + r"\]\([^)]*\)\.\s*(.*)", r[0])
            out.append((m.group(1), strip_md(m.group(2)), dict(zip(cols, r[1:]))))
        return cols, out

    cols, rows = matrix(section(md, "### Матриця до виправлень", "**Чому саме ці клітинки:**"))
    _, after = matrix(section(md, "### Матриця після виправлень", "**Підсумок:**"))
    fixed = {code: (code, title, cells) for code, title, cells in after}
    rows = [fixed.get(code, (code, title, cells)) for code, title, cells in rows]

    actions = {}
    for row in table_rows(section(md, "### Jobs-сироти", "### Матриця після виправлень"))[1:]:
        m = re.search(r"\[" + JOB_RE + r"\]", row[0])
        actions[m.group(1)] = strip_md(row[2])
    return screens, types, cols, rows, actions


# ---------------------------------------------------------------- flows
DARK_CLASSDEF = {
    "empty": "fill:#3b3427,stroke:#c2b28f,color:#f3ead8",
    "error": "fill:#47271e,stroke:#d08a70,color:#f6e1d8",
    "loading": "fill:#1f2d3a,stroke:#86a6c2,color:#dde8f2",
    "ok": "fill:#1c3b32,stroke:#6cc0a3,color:#dcf2ea,stroke-width:2px",
    "dead": "fill:#2b2b2b,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e0e0e0",
}


def parse_flows(md: str):
    parsed = parse_blocks(md)
    flows = []
    for k, chunk in enumerate(re.split(r"\n## ", md)[1:]):
        if "```mermaid" not in chunk:
            continue
        title = chunk.splitlines()[0].strip()
        code = re.search(r"```mermaid\n(.*?)```", chunk, re.S).group(1)
        intro = chunk.split("\n\n")[1].strip()
        touches = re.findall(r"\*\*Дотики на happy-path:\*\*.*", chunk)
        states = re.search(r"\*\*Стани:\*\*\n((?:- .*\n?)+)", chunk)
        flows.append({"title": title, "code": code, "intro": intro, "touches": touches,
                      "states": [l[2:] for l in states.group(1).strip().splitlines()] if states else []})
    if len(flows) != len(parsed) or len(flows) != len(FLOWS):
        sys.exit("flows.md: number of mermaid blocks does not match scripts/flows_svg.py")
    for f, (_, edges, _), spec in zip(flows, parsed, FLOWS):
        happy = set(zip(spec["happy"], spec["happy"][1:]))
        idx = [i for i, (s, d, _) in enumerate(edges) if (s, d) in happy]
        code = f["code"]
        for name, style in DARK_CLASSDEF.items():
            code = re.sub(rf"classDef {name} .*", f"classDef {name} {style}", code)
        if idx:
            code = code.rstrip() + f"\n    linkStyle {','.join(map(str, idx))} stroke:#6cc0a3,stroke-width:3px\n"
        f["code"] = code
        f["slug"] = spec["slug"]
    return flows


# ---------------------------------------------------------------- page
def build():
    sitemap_md = (ROOT / "sitemap.md").read_text(encoding="utf-8")
    flows_md = (ROOT / "flows.md").read_text(encoding="utf-8")
    screens, types, cols, rows, actions = parse_sitemap(sitemap_md)
    flows = parse_flows(flows_md)
    titles = {code: title for code, title, _ in rows}

    base_css = re.search(r"<style>(.*?)</style>", (ROOT / "personas.html").read_text(encoding="utf-8"), re.S).group(1)

    # ---- tree
    groups: dict[str, list] = {}
    for s in screens:
        groups.setdefault(s["group"], []).append(s)
    tree = ['<ul class="tree"><li class="root"><span class="node-root">Kid Chart · PWA</span><ul>']
    for g, items in groups.items():
        tree.append(f'<li><span class="node-group">{html.escape(g)}</span><ul>')
        for s in items:
            kind = types.get(s["file"], "")
            jobs = "".join(
                f'<span class="job-chip" title="{html.escape(titles.get(j, ""), quote=True)}">'
                f'<b>{j}</b> {html.escape(titles.get(j, ""))}</span>' for j in s["jobs"])
            states = "".join(f"<li>{x}</li>" for x in s["states"])
            tree.append(
                f'<li><div class="screen{" main" if s["main"] else ""}">'
                f'<div class="screen-head"><strong>{html.escape(s["name"])}</strong>'
                f'<code>{html.escape(s["file"])}</code>'
                + (' <span class="tag primary">головний</span>' if s["main"] else "")
                + (f' <span class="tag">{html.escape(kind.lower())}</span>' if kind else "")
                + f' <span class="tag">{html.escape(s["who"])}</span></div>'
                f'<div class="jobs">{jobs}</div>'
                f'<details><summary>Стани ({len(s["states"])})</summary><ul class="states">{states}</ul></details>'
                f'</div></li>')
        tree.append("</ul></li>")
    tree.append("</ul></li></ul>")

    # ---- matrix with orphans
    def has(cells, c, strict=False):
        v = cells.get(c, "")
        return v == "x" if strict else bool(v)

    col_orphan = [c for c in cols if not any(has(cells, c) for _, _, cells in rows)]
    col_risk = [c for c in cols if c not in col_orphan and not any(has(cells, c, True) for _, _, cells in rows)]
    row_orphan = [code for code, _, cells in rows if not any(cells.values())]
    row_risk = [code for code, _, cells in rows if code not in row_orphan and "x" not in cells.values()]

    head = "".join(
        f'<th class="{"orphan" if c in col_orphan else "risk" if c in col_risk else ""}"><span>{c}</span></th>'
        for c in cols)
    body = []
    for code, title, cells in rows:
        cls = "orphan" if code in row_orphan else "risk" if code in row_risk else ""
        note = ""
        if code in row_orphan:
            note = f'<span class="flag orphan">сирота · {html.escape(actions.get(code, "без дії"))}</span>'
        elif code in row_risk:
            note = '<span class="flag risk">лише (x)</span>'
        tds = []
        for c in cols:
            v = cells.get(c, "")
            colcls = "orphan" if c in col_orphan else "risk" if c in col_risk else ""
            mark = '<span class="m-x">x</span>' if v == "x" else '<span class="m-px">(x)</span>' if v else ""
            tds.append(f'<td class="{colcls}">{mark}</td>')
        body.append(f'<tr class="{cls}"><th><b>{code}</b> {inline(title)}{note}</th>{"".join(tds)}</tr>')

    def names(lst):
        return ", ".join(f"<code>{x}</code>" for x in lst) or "немає"

    summary = (
        f'<div class="grid grid-2 stats">'
        f'<div class="card {"warn" if col_orphan else "key"}"><h4>Екрани-сироти</h4><p>{names(col_orphan)}</p>'
        f'<p class="small muted">Під ризиком, лише «(x)» без flow: {names(col_risk)}</p></div>'
        f'<div class="card warn"><h4>Jobs-сироти</h4><p>{names(row_orphan)}</p>'
        f'<p class="small muted">Лише «(x)», без flow: {names(row_risk)}</p></div></div>')

    # ---- flows
    flow_html = []
    for f in flows:
        states = "".join(f"<li>{inline(x)}</li>" for x in f["states"])
        touches = "".join(f"<p>{inline(t)}</p>" for t in f["touches"])
        flow_html.append(
            f'<section class="flow" id="{f["slug"]}"><h3>{inline(f["title"])}</h3>'
            f'<p class="small muted">{inline(f["intro"])}</p>{touches}'
            f'<div class="mermaid-wrap"><pre class="mermaid">{html.escape(f["code"], quote=False)}</pre></div>'
            f'<details class="flow-states"><summary>Стани й кінці flow</summary><ul>{states}</ul></details></section>')

    toc_flows = "".join(f'<a href="#{f["slug"]}">{html.escape(f["title"].split(".")[0])}</a>' for f in flows)
    page = f"""<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Kid Chart — знімок IA</title>
  <script src="./_nav/nav.js" data-root="./" defer></script>
  <style>{base_css}
    /* ia.html */
    .eyebrow {{ font: 600 12px/1 ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--muted); letter-spacing: 0.04em; text-transform: uppercase; margin: 0 0 8px; }}
    code {{ font: 12px/1.4 ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--surface-2); padding: 1px 5px; border-radius: 4px; }}
    .stats {{ margin: 16px 0; }}
    .stats .card p {{ margin: 0 0 6px; }}

    .tree, .tree ul {{ list-style: none; margin: 0; padding: 0; }}
    .tree ul {{ padding-left: 22px; }}
    .tree li {{ position: relative; margin: 0; padding: 6px 0 6px 22px; }}
    .tree li::before {{ content: ""; position: absolute; left: 0; top: 0; bottom: 0; border-left: 1px solid #c9ccc6; }}
    .tree li:last-child::before {{ bottom: auto; height: 24px; }}
    .tree li::after {{ content: ""; position: absolute; left: 0; top: 24px; width: 16px; border-top: 1px solid #c9ccc6; }}
    .tree > li {{ padding-left: 0; }}
    .tree > li::before, .tree > li::after {{ display: none; }}
    .node-root {{ display: inline-block; font-weight: 700; padding: 6px 12px; border-radius: 8px; background: var(--text); color: var(--bg); }}
    .node-group {{ display: inline-block; font-weight: 600; font-size: 13px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); padding-top: 14px; }}
    .screen {{ background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 10px 14px; max-width: 860px; }}
    .screen.main {{ border: 2px solid var(--accent); background: #f1f7f5; }}
    .screen-head {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px; }}
    .screen-head strong {{ font-size: 15px; }}
    .jobs {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 2px; }}
    .job-chip {{ font-size: 12px; line-height: 1.5; padding: 1px 8px; border-radius: 999px; background: var(--bg); border: 1px solid #b9d8cf; color: var(--text); }}
    .job-chip b {{ color: var(--accent); }}
    details {{ margin-top: 6px; }}
    summary {{ cursor: pointer; font-size: 12.5px; color: var(--muted); }}
    .states {{ font-size: 13px; margin: 6px 0 0; }}

    .flow {{ margin-top: 40px; }}
    .mermaid-wrap {{ background: #17191c; border: 1px solid #2c3035; border-radius: 12px; padding: 20px; margin: 14px 0 8px; overflow: auto; max-height: 85vh; }}
    .mermaid-wrap pre.mermaid {{ margin: 0; background: none; }}
    .mermaid-wrap pre.mermaid:not([data-processed]) {{ color: #9aa1a9; font: 12px/1.4 ui-monospace, monospace; white-space: pre; }}
    .mermaid-wrap svg {{ max-width: none !important; height: auto; }}
    .flow-states ul {{ font-size: 13.5px; margin-top: 6px; }}
    .mlegend {{ display: flex; flex-wrap: wrap; gap: 8px 16px; font-size: 13px; color: var(--muted); align-items: center; }}
    .sw {{ display: inline-block; width: 22px; height: 12px; border-radius: 3px; vertical-align: -1px; margin-right: 6px; border: 1px solid; }}

    table.trace {{ font-size: 12.5px; }}
    table.trace th, table.trace td {{ padding: 8px; }}
    table.trace thead th {{ writing-mode: vertical-rl; transform: rotate(180deg); white-space: nowrap; font: 500 12px ui-monospace, SFMono-Regular, Menlo, monospace; text-align: left; }}
    table.trace thead th:first-child {{ writing-mode: horizontal-tb; transform: none; font-family: inherit; }}
    table.trace td {{ text-align: center; min-width: 34px; }}
    table.trace tbody th {{ width: auto; min-width: 260px; font-weight: 400; }}
    table.trace tbody th b {{ color: var(--accent); margin-right: 4px; }}
    .m-x {{ font-weight: 700; color: var(--accent); }}
    .m-px {{ font-weight: 600; color: var(--accent-2); }}
    table.trace .orphan {{ background: #f8e7e4; }}
    table.trace thead th.orphan {{ background: #f1d2cc; color: var(--no); }}
    table.trace tr.orphan th {{ background: #f8e7e4; }}
    table.trace .risk {{ background: #fbf4ea; }}
    table.trace thead th.risk {{ background: #f4e4cc; color: var(--accent-2); }}
    table.trace tr.risk th {{ background: #fbf4ea; }}
    .flag {{ display: inline-block; margin-left: 8px; font-size: 11.5px; padding: 0 7px; border-radius: 999px; border: 1px solid; white-space: nowrap; }}
    .flag.orphan {{ color: var(--no); border-color: #e6c4c4; background: #fff; }}
    .flag.risk {{ color: var(--accent-2); border-color: #e3cba9; background: #fff; }}
  </style>
</head>
<body>
<main>

  <header>
    <p class="eyebrow">Знімок IA для перегляду</p>
    <h1>Інформаційна архітектура Kid Chart</h1>
    <p class="lead">Карта екранів, маршрути ключових jobs і трасування «job → екран» на одній сторінці. {len(screens)} екранів, {len(flows)} flows, {len(rows)} jobs.</p>
    <nav class="toc" aria-label="Зміст">
      <a href="#sitemap">1 · Sitemap</a>
      <a href="#flows">2 · Flows</a>
      <a href="#trace">3 · Матриця трасування</a>
    </nav>
    <div class="card warn" style="margin-top:24px">
      <h4>Звідки ця сторінка</h4>
      <p class="small">Знімок зібрано скриптом <code>scripts/build_ia.py</code> з <a href="./sitemap.md">sitemap.md</a> (карта екранів) і <a href="./flows.md">flows.md</a> (маршрути). Джерело правди — markdown: правиш його, перезбираєш сторінку. Детальна версія з поясненнями й діаграмами із зумом — <a href="./architecture.html">architecture.html</a>. Позначка <span class="q">[?]</span> — припущення, яке ще треба перевірити.</p>
    </div>
  </header>

  <h2 id="sitemap"><span class="num">1</span>Sitemap</h2>
  <p class="muted">Групи екранів з реєстру <a href="./sitemap.md#екрани">sitemap.md → Екрани</a>. Біля кожного екрана — файл, тип у навігації, для кого і jobs, які він закриває. Стани живуть у тому самому файлі, а не на окремих екранах.</p>
  {"".join(tree)}

  <h2 id="flows"><span class="num">2</span>Flows</h2>
  <p class="muted">Усі flows з <a href="./flows.md">flows.md</a>, як є, рендерить Mermaid. Діаграма прокручується в рамці.</p>
  <div class="mlegend">
    <span><span class="sw" style="background:#1c3b32;border-color:#6cc0a3"></span>успіх</span>
    <span><span class="sw" style="background:#2b2b2b;border-color:#9a9a9a;border-style:dashed"></span>тупик</span>
    <span><span class="sw" style="background:#3b3427;border-color:#c2b28f"></span>empty</span>
    <span><span class="sw" style="background:#47271e;border-color:#d08a70"></span>error</span>
    <span><span class="sw" style="background:#1f2d3a;border-color:#86a6c2"></span>loading</span>
    <span><span class="sw" style="background:#6cc0a3;border-color:#6cc0a3;height:3px"></span>happy path</span>
  </div>
  <nav class="toc" aria-label="Flows">{toc_flows}</nav>
  {"".join(flow_html)}

  <h2 id="trace"><span class="num">3</span>Матриця трасування</h2>
  <p class="muted">З <a href="./sitemap.md#трасування">sitemap.md → Трасування</a>, рядки E2 і E4 — після виправлень. <span class="m-x">x</span> — екран бере участь у закритті job, це видно у flow. <span class="m-px">(x)</span> — за описом, flow ще немає. <span class="flag orphan">червоне</span> — сирота: жодної позначки. <span class="flag risk">бурштинове</span> — тримається лише на «(x)».</p>
  {summary}
  <div class="table-wrap"><table class="trace"><thead><tr><th>Job</th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>

  <footer class="page">
    Джерела: <a href="./sitemap.md">sitemap.md</a>, <a href="./flows.md">flows.md</a> · Jobs: <a href="./jtbd.md">jtbd.md</a> · Персони: <a href="./personas.md">personas.md</a> · Бриф: <a href="./CLAUDE.md">CLAUDE.md</a>
  </footer>

</main>
<script type="module">
  import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
  mermaid.initialize({{ startOnLoad: false, theme: "dark", securityLevel: "strict",
    flowchart: {{ useMaxWidth: false, htmlLabels: true }},
    themeVariables: {{ fontSize: "14px", background: "#17191c" }} }});
  await mermaid.run({{ querySelector: "pre.mermaid" }});
</script>
</body>
</html>
"""
    (ROOT / "ia.html").write_text(page, encoding="utf-8")
    print(f"ia.html: {len(screens)} screens, {len(flows)} flows, {len(rows)} jobs; "
          f"orphan screens {col_orphan or '-'}, risk {col_risk}, orphan jobs {row_orphan}, only (x) {row_risk}")


if __name__ == "__main__":
    build()
