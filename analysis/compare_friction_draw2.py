"""2nd draw: effect of friction (punch vs die side) on wall thickness.
Needs results/draw2_thickness.csv and results/draw2mu_thickness.csv
(wall_thickness_redraw.py). Writes results/draw2_friction_study.png/.csv."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path(__file__).resolve().parents[1] / "results"
CASES = [("draw2", 0.10, 0.10), ("draw2mu", 0.25, 0.05)]
rows = []
fig, ax = plt.subplots(figsize=(7, 4.2))
for st, mp, md in CASES:
    d = np.genfromtxt(RES / f"{st}_thickness.csv", delimiter=",", names=True)
    t, h = d["thickness_mm"], d["height_mm"]
    rows.append((mp, md, t[0], t.min(), (t.min() / 3.3 - 1) * 100, t[-1]))
    ax.plot(h, t, label=f"μ punch {mp:g} / die {md:g}")
ax.axhline(3.3, color="0.5", ls="--", lw=1, label="strip t0 = 3.3 mm")
ax.set_xlabel("height above outer base (mm)"); ax.set_ylabel("wall thickness (mm)")
ax.set_title("2nd draw: effect of friction on wall thickness"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(RES / "draw2_friction_study.png", dpi=150)
np.savetxt(RES / "draw2_friction_study.csv", np.array(rows), delimiter=",", fmt="%.3f",
           header="mu_punch,mu_die,base_thk_mm,min_thk_mm,min_vs_strip_pct,rim_thk_mm", comments="")
for r in rows:
    print("mu punch %.2f / die %.2f: base %.2f, min %.2f mm (%.1f %%), rim %.2f" % r)
