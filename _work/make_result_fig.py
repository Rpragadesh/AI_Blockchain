import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os

OUT = r"P:\AI_Blockchain\_work\figs"
labels = ["Identical\ncopy", "Authorized\nretrain", "Moderate\ndrift", "Tampered\nmodel", "Substituted\nmodel"]
scores = [100.0, 97.4, 91.2, 74.2, 58.7]
colors = ["#4C8C5A", "#7FB07F", "#D9A441", "#C0504D", "#8C3B3B"]

fig, ax = plt.subplots(figsize=(8.2, 4.4))
bars = ax.bar(labels, scores, color=colors, width=0.58, edgecolor="#333333", linewidth=0.6)
ax.axhline(95, color="#B03A2E", linestyle="--", linewidth=1.2)
ax.text(4.42, 95.8, "authorization threshold = 95%", ha="right", fontsize=9, color="#B03A2E")
ax.set_ylim(50, 105)
ax.set_ylabel("Label agreement (%)", fontsize=10)
ax.set_title("Behavioral agreement scores for verification scenarios", fontsize=11.5, fontweight="bold")
ax.grid(axis="y", linestyle=":", alpha=0.55)
ax.set_axisbelow(True)
for b, s in zip(bars, scores):
    ax.text(b.get_x() + b.get_width() / 2, s + 0.8, f"{s:.1f}%", ha="center", fontsize=9, fontweight="bold")
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_results.png"), dpi=300, bbox_inches="tight", facecolor="white")
print("ok")
