"""Springback and residual hoop stress of the cupped part (R3 punch).

Load steps in Mechanical: 1 draw to 16 mm (cup in the die), 2 push through to 26 mm
(cup leaves the die bottom), 3 punch back 2 mm (cup free).
Inputs : results/spb1_ux|uy.txt (t = 1000 ms), spb3_ux|uy.txt (t = 3000 ms),
         spb3_hoop.txt (Normal stress Z = hoop stress in 2D axisymmetric, t = 3000 ms)
Outputs: results/springback_residual.png, results/springback_residual.csv
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path(__file__).resolve().parents[1] / "results"
T0, tol = 3.3, 1e-4


def load(name):
    rows = {}
    with open(RES / name, encoding="utf-8", errors="replace") as f:
        head = next(f)
        scale = 1000.0 if "(GPa)" in head else 1.0          # stress -> MPa
        for line in f:
            p = line.strip().replace(",", ".").split("\t")
            if len(p) >= 5:
                rows[int(p[0])] = [float(v) for v in p[1:5]]
    return rows, scale


def shape(tag):
    ux, _ = load(f"spb{tag}_ux.txt"); uy, _ = load(f"spb{tag}_uy.txt")
    n = sorted(set(ux) & set(uy))
    X0 = np.array([ux[i][0] for i in n]); Y0 = np.array([ux[i][1] for i in n])
    x = X0 + np.array([ux[i][3] for i in n]); y = Y0 + np.array([uy[i][3] for i in n])
    return n, X0, Y0, x, y


n, X0, Y0, x1, y1 = shape(1)
_, _, _, x3, y3 = shape(3)
outer = np.where(np.abs(Y0) < tol)[0];      outer = outer[np.argsort(X0[outer])]
inner = np.where(np.abs(Y0 - T0) < tol)[0]; inner = inner[np.argsort(X0[inner])]

hoop, sc = load("spb3_hoop.txt")
s_hoop = np.array([hoop[i][3] * sc if i in hoop else np.nan for i in n])

def wall(idx, x, y):                 # points on the straight wall (above the base corner)
    h = y[idx] - y[outer].min()
    return idx[h > 6.0]

w1, w3 = wall(outer, x1, y1), wall(outer, x3, y3)
r_rim1, r_rim3 = x1[outer][-1], x3[outer][-1]
r_mid1, r_mid3 = np.median(x1[w1]), np.median(x3[w3])
h1 = y1[inner].max() - y1[outer].min(); h3 = y3[inner].max() - y3[outer].min()

ho = y3[outer] - y3[outer].min(); hi = y3[inner] - y3[outer].min()
so, si = s_hoop[outer], s_hoop[inner]
wo, wi = ho > 6.0, hi > 6.0

print("springback (cup in die, loaded -> free):")
print(f"  rim outer radius   {r_rim1:.3f} -> {r_rim3:.3f} mm  (dD = {2*(r_rim3-r_rim1)*1000:+.0f} um)")
print(f"  wall outer radius  {r_mid1:.3f} -> {r_mid3:.3f} mm  (dD = {2*(r_mid3-r_mid1)*1000:+.0f} um)  [die bore 8.750]")
print(f"  cup height         {h1:.3f} -> {h3:.3f} mm")
print("residual hoop stress in the wall (free cup):")
print(f"  outer surface {np.nanmin(so[wo]):.0f} .. {np.nanmax(so[wo]):.0f} MPa, at rim {so[-1]:.0f} MPa")
print(f"  inner surface {np.nanmin(si[wi]):.0f} .. {np.nanmax(si[wi]):.0f} MPa, at rim {si[-1]:.0f} MPa")

np.savetxt(RES / "springback_residual.csv",
           np.c_[ho, so, np.interp(ho, hi, si)], delimiter=",", fmt="%.4f",
           header="height_mm,hoop_outer_MPa,hoop_inner_MPa", comments="")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
a1.plot(x1[outer], y1[outer] - y1[outer].min(), "--", color="0.5", label="in die, loaded (16 mm)")
a1.plot(x3[outer], y3[outer] - y3[outer].min(), color="C3", label="after push-through, unloaded")
a1.axvline(8.75, color="0.7", lw=0.8, ls=":", label="die bore r = 8.75")
a1.set_xlim(7.5, 9.5); a1.set_xlabel("outer radius (mm)"); a1.set_ylabel("height (mm)")
a1.set_title("springback of the outer wall"); a1.legend(fontsize=8)
a2.plot(ho, so, label="outer surface"); a2.plot(hi, si, label="inner surface")
a2.axhline(0, color="0.5", lw=0.8)
a2.set_xlabel("height above outer base (mm)"); a2.set_ylabel("residual hoop stress (MPa)")
a2.set_title("residual hoop stress after push-through (cup on punch, no load)"); a2.grid(alpha=0.3); a2.legend(fontsize=8)
fig.tight_layout(); fig.savefig(RES / "springback_residual.png", dpi=150)
