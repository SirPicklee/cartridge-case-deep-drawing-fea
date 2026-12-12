"""Summary figure: deformed half-sections after each draw, coloured by wall thickness.
Needs results/{rp3,draw2mu,draw3}_thickness.csv (+ the ux/uy exports for the outer
surface, read through the stage scripts). Writes results/process_chain.png."""
import io, contextlib, runpy, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
STAGES = [("rp3", "wall_thickness.py", None, "1st draw (cupping)\nD17.5, punch R3"),
          ("draw2mu", "wall_thickness_redraw.py", ROOT / "fea" / "draw2", "2nd draw\nD14.5, 10 % ironing"),
          ("draw3", "wall_thickness_redraw.py", ROOT / "fea" / "draw3", "3rd draw (fails)\nD12.0, last converged")]

fig, axes = plt.subplots(1, 3, figsize=(12, 6), sharey=True)
norm = colors.Normalize(0.3, 3.5)
for ax, (st, script, prof, title) in zip(axes, STAGES):
    sys.argv = ["x", st, str(RES), str(RES / "_tmp")] + ([str(prof)] if prof else [])  # _tmp: scratch, git-ignored
    with contextlib.redirect_stdout(io.StringIO()):
        g = runpy.run_path(str(ROOT / "analysis" / script), run_name="__main__")
    x, y, outer, inner, thk = g["x"], g["y"], g["outer"], g["inner"], g["thk"]
    y0 = y[outer].min()
    ax.plot(x[outer], y[outer] - y0, color="0.25", lw=1.2)
    sc = ax.scatter(x[inner], y[inner] - y0, c=thk, cmap="viridis", norm=norm, s=10)
    ax.set_aspect("equal"); ax.set_xlim(-0.5, 9.5)
    ax.set_title(title, fontsize=10); ax.set_xlabel("r (mm)")
    ax.text(0.3, 23.0, f"min t = {thk.min():.2f} mm", fontsize=9)
axes[0].set_ylabel("height (mm)")
fig.colorbar(sc, ax=axes, shrink=0.8, label="wall thickness (mm)")
fig.suptitle("7.62×51 case cup – deformed half-sections after each draw (C26000, annealed between draws)", fontsize=11)
fig.savefig(RES / "process_chain.png", dpi=150, bbox_inches="tight")
print("written", RES / "process_chain.png")
