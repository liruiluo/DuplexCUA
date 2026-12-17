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
    d = Art(152)
    d.txt(1, 8, "A   One policy with two contexts", 9, navy, True)
    d.txt(258, 8, "B   What a token can read", 9, navy, True)
    d.line(248, 1, 248, 150, grid)
    for x, w, n in [(1, 58, "Screen"), (65, 68, "User text"), (139, 98, "Job receipts")]:
        d.box(x, 21, w, 16, pale, grid, r=3)
        d.txt(x + w / 2, 29, n, 7.65, navy, True, "center")
        d.arrow(x + w / 2, 38, x + w / 2, 47)
    d.box(1, 48, 236, 24, aqua, r=4)
    d.txt(119, 56, "Input context", 8.4, teal, True, "center")
    d.txt(119, 66, "Encode packets and publish a bounded view", 7.45, teal, False, "center")
    d.arrow(172, 73, 172, 94, teal, 1.3)
    d.txt(178, 84, "Read once", 7.25, teal, True)
    d.box(1, 95, 236, 26, ice, r=4)
    d.txt(119, 103, "Autoregressive decoder", 8.2, blue, True, "center")
    d.txt(
        119,
        114,
        "Self-attention over output, cross-attention to input",
        7.28,
        blue,
        False,
        "center",
    )
    d.arrow(63, 94, 63, 74, blue, 1.0)
    d.txt(57, 84, "Requests", 7.25, blue, True, "right")
    d.arrow(119, 122, 119, 130)
    d.box(1, 131, 236, 20, navy, r=3)
    d.txt(
        119,
        141,
        "Edit draft     ·     Dispatch action     ·     Wait",
        7.9,
        white,
        True,
        "center",
    )
    d.txt(259, 29, "Ready", 7.4, gray, True)
    d.arrow(296, 29, 484, 29, gray, 0.8)
    d.a.patches[-1].set_zorder(0.35)
    for x, t in [(298, "v4"), (377, "v5"), (442, "v6")]:
        d.box(x - 10, 21, 20, 16, aqua, r=3)
        d.txt(x, 29, t, 7.6, teal, True, "center", True)
    d.txt(259, 63, "Decode", 7.4, gray, True)
    for j, (x, v) in enumerate([(302, 4), (351, 4), (400, 5), (449, 6)]):
        d.box(x, 52, 35, 23, ice, r=2)
        d.txt(x + 17.5, 63, "y" + str(j + 1), 8.4, blue, True, "center", True)
        d.txt(x + 17.5, 85, "v" + str(v), 7.8, teal, True, "center", True)
        d.line(x, 42, x, 51, gray, 0.6)
    d.txt(259, 85, "Reads", 7.4, gray, True)
    d.arrow(376, 38, 399, 51, teal, 1.1)
    d.arrow(442, 38, 449, 51, teal, 1.1)
    d.box(257, 100, 228, 51, pale, grid, 4)
    d.txt(265, 111, "v5 arrives during the second token.", 8, navy, True)
    d.txt(265, 125, "The third token can use it. During replay,", 7.9, gray)
    d.txt(265, 138, "the second token still sees v4.", 7.9, gray)
    d.save("architecture")


def timing():
    d = Art(110)
    d.txt(0, 7, "Same patch, different delivery times", 8.9, navy, True)
    for x, s in [
        (123, "Start draft"),
        (285, "Submit patch"),
        (388, "File changes"),
        (467, "Deadline"),
    ]:
        d.txt(x, 25, s, 7.35, gray, True, "center")
        d.line(x, 33, x, 108, grid, 0.8, "--")
    for i, (title, x, t, c, col) in enumerate(
        [
            ("Early evidence", 159, "Revise draft in place", teal, aqua),
            ("Later evidence", 317, "Queue a correction", blue, ice),
            ("After the deadline", 475, "No timely effect", red, "#FCECE4"),
        ]
    ):
        y = 45 + i * 25
        d.txt(0, y, title, 7.8, navy, True)
        d.line(102, y, 484, y, grid, 1)
        d.a.lines[-1].set_zorder(0.45)
        d.box(123, y - 5, 162, 10, "#DAE5F7", r=2)
        d.box(285, y - 5, 103, 10, "#F9E6BE", r=2)
        d.dot(x, y, 4.1, c)
        tx = [176, 330, 326][i]
        d.box(tx - 4, y - 8, 107, 16, col, r=3)
        d.txt(tx, y, t, 7.4, c, True)
    d.save("timing")


if __name__ == "__main__":
    example()
    architecture()
    timing()
