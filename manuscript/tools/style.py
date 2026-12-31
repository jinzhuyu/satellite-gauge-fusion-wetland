"""Shared figure style: the 'forest' six-colour palette (dark / main / light), line styles, markers and hatches."""
import matplotlib as mpl

PAL = {  # name: (dark, main, light)
    "moss": ("#87A03A", "#9FB361", "#CDD7AC"),
    "sky": ("#4A8FBA", "#6EA5C8", "#B3D0E2"),
    "brown": ("#8A4B26", "#A16F51", "#CEB3A4"),
    "green": ("#1F4D36", "#4C715E", "#A1B4AB"),
    "sand": ("#AB916E", "#C6B08F", "#EDE3D0"),
    "plum": ("#7B4B7A", "#956F95", "#CDB2CF"),
}
ORDER = ["moss", "sky", "brown", "green", "sand", "plum"]
LS = {"moss": "-", "sky": "--", "brown": "-.", "green": ":", "sand": (0, (6, 2)), "plum": (0, (4, 1.5, 1, 1.5, 1, 1.5))}
MK = {"moss": "o", "sky": "s", "brown": "^", "green": "D", "sand": "v", "plum": "P"}
HATCH = {"moss": "", "sky": "////", "brown": "....", "green": "xxxx", "sand": "----", "plum": "\\\\\\\\"}
INK = "#222222"; GRID = "#DDDDDD"

# fixed semantic assignments (colour follows the entity, never its rank)
SYS = {"EDEN": "sky", "CRMS": "brown"}
NCOL = {0: "sand", 3: "moss", 10: "sky", 20: "brown", 84: "green"}
COMP = {"A": "green", "T": "sky", "Bk": "brown", "X": "plum", "V": "sand"}
MM = 1 / 25.4
W2 = 190 * MM; W15 = 140 * MM; W1 = 90 * MM


def setup():
    mpl.rcParams.update({
        "font.family": "Arial", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.8, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "lines.linewidth": 1.2, "lines.markersize": 4, "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
        "legend.frameon": False, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 600,
        "hatch.linewidth": 0.5, "axes.grid": False,
    })


def panel(ax, s, x=-0.14, y=1.04):
    ax.text(x, y, f"({s})", transform=ax.transAxes, fontweight="bold", fontsize=8.5, va="bottom", ha="left")


def c(name, shade=1):
    return PAL[name][shade]
