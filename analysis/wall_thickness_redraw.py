"""Wall thickness after a redraw stage (blank = cup from the previous stage).

Inputs : results/<stage>_ux.txt, results/<stage>_uy.txt  (BLANK, node locations on)
         fea/<stage>/cup_profile.csv + cup_profile_labels.csv (export_cup_profile.py)
Outputs: results/<stage>_thickness.csv / .png

Boundary nodes of the stage mesh are matched to the starting cup outline; the
labels tell which belong to the outer and the inner surface. Thickness at each
inner-surface node = shortest distance to the deformed outer-surface polyline.
Usage: python analysis/wall_thickness_redraw.py draw2 [results_dir] [out_dir]
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
stage = sys.argv[1] if len(sys.argv) > 1 else "draw2"
res = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results"
out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else res
prof_dir = Path(sys.argv[4]) if len(sys.argv) > 4 else ROOT / "fea" / stage
T_REF = 3.3   # original strip thickness


def load(path):
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        next(f)
        for line in f:
            p = line.strip().replace(",", ".").split("\t")
            if len(p) >= 5:
                rows.append([float(v) for v in p[:5]])
    return {int(r[0]): r for r in rows}


ux, uy = load(res / f"{stage}_ux.txt"), load(res / f"{stage}_uy.txt")
n = sorted(set(ux) & set(uy))
X0 = np.array([ux[i][1] for i in n]); Y0 = np.array([ux[i][2] for i in n])
x = X0 + np.array([ux[i][4] for i in n]); y = Y0 + np.array([uy[i][4] for i in n])

P = np.loadtxt(prof_dir / "cup_profile.csv", delimiter=",", skiprows=1)
lab = np.loadtxt(prof_dir / "cup_profile_labels.csv", dtype=str, skiprows=1)
P[:, 1] += Y0.min() - P[:, 1].min()          # same placement as in the NX journal
A, B = P, np.roll(P, -1, axis=0)
seg_lab = np.where(lab == np.roll(lab, -1), lab, "X")   # segment between two labels

AB = B - A
L2 = (AB ** 2).sum(1)
idx = np.empty(len(n), int); pos = np.empty(len(n)); dist = np.empty(len(n))
for k in range(len(n)):
    q = np.array([X0[k], Y0[k]])
    t = np.clip(((q - A) * AB).sum(1) / L2, 0, 1)
    d = np.hypot(*(A + t[:, None] * AB - q).T)
    j = d.argmin(); idx[k], pos[k], dist[k] = j, j + t[j], d[j]
on = dist < 2e-3
outer = np.where(on & (seg_lab[idx] == "O"))[0]; outer = outer[np.argsort(pos[outer])]
inner = np.where(on & (seg_lab[idx] == "I"))[0]; inner = inner[np.argsort(-pos[inner])]  # axis -> rim

Q = np.c_[x[outer], y[outer]]; QA, QB = Q[:-1], Q[1:]; QAB = QB - QA; QL2 = (QAB ** 2).sum(1)
def d_outer(p):
    t = np.clip(((p - QA) * QAB).sum(1) / QL2, 0, 1)
    return np.hypot(*(QA + t[:, None] * QAB - p).T).min()
thk = np.array([d_outer(np.array([x[i], y[i]])) for i in inner])
yb = y[outer].min()
h = y[inner] - yb                         # height above the outer base (deformed)
s = np.r_[0, np.cumsum(np.hypot(np.diff(x[inner]), np.diff(y[inner])))]

out_dir.mkdir(parents=True, exist_ok=True)
np.savetxt(out_dir / f"{stage}_thickness.csv",
           np.c_[s, x[inner], h, thk, (thk / T_REF - 1) * 100], delimiter=",", fmt="%.5f",
           header="arc_from_axis_mm,r_def_mm,height_mm,thickness_mm,change_vs_strip_pct", comments="")
wall = (x[inner] > x[inner].max() - 0.5)
i_min = thk.argmin()
print(f"stage {stage}: {len(inner)} inner / {len(outer)} outer surface nodes")
print(f"base (axis)        : {thk[0]:.3f} mm ({(thk[0]/T_REF-1)*100:+.1f} % vs strip)")
print(f"minimum            : {thk[i_min]:.3f} mm ({(thk[i_min]/T_REF-1)*100:+.1f} %) at height {h[i_min]:.2f} mm, r {x[inner][i_min]:.2f}")
print(f"wall (straight part): {thk[wall].min():.3f} - {thk[wall].max():.3f} mm")
print(f"rim                : {thk[-1]:.3f} mm")
print(f"cup: outer radius {x[outer].max():.3f} (OD {2*x[outer].max():.2f}), inner radius {x[inner].max():.3f}, "
      f"height {y[outer].max()-yb:.2f} mm")

fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.8))
a1.plot(x[outer], y[outer] - yb, color="0.3", label="outer surface")
sc = a1.scatter(x[inner], h, c=thk, s=10, cmap="viridis", label="inner surface")
fig.colorbar(sc, ax=a1, label="wall thickness (mm)")
a1.set_aspect("equal"); a1.set_xlabel("r (mm)"); a1.set_ylabel("height (mm)")
a1.set_title(f"{stage}: deformed section"); a1.legend(fontsize=8, loc="upper left")
a2.plot(h, thk, color="C0")
a2.axhline(T_REF, color="0.5", ls="--", lw=1, label=f"strip t0 = {T_REF} mm")
a2.set_xlabel("height above outer base (mm)"); a2.set_ylabel("wall thickness (mm)")
a2.set_title("thickness along the cup (base -> rim)"); a2.grid(alpha=0.3); a2.legend(fontsize=8)
fig.tight_layout(); fig.savefig(out_dir / f"{stage}_thickness.png", dpi=150)
