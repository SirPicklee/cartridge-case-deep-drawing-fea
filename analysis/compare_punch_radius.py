"""Punch nose radius study (cupping stage): wall thickness of R1.5 / R3 / R5.

Needs results/<stage>_thickness.csv from wall_thickness.py for each stage.
Writes results/punch_radius_study.png and results/punch_radius_study.csv.
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = 3.3
RES = Path(__file__).resolve().parents[1] / "results"
CASES = [("cup1", 1.5, "R1.5 (15.5 mm, last converged step)"),
         ("rp3", 3.0, "R3 (16 mm stroke, linear elements)"),
         ("rp5", 5.0, "R5 (16 mm stroke)")]

rows = []
fig, ax = plt.subplots(figsize=(7, 4.2))
for stage, rp, label in CASES:
    d = np.genfromtxt(RES / f"{stage}_thickness.csv", delimiter=",", names=True)
    r0, t = d["r0_mm"], d["thickness_mm"]
    i = t.argmin()
    rows.append((rp, t[0], t[i], r0[i], (t[i] / T0 - 1) * 100, t[-1]))
    ax.plot(r0, t, label=label)
ax.axhline(T0, color="0.5", ls="--", lw=1, label=f"blank t0 = {T0} mm")
ax.set_xlabel("original radial position in blank, r0 (mm)")
ax.set_ylabel("wall thickness (mm)")
ax.set_title("Cupping: effect of punch nose radius on wall thickness")
ax.grid(alpha=0.3)
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(RES / "punch_radius_study.png", dpi=150)
np.savetxt(RES / "punch_radius_study.csv", np.array(rows), delimiter=",", fmt="%.3f",
           header="punch_nose_radius_mm,base_thk_mm,min_thk_mm,min_at_r0_mm,max_thinning_pct,rim_thk_mm",
           comments="")
for r in rows:
    print("R%.1f: base %.2f, min %.2f mm (%.1f %%) at r0=%.1f, rim %.2f" % (r[0], r[1], r[2], r[4], r[3], r[5]))
