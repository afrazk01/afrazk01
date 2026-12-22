# /// script
# requires-python = ">=3.10"
# dependencies = ["uharfbuzz", "fonttools"]
# ///
"""Regenerate the README panels: uv run assets/build.py

Text is outlined to paths because GitHub serves SVGs without web fonts.
Fonts (OFL, google/fonts) and logos (simple-icons, lobe-icons) are fetched at build time.
"""
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

OUT = Path(__file__).parent
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FACES = {
    "sans": hb.Face(urllib.request.urlopen(BASE + "schibstedgrotesk/SchibstedGrotesk%5Bwght%5D.ttf").read()),
    "mono": hb.Face(urllib.request.urlopen(BASE + "martianmono/MartianMono%5Bwdth,wght%5D.ttf").read()),
}
PAPER, INK, MUTED, BLUE, PALE = "#ECEEE8", "#15181B", "#555C60", "#2239E8", "#C5CCFF"


def text(x, y, s, size, fill=INK, face="sans", wght=400, anchor="start", track=0):
    """Return (svg, x0, x1) for one outlined line with its baseline at y."""
    font = hb.Font(FACES[face])
    font.set_variations({"wght": wght, "wdth": 87.5})
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    k = size / FACES[face].upem
    width = sum(p.x_advance for p in buf.glyph_positions) * k + track * (len(s) - 1)
    if anchor == "end":
        x -= width
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    cx = x
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        assert info.codepoint, f"missing glyph in {s!r}"
        font.draw_glyph_with_pen(info.codepoint, TransformPen(pen, (k, 0, 0, -k, cx + pos.x_offset * k, y)))
        cx += pos.x_advance * k + track
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>', x, x + width


def box(x0, x1, y, size, n=None, delay=0.0, tag=20, pad=8, descent=0.22, rise=0):
    """Detection box around a line of text (rise extends it over lines above), with an optional numbered tag."""
    top, h = y - size * 0.76 - pad - rise, size * (0.76 + descent) + pad * 2 + rise
    x0, w = x0 - pad, x1 - x0 + pad * 2
    out = (f'<rect class="b" style="animation-delay:{delay:.2f}s" pathLength="1" x="{x0:.1f}" y="{top:.1f}" '
           f'width="{w:.1f}" height="{h:.1f}" fill="{BLUE}" fill-opacity=".07" stroke="{BLUE}" stroke-width="2.5"/>')
    if n:
        side = tag * 1.35
        label, a, b = text(0, 0, str(n), tag * 0.8, "#fff", "mono", 600)
        out += (f'<g class="f" style="animation-delay:{delay + .25:.2f}s">'
                f'<rect x="{x0 + w:.1f}" y="{top - 1.25:.1f}" width="{side:.1f}" height="{side:.1f}" fill="{BLUE}"/>'
                f'<g transform="translate({x0 + w + (side - b + a) / 2:.1f} {top + tag * .94:.1f})">{label}</g></g>')
    return out


STYLE = """<style>
.b{stroke-dasharray:1;animation:d .6s cubic-bezier(.2,.7,.2,1) both}
.f{animation:f .35s ease-out both}
.v{animation:v .5s ease-out both}
@keyframes d{from{stroke-dashoffset:1;fill-opacity:0}}
@keyframes f{from{opacity:0}}
@keyframes v{from{opacity:.35}}
@media (prefers-reduced-motion:reduce){.b,.f,.v{animation:none}}
</style>"""


def save(name, w, h, body, title):
    title = title.replace("&", "&amp;")
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{title}</title>{STYLE}{body}</svg>\n")


FIELDS = [
    ("name", ["Afraz Khan"]),
    ("role", ["Founder & Lead", "AI Engineer"]),
    ("company", ["EpochC"]),
    ("builds", ["agents, retrieval,", "document AI, APIs"]),
    ("based_in", ["Islamabad, Pakistan"]),
    ("degree", ["B.S. Computer Science"]),
]


def hero(name, w, h, paper, lines, out):
    """lines: (x, y, size, weight, [(text, field number or None), ...])."""
    px, py, pw, ph = paper
    body = [f'<rect width="{w}" height="{h}" fill="{BLUE}"/>',
            f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="{PAPER}"/>']
    boxes = []
    for x, y, size, wght, runs in lines:
        for s, n in runs:
            track = -size * 0.035 if size > 80 else 0
            svg, a, b = text(x, y, s, size, INK, wght=wght, track=track)
            body.append(svg)
            if size > 80 and not n:
                name_x = (a, b)
            if n:
                boxes.append(box(a if n > 1 else name_x[0], b if n > 1 else max(b, name_x[1]), y, size, n, 0.2 + n * 0.3, out["tag"], out["pad"], 0.03 if size > 80 else 0.22,
                                 rise=out["rise"] if n == 1 else 0))
            x = b + size * 0.26 + (out["tag"] * 1.35 + out["pad"] if n else out["pad"])
    y = out["y"]
    for i, (key, vals) in enumerate(FIELDS, 1):
        g = text(out["x"], y, str(i), out["key"], PALE, "mono", 500)[0]
        g += text(out["x"] + out["gap"], y, key, out["key"], PALE, "mono", 400)[0]
        for v in vals:
            y += out["lead"]
            g += text(out["x"] + out["gap"], y, v, out["val"], "#fff", wght=600)[0]
        y += out["row"]
        body.append(f'<g class="v" style="animation-delay:{.5 + i * .3:.2f}s">{g}</g>')
    save(name, w, h, "".join(body + boxes), "Afraz Khan, Founder & Lead AI Engineer at EpochC")


hero("hero.svg", 1200, 620, (0, 0, 790, 620), [
    (52, 172, 164, 800, [("Afraz", None)]),
    (52, 318, 164, 800, [("Khan", 1)]),
    (56, 398, 29, 600, [("Founder & Lead AI Engineer", 2), ("at", None), ("EpochC", 3)]),
    (56, 458, 25, 400, [("I build AI systems that run in production:", None)]),
    (56, 502, 25, 400, [("agents, retrieval pipelines, document intelligence, APIs", 4)]),
    (56, 572, 21, 400, [("Islamabad, Pakistan", 5)]),
    (308, 572, 21, 400, [("B.S. CS, University of the Punjab", 6)]),
], dict(x=838, y=62, gap=34, key=17, val=27, lead=33, row=43, tag=18, pad=7, rise=146))

hero("hero-narrow.svg", 640, 1290, (0, 0, 640, 610), [
    (32, 146, 142, 800, [("Afraz", None)]),
    (32, 274, 142, 800, [("Khan", 1)]),
    (36, 346, 27, 600, [("Founder & Lead AI Engineer", 2), ("at", None), ("EpochC", 3)]),
    (36, 404, 27, 400, [("I build AI systems that run in production:", None)]),
    (36, 450, 27, 400, [("agents, retrieval, document AI, APIs", 4)]),
    (36, 510, 27, 400, [("Islamabad, Pakistan", 5)]),
    (36, 568, 27, 400, [("B.S. CS, University of the Punjab", 6)]),
], dict(x=36, y=664, gap=42, key=23, val=33, lead=40, row=50, tag=20, pad=6, rise=128))

CASES = [
    ("clinical", "Clinical multi-agent API",
     ["A LangGraph orchestrator over GPT-4o that routes", "requests to notes, eligibility, records and routing agents."],
     [("80%", "less code"), ("0", "citation hallucinations")]),
    ("scribe", "AI medical scribe",
     ["Real-time diarized transcription, structured extraction", "and confidence-scored form autofill."],
     [("10+", "forms filled per consult")]),
    ("kyc", "KYC document automation",
     ["Document classification, OCR and face matching", "for customer onboarding."],
     [("€40k", "a year removed"), ("98%", "field detection"), ("70%", "less compute")]),
]

for slug, title, desc, stats in CASES:
    label = f"{title}: " + ", ".join(f"{a} {b}" for a, b in stats)
    b = [f'<rect width="1200" height="196" fill="{PAPER}"/>', text(52, 74, title, 38, wght=700)[0]]
    b += [text(52, 116 + i * 31, d, 22, MUTED)[0] for i, d in enumerate(desc)]
    for i, (num, cap) in enumerate(stats):
        x = 690 + i * 168
        svg, x0, x1 = text(x, 102, num, 54, BLUE, wght=800, track=-1)
        b += [svg, box(x0, x1, 102, 54, delay=.3 + i * .2, descent=.04), text(x - 8, 148, cap, 19, INK)[0]]
    save(f"{slug}.svg", 1200, 196, "".join(b), label)

    b = [f'<rect width="640" height="356" fill="{PAPER}"/>', text(36, 66, title, 40, wght=700)[0]]
    words, rows = " ".join(desc).split(), [""]
    for word in words:
        trial = f"{rows[-1]} {word}".strip()
        if text(0, 0, trial, 26)[2] > 566:
            rows.append(word)
        else:
            rows[-1] = trial
    b += [text(36, 110 + i * 35, r, 26, MUTED)[0] for i, r in enumerate(rows)]
    for i, (num, cap) in enumerate(stats):
        x = 44 + i * 198
        svg, x0, x1 = text(x, 278, num, 54, BLUE, wght=800, track=-1)
        b += [svg, box(x0, x1, 278, 54, delay=.3 + i * .2, descent=.04), text(x - 8, 326, cap, 24, INK)[0]]
    save(f"{slug}-narrow.svg", 640, 356, "".join(b), label)

SIMPLE = "https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/{}.svg"
SIMPLE_NEW = "https://cdn.jsdelivr.net/npm/simple-icons@15.0.0/icons/{}.svg"
LOBE = "https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.107.0/icons/{}.svg"
STACK = [
    ("Agents and LLMs", [("OpenAI", LOBE, "openai"), ("LangGraph", LOBE, "langgraph"),
                         ("LangChain", LOBE, "langchain"), ("Hugging Face", SIMPLE, "huggingface")]),
    ("Retrieval and data", [("pgvector", SIMPLE, "postgresql"), ("PostgreSQL", SIMPLE, "postgresql"),
                            ("Neo4j", SIMPLE, "neo4j"), ("Redis", SIMPLE, "redis"), ("MongoDB", SIMPLE, "mongodb")]),
    ("Vision, OCR and speech", [("OpenCV", SIMPLE, "opencv"), ("YOLOv8", SIMPLE_NEW, "ultralytics"),
                                ("PaddleOCR", SIMPLE, "paddlepaddle"), ("Deepgram", SIMPLE, "deepgram")]),
    ("Machine learning", [("PyTorch", SIMPLE, "pytorch"), ("TensorFlow", SIMPLE, "tensorflow"),
                          ("Keras", SIMPLE, "keras"), ("scikit-learn", SIMPLE, "scikitlearn"),
                          ("NumPy", SIMPLE, "numpy"), ("Pandas", SIMPLE, "pandas"), ("Jupyter", SIMPLE, "jupyter")]),
    ("Backend", [("Python", SIMPLE, "python"), ("FastAPI", SIMPLE, "fastapi"),
                 ("Pydantic", SIMPLE, "pydantic"), ("SQLAlchemy", SIMPLE, "sqlalchemy")]),
    ("Cloud and LLMOps", [("AWS", LOBE, "aws"), ("Docker", SIMPLE, "docker"), ("Git", SIMPLE, "git"),
                          ("Linux", SIMPLE, "linux"), ("Langfuse", LOBE, "langfuse"),
                          ("LangSmith", LOBE, "langsmith"), ("GitHub Actions", SIMPLE, "githubactions")]),
]
BUTTONS = [("start", "Start a project", None), ("linkedin", "LinkedIn", (SIMPLE, "linkedin")),
           ("upwork", "Upwork", (SIMPLE, "upwork")), ("email", "Email", (SIMPLE, "gmail"))]


def fetch_icon(ref):
    svg = urllib.request.urlopen(ref[0].format(ref[1])).read().decode()
    assert 'viewBox="0 0 24 24"' in svg, ref
    return "".join(f'<path d="{d}"/>' for d in re.findall(r'<path[^>]*? d="([^"]+)"', svg))


refs = sorted({i[1:] for _, items in STACK for i in items} | {b[2] for b in BUTTONS if b[2]})
with ThreadPoolExecutor(12) as pool:
    ICONS = dict(zip(refs, pool.map(fetch_icon, refs)))


def icon(ref, x, y, size, fill=INK):
    rule = ' fill-rule="evenodd"' if ref[0] == LOBE else ""
    return f'<g fill="{fill}"{rule} transform="translate({x} {y:.1f}) scale({size / 24:.4f})">{ICONS[ref]}</g>'


def stack(name, w, cols, x0, col_w, size, line, head, pad):
    """head: extra height for a heading above the items, or 0 to set it in the left column."""
    body, y = [], pad
    for i, (cat, items) in enumerate(STACK):
        if i:
            body.append(f'<rect x="{pad}" y="{y}" width="{w - 2 * pad}" height="1.5" fill="{INK}" fill-opacity=".14"/>')
            y += 24
        body.append(text(pad, y + line * .5 + size * .35, cat, size * 1.05, wght=700)[0])
        y += head
        for j, (label, *ref) in enumerate(items):
            x, cy = x0 + j % cols * col_w, y + (j // cols + .5) * line
            svg, _, end = text(x + size * 1.75, cy + size * .35, label, size)
            assert end <= x + col_w - 6, f"{label} overflows its column"
            body += [icon(tuple(ref), x, cy - size * .62, size * 1.24), svg]
        y += -(-len(items) // cols) * line + 24
    h = y - 24 + pad
    save(name, w, h, f'<rect width="{w}" height="{h}" fill="{PAPER}"/>' + "".join(body),
         "Stack: " + "; ".join(f"{c}: " + ", ".join(i[0] for i in items) for c, items in STACK))


stack("stack.svg", 1200, 4, 352, 203, 22, 50, 0, 52)
stack("stack-narrow.svg", 640, 2, 36, 290, 27, 56, 56, 36)

for slug, label, ref in BUTTONS:
    primary = ref is None
    fg, bg = ("#fff", BLUE) if primary else (INK, PAPER)
    svg, _, end = text(22 if primary else 54, 35.5, label, 21, fg, wght=600)
    if primary:
        mark = f'<path d="M{end + 14:.1f} 28h18m-7-7 7 7-7 7" fill="none" stroke="#fff" stroke-width="2.5"/>'
        end += 32
    else:
        mark = icon(ref, 21, 17, 22, fg)
    w = round(end + 22)
    save(f"btn-{slug}.svg", w, 56, f'<rect width="{w}" height="56" fill="{bg}"/>{mark}{svg}', label)
