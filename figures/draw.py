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
        if name in ("example", "rollout", "boundary"):
            self.f.savefig(BASE / "docs" / (name + ".png"), dpi=240)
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


def rollout():
    """The one-policy loop, with immutable token provenance and delayed learning."""
    d = Art(222)
    steel = "#57738D"
    corn = "#D6E5F9"
    warm = "#FFF2D9"
    fall = "#795119"

    def mid(x, y, msg, size=7.6, c=navy, b=False, mono=False):
        d.txt(x, y, msg, size, c, b, "center", mono)

    def link(x, y, x1, y1, c=steel):
        d.arrow(x, y, x1, y1, c, 1.15)

    def section(x, k, title):
        d.box(x, 1, 14, 14, navy, r=4)
        mid(x + 7, 8, k, 8.1, white, True)
        d.txt(x + 19, 8, title, 8.8, navy, True)

    section(1, "1", "Observe")
    section(126, "2", "Time-driven rollout")
    section(350, "3", "Act")
    # The three sources and their queue.
    d.box(1, 22, 106, 79, "#F4F8FB", grid, 4)
    for y in (48, 74):
        d.line(8, y, 100, y, grid, 0.55)
    d.box(9, 29, 15, 10, white, teal, 1.5, 0.95)
    d.line(16.5, 39, 16.5, 42, teal, 1)
    d.line(12.5, 42, 20.5, 42, teal, 1)
    d.a.add_patch(p.Polygon([(15, 31), (15, 37), (20, 34)], color=teal, lw=0))
    d.box(9, 55, 15, 10, white, teal, 2.6, 0.95)
    d.line(12, 65, 12, 68, teal, 0.95)
    d.line(12, 68, 16, 65, teal, 0.95)
    for x in (13, 16.5, 20):
        d.dot(x, 60, 0.85, teal)
    d.box(9, 81, 15, 12, teal, r=2)
    mid(16.5, 86.7, ">_", 7, white, True, True)
    for y, msg in [(35, "Screen · 5 Hz"), (61, "User text"), (87, "Tool output")]:
        d.txt(31, y, msg, 7.9, navy, True)
    link(54, 102, 54, 112, teal)
    d.box(1, 113, 106, 33, aqua, "#B6DCD6", 4)
    mid(54, 124, "Ready queue", 8.5, teal, True)
    mid(54, 136, "Time + source", 7.4, teal)
    link(108, 129.5, 124, 129.5, teal)
    # Aligned arrows show arrivals and later admissions on the same wall clock.
    d.box(126, 22, 204, 79, "#F5F8FC", "#BACDE2", 4)
    d.box(126, 22, 204, 21, navy, r=4)
    d.box(126, 36, 204, 7, navy, r=0)
    d.txt(134, 32.5, "Qwen4-35B-A3B", 8.1, white, True)
    d.txt(322, 32.5, "One causal sequence", 7.25, "#D9E9FA", False, "right")
    X = lambda t: 140 + 0.38 * t
    d.line(134, 68, 322, 68, steel, 0.7)
    d.box(134, 79, 188, 13, "#B7D0F4", r=1)
    for arrival, admit, end, src in [
        (0, 10, 50, "Frame"),
        (85, 97, 114, "Text"),
        (200, 210, 250, "Frame"),
        (315, 326, 348, "Log"),
        (400, 410, 450, "Frame"),
    ]:
        center = X(arrival)
        mid(center + (4 if arrival == 0 else 0), 50.5, src, 7.2, teal, True)
        mid(center + (4 if arrival == 0 else 0), 60, str(arrival) + " ms", 6.8, gray)
        d.dot(center, 68, 1.7, teal)
        d.arrow(center, 69, X(admit), 78.8, teal, 0.85)
        d.box(X(admit), 79, X(end) - X(admit), 13, teal, r=0.5)
    d.box(126, 113, 96, 33, aqua, "#B6DCD6", 4)
    mid(174, 124, "Prefill", 8.55, teal, True)
    mid(174, 136, "At a safe boundary", 7.25, teal)
    d.box(234, 113, 96, 33, ice, "#BDCEEA", 4)
    mid(282, 124, "Decode", 8.55, blue, True)
    mid(282, 136, "Until an update", 7.45, blue)
    link(174, 112, 174, 102, teal)
    link(276, 102, 276, 112, blue)
    link(288, 112, 288, 102, blue)
    link(331, 129.5, 348, 129.5, blue)

    # Parser fans out to private or live channels.
    d.box(350, 113, 135, 33, ice, "#BDCEEA", 4)
    mid(417.5, 124, "Action parser", 8.55, blue, True)
    mid(417.5, 136, "Policy bytes only", 7.5, blue)
    link(417, 112, 417, 102, blue)
    d.box(350, 22, 135, 79, "#F4F8FB", grid, 4)
    for j, (icon, msg) in enumerate(
        [
            ("GUI", "Keys and pointer"),
            ("{}", "Edit a code draft"),
            (">_", "Submit a job"),
            ("Aa", "Reply to user"),
        ]
    ):
        y = 33 + j * 19
        d.box(356, y - 6.8, 24, 13.6, "#DEE9F8", r=2)
        mid(368, y, icon, 7.2, blue, True, True)
        d.txt(386, y, msg, 7.6, navy, True)
    # Effects return through externally visible receipts, only after dispatch.
    d.line(349, 61, 340, 61, steel, 1.1)
    d.line(340, 61, 340, 155, steel, 1.1)
    d.line(340, 155, 56, 155, steel, 1.1)
    d.line(56, 155, 56, 149, steel, 1.05)
    link(56, 153.5, 56, 146.8)
    d.box(334, 124, 12, 10, white, r=0)
    d.a.patches[-1].set_zorder(2.5)
    d.box(89, 148.4, 221, 13.2, white, r=2)
    d.a.patches[-1].set_zorder(2.5)
    mid(199.5, 155, "Live desktop returns new frames and receipts", 7.7, navy, True)
    # Training is off the inference path.
    d.line(1, 168, 485, 168, grid, 0.8, "--")
    d.txt(1, 178, "Post-training", 8.25, fall, True)
    d.txt(485, 178, "Fixed policy within a rollout", 7.5, gray, False, "right")
    for x, w, t, u in [
        (1, 145, "Record the trajectory", "Token IDs, origins, timestamps"),
        (169, 145, "Check the outcome", "Artifacts at the deadline"),
        (337, 148, "Update existing weights", "Loss on sampled tokens"),
    ]:
        d.box(x, 188, w, 33, warm, "#EDD8AC", 4)
        mid(x + w / 2, 199, t, 7.9, fall, True)
        mid(x + w / 2, 211, u, 7.25, fall)
    link(148, 204, 167, 204, fall)
    link(316, 204, 335, 204, fall)
    d.save("rollout")


def boundary():
    """An event becomes ready inside a decode step. A second waits during prefill."""
    d = Art(152)

    def mid(x, y, t, size=7.5, c=navy, b=False):
        d.txt(x, y, t, size, c, b, "center")

    d.txt(1, 6, "A   Wall time", 8.6, navy, True)
    d.txt(
        485, 6, "Illustrative single-step schedule in milliseconds", 7.35, gray, False, "right"
    )
    # 190..290 ms. The first resumed sample uses the final visual readout.
    x = lambda t: 96 + (t - 190) * 3.76
    d.txt(1, 31, "Incoming", 7.8, navy, True)
    d.txt(1, 58, "Model", 7.8, navy, True)
    d.txt(x(200) - 4, 22, "Capture at 200", 7.3, teal, True, "right")
    d.line(x(200), 23, x(200), 35, teal, 0.75)
    d.dot(x(200), 35, 2, teal)
    d.line(x(200), 35, x(204), 35, teal, 1.2)
    d.dot(x(204), 35, 2, teal)
    d.txt(x(204) + 2, 22, "Frame ready at 204", 7.25, teal, True)
    d.line(x(204), 25, x(204), 35, teal, 0.75)
    d.line(x(204), 35, x(210), 35, teal, 0.95, "--")
    d.arrow(x(210), 35, x(210), 45, teal, 1.0)
    amber = "#8C5605"
    d.dot(x(236), 35, 2, amber)
    mid(x(236) + 14, 22, "Text ready at 236", 7.3, amber, True)
    d.line(x(236), 25, x(236), 35, amber, 0.75)
    d.line(x(236), 35, x(250), 35, amber, 0.95, "--")
    d.arrow(x(250), 35, x(250), 45, amber, 1.0)
    d.txt(x(250) + 6, 34, "Wait for token 81", 7.3, amber, True)
    for a, b, title, fill, c in [
        (190, 210, "Decode 80", "#D7E6F9", blue),
        (210, 250, "Read frame → 81", "#BDE9DF", teal),
        (250, 270, "Read text → 82", "#FFE7B9", amber),
        (270, 290, "Decode 83", "#D7E6F9", blue),
    ]:
        d.box(x(a) + 0.55, 47, x(b) - x(a) - 1.1, 21, fill, r=1)
        mid((x(a) + x(b)) / 2, 57.5, title, 7.65, c, True)
    for t in [190, 210, 250, 270, 290]:
        d.line(x(t), 68, x(t), 71, gray, 0.7)
        mid(x(t), 77, str(t), 7.3, gray)
    d.line(1, 87, 485, 87, grid, 0.8)
    d.txt(1, 97, "B   Recorded order", 8.5, navy, True)
    d.txt(
        485,
        97,
        "Only sampled targets contribute to the policy loss",
        7.35,
        gray,
        False,
        "right",
    )
    d.txt(1, 118, "Prefix", 7.8, navy, True)
    d.txt(1, 142, "Loss mask", 7.8, navy, True)
    for a, b, title, mask, fill, c in [
        (96, 150, "Token 80", "1", ice, blue),
        (153, 239, "Frame + label", "0", aqua, teal),
        (242, 294, "Token 81", "1", blue, white),
        (297, 360, "User text", "0", "#FFF1D7", amber),
        (363, 416, "Token 82", "1", blue, white),
        (419, 472, "Token 83", "1", ice, blue),
    ]:
        d.box(a, 108, b - a, 20, fill, r=2)
        mid((a + b) / 2, 118, title, 7.45, c, True)
        mid((a + b) / 2, 142, mask, 8, blue if c == white else c, True)
    d.save("boundary")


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
    rollout()
    architecture()
    timing()
    boundary()
