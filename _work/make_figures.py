import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle
import os

OUT = r"P:\AI_Blockchain\_work\figs"
os.makedirs(OUT, exist_ok=True)

C_BLUE = "#DCE9F7"
C_GREEN = "#DFF0E2"
C_ORANGE = "#FCE8D5"
C_PURPLE = "#E8E0F5"
C_GREY = "#EDEDED"
C_YELLOW = "#FFF4CC"


def canvas(w=10, h=6.4):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fc=C_BLUE, ec="#2F4F6F", fs=9, bold=False, rounded=1.2, lw=1.1):
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle=f"round,pad=0.25,rounding_size={rounded}",
                       linewidth=lw, edgecolor=ec, facecolor=fc)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold" if bold else "normal", color="#1B1B1B", zorder=5)
    return (x, y, w, h)


def arrow(ax, p1, p2, text="", color="#33475B", lw=1.2, style="-|>", rad=0.0, fs=8, tx=0, ty=0, ls="-"):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=12,
                        linewidth=lw, color=color, connectionstyle=f"arc3,rad={rad}", linestyle=ls)
    ax.add_patch(a)
    if text:
        ax.text((p1[0] + p2[0]) / 2 + tx, (p1[1] + p2[1]) / 2 + ty, text,
                fontsize=fs, ha="center", va="center", color="#33475B",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))


def top(b):   return (b[0] + b[2] / 2, b[1] + b[3])
def bottom(b): return (b[0] + b[2] / 2, b[1])
def left(b):  return (b[0], b[1] + b[3] / 2)
def right(b): return (b[0] + b[2], b[1] + b[3] / 2)


# ------------------------------------------------------------------ Figure 1.4.1
def fig_architecture():
    fig, ax = canvas(10.5, 7.2)
    ax.text(50, 97, "ModelSentinel — System Architecture", ha="center", va="center",
            fontsize=13, fontweight="bold", color="#1F3864")

    owner = box(ax, 1, 44, 13, 12, "Model Owner /\nAuditor", C_GREY, fs=9, bold=True)
    dash = box(ax, 30, 78, 40, 10, "Flask Web Dashboard\n(enrolment, verification, reports)", C_ORANGE, fs=9, bold=True)

    ref = box(ax, 16, 62, 20, 9, "Reference Dataset R\n(fixed, versioned)", C_GREEN, fs=9)
    base = box(ax, 64, 62, 20, 9, "Baseline Model\n(scikit-learn)", C_GREEN, fs=9)

    ml = box(ax, 2, 44, 17, 11, "ML Pipeline\nModule", C_BLUE, fs=9, bold=True)
    fp = box(ax, 23, 44, 18, 11, "Fingerprint\nEngine Module", C_BLUE, fs=9, bold=True)
    cmp = box(ax, 45, 44, 18, 11, "Comparison\nEngine Module", C_BLUE, fs=9, bold=True)
    rep = box(ax, 67, 44, 17, 11, "Reporting\nModule", C_BLUE, fs=9, bold=True)

    db = box(ax, 10, 25, 22, 10, "Audit Database\n(SQLite + hash chain)", C_PURPLE, fs=8.5)
    reg = box(ax, 39, 25, 24, 10, "ModelFingerprintRegistry\n(Solidity contract)", C_YELLOW, fs=8.5)
    repst = box(ax, 70, 25, 20, 10, "Report Store\n(JSON / CSV / PDF)", C_PURPLE, fs=8.5)

    chain = box(ax, 33, 7, 36, 10, "Hardhat Local Blockchain\n(chain ID 31337, JSON-RPC)", C_GREY, fs=9, bold=True)

    arrow(ax, right(owner), left(dash), "submit /\nreview", tx=1, ty=1.5)
    arrow(ax, (40, 78), bottom(ref), "")
    arrow(ax, (60, 78), bottom(base), "")
    arrow(ax, (34, 78), top(ml), "")
    arrow(ax, (44, 78), top(fp), "")
    arrow(ax, (58, 78), top(cmp), "")
    arrow(ax, (67, 78), top(rep), "")

    arrow(ax, right(ref), (64, 66.5), "training data", ty=1.5)
    arrow(ax, bottom(ml), (18, 35), "model", tx=-4)
    arrow(ax, bottom(fp), top(reg), "fingerprint", tx=-2)
    arrow(ax, bottom(cmp), top(reg), "verify / read", tx=8)
    arrow(ax, bottom(ml), (25, 30), "metadata", tx=1)
    arrow(ax, bottom(cmp), (24, 30), "result", tx=-4)
    arrow(ax, bottom(rep), top(repst), "")
    arrow(ax, bottom(db), (40, 17), "", rad=0.0)
    arrow(ax, (49, 25), top(chain), "")
    arrow(ax, (66, 25), (66, 17), "")

    ax.text(50, 2.5, "All verification decisions and their evidence are persisted in an append-only audit log.",
            ha="center", fontsize=8, style="italic", color="#555555")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_architecture.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ Figure 3.2.1
def fig_pipeline():
    fig, ax = canvas(10.5, 6.2)
    ax.text(50, 97, "Behavioral Fingerprint Generation and Verification", ha="center",
            fontsize=12.5, fontweight="bold", color="#1F3864")

    steps = [
        (2, 70, 14, 11, "Fixed\nreference set R"),
        (19, 70, 14, 11, "Baseline\npredictions p(x)"),
        (36, 70, 14, 11, "Canonical\nJSON"),
        (53, 70, 14, 11, "SHA-256\nhash"),
        (70, 70, 14, 11, "Behavioral\nfingerprint F"),
        (85, 70, 13, 11, "Anchor in\nsmart contract"),
    ]
    cols = [C_GREEN, C_GREEN, C_BLUE, C_BLUE, C_YELLOW, C_YELLOW]
    boxes = []
    for (x, y, w, h, t), c in zip(steps, cols):
        boxes.append(box(ax, x, y, w, h, t, c, fs=8.5, bold=True))
    for i in range(len(boxes) - 1):
        arrow(ax, right(boxes[i]), left(boxes[i + 1]))

    ax.text(3, 86, "ENROLMENT (trusted)", fontsize=9, fontweight="bold", color="#2E6B3A")
    ax.plot([3, 97], [84, 84], color="#B7D3BE", lw=1)

    ax.text(3, 54, "VERIFICATION (zero execution of untrusted files)", fontsize=9, fontweight="bold", color="#8A4B08")
    ax.plot([3, 97], [52, 52], color="#E8C39E", lw=1)

    cand = box(ax, 2, 34, 16, 11, "Candidate\ndescriptor JSON", C_ORANGE, fs=8.5, bold=True)
    val = box(ax, 22, 34, 16, 11, "Schema and\nhash validation", C_ORANGE, fs=8.5)
    rec = box(ax, 42, 34, 16, 11, "Recompute\nfingerprint", C_BLUE, fs=8.5)
    agr = box(ax, 62, 34, 16, 11, "Agreement and\ndivergence scores", C_BLUE, fs=8.5)
    dec = box(ax, 82, 31, 15, 17, "Decision\nengine", C_PURPLE, fs=9, bold=True)

    for a, b in [(cand, val), (val, rec), (rec, agr), (agr, dec)]:
        arrow(ax, right(a), left(b))

    outs = [
        (14, 10, 18, 10, "Fingerprint match\n→ unchanged", C_GREEN),
        (37, 10, 20, 10, "High agreement\n→ authorized update", C_GREEN),
        (62, 10, 18, 10, "Low agreement\n→ tampered / clone", "#F8D7DA"),
        (83, 10, 14, 10, "Audit and\nreport", C_GREY),
    ]
    ob = []
    for x, y, w, h, t, c in outs:
        ob.append(box(ax, x, y, w, h, t, c, fs=8))
    for b in ob[:3]:
        arrow(ax, (dec[0] + dec[2] / 2, dec[1]), top(b), "", rad=0)
    arrow(ax, right(ob[2]), left(ob[3]), "")

    ax.text(50, 3, "F = SHA-256( canonical_json( [p(x) for x in R] ) )",
            ha="center", fontsize=9, family="monospace",
            bbox=dict(boxstyle="round,pad=0.35", fc="#F4F6F8", ec="#BFC9D4"))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_pipeline.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ Activity diagram
def fig_activity():
    fig, ax = canvas(8.6, 9.6)

    def act(y, text, fc=C_BLUE):
        return box(ax, 26, y, 48, 6.2, text, fc, fs=9)

    def diamond(cx, cy, w, h, text):
        pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
        ax.add_patch(Polygon(pts, closed=True, fc=C_YELLOW, ec="#2F4F6F", lw=1.1))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=8.5)

    ax.add_patch(Circle((50, 96), 1.6, fc="#2F4F6F", ec="#2F4F6F"))
    a1 = act(85, "User submits model file or safe JSON descriptor", C_ORANGE)
    a2 = act(75, "Dashboard validates descriptor schema and checksums")
    d1y = 66
    diamond(50, d1y, 22, 10, "Descriptor valid?")
    a3 = act(53, "Reject request and write failure to audit log", "#F8D7DA")
    a4 = act(44, "Recompute behavioral fingerprint and load registered baseline")
    d2y = 34
    diamond(50, d2y, 24, 10, "Fingerprint\nexists on-chain?")
    a5 = act(22, "Compute agreement and divergence against baseline predictions")
    d3y = 12
    diamond(50, d3y, 26, 10, "Agreement ≥\nthreshold?")
    a6 = box(ax, 79, 21, 19, 6.2, "Register new\nversion", C_GREEN, fs=8.5)
    a7 = box(ax, 79, 9, 19, 6.2, "Flag tampering /\nunauthorized clone", "#F8D7DA", fs=8.5)
    a8 = box(ax, 79, 43, 19, 6.2, "Verify as\ntrusted model", C_GREEN, fs=8.5)
    a9 = box(ax, 5, 6.5, 20, 7, "Generate JSON/CSV/PDF\nreport and log evidence", C_GREY, fs=8)
    ax.add_patch(Circle((50, 2.5), 1.6, fc="white", ec="#2F4F6F", lw=1.2))
    ax.add_patch(Circle((50, 2.5), 1.05, fc="#2F4F6F", ec="#2F4F6F"))

    arrow(ax, (50, 94.4), top(a1))
    arrow(ax, bottom(a1), top(a2))
    arrow(ax, bottom(a2), (50, d1y + 5))
    arrow(ax, (50, d1y - 5), top(a3))
    ax.text(52, 60, "No", fontsize=8.5, fontweight="bold")
    arrow(ax, (61, d1y), (74, 48), "Yes", tx=2, ty=2)
    arrow(ax, (26, 47), bottom_left := (50, 38.9) if False else (50, 39), "")
    arrow(ax, bottom(a4), (50, d2y + 5))
    arrow(ax, (38, d2y), (30, 30), "No", tx=-3)
    arrow(ax, (62, d2y), (79, 46), "Yes", tx=3, ty=1)
    arrow(ax, (50, d2y - 5), top(a5), "New / changed", tx=11)
    arrow(ax, bottom(a5), (50, d3y + 5))
    arrow(ax, (63, d3y), (79, 24), "Yes", tx=2, ty=1)
    arrow(ax, (37, d3y), (79, 12), "No", tx=-3, ty=-2)
    for b in [a6, a7]:
        arrow(ax, (79, b[1] + 3.1), (25, 9), "")
    arrow(ax, (15, 6.5), (15, 4.1), "")
    arrow(ax, (25, 9), (50, 4.1), "")

    # fix arrow from a1 invalid branch
    arrow(ax, (50, d1y - 5), top(a3))
    # arrow from invalid to a9
    arrow(ax, bottom(a3), (25, 13.5), "", rad=0.25)
    ax.text(50, 99.5, "", ha="center")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_activity.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ DFD level 0
def fig_dfd0():
    fig, ax = canvas(9.5, 5.6)
    ent1 = box(ax, 2, 40, 16, 12, "Model Owner /\nAuditor", C_GREY, fs=9, bold=True)
    proc = box(ax, 34, 36, 30, 22, "0\n\nModelSentinel\nSystem", C_ORANGE, fs=11, bold=True)
    ent2 = box(ax, 80, 40, 17, 12, "Blockchain\nNetwork", C_YELLOW, fs=9, bold=True)
    store = box(ax, 38, 8, 22, 12, "D1 | Audit\nDatabase", C_PURPLE, fs=9)

    arrow(ax, right(ent1), left(proc), "model descriptor,\nverification request", ty=3)
    arrow(ax, left(proc), right(ent1), "decision, report", ty=-3, rad=0)
    arrow(ax, right(proc), left(ent2), "fingerprint, verify", ty=3)
    arrow(ax, left(ent2), right(proc), "on-chain record", ty=-3)
    arrow(ax, bottom(proc), top(store), "evidence, results")
    ax.text(50, 3, "Fig. 4.2  Data Flow Diagram — Level 0 (context diagram)", ha="center", fontsize=9, style="italic")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_dfd0.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ DFD level 1
def fig_dfd1():
    fig, ax = canvas(10.2, 7.4)
    user = box(ax, 1, 55, 13, 12, "Model Owner /\nAuditor", C_GREY, fs=8.5, bold=True)
    chain = box(ax, 85, 55, 14, 12, "Blockchain\nRegistry", C_YELLOW, fs=8.5, bold=True)

    p1 = box(ax, 24, 76, 22, 10, "1.0\nManage model and\ndescriptor", C_ORANGE, fs=8)
    p2 = box(ax, 51, 76, 20, 10, "2.0\nCompute behavioral\nfingerprint", C_ORANGE, fs=8)
    p3 = box(ax, 24, 51, 22, 10, "3.0\nCompare with\nbaseline", C_ORANGE, fs=8)
    p4 = box(ax, 51, 51, 20, 10, "4.0\nAnchor / verify\non-chain", C_ORANGE, fs=8)
    p5 = box(ax, 24, 26, 22, 10, "5.0\nRecord audit\nevidence", C_ORANGE, fs=8)
    p6 = box(ax, 51, 26, 20, 10, "6.0\nGenerate\nreport", C_ORANGE, fs=8)

    d1 = box(ax, 78, 76, 17, 10, "D1 | Models", C_PURPLE, fs=8)
    d2 = box(ax, 78, 51, 17, 10, "D2 | Fingerprints", C_PURPLE, fs=8)
    d3 = box(ax, 78, 26, 17, 10, "D3 | Audit log", C_PURPLE, fs=8)
    d4 = box(ax, 12, 26, 17, 10, "D4 | Reports", C_PURPLE, fs=8)

    arrow(ax, right(user), (24, 80), "descriptor", ty=2.5)
    arrow(ax, (24, 55), left(user), "decision", ty=2.5)
    arrow(ax, right(p1), left(p2), "")
    arrow(ax, right(p2), left(d1), "")
    arrow(ax, bottom(p1), top(p3), "")
    arrow(ax, bottom(p2), top(p4), "")
    arrow(ax, bottom(p4), top(p6), "")
    arrow(ax, right(p3), left(p4), "scores", ty=1.5)
    arrow(ax, right(p4), left(d2), "")
    arrow(ax, right(p4), left(chain), "register /\nread", ty=3)
    arrow(ax, left(chain), right(p4), "record", ty=-3)
    arrow(ax, bottom(p3), top(p5), "")
    arrow(ax, bottom(p5), (22, 31), "")
    arrow(ax, left(p5), right(d4), "evidence", ty=1.5)
    arrow(ax, left(p6), right(d3), "")
    arrow(ax, bottom(p5), (12, 31), "")
    arrow(ax, bottom(p6), (61, 20), "")
    arrow(ax, (61, 20), (20, 20), "")
    arrow(ax, (20, 20), bottom(d4), "")

    ax.text(50, 5, "Fig. 4.3  Data Flow Diagram — Level 1", ha="center", fontsize=9, style="italic")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_dfd1.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ Collaboration
def fig_collab():
    fig, ax = canvas(9.8, 6.8)
    objs = {
        "aud": box(ax, 2, 62, 18, 10, ":Auditor", C_GREY, fs=9, bold=True),
        "dash": box(ax, 31, 76, 20, 10, ":Dashboard", C_ORANGE, fs=9, bold=True),
        "fp": box(ax, 60, 76, 19, 10, ":FingerprintEngine", C_BLUE, fs=8.5, bold=True),
        "cmp": box(ax, 80, 55, 18, 10, ":ComparisonEngine", C_BLUE, fs=8.5, bold=True),
        "reg": box(ax, 55, 48, 19, 10, ":RegistryContract", C_YELLOW, fs=8.5, bold=True),
        "db": box(ax, 31, 20, 18, 10, ":AuditDatabase", C_PURPLE, fs=8.5, bold=True),
        "rep": box(ax, 58, 20, 18, 10, ":ReportGenerator", C_PURPLE, fs=8.5, bold=True),
    }
    arrow(ax, right(objs["aud"]), left(objs["dash"]), "1: submit descriptor", ty=2.5)
    arrow(ax, bottom(objs["dash"]), top(objs["db"]), "2: validate and persist", tx=4)
    arrow(ax, right(objs["dash"]), left(objs["fp"]), "3: compute F", ty=1.5)
    arrow(ax, right(objs["fp"]), (80, 60), "4: compare", ty=2)
    arrow(ax, bottom(objs["cmp"]), (74, 58), "5: verify", tx=3)
    arrow(ax, left(objs["reg"]), right(objs["db"]), "6: anchored record", ty=-2)
    arrow(ax, bottom(objs["cmp"]), top(objs["rep"]), "7: decision", tx=5)
    arrow(ax, left(objs["rep"]), right(objs["db"]), "8: evidence", ty=2)
    arrow(ax, bottom(objs["db"]), (40, 8), "9: audit trail", tx=6)
    arrow(ax, (40, 8), (2, 8), "")
    arrow(ax, (2, 8), (2, 62), "")
    ax.text(50, 2.5, "Numbered messages show the order of interactions for a verification request.",
            ha="center", fontsize=8, style="italic", color="#555555")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_collab.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ Module interaction
def fig_modules():
    fig, ax = canvas(9.8, 5.8)
    m1 = box(ax, 3, 72, 20, 12, "Flask Dashboard\nModule", C_ORANGE, fs=8.5, bold=True)
    m2 = box(ax, 29, 72, 20, 12, "ML Pipeline\nModule", C_GREEN, fs=8.5, bold=True)
    m3 = box(ax, 55, 72, 20, 12, "Fingerprint Engine\nModule", C_BLUE, fs=8.5, bold=True)
    m4 = box(ax, 80, 72, 17, 12, "Comparison\nModule", C_BLUE, fs=8.5, bold=True)
    m5 = box(ax, 20, 38, 24, 12, "Smart Contract Module\n(Solidity + Web3.py)", C_YELLOW, fs=8.5, bold=True)
    m6 = box(ax, 56, 38, 22, 12, "Audit Database\nModule", C_PURPLE, fs=8.5, bold=True)
    m7 = box(ax, 38, 9, 24, 11, "Reporting and Export\n(JSON / CSV / PDF)", C_GREY, fs=8.5, bold=True)

    arrow(ax, right(m1), left(m2), "model metadata", ty=2)
    arrow(ax, right(m2), left(m3), "predictions", ty=2)
    arrow(ax, right(m3), left(m4), "fingerprint", ty=2)
    arrow(ax, bottom(m2), top(m5), "register", tx=4)
    arrow(ax, bottom(m3), top(m6), "hash", tx=5)
    arrow(ax, bottom(m4), top(m6), "result", tx=-5)
    arrow(ax, bottom(m5), (38, 15), "")
    arrow(ax, bottom(m6), (56, 15), "")
    arrow(ax, left(m6), right(m7), "records", ty=1)
    arrow(ax, left(m1), (10, 15), "", rad=0.0)
    arrow(ax, (10, 15), left(m7), "")
    ax.text(50, 3, "Fig. 5.1  Module interaction diagram", ha="center", fontsize=9, style="italic")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_modules.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


for fn in [fig_architecture, fig_pipeline, fig_activity, fig_dfd0, fig_dfd1, fig_collab, fig_modules]:
    fn()
print("figures written to", OUT)
