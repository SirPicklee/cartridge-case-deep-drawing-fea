import numpy as np

K, n = 900.0, 0.49   # MPa, Hollomon katsayıları (70/30 pirinç, tavlı)
sy = 131.0           # MPa, OS025 akma dayanımı (19 ksi)
e0 = (sy / K) ** (1 / n)   # Swift kaydırması: eğri tam akmada başlasın

ep = np.r_[0, np.geomspace(0.002, 1.5, 30)]   # plastik şekil değiştirme
s = K * (e0 + ep) ** n                        # gerçek gerilme, MPa

np.savetxt("brass_C26000_flow.csv", np.c_[ep, s], delimiter=",",
           header="plastic_strain,true_stress_MPa", comments="", fmt="%.5f")
print(f"e0 = {e0:.4f}, sigma(ep=1.5) = {s[-1]:.0f} MPa")