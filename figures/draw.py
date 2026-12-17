"""Deterministic vector illustrations for the research proposal. No measured data."""

from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import patches as p
from matplotlib.colors import to_rgb

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
(BASE / "docs").mkdir(exist_ok=True)
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
navy, gray, teal, blue, red, gold = (
    "#102D47",
    "#4B6178",
    "#006F67",
    "#285CA0",
    "#A33D22",
    "#FBBA58",
)
aqua, ice, pale, grid, white = "#E1F3F0", "#E9F0FB", "#F1F5F9", "#D4DFE9", "#FFFFFF"


class Art:
    def __init__(self, h):
        self.f = plt.figure(figsize=(486 / 72, h / 72))
        self.a = self.f.add_axes([0, 0, 1, 1], xlim=(0, 486), ylim=(h, 0))
        self.a.axis("off")

    def box(self, x, y, w, h, c, edge="none", r=3, lw=0.6):
        patch = p.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f"round,pad=0,rounding_size={r}",
            facecolor=c,
            edgecolor=edge,
            lw=lw,
        )
        self.a.add_patch(patch)
        return patch

    def txt(self, x, y, t, z=8, c=navy, b=False, align="left", mono=False):
        self.a.text(
            x,
            y,
            t,
            fontsize=z,
            color=c,
            ha=align,
            va="center",
            family="DejaVu Sans Mono" if mono else "DejaVu Sans",
            fontweight="bold" if b else "normal",
            zorder=4,
        )

    def line(self, x, y, x1, y1, c=gray, lw=0.8, ls="-"):
        self.a.plot([x, x1], [y, y1], color=c, lw=lw, linestyle=ls, zorder=2)

    def arrow(self, x, y, x1, y1, c=gray, lw=1.05, rad=0):
        self.a.add_patch(
            p.FancyArrowPatch(
                (x, y),
                (x1, y1),
                arrowstyle="-|>",
                lw=lw,
                color=c,
                mutation_scale=7,
                shrinkA=0,
                shrinkB=0,
                zorder=3,
                connectionstyle=f"arc3,rad={rad}",
            )
        )

    def dot(self, x, y, r, c):
        self.a.add_patch(p.Circle((x, y), r, color=c, lw=0, zorder=3))

    def save(self, name):
        self.f.savefig(OUT / (name + ".pdf"), metadata={"CreationDate": None, "ModDate": None})
        if name == "example":
            self.f.savefig(BASE / "docs" / "example.png", dpi=240)
        plt.close(self.f)


def preview(d, x, y, top):
    """Schematic portrait player showing the same frame in both layouts."""
    d.box(x - 1.6, y - 1.6, 61.2, 101.2, navy, r=3)
    colors = [to_rgb(s) for s in ("#263970", "#C06175", "#FFB970")]
    for i in range(30):
        k = i // 15
        f = (i % 15) / 15
        tone = tuple(u * (1 - f) + v * f for u, v in zip(colors[k], colors[k + 1]))
        d.box(x, y + i * 2, 58, 2.05, tone, r=0)
    d.dot(x + 40, y + 37, 8.3, "#FFDF9C")
    d.box(x, y + 55, 58, 43, "#2D385C", r=0)
    for path, tone in [
        ([(0, 46), (8, 43), (24, 52), (29, 50), (39, 54), (58, 48)], "#854F6B"),
        ([(0, 51), (13, 53), (22, 58), (31, 56), (44, 49), (58, 46)], "#4F4265"),
        ([(0, 55), (14, 62), (26, 66), (38, 63), (58, 50)], "#232E4E"),
    ]:
        d.a.add_patch(
            p.Polygon([(x + u, y + v) for u, v in path + [(58, 68), (0, 68)]], color=tone, lw=0)
        )
    for k in range(5):
        d.line(
            x + 22 - k * 1.8, y + 64 + k * 3, x + 36 + k * 1.8, y + 64 + k * 3, "#9D7280", 0.65
        )
    d.line(x + 6, y + 93, x + 27, y + 61, "#DF9B7D", 1)
    d.line(x + 52, y + 93, x + 31, y + 61, "#DF9B7D", 1)
    for u, h in [(7, 12), (18, 8), (46, 10)]:
        d.line(x + u, y + 64 - h, x + u, y + 64, navy, 1)
        d.dot(x + u, y + 64 - h, 1.1, gold)
    ty = 15 if top else 82
    # Draw a title, then overlay a player bar over its lower half on the draft.
    d.box(x + 2, y + ty - 6, 54, 12, "#172D46", r=2)
    d.a.text(
        x + 29,
        y + ty,
        "NIGHT LINE",
        fontsize=7,
        ha="center",
        va="center",
        color="white",
        weight="bold",
        zorder=3.5,
    )
    ctrl = d.box(x, y + 82.5, 58, 15.5, "#080F20", r=0)
    ctrl.set_zorder(3.6)
    d.a.add_patch(
        p.Polygon(
            [(x + 4, y + 87), (x + 4, y + 94), (x + 9, y + 90.5)], color="white", lw=0, zorder=4
        )
    )
    d.a.plot([x + 13, x + 53], [y + 90.5, y + 90.5], color="#5B6678", lw=1.2, zorder=4)
    d.a.plot([x + 13, x + 32], [y + 90.5, y + 90.5], color=gold, lw=1.3, zorder=4)
    outline = d.box(
        x + 1.5, y + ty - 6.5, 55, 13, "none", "#53E4CC" if top else "#FFAD74", r=1.5, lw=1
    )
    outline.set_zorder(4.1)


def example():
    d = Art(153)
    for x, num, t in [
        (1, "1", "An unfinished patch"),
        (164, "2", "New input mid-draft"),
        (332, "3", "One layout changes"),
    ]:
        d.box(x, 1, 14, 14, navy, r=4)
        d.txt(x + 7, 8, num, 8, white, True, "center")
        d.txt(x + 19, 8, t, 8.6, navy, True)
    d.box(1, 21, 146, 105, navy, r=5)
    d.dot(11, 32, 2.1, gold)
    d.txt(19, 32, "portrait.ts", 7.9, "#E3ECF8", True, mono=True)
    d.txt(139, 32, "Draft", 7.1, "#A6C7E7", align="right")
    d.line(8, 41, 140, 41, "#3A5270")
    for i, (s, c) in enumerate(
        [
            ("const title = {", "#C3D7FF"),
            ('  text: "NIGHT LINE",', "#F2F6FA"),
            ('  dock: "bottom",', "#FFD297"),
            ("  size: 48", "#C2F4E9"),
        ]
    ):
        d.txt(10, 53 + i * 14, s, 8.0, c, mono=True)
    d.line(59, 91, 59, 99, "#8FDAC5", 1.3)
    d.txt(10, 114, "No file written yet", 7.4, "#B9CDE3")
    d.arrow(149, 75, 161, 75)
    d.box(164, 21, 152, 105, pale, grid, 5)
    preview(d, 169, 24.5, False)
    d.txt(235, 34, "Player overlay", 7.7, red, True)
    d.txt(235, 46, "Title is covered", 7.3, gray)
    d.box(233, 60, 78, 59, white, grid, 3)
    d.txt(239, 71, "User message", 7.1, blue, True)
    for j, line in enumerate(["“Move it clear.", "Portrait only.”"]):
        d.txt(239, 87 + j * 12, line, 7.35, navy)
    d.arrow(318, 75, 329, 75)
    d.box(332, 21, 153, 105, aqua, "#C5E4DF", 5)
    preview(d, 337, 24.5, True)
    d.txt(403, 35, "Revise draft", 7.8, teal, True)
    d.txt(403, 50, 'dock: "top"', 7.8, navy, True, mono=True)
    d.line(403, 62, 477, 62, "#B6D9D5")
    for j, line in enumerate(["Apply patch", "Check player", "Keep wide cut"]):
        d.line(404, 77 + j * 17, 406.2, 79.2 + j * 17, teal, 1.05)
        d.line(406.2, 79.2 + j * 17, 410, 74 + j * 17, teal, 1.05)
        d.txt(414, 77 + j * 17, line, 7.4, navy)
    d.box(1, 132, 484, 20, ice, r=3)
    d.txt(9, 142, "Background job", 7.8, blue, True)
    d.txt(88, 142, "wide.mp4", 7.9, navy, True, mono=True)
    d.arrow(136, 142, 370, 142, blue, 1.3)
    d.txt(477, 142, "Rendering throughout", 7.5, blue, True, "right")
    d.save("example")


def architecture():
    d = Art(146)
    d.txt(1, 8, "One causal sequence", 9, navy, True)
    d.txt(484, 8, "A frame is ready before the tool request closes", 7.7, gray, False, "right")
    cells = [
        (1, 86, "Prefix", "Task + screen", pale, navy),
        (99, 110, "Decode", 'insert("', ice, blue),
        (221, 132, "Incremental prefill", "Frame + user text", aqua, teal),
        (365, 120, "Resume decode", 'top")', ice, blue),
    ]
    for i, (x, w, l, v, c, t) in enumerate(cells):
        d.box(x, 21, w, 36, c, grid, 3)
        d.txt(x + w / 2, 31, l, 7.5, t, True, "center")
        d.txt(x + w / 2, 46, v, 8.15, navy, i in [1, 3], "center", i in [1, 3])
        if i < 3:
            d.arrow(x + w + 2, 39, x + w + 10, 39)
    d.txt(1, 70, "RL targets", 7.8, gray, True)
    for x, label, c in [
        (154, "Score sampled tokens", blue),
        (287, "Condition only", teal),
        (425, "Score sampled tokens", blue),
    ]:
        d.txt(x, 70, label, 7.15, c, False, "center")
    d.line(1, 82, 485, 82, grid, 0.75)
    d.txt(1, 97, "Action parser", 8, navy, True)
    d.txt(1, 112, "Policy bytes", 7.5, gray)
    d.txt(1, 123, "only", 7.5, gray)
    for x, w, l, v, c in [
        (99, 110, "Keep partial bytes", 'insert("', blue),
        (221, 132, "Skip observation bytes", "Request stays open", teal),
        (365, 120, "Complete draft edit", 'insert("top")', blue),
    ]:
        d.box(x, 92, w, 37, white, grid, 3)
        d.txt(x + w / 2, 102, l, 7.4, c, True, "center")
        d.txt(x + w / 2, 117, v, 7.9, navy, c == blue, "center", c == blue)
    d.arrow(211, 111, 219, 111, blue)
    d.arrow(355, 111, 363, 111, blue)
    d.txt(
        485,
        141,
        "The open file is unchanged until the policy submits the draft.",
        7.4,
        gray,
        False,
        "right",
    )
    d.save("architecture")


def timing():
    d = Art(111)
    d.txt(1, 7, "Where decoder time goes", 8.8, navy, True)
    for x, c, title in [
        (171, "#CDDDF4", "Decode"),
        (246, "#B1E7DA", "Prefill"),
        (306, "#F8DDA6", "Dispatch to effect"),
    ]:
        d.box(x, 3, 10, 8, c, r=1)
        d.txt(x + 14, 7, title, 7.4, navy)
    d.txt(163, 25, "Packet ready", 7.3, teal, True, "center")
    d.txt(375, 25, "Deadline", 7.3, red, True, "center")
    for j, (label, x, z, end) in enumerate(
        [
            ("Short prefill", 178, 214, 325),
            ("Large batch", 178, 316, 427),
            ("Hold until boundary", 296, 332, 443),
        ]
    ):
        y = 44 + 25 * j
        d.txt(1, y, label, 7.8, navy, True)
        d.box(100, y - 6, x - 100, 12, "#CDDDF4", r=1)
        d.box(x, y - 6, z - x, 12, "#B1E7DA", r=1)
        d.box(z, y - 6, 67, 12, "#CDDDF4", r=1)
        d.box(z + 67, y - 6, end - z - 67, 12, "#F8DDA6", r=1)
        d.dot(end, y, 3.1, red if j else teal)
        d.txt(end + 6, y, "Late" if j else "On time", 7.2, red if j else teal, True)
    for x, c in [(163, teal), (375, red)]:
        d.line(x, 31, x, 106, c, 0.85, "--")
    d.save("timing")


if __name__ == "__main__":
    example()
    architecture()
    timing()
