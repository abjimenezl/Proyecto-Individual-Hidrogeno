"""
Calibración del coeficiente global U para LH2 con un estanque esférico real y
contraste del modelo a escala mayor.

  * Calibración: NASA KSC LC-39 (1965), 3 218 m3, perlita evacuada ~1.2 m,
    tasa normal de evaporación (NER) = 0.0625 %/d [DOE/NASA 2021]. T_air = 22 °C (Florida).
  * Contraste (misma k_eff de la aislación, U_o = k r_i / (r_o t)):
      - NASA LC-39B (2022): D_int 21.8 m, D_ext 25.3 m, 4 732 m3 útiles, NER máx. 0.048 %/d
        (aislación distinta: microesferas de vidrio, 1.75 m).
      - Esfera 40 000 m3 con 1.0 m de perlita: BOR 0.04 %/d (arXiv 2412.11720).
      - CB&I: estado del arte < 0.05 %/d para esferas grandes.

Uso:  python calibracion.py   (imprime k_eff calibrado; actualizar parametros.K_LH2_CALIBRADO)
"""
import os
import sys
import json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "CryoEvap"))
sys.path.insert(0, HERE)
from cryoevap.storage_tanks.spherical_tank import SphericalTank  # noqa: E402
from cryoevap.cryogens.cryogen import Cryogen                     # noqa: E402
import parametros as par                                          # noqa: E402

T_FLORIDA = 273.15 + 22.0
h2 = Cryogen("hydrogen")
h2.set_coolprops(par.P_OP)


def bor_ss(U, d_i, d_o, LF, T_air, horas=120):
    tk = SphericalTank(d_i, d_o, LF=LF)
    tk.set_HeatTransProps(U, U, T_air, eta_w=par.ETA_W)
    tk.cryogen = h2
    tk.z_grid = np.linspace(0, 1, par.N_NODOS)
    tk.time_interval = 1800
    tk.evaporate(horas * 3600)
    return tk.data["BOR_day"][-1] * 100


def d_from_V(V):
    return 2 * (3 * V / (4 * np.pi)) ** (1 / 3)


# --- Calibración LC-39 -------------------------------------------------------
d_i = d_from_V(3218.0)
d_o = d_i + 2 * 1.2
objetivo = 0.0625
t_ins = 1.2
U = 0.0025
for _ in range(4):
    b = bor_ss(U, d_i, d_o, par.LF0, T_FLORIDA)
    U = U * objetivo / b
b_cal = bor_ss(U, d_i, d_o, par.LF0, T_FLORIDA)
# conductividad efectiva de la cáscara: U_o = k r_i / (r_o t)
k_eff = U * (d_o / 2) * t_ins / (d_i / 2)


def U_cascara(di, do):
    t = (do - di) / 2
    return k_eff * (di / 2) / ((do / 2) * t)

# --- Contraste ----------------------------------------------------------------
V39B_bruto = 4 / 3 * np.pi * (21.8 / 2) ** 3
b39B = bor_ss(U_cascara(21.8, 25.3), 21.8, 25.3, 4732 / V39B_bruto, T_FLORIDA)
d40 = d_from_V(40000.0)
b40 = bor_ss(U_cascara(d40, d40 + 2.0), d40, d40 + 2.0, par.LF0, T_FLORIDA)

res = {
    "U_calibrado_W_m2K": U, "k_eff_calibrado_W_mK": k_eff,
    "LC39_BOR_modelo_pct_d": b_cal, "LC39_BOR_ref": objetivo,
    "LC39B_BOR_modelo_pct_d": b39B, "LC39B_BOR_ref": 0.048,
    "esfera40k_BOR_modelo_pct_d": b40, "esfera40k_BOR_ref": 0.04,
}
os.makedirs(os.path.join(HERE, "resultados"), exist_ok=True)
with open(os.path.join(HERE, "resultados", "calibracion.json"), "w") as f:
    json.dump(res, f, indent=2)
print(json.dumps(res, indent=2))
