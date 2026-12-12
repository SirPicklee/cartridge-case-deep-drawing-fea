"""Deformed cup after a REDRAW stage -> closed profile for the next stage.

Same output as export_cup_profile.py (cup_profile.csv + cup_profile_labels.csv),
but the starting blank of the finished stage was itself a cup: its boundary nodes
are matched to that stage's starting outline and labels (O/R/I/A).
Usage: python analysis/export_cup_profile_redraw.py <stage> <prev_profile_dir> <out_dir>
  e.g. python analysis/export_cup_profile_redraw.py draw2mu fea/draw2 fea/draw3
"""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
stage, prev_dir, out_dir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
res = ROOT / "results"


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

P = np.loadtxt(prev_dir / "cup_profile.csv", delimiter=",", skiprows=1)
lab = np.loadtxt(prev_dir / "cup_profile_labels.csv", dtype=str, skiprows=1)
P[:, 1] += Y0.min() - P[:, 1].min()
A, B = P, np.roll(P, -1, axis=0); AB = B - A; L2 = (AB ** 2).sum(1)
seg_lab = np.where(lab == np.roll(lab, -1), lab, lab)    # segment takes its start label
pos = np.full(len(n), np.nan)
for k in range(len(n)):
    q = np.array([X0[k], Y0[k]])
    t = np.clip(((q - A) * AB).sum(1) / L2, 0, 1)
    d = np.hypot(*(A + t[:, None] * AB - q).T)
    j = d.argmin()
    if d[j] < 2e-3:
        pos[k] = j + t[j]
bnd = np.where(~np.isnan(pos))[0]
bnd = bnd[np.argsort(pos[bnd])]                 # boundary nodes in loop order
blab = seg_lab[np.floor(pos[bnd]).astype(int) % len(P)]
Q = np.c_[x[bnd], y[bnd]]
Q[:, 0] = np.where(np.abs(Q[:, 0]) < 1e-3, 0.0, Q[:, 0])
Q[:, 1] -= Q[:, 1].min()
keep = np.r_[True, np.hypot(*np.diff(Q, axis=0).T) > 1e-3]
Q, blab = Q[keep], blab[keep]

out_dir.mkdir(parents=True, exist_ok=True)
np.savetxt(out_dir / "cup_profile.csv", Q, delimiter=",", fmt="%.5f", header="x_mm,y_mm", comments="")
with open(out_dir / "cup_profile_labels.csv", "w") as f:
    f.write("surface\n" + "\n".join(blab) + "\n")
area = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
xc = np.sum((Q[:, 0] + np.roll(Q[:, 0], -1)) *
            (Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])) / (6 * area)
print(f"{stage}: {len(Q)} profile points -> {out_dir/'cup_profile.csv'}")
print("labels:", {s: int((blab == s).sum()) for s in "ORIA"})
print(f"volume (Pappus) {2*np.pi*xc*area:.0f} mm3 (blank 1493), outer r max {Q[:,0].max():.3f}, height {Q[:,1].max():.3f}")
