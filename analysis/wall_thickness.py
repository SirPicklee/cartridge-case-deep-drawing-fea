"""Wall thickness of the drawn cup from Ansys nodal displacements.

Inputs  (Mechanical: Directional Deformation X / Y on the BLANK, exported as
text with File > Options > Export > Include Node Location = Yes):
    results/<stage>_ux.txt, results/<stage>_uy.txt
Outputs:
    results/<stage>_thickness.csv   thickness along the cup (inner-surface nodes)
    results/<stage>_thickness.png   deformed section + thickness profile

Method: in the undeformed blank the outer cup surface is y = 0 (die side) and
the inner surface is y = t0 (punch side). Both are moved to their deformed
positions; the local wall thickness at each inner-surface node is its shortest
distance to the deformed outer-surface polyline.

Usage:  python analysis/wall_thickness.py [stage] [results_dir] [out_dir]
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = 3.3  # initial blank thickness, mm (data/process_geometry.md)

ROOT = Path(__file__).resolve().parents[1]
stage = sys.argv[1] if len(sys.argv) > 1 else "cup1"
res_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results"
out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else res_dir


def load(path):
    """Ansys text export: tab separated, decimal comma, header row."""
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        next(f)
        for line in f:
            p = line.strip().replace(",", ".").split("\t")
            if len(p) >= 5:
                rows.append([float(v) for v in p[:5]])
    a = np.array(rows)
    return {int(n): (x, y, u) for n, x, y, _, u in a}


ux = load(res_dir / f"{stage}_ux.txt")
uy = load(res_dir / f"{stage}_uy.txt")
nodes = sorted(set(ux) & set(uy))
X0 = np.array([ux[n][0] for n in nodes])
Y0 = np.array([ux[n][1] for n in nodes])
x = X0 + np.array([ux[n][2] for n in nodes])
y = Y0 + np.array([uy[n][2] for n in nodes])

tol = 1e-4
outer = np.where(np.abs(Y0) < tol)[0]
inner = np.where(np.abs(Y0 - T0) < tol)[0]
outer = outer[np.argsort(X0[outer])]
inner = inner[np.argsort(X0[inner])]

P = np.c_[x[outer], y[outer]]          # outer polyline (deformed)
A, B = P[:-1], P[1:]
AB = B - A
L2 = (AB ** 2).sum(1)


def dist_to_outer(q):
    t = np.clip(((q - A) * AB).sum(1) / L2, 0.0, 1.0)
    proj = A + t[:, None] * AB
    return np.sqrt(((q - proj) ** 2).sum(1)).min()


thk = np.array([dist_to_outer(np.array([x[i], y[i]])) for i in inner])
r0 = X0[inner]

# arc length along the deformed inner surface (cup centre -> rim)
s = np.r_[0, np.cumsum(np.hypot(np.diff(x[inner]), np.diff(y[inner])))]

out_dir.mkdir(parents=True, exist_ok=True)
np.savetxt(out_dir / f"{stage}_thickness.csv",
           np.c_[r0, s, x[inner], y[inner], thk, (thk / T0 - 1) * 100],
           delimiter=",", fmt="%.5f",
           header="r0_mm,arc_mm,x_def_mm,y_def_mm,thickness_mm,change_pct", comments="")

i_min, i_max = thk.argmin(), thk.argmax()
print(f"stage {stage}: {len(inner)} inner / {len(outer)} outer surface nodes")
print(f"base (r0=0)      : {thk[0]:.3f} mm ({(thk[0]/T0-1)*100:+.1f} %)")
print(f"minimum          : {thk[i_min]:.3f} mm ({(thk[i_min]/T0-1)*100:+.1f} %) at r0 = {r0[i_min]:.2f} mm")
print(f"maximum          : {thk[i_max]:.3f} mm ({(thk[i_max]/T0-1)*100:+.1f} %) at r0 = {r0[i_max]:.2f} mm")
print(f"rim (r0={r0[-1]:.1f})    : {thk[-1]:.3f} mm ({(thk[-1]/T0-1)*100:+.1f} %)")
print(f"cup height       : {y[inner].max() - y[outer].min():.2f} mm, "
      f"outer radius at rim {x[outer][-1]:.2f} mm")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
ax1.plot(x[outer], y[outer], "-", color="0.3", label="outer surface")
ax1.plot(x[inner], y[inner], "-", color="C0", label="inner surface")
sc = ax1.scatter(x[inner], y[inner], c=thk, cmap="viridis", s=12, zorder=3)
fig.colorbar(sc, ax=ax1, label="wall thickness (mm)")
ax1.set_aspect("equal")
ax1.set_xlabel("r (mm)")
ax1.set_ylabel("z (mm)")
ax1.set_title(f"{stage}: deformed section")
ax1.legend(loc="lower left", fontsize=8)

ax2.plot(r0, thk, "-", color="C0")
ax2.axhline(T0, color="0.5", ls="--", lw=1, label=f"blank t0 = {T0} mm")
ax2.set_xlabel("original radial position in blank, r0 (mm)")
ax2.set_ylabel("wall thickness (mm)")
ax2.set_title("thickness along the cup (base -> rim)")
ax2.legend(fontsize=8)
ax2.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(out_dir / f"{stage}_thickness.png", dpi=150)
print("written:", out_dir / f"{stage}_thickness.csv", out_dir / f"{stage}_thickness.png")
