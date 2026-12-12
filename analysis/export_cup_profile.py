"""Deformed cup section -> closed profile for the next drawing stage.

The cup is annealed between stages, so the next stage starts from the deformed
shape with no residual stress or plastic strain (fresh annealed material).
This script takes the nodal export of a finished stage, builds the closed
outline of the deformed blank and moves it so that the outer base sits at y = 0
(the top face of the next die).

Usage: python analysis/export_cup_profile.py <stage> <out_csv>
       e.g.  python analysis/export_cup_profile.py rp3 fea/draw2/cup_profile.csv
"""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
stage = sys.argv[1] if len(sys.argv) > 1 else "rp3"
out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "fea" / "draw2" / "cup_profile.csv"
res = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "results"
T0, RB = 3.3, 12.0
tol = 1e-4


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

outer = np.where(np.abs(Y0) < tol)[0];        outer = outer[np.argsort(X0[outer])]
rim   = np.where(np.abs(X0 - RB) < tol)[0];   rim   = rim[np.argsort(Y0[rim])]
inner = np.where(np.abs(Y0 - T0) < tol)[0];   inner = inner[np.argsort(-X0[inner])]
axis  = np.where(np.abs(X0) < tol)[0];        axis  = axis[np.argsort(-Y0[axis])]

# closed loop, counter-clockwise: outer surface -> rim -> inner surface -> axis
loop = np.r_[outer, rim[1:-1], inner, axis[1:-1]]
lab = np.array(["O"] * len(outer) + ["R"] * (len(rim) - 2) + ["I"] * len(inner) + ["A"] * (len(axis) - 2))
P = np.c_[x[loop], y[loop]]
P[:, 0] = np.where(np.abs(P[:, 0]) < 1e-3, 0.0, P[:, 0])   # axis nodes exactly on x = 0
P[:, 1] -= P[:, 1].min()                                    # outer base on y = 0

# drop points closer than 1 µm (duplicates at the corners)
keep = np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-3]
P, lab = P[keep], lab[keep]
if np.hypot(*(P[0] - P[-1])) < 1e-3:
    P, lab = P[:-1], lab[:-1]

out.parent.mkdir(parents=True, exist_ok=True)
np.savetxt(out, P, delimiter=",", fmt="%.5f", header="x_mm,y_mm", comments="")
# surface label of each profile point (O outer, R rim, I inner, A axis) for the
# next stage's thickness evaluation; kept separate so the NX journal reads 2 columns
with open(out.with_name(out.stem + "_labels.csv"), "w") as f:
    f.write("surface\n" + "\n".join(lab) + "\n")
area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
xc = np.sum((P[:, 0] + np.roll(P[:, 0], -1)) *
            (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])) / (6 * area)
print(f"{stage}: {len(P)} profile points -> {out}")
print(f"section area {area:.2f} mm2, volume (Pappus) {2*np.pi*xc*area:.0f} mm3 "
      f"(blank: {np.pi*RB**2*T0:.0f} mm3)")
print(f"outer radius max {P[:,0].max():.3f}, height {P[:,1].max():.3f}, "
      f"inner base y {y[inner].min() - y[outer].min():.3f}")
