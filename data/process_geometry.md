# Process geometry – cupping (1st draw)

All values are engineering assumptions (no public tooling data for 7.62×51 cases).
Units: mm. Model: 2D axisymmetric, Y = symmetry axis.

## Blank size from volume constancy

- Finished case (project 1): OD 11.95, length 51.18.
- Case mass ≈ 12 g (assumption, to be verified) → V = 12 / 8.53 g/cm³ ≈ 1410 mm³.
- +5 % trim allowance at the mouth → V ≈ 1480 mm³.
- Strip thickness 3.3 → blank diameter √(4V / πt) ≈ 24 mm.
- t/D ≈ 14 % → thick blank, no wrinkling expected → no blank holder.

## Cupping tools

| Parameter | Value | Note |
|---|---|---|
| Blank diameter / thickness | Ø24 / 3.3 | |
| Die bore | Ø17.5 | draw ratio 24/17.5 = 1.37 |
| Punch diameter | Ø10.2 | clearance (8.75 − 5.1) = 3.65 ≈ 1.1 t |
| Die entry radius | R3 | |
| Punch nose radius | **R3** (studied: R1.5, R3, R5) | chosen from `results/punch_radius_study.csv` |
| Friction (all contacts) | μ = 0.1 | lubricated |
| Punch stroke | 16 | cup fully through the die entry radius |
| Tools | elastic structural steel | rigid bodies not available in 2D axisymmetric |

## Result summary (linear elements, 0.2 mm blank mesh)

| Punch nose radius | Min. wall thickness | Location | Base thickness |
|---|---|---|---|
| R1.5 (15.5 mm stroke) | 1.84 (−44 %) | punch corner | 2.74 |
| R3 | 2.21 (−33 %) | punch corner | 2.63 |
| R5 | 2.28 (−31 %) | base centre | 2.28 |

Cup after the 1st draw (R3): OD 17.5, height ≈ 12.5. The hand estimate of 7.6 mm
assumed a flat base of die diameter; the real base has punch diameter and thins by
~20 %, so more metal goes into the wall.

## 2nd draw (redraw + ironing) – annealed cup from the 1st draw (R3)

| Trial | Die bore | Punch (nose) | Wall clearance | μ punch / die | Result |
|---|---|---|---|---|---|
| 2a | Ø14.5 | Ø9.5 (R3) | 2.5 (~25 % ironing) | 0.1 / 0.1 | fails at 12 mm stroke: elements invert at the punch nose (excessive stretching → tear) |
| 2b | Ø14.5 | Ø8.5 (R3) | 3.0 (~10 % ironing) | 0.1 / 0.1 | completes: base 2.05, min 1.50 (−55 % vs strip) at punch nose |
| 2c | Ø14.5 | Ø8.5 (R3) | 3.0 | **0.25 / 0.05** | completes: base 2.41, min **1.88 (−43 %)** → chosen |

Rough punch / lubricated die carries part of the drawing force through friction on the
punch flank, so the base and punch-nose region thin less (`results/draw2_friction_study.*`).

## 3rd draw – limit found

| Trial | Die bore | Punch (nose) | Clearance | Result |
|---|---|---|---|---|
| 3a | Ø12.0 | Ø6.8 (R2) | 2.6 (~13 % ironing) | fails at 45 % stroke (≈ 10 mm) |
| 3b | Ø12.0 | Ø5.9 (R2) | 3.05 (no ironing) | fails at 41 % stroke; at the last converged step the punch-nose corner is **0.37 mm** (−80 % in this stage, −89 % vs strip) → necking / tear |

Conclusion: with a thinned, unsupported base corner after two draws, a further 17 %
diameter reduction is not feasible. Real practice keeps the base thick (flat punch face,
counter-punch / ejector support, smaller reductions, conical die entry); these are the
next design changes, outside the scope of this study.
