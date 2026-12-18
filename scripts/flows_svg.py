#!/usr/bin/env python3
"""Redraw the four user flows from flows.md as editorial SVG (diagram-design skill).

flows.md stays the source of truth: nodes, labels, edges and states are parsed
from its Mermaid blocks. This file only adds layout (grid cell per node), the
routing of each connector and the happy path, which is drawn in green.

Usage:
    python3 scripts/flows_svg.py            # rewrite the diagrams in architecture.html
    python3 scripts/flows_svg.py --preview DIR   # also write one standalone HTML per flow
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- tokens
PAPER = "#ffffff"
INK = "#1d1f21"
MUTED = "#5f6670"
SOFT = "#8a9099"
RULE = "#e2e2de"
GREEN = "#2b7563"
GREEN_TINT = "#eef6f3"
FONT_SANS = "'Geist', ui-sans-serif, system-ui, sans-serif"
FONT_MONO = "'Geist Mono', ui-monospace, monospace"

KIND = {
    #          fill        stroke                 dash    tag         tag colour
    "screen":  ("#ffffff", INK,                   None,   "ЕКРАН",    INK),
    "state":   ("#f7f7f5", "#b9bdc2",             None,   None,       None),
    "loading": ("#eef2f6", "#8ea2b5",             None,   "LOADING",  "#4c6378"),
    "empty":   ("#f7f3ea", "#b3a88f",             None,   "EMPTY",    "#6e6350"),
    "error":   ("#f8ebe5", "#b88a76",             None,   "ERROR",    "#8a4f39"),
    "event":   ("#f5f5f3", "#b9bdc2",             None,   "ПОДІЯ",    MUTED),
    "ok":      (GREEN_TINT, GREEN,                None,   "УСПІХ",    GREEN),
    "dead":    ("#f4f4f4", "#8c8c8c",             "4,3",  "ТУПИК",    "#5c5c5c"),
    "dec":     ("#ffffff", INK,                   None,   None,       None),
}
PREFIX = {"error:": "error", "loading:": "loading", "empty:": "empty",
          "тупик:": "dead", "тупик для файлу:": "dead", "успіх:": "ok"}

# ---------------------------------------------------------------- geometry
W = 200            # node width
COL = 280          # column pitch (80px gutter)
ROW_GAP = 48       # vertical gap between rows
MARGIN = 56
NAME_PX = 13
LINE_H = 17
TAG_H = 14
LABEL_PX = 10
R = 8              # elbow radius
TIP = 18           # decision point inset


def text_w(s: str, px: float) -> float:
    wide = set("ЖШЩЮЫМДФжшщюымдфWMmw«»—")
    narrow = set("іїІЇ,.:;!'’ ()ljtfr")
    w = 0.0
    for ch in s:
        w += 0.86 if ch in wide else 0.36 if ch in narrow else 0.6
    return w * px


def wrap(s: str, width: float, px: float) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for wd in words:
        cand = f"{cur} {wd}".strip()
        if text_w(cand, px) <= width or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def mono_w(s: str, px: float, spacing: float = 0.06) -> float:
    return len(s) * px * (0.62 + spacing)


# ---------------------------------------------------------------- parse mermaid
NODE_RE = re.compile(r'([A-Za-z][\w]*)\s*(\(\[|\(|\[|\{)"(.*?)"(\]\)|\)|\]|\})')


def parse_blocks(md: str):
    blocks = re.findall(r"```mermaid\n(.*?)```", md, re.S)
    flows = []
    for b in blocks:
        nodes, edges, classes = {}, [], {}
        for raw in b.splitlines():
            line = raw.strip()
            if not line or line.startswith(("flowchart", "classDef")):
                continue
            if line.startswith("class "):
                ids, kind = line[6:].rsplit(" ", 1)
                for i in ids.split(","):
                    classes[i.strip()] = kind
                continue
            for m in NODE_RE.finditer(line):
                nid, opn, label, _ = m.groups()
                shape = {"([": "event", "(": "state", "[": "screen", "{": "dec"}[opn]
                nodes[nid] = (shape, label)
            stripped = NODE_RE.sub(lambda m: m.group(1), line)
            em = re.match(r"(\w+)\s*-->\s*(?:\|([^|]*)\|\s*)?(\w+)$", stripped)
            if em:
                edges.append((em.group(1), em.group(3), (em.group(2) or "").strip()))
        flows.append((nodes, edges, classes))
    return flows


def node_kind(shape: str, label: str, cls: str | None) -> tuple[str, str]:
    low = label.lower()
    for p, k in PREFIX.items():
        if low.startswith(p):
            rest = label[len(p):].strip()
            return k, rest[:1].upper() + rest[1:]
    if shape == "dec":
        return "dec", label
    if cls in ("ok", "dead"):
        return cls, label
    return shape, label


# ---------------------------------------------------------------- layout specs
# Each flow: grid cell per node (col, row), happy path, and routes.
# Route grammar: "EXIT[:via,via...]>ENTER". Sides T/B/L/R. Vias alternate the
# free coordinate, starting with the exit orientation:
#   yN  centre y of row N      gyN[+-k] gutter under row N
#   xN  centre x of column N   gxN[+-k] gutter right of column N
FLOWS = [
    {
        "slug": "flow-main",
        "title": "Main job. Розуміти, що змінилось, щоб відповідати лікарю фактами",
        "desc": "Флоучарт: Олена відкриває зведення за період до алерголога і показує його лікарю; зеленим позначено happy path від запуску до успіху, решта гілок ведуть до станів empty, error і тупиків.",
        "grid": {
            "M0": (0, 0), "M1": (0, 1),
            "M2": (0, 2), "M3": (1, 2), "M4": (2, 2), "M40": (3, 2),
            "M5": (0, 3), "M41": (3, 3), "M42": (4, 3),
            "M6": (0, 4), "M7": (1, 4), "MX1": (3, 4), "M43": (-2, 4), "M44": (-3, 4), "M45": (-4, 4),
            "M8": (0, 5), "M10": (1, 5),
            "M9": (0, 6), "M11": (1, 6), "M12": (2, 6),
            "M14": (0, 7), "MR3": (2, 7),
            "M15": (0, 8), "M16": (1, 8), "M17": (2, 8),
            "M18": (2, 9), "M19": (3, 9),
            "M20": (0, 10), "M21": (-1, 10), "MOK2": (-2, 10),
            "M46": (0, 11), "M47": (1, 11),
            "M23": (0, 12), "M22": (1, 12),
            "M24": (1, 13), "M25": (2, 13),
            "M30": (0, 14), "M29": (1, 14), "M26": (2, 14), "M27": (3, 14),
            "M31": (0, 15), "M32": (-1, 15), "MOK3": (1, 15), "M28": (2, 15),
            "M33": (-1, 16), "M49": (-2, 16),
            "M34": (0, 17), "M48": (-1, 17), "M35": (1, 17),
            "M36": (1, 18), "M38": (2, 18),
            "MOK": (0, 19), "M37": (1, 19), "M39": (2, 19),
        },
        "happy": ["M0", "M1", "M2", "M5", "M6", "M8", "M9", "M14", "M15", "M20", "M46", "M23",
                  "M30", "M31", "M34", "MOK"],
        "routes": {
            ("M4", "M5"): "B:gy2>T",
            ("M42", "M1"): "T:y1>R",
            ("M7", "M5"): "T:y3>R",
            ("M43", "M44"): "L>R",
            ("M44", "M5"): "T:y3>L",
            ("M45", "M43"): "B:gy4,x-2>B",
            ("M11", "M14"): "B:gy6>T",
            ("M19", "M17"): "T:y8>R",
            ("M19", "M10"): "R:gx3,y5>R",
            ("M18", "M20"): "L>T",
            ("M21", "M17"): "T:gy8>B",
            ("M47", "M23"): "B:gy11>T",
            ("M28", "M22"): "R:gx3>R",
            ("M25", "M22"): "T>R",
            ("M27", "M25"): "T:y13>R",
            ("M29", "M30"): "L>R",
            ("M30", "M22"): "T:gy12>B",
            ("M48", "M34"): "R>L",
            ("M49", "M34"): "B:gy17>B",
            ("M37", "MOK"): "L>R",
            ("M39", "M37"): "L>R",
            ("M39", "MOK"): "B:gy19>B",
        },
    },
    {
        "slug": "flow-r1",
        "title": "R1. Не тримати графік ліків у голові",
        "desc": "Флоучарт: Олена отримує нагадування і відмічає дозу антигістамінного засобу як дану чи пропущену; зеленим позначено happy path, решта гілок ведуть до станів empty, error і тупиків.",
        "grid": {
            "R0": (0, 0), "R1": (0, 1), "R2": (1, 1), "R3": (1, 2), "R4": (2, 2), "R5": (2, 3), "RX1": (3, 3),
            "R6": (0, 2), "R7": (0, 3), "R8": (0, 4), "R9": (0, 5),
            "R10": (-1, 5), "R11": (-1, 6), "ROK2": (-1, 7), "R28": (-2, 6), "R12": (-2, 7), "R13": (-2, 8), "R14": (-3, 8),
            "R15": (0, 6), "R16": (1, 6), "R29": (2, 6), "ROK3": (3, 6),
            "R17": (0, 7), "R19": (1, 7), "R30": (2, 7),
            "R18": (0, 8), "R20": (0, 9), "R21": (0, 10),
            "R22": (1, 10), "R23": (2, 10), "R31": (3, 10), "RX2": (3, 11),
            "R24": (0, 11), "R25": (0, 12), "ROK": (0, 13),
        },
        "happy": ["R0", "R1", "R6", "R7", "R8", "R9", "R15", "R17", "R18", "R20", "R21", "R24", "R25", "ROK"],
        "routes": {
            ("R3", "R6"): "L>R",
            ("R4", "R2"): "T:y1>R",
            ("R5", "R8"): "B:gy3>T",
            ("R7", "R5"): "R>L",
            ("R9", "R10"): "L>R",
            ("R11", "R28"): "L>R",
            ("R13", "R14"): "L>R",
            ("R14", "R12"): "T:y7>L",
            ("R14", "R28"): "L:gx-4,y6>L",
            ("R13", "R8"): "B:gy8,gx-4-14,y4>L",
            ("R30", "R17"): "T:gy6>T",
            ("R19", "R20"): "B:y9>R",
            ("R23", "R24"): "B:gy10>T",
            ("R25", "R30"): "R:gx1,y7>L",
        },
    },
    {
        "slug": "flow-r2",
        "title": "R2. Зафіксувати симптом, поки він є",
        "desc": "Флоучарт: Олена однією рукою фотографує новий висип Соломії і бачить серію фото в Стрічці; зеленим позначено happy path, решта гілок ведуть до станів empty, error і тупика.",
        "grid": {
            "S0": (0, 0), "S1": (0, 1), "S2": (0, 2), "S23": (0, 3), "S24": (1, 3), "S3": (0, 4),
            "S4": (0, 5), "S5": (1, 5),
            "S7": (0, 6), "S6": (1, 6), "S8": (2, 6),
            "S11": (0, 7), "S25": (-1, 7), "S9": (2, 7), "S10": (3, 7),
            "S12": (0, 8), "S13": (0, 9), "S14": (1, 9),
            "S16": (0, 10), "S15": (1, 10), "S26": (2, 10), "SX1": (3, 10),
            "S19": (0, 11), "S20": (1, 11), "SOK2": (1, 12),
            "S21": (0, 12), "S22": (0, 13), "SOK": (0, 14),
        },
        "happy": ["S0", "S1", "S2", "S23", "S3", "S4", "S7", "S11", "S12", "S13", "S16", "S19", "S21", "S22", "SOK"],
        "routes": {
            ("S24", "S3"): "B:y4>R",
            ("S6", "S7"): "L>R",
            ("S10", "S8"): "T:y6>R",
            ("S10", "S1"): "R:gx3,y1>R",
            ("S9", "S12"): "B:gy7>T",
            ("S11", "S25"): "L>R",
            ("S25", "S7"): "T:y6>L",
            ("S25", "S8"): "L:gx-2,gy4,x2>T",
            ("S15", "S16"): "L>R",
        },
    },
    {
        "slug": "flow-r3",
        "title": "R3. Не загубити результат візиту",
        "desc": "Флоучарт: Олена після прийому записує візит до алерголога з фото висновку, новими ліками й наступним візитом; зеленим позначено happy path, решта гілок ведуть до станів empty, error і тупика.",
        "grid": {
            "V0": (0, 0), "V1": (0, 1), "V2": (0, 2), "V4": (1, 2),
            "V3": (0, 3), "V5": (1, 3), "V5a": (2, 3),
            "V5b": (2, 4), "V5c": (3, 4),
            "V6": (0, 5),
            "V7": (0, 6), "V8": (1, 6),
            "V9": (0, 7),
            "V28": (0, 8),
            "V30": (0, 9), "V31": (-1, 9),
            "V10": (0, 10),
            "V11": (0, 11), "V32": (-1, 11),
            "V12": (0, 12), "V29": (-1, 12),
            "V13": (1, 13), "V14": (2, 13), "V15": (3, 13),
            "V16": (0, 14), "V18": (-1, 14), "V19": (1, 14),
            "V17": (0, 15),
            "V20": (0, 16), "V21": (-1, 16),
            "V22": (0, 17),
            "V23": (0, 18), "V24": (1, 18), "V25": (2, 18), "V33": (3, 18),
            "V26": (0, 19), "VX1": (3, 19),
            "V27": (0, 20), "VOK": (0, 21),
        },
        "happy": ["V0", "V1", "V2", "V3", "V6", "V7", "V9", "V28", "V30", "V10", "V11", "V12", "V16", "V17",
                  "V20", "V22", "V23", "V26", "V27", "VOK"],
        "routes": {
            ("V5", "V6"): "B:gy3>T",
            ("V5c", "V5a"): "T:y3>R",
            ("V5b", "V6"): "B:y5>R",
            ("V8", "V28"): "B:gy7>T",
            ("V28", "V29"): "L:gx-2>L",
            ("V31", "V29"): "L:gx-2-14>L",
            ("V32", "V10"): "T:y10>L",
            ("V12", "V13"): "R>T",
            ("V15", "V13"): "T:gy12>T",
            ("V14", "V16"): "B:gy13>T",
            ("V15", "V16"): "B:gy13+14>T",
            ("V16", "V18"): "L>R",
            ("V20", "V21"): "L>R",
            ("V21", "V17"): "T:y15>L",
            ("V21", "V18"): "T>B",
            ("V18", "V22"): "L:gx-2>L",
            ("V19", "V22"): "B>R",
            ("V25", "V26"): "B:gy18>T",
        },
    },
]


# ---------------------------------------------------------------- build
class Node:
    def __init__(self, nid, kind, label, col, row):
        self.id, self.kind, self.label, self.col, self.row = nid, kind, label, col, row
        inner = W - (2 * TIP + 20 if kind == "dec" else 24)
        self.lines = wrap(label, inner, NAME_PX)
        tag = KIND[kind][3]
        self.h = len(self.lines) * LINE_H + 22 + (TAG_H + 4 if tag else 0)
        if kind == "dec":
            self.h = max(self.h, 56)
        self.h = int(-(-self.h // 4) * 4)
        self.w = W
        self.x = self.y = 0.0

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2


def build(spec, nodes_src, edges_src, classes):
    grid = spec["grid"]
    missing = set(nodes_src) - set(grid)
    if missing:
        sys.exit(f"{spec['slug']}: no grid cell for {sorted(missing)}")
    nodes = {}
    for nid, (shape, label) in nodes_src.items():
        kind, text = node_kind(shape, label, classes.get(nid))
        c, r = grid[nid]
        nodes[nid] = Node(nid, kind, text, c, r)
    cols = sorted({n.col for n in nodes.values()})
    rows = sorted({n.row for n in nodes.values()})
    cmin = cols[0]
    row_h = {r: max(n.h for n in nodes.values() if n.row == r) for r in rows}
    row_top, y = {}, MARGIN
    for r in range(rows[0], rows[-1] + 1):
        row_top[r] = y
        y += row_h.get(r, 40) + ROW_GAP
    height = y - ROW_GAP + MARGIN
    width = MARGIN * 2 + (cols[-1] - cmin) * COL + W
    colx = lambda c: MARGIN + (c - cmin) * COL + W / 2
    rowy = lambda r: row_top[r] + row_h[r] / 2
    for n in nodes.values():
        n.x = colx(n.col) - W / 2
        n.y = rowy(n.row) - n.h / 2

    def coord(tok: str) -> float:
        m = re.match(r"(gy|gx|y|x)(-?\d+)([+-]\d+)?$", tok)
        kind, idx, off = m.group(1), int(m.group(2)), int(m.group(3) or 0)
        if kind == "y":
            return rowy(idx) + off
        if kind == "x":
            return colx(idx) + off
        if kind == "gy":
            return row_top[idx] + row_h[idx] + ROW_GAP / 2 + off
        if idx < cmin:  # outer channel left of the leftmost column
            return colx(cmin) - W / 2 - 28 + off
        return colx(idx) + COL / 2 + off

    happy = spec["happy"]
    happy_edges = set(zip(happy, happy[1:]))
    edges = []
    for s, d, lab in edges_src:
        a, b = nodes[s], nodes[d]
        route = spec["routes"].get((s, d))
        if route is None:
            if a.col == b.col and b.row > a.row:
                route = "B>T"
            elif a.row == b.row:
                route = "R>L" if b.col > a.col else "L>R"
            elif b.row > a.row:
                route = ("R" if b.col > a.col else "L") + ">T"
            else:
                sys.exit(f"{spec['slug']}: need a route for {s}->{d}")
        m = re.match(r"([TBLR])(?::([^>]*))?>([TBLR])$", route)
        ex, vias, en = m.group(1), m.group(2), m.group(3)
        vias = [coord(v) for v in vias.split(",")] if vias else []
        edges.append({"s": s, "d": d, "label": lab, "exit": ex, "enter": en, "vias": vias,
                      "happy": (s, d) in happy_edges})
    for (s, d) in happy_edges:
        if not any(e["s"] == s and e["d"] == d for e in edges):
            sys.exit(f"{spec['slug']}: happy edge {s}->{d} not in flows.md")

    def side_point(n: Node, side: str, off: float = 0.0):
        if side == "T":
            return (n.cx + off, n.y)
        if side == "B":
            return (n.cx + off, n.y + n.h)
        if side == "L":
            return (n.x, n.cy + off)
        return (n.x + n.w, n.cy + off)

    def route_points(e, so=0.0, do=0.0):
        a, b = nodes[e["s"]], nodes[e["d"]]
        p0 = side_point(a, e["exit"], so)
        pe = side_point(b, e["enter"], do)
        pts = [p0]
        vert = e["exit"] in "TB"
        cur = p0
        for v in e["vias"]:
            cur = (cur[0], v) if vert else (v, cur[1])
            pts.append(cur)
            vert = not vert
        end_vert = e["enter"] in "TB"
        if vert != end_vert:
            cur = (cur[0], pe[1]) if vert else (pe[0], cur[1])
            pts.append(cur)
        else:
            if vert and abs(cur[0] - pe[0]) > 0.5:
                mid = (cur[1] + pe[1]) / 2
                pts += [(cur[0], mid), (pe[0], mid)]
            elif not vert and abs(cur[1] - pe[1]) > 0.5:
                mid = (cur[0] + pe[0]) / 2
                pts += [(mid, cur[1]), (mid, pe[1])]
        pts.append(pe)
        clean = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - clean[-1][0]) > 0.01 or abs(p[1] - clean[-1][1]) > 0.01:
                clean.append(p)
        # drop collinear midpoints
        out = [clean[0]]
        for i in range(1, len(clean) - 1):
            a0, b0, c0 = out[-1], clean[i], clean[i + 1]
            if (abs(a0[0] - b0[0]) < .01 and abs(b0[0] - c0[0]) < .01) or \
               (abs(a0[1] - b0[1]) < .01 and abs(b0[1] - c0[1]) < .01):
                continue
            out.append(b0)
        out.append(clean[-1])
        return out

    # fan ports: first pass with centred ports
    for e in edges:
        e["pts"] = route_points(e)
    ports: dict[tuple[str, str], list] = {}
    for e in edges:
        ports.setdefault((e["s"], e["exit"]), []).append((e, "s"))
        ports.setdefault((e["d"], e["enter"]), []).append((e, "d"))
    offs = {}
    for (nid, side), lst in ports.items():
        n = nodes[nid]
        if len(lst) == 1:
            offs[(id(lst[0][0]), lst[0][1])] = 0.0
            continue
        if n.kind == "dec" and side in "LR":
            sys.exit(f"{spec['slug']}: decision {nid} has {len(lst)} connectors on tip {side}")

        def adj(item):
            e, end = item
            seq = e["pts"] if end == "s" else e["pts"][::-1]
            k = 0 if side in "TB" else 1
            for p in seq[1:]:
                if abs(p[k] - seq[0][k]) > 0.5:
                    return p[k]
            return seq[0][k]

        lst.sort(key=adj)
        straight = None
        for i, (e, end) in enumerate(lst):
            p0 = e["pts"][0] if end == "s" else e["pts"][-1]
            p1 = e["pts"][1] if end == "s" else e["pts"][-2]
            if len(e["pts"]) == 2:
                straight = i
        step = 16
        for i, item in enumerate(lst):
            if straight is not None:
                o = (i - straight) * step
            else:
                o = (i - (len(lst) - 1) / 2) * step
            offs[(id(item[0]), item[1])] = o
    for e in edges:
        e["pts"] = route_points(e, offs.get((id(e), "s"), 0.0), offs.get((id(e), "d"), 0.0))
    return nodes, edges, width, height


# ---------------------------------------------------------------- checks
def segs(pts):
    return list(zip(pts, pts[1:]))


def seg_hits_box(p, q, box, pad=2):
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    if abs(p[0] - q[0]) < .01:
        x = p[0]
        lo, hi = sorted((p[1], q[1]))
        return x0 < x < x1 and lo < y1 and hi > y0
    y = p[1]
    lo, hi = sorted((p[0], q[0]))
    return y0 < y < y1 and lo < x1 and hi > x0


def check(spec, nodes, edges, labels):
    problems = []
    boxes = {nid: (n.x, n.y, n.x + n.w, n.y + n.h) for nid, n in nodes.items()}
    for e in edges:
        for p, q in segs(e["pts"]):
            for nid, b in boxes.items():
                if nid in (e["s"], e["d"]):
                    continue
                if seg_hits_box(p, q, b):
                    problems.append(f"{e['s']}->{e['d']} crosses node {nid}")
        # own endpoints: interior segments must not re-enter
        for k, (p, q) in enumerate(segs(e["pts"])):
            for nid in (e["s"], e["d"]):
                if (k == 0 and nid == e["s"]) or (k == len(e["pts"]) - 2 and nid == e["d"]):
                    continue
                if seg_hits_box(p, q, boxes[nid], pad=-1):
                    problems.append(f"{e['s']}->{e['d']} runs through its own end {nid}")
    # overlaps / crossings between edges
    crossings = []
    for i, a in enumerate(edges):
        for b in edges[i + 1:]:
            for p, q in segs(a["pts"]):
                for r, s in segs(b["pts"]):
                    av, bv = abs(p[0] - q[0]) < .01, abs(r[0] - s[0]) < .01
                    if av == bv:
                        if av and abs(p[0] - r[0]) < 6:
                            lo = max(min(p[1], q[1]), min(r[1], s[1]))
                            hi = min(max(p[1], q[1]), max(r[1], s[1]))
                            if hi - lo > 2:
                                problems.append(f"stacked vertical {a['s']}->{a['d']} / {b['s']}->{b['d']}")
                        if not av and abs(p[1] - r[1]) < 6:
                            lo = max(min(p[0], q[0]), min(r[0], s[0]))
                            hi = min(max(p[0], q[0]), max(r[0], s[0]))
                            if hi - lo > 2:
                                problems.append(f"stacked horizontal {a['s']}->{a['d']} / {b['s']}->{b['d']}")
                    else:
                        (vp, vq), (hp, hq) = ((p, q), (r, s)) if av else ((r, s), (p, q))
                        x, y = vp[0], hp[1]
                        if min(hp[0], hq[0]) + 1 < x < max(hp[0], hq[0]) - 1 and \
                           min(vp[1], vq[1]) + 1 < y < max(vp[1], vq[1]) - 1:
                            crossings.append((a, b, x, y, av))
    xmax = max(b[2] for b in boxes.values()) + MARGIN
    for lab in labels:
        lx0, ly0, lx1, ly1 = lab["box"]
        if lx0 < 8 or lx1 > xmax - 8:
            problems.append(f"label {lab['text']} ({lab['e']['s']}->{lab['e']['d']}) leaves the canvas")
        for nid, b in boxes.items():
            if lx0 < b[2] and lx1 > b[0] and ly0 < b[3] and ly1 > b[1]:
                problems.append(f"label {lab['text']} ({lab['e']['s']}->{lab['e']['d']}) overlaps node {nid}")
        for e in edges:
            for p, q in segs(e["pts"]):
                if seg_hits_box(p, q, lab["box"], pad=3):
                    problems.append(f"label {lab['text']} ({lab['e']['s']}->{lab['e']['d']}) touches edge {e['s']}->{e['d']}")
    # a crossing is drawn as a hop on the horizontal segment; it must sit clear of elbows
    hops = []
    for a, b, x, y, av in crossings:
        h = b if av else a
        near = any(abs(x - p[0]) < 14 and abs(y - p[1]) < 14 for e in (a, b) for p in e["pts"])
        if near:
            problems.append(f"crossing too close to an elbow {a['s']}->{a['d']} x {b['s']}->{b['d']} at ({x:.0f},{y:.0f})")
        hops.append((h, x, y))
    return problems, hops


# ---------------------------------------------------------------- render
def esc(s):
    return html.escape(s, quote=True)


def path_d(pts, hops=()):
    """Rounded orthogonal path; hops = list of (x, y) where this path jumps."""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(1, len(pts)):
        p, q = pts[i - 1], pts[i]
        nxt = pts[i + 1] if i + 1 < len(pts) else None
        seglen = abs(q[0] - p[0]) + abs(q[1] - p[1])
        r_in = min(R, seglen / 2)
        # hops on this segment (horizontal segments only)
        if abs(p[1] - q[1]) < .01:
            for hx, hy in sorted((h for h in hops if abs(h[1] - p[1]) < .01 and
                                  min(p[0], q[0]) < h[0] < max(p[0], q[0])),
                                 key=lambda h: h[0], reverse=q[0] < p[0]):
                sgn = 1 if q[0] > p[0] else -1
                d += f" L{hx - 5 * sgn:.1f},{hy:.1f} A5,5 0 0 {1 if sgn > 0 else 0} {hx + 5 * sgn:.1f},{hy:.1f}"
        if nxt is None:
            d += f" L{q[0]:.1f},{q[1]:.1f}"
            break
        nlen = abs(nxt[0] - q[0]) + abs(nxt[1] - q[1])
        r = min(r_in, nlen / 2)
        ux, uy = (q[0] - p[0]), (q[1] - p[1])
        ul = max(abs(ux), abs(uy)) or 1
        ux, uy = ux / ul, uy / ul
        vx, vy = (nxt[0] - q[0]), (nxt[1] - q[1])
        vl = max(abs(vx), abs(vy)) or 1
        vx, vy = vx / vl, vy / vl
        a = (q[0] - ux * r, q[1] - uy * r)
        b = (q[0] + vx * r, q[1] + vy * r)
        d += f" L{a[0]:.1f},{a[1]:.1f} Q{q[0]:.1f},{q[1]:.1f} {b[0]:.1f},{b[1]:.1f}"
    return d


def place_label(e, text, blocked=lambda box, e: False):
    tw = mono_w(text, LABEL_PX) + 10
    th = 14
    pts = e["pts"]
    cand = segs(pts)
    # prefer first segment that is long enough, else the longest of the first two
    choice = None
    for p, q in cand[:2]:
        L = abs(q[0] - p[0]) + abs(q[1] - p[1])
        need = (th if abs(p[0] - q[0]) < .01 else tw) + 20
        if L >= need:
            choice = (p, q)
            break
    if choice is None:
        choice = max(cand[:2], key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]))
    p, q = choice
    gap = 7
    if abs(p[0] - q[0]) < .01:  # vertical: label beside, right first, then left
        my = (p[1] + q[1]) / 2
        x0 = p[0] + gap
        box = (x0, my - th / 2, x0 + tw, my + th / 2)
        if blocked(box, e):
            x1 = p[0] - gap
            box = (x1 - tw, my - th / 2, x1, my + th / 2)
    else:
        mx = (p[0] + q[0]) / 2
        box = (mx - tw / 2, p[1] - gap - th, mx + tw / 2, p[1] - gap)
    return {"e": e, "text": text, "box": box}


def render(spec, nodes, edges, width, height, problems_out):
    slug = spec["slug"]
    boxes = [(n.x, n.y, n.x + n.w, n.y + n.h) for n in nodes.values()]

    def blocked(box, own):
        if box[0] < 8 or box[2] > width - 8:
            return True
        for b in boxes:
            if box[0] < b[2] and box[2] > b[0] and box[1] < b[3] and box[3] > b[1]:
                return True
        return any(seg_hits_box(p, q, box, pad=3) for e2 in edges if e2 is not own for p, q in segs(e2["pts"]))

    labels = [place_label(e, e["label"].upper(), blocked) for e in edges if e["label"]]
    problems, crossing_hops = check(spec, nodes, edges, labels)
    # hops: at each crossing the horizontal segment jumps over the vertical one
    hops = {id(e): [] for e in edges}
    for e, x, y in crossing_hops:
        hops[id(e)].append((x, y))
    problems_out.extend(f"{slug}: {p}" for p in problems)

    legend_y = height + 8
    total_h = height + 64
    o = []
    o.append(f'<svg class="flow-svg" viewBox="0 0 {width:.0f} {total_h:.0f}" width="{width:.0f}" height="{total_h:.0f}" '
             f'xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{slug}-title {slug}-desc">')
    o.append(f'<title id="{slug}-title">{esc(spec["title"][:60])}</title>')
    o.append(f'<desc id="{slug}-desc">{esc(spec["desc"])}</desc>')
    o.append("<defs>"
             f'<marker id="{slug}-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{SOFT}"/></marker>'
             f'<marker id="{slug}-arrow-happy" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{GREEN}"/></marker>'
             "</defs>")
    o.append(f'<rect width="100%" height="100%" fill="{PAPER}"/>')
    # connectors: non-happy first, happy on top
    for e in sorted(edges, key=lambda e: e["happy"]):
        col = GREEN if e["happy"] else SOFT
        sw = 2 if e["happy"] else 1.2
        mk = f"{slug}-arrow-happy" if e["happy"] else f"{slug}-arrow"
        cls = "edge happy" if e["happy"] else "edge"
        o.append(f'<path class="{cls}" data-from="{e["s"]}" data-to="{e["d"]}" d="{path_d(e["pts"], hops[id(e)])}" fill="none" stroke="{col}" '
                 f'stroke-width="{sw}" marker-end="url(#{mk})"/>')
    for lab in labels:
        x0, y0, x1, y1 = lab["box"]
        col = GREEN if lab["e"]["happy"] else MUTED
        o.append(f'<g class="edge-label" data-from="{lab["e"]["s"]}" data-to="{lab["e"]["d"]}">')
        o.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2" fill="{PAPER}"/>')
        o.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y1 - 3.5:.1f}" fill="{col}" font-size="{LABEL_PX}" '
                 f'font-family="{FONT_MONO}" font-weight="{600 if lab["e"]["happy"] else 500}" text-anchor="middle" '
                 f'letter-spacing="0.06em">{esc(lab["text"])}</text></g>')
    for n in nodes.values():
        fill, stroke, dash, tag, tagc = KIND[n.kind]
        on_happy = n.id in spec["happy"]
        sw = 1.6 if (on_happy and n.kind in ("ok",)) else 1.2 if n.kind in ("screen", "dec") else 1
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<g class="node" data-id="{n.id}" tabindex="0" role="button" aria-pressed="false" '
                 f'aria-label="{esc(n.label)}: показати лише його зв\'язки">')
        if n.kind == "dec":
            x0, y0, x1, y1 = n.x, n.y, n.x + n.w, n.y + n.h
            pts = f"{x0 + TIP},{y0} {x1 - TIP},{y0} {x1},{n.cy} {x1 - TIP},{y1} {x0 + TIP},{y1} {x0},{n.cy}"
            o.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        else:
            rx = n.h / 2 if n.kind in ("event", "ok", "dead") else 6
            rx = min(rx, 22)
            o.append(f'<rect x="{n.x:.1f}" y="{n.y:.1f}" width="{n.w}" height="{n.h}" rx="{rx:.0f}" fill="{PAPER}"/>')
            o.append(f'<rect x="{n.x:.1f}" y="{n.y:.1f}" width="{n.w}" height="{n.h}" rx="{rx:.0f}" fill="{fill}" '
                     f'stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>')
        block_h = len(n.lines) * LINE_H + ((TAG_H + 4) if tag else 0)
        ty = n.cy - block_h / 2
        if tag:
            tw = mono_w(tag, 8.5, 0.1) + 10
            o.append(f'<rect x="{n.cx - tw / 2:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="{TAG_H}" rx="2" '
                     f'fill="none" stroke="{tagc}" stroke-opacity="0.45" stroke-width="0.8"/>')
            o.append(f'<text x="{n.cx:.1f}" y="{ty + 10:.1f}" fill="{tagc}" font-size="8.5" font-family="{FONT_MONO}" '
                     f'font-weight="500" text-anchor="middle" letter-spacing="0.1em">{esc(tag)}</text>')
            ty += TAG_H + 4
        for i, line in enumerate(n.lines):
            o.append(f'<text x="{n.cx:.1f}" y="{ty + i * LINE_H + 12.5:.1f}" fill="{INK}" font-size="{NAME_PX}" '
                     f'font-weight="{600 if n.kind in ("screen", "dec", "ok") else 500}" font-family="{FONT_SANS}" '
                     f'text-anchor="middle">{esc(line)}</text>')
        o.append("</g>")
    # legend strip
    ly = legend_y
    o.append(f'<line x1="{MARGIN}" y1="{ly}" x2="{width - MARGIN:.0f}" y2="{ly}" stroke="{RULE}" stroke-width="1"/>')
    o.append(f'<text x="{MARGIN}" y="{ly + 30}" fill="{MUTED}" font-size="10" font-family="{FONT_MONO}" letter-spacing="0.14em">ЛЕГЕНДА</text>')
    x = MARGIN + 96
    cy = ly + 26

    def item(shape_svg, label, x):
        o.append(shape_svg)
        o.append(f'<text x="{x + 40}" y="{cy + 4}" fill="{MUTED}" font-size="11" font-family="{FONT_SANS}">{esc(label)}</text>')
        return x + 40 + text_w(label, 11) + 28

    x = item(f'<line x1="{x}" y1="{cy}" x2="{x + 30}" y2="{cy}" stroke="{GREEN}" stroke-width="2" marker-end="url(#{slug}-arrow-happy)"/>', "Happy path", x)
    x = item(f'<line x1="{x}" y1="{cy}" x2="{x + 30}" y2="{cy}" stroke="{SOFT}" stroke-width="1.2" marker-end="url(#{slug}-arrow)"/>', "Інша гілка", x)
    x = item(f'<rect x="{x}" y="{cy - 8}" width="30" height="16" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.2"/>', "Екран", x)
    x = item(f'<rect x="{x}" y="{cy - 8}" width="30" height="16" rx="3" fill="#f7f7f5" stroke="#b9bdc2"/>', "Стан екрана", x)
    x = item(f'<polygon points="{x + 6},{cy - 8} {x + 24},{cy - 8} {x + 30},{cy} {x + 24},{cy + 8} {x + 6},{cy + 8} {x},{cy}" fill="#fff" stroke="{INK}" stroke-width="1.2"/>', "Розвилка", x)
    x = item(f'<rect x="{x}" y="{cy - 8}" width="30" height="16" rx="8" fill="#f5f5f3" stroke="#b9bdc2"/>', "Подія, кінець flow", x)
    o.append("</svg>")
    return "\n".join(o), labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    md = (ROOT / "flows.md").read_text(encoding="utf-8")
    parsed = parse_blocks(md)
    if len(parsed) != len(FLOWS):
        sys.exit(f"flows.md has {len(parsed)} mermaid blocks, expected {len(FLOWS)}")
    svgs, problems = [], []
    for spec, (nsrc, esrc, cls) in zip(FLOWS, parsed):
        nodes, edges, width, height = build(spec, nsrc, esrc, cls)
        svg, _ = render(spec, nodes, edges, width, height, problems)
        svgs.append((spec, svg))
        print(f"{spec['slug']}: {len(nodes)} nodes, {len(edges)} edges, {width:.0f}x{height + 64:.0f}")
    for p in problems:
        print("  !", p)
    if args.preview:
        args.preview.mkdir(parents=True, exist_ok=True)
        for spec, svg in svgs:
            (args.preview / f"{spec['slug']}.html").write_text(standalone(spec, svg), encoding="utf-8")
    if not args.no_write:
        inject(svgs)
    return 1 if problems else 0


FONT_LINK = (
             '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&amp;family=Geist+Mono:wght@400;500;600&amp;display=swap" rel="stylesheet">')


def standalone(spec, svg):
    return f"""<!DOCTYPE html>
<html lang="uk"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(spec['title'])}</title>
{FONT_LINK}
<style>body{{margin:0;background:#fff}} .diagram-container{{width:100%;overflow-x:auto}} svg{{display:block}}</style>
</head><body><div class="diagram-container">
{svg}
</div></body></html>
"""


def inject(svgs):
    page = ROOT / "architecture.html"
    src = page.read_text(encoding="utf-8")
    blocks = list(re.finditer(r'<div class="(?:diagram|flow-viewer)"[^>]*>.*?</div><!-- /flow -->|<div class="diagram"><pre class="mermaid">.*?</pre></div>', src, re.S))
    if len(blocks) != len(svgs):
        sys.exit(f"architecture.html has {len(blocks)} diagram blocks, expected {len(svgs)}")
    out, last = [], 0
    for m, (spec, svg) in zip(blocks, svgs):
        out.append(src[last:m.start()])
        out.append(
            f'<div class="flow-viewer" data-flow="{spec["slug"]}">\n'
            f'<div class="flow-toolbar" role="toolbar" aria-label="Перегляд діаграми">'
            f'<button type="button" data-zoom="out" aria-label="Зменшити">−</button>'
            f'<button type="button" data-zoom="in" aria-label="Збільшити">+</button>'
            f'<button type="button" data-zoom="fit">Вмістити</button>'
            f'<button type="button" data-zoom="full">На весь екран</button>'
            f'<span class="flow-hint">Тягніть, щоб рухати · Ctrl/⌘ + колесо або щипок — масштаб · клік на вузол — лише шляхи через нього, Esc — усі</span></div>\n'
            f'<div class="flow-viewport" tabindex="0" aria-label="{esc(spec["title"])}: область перегляду">'
            f'<div class="flow-stage">\n{svg}\n</div></div>\n</div><!-- /flow -->')
        last = m.end()
    out.append(src[last:])
    page.write_text("".join(out), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
