"""
Verificación del modelo esférico (SphericalTank).

1. Solución analítica de la altura de líquido z_int(t) (Burton, App. B.2):
   U_V -> 0, Q_VL despreciable  =>  (2R - h) dh/dt = -K,
   K = w U_L (T_air - T_sat) / (pi rho_L dH_LV)
   =>  2 R h - h^2/2 = 2 R h0 - h0^2/2 - K t
2. Validación con Stochl & Knoll (LH2, 4.89 m3, flujo 3.5 W/m2, LF0 = 0.95):
   BOG experimental en estado estacionario ~ 4.7 SCMH.
3. Independencia de malla (BOG y T_BOG) para un estanque grande.
4. Cierre de balances de masa y energía (criterio < 1 %).

Uso:  python verificacion.py      (genera figuras en ./figuras y tabla en ./resultados)
"""
import os
import sys
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "CryoEvap"))
from cryoevap.storage_tanks.spherical_tank import SphericalTank  # noqa: E402
from cryoevap.cryogens.cryogen import Cryogen                     # noqa: E402
from estilo import aplicar_estilo, COLORES                        # noqa: E402

FIG = os.path.join(HERE, "figuras")
RES = os.path.join(HERE, "resultados")
os.makedirs(FIG, exist_ok=True)
os.makedirs(RES, exist_ok=True)
aplicar_estilo()

P = 101325.0
salida = {}

# ---------------------------------------------------------------------------
# 1. Solución analítica
# ---------------------------------------------------------------------------
h2 = Cryogen("hydrogen")
h2.set_coolprops(P)
T_air = 293.15
U_L = 0.05
tk = SphericalTank(2.106, 2.106, LF=0.95)
tk.set_HeatTransProps(U_L, 0.0, T_air, eta_w=0.0)
tk.cryogen = h2
tk.time_interval = 3600
t_f = 30 * 24 * 3600
tk.evaporate(t_f)

R = tk.R
K = tk.w * U_L * (T_air - h2.T_sat) / (np.pi * h2.rho_L * (h2.h_V - h2.h_L))
h0 = tk.data["h"][0]
t = tk.data["Time"]
c0 = 2 * R * h0 - h0 ** 2 / 2 - K * t
h_an = 2 * R - np.sqrt(4 * R ** 2 - 2 * c0)
err_h = np.max(np.abs(tk.data["h"] - h_an) / h_an)
salida["analitica_error_max_rel_h"] = float(err_h)

fig, ax = plt.subplots(figsize=(5.2, 3.4))
ax.plot(t / 86400, h_an, color=COLORES[0], lw=2, label="Analítica")
ax.plot(t[::48] / 86400, tk.data["h"][::48], "o", color=COLORES[1], ms=5,
        label="Modelo 1D esférico")
ax.set_xlabel("Tiempo / d")
ax.set_ylabel("Altura de líquido $z_{int}$ / m")
ax.set_title(f"Verificación analítica (error máx. {err_h:.1e})", loc="left")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig1_verificacion_analitica.png"), dpi=200)
plt.close(fig)

# ---------------------------------------------------------------------------
# 2. Validación Stochl & Knoll
# ---------------------------------------------------------------------------
T_amb = 294.0
U_flux = 3.5 / (T_amb - h2.T_sat)          # W/m2/K equivalente a 3.5 W/m2
sk = SphericalTank(2.106, 2.106, LF=0.95)
sk.set_HeatTransProps(U_flux, U_flux, T_amb, eta_w=0.95)
sk.cryogen = h2
sk.time_interval = 300
sk.evaporate(50 * 3600)
rho_std = 101325 * h2.MW / (8.314 * 288.71)   # H2 a 60 °F, 1 atm (kg/m3)
scmh = sk.data["BOG"] * 3600 / rho_std
scmh_ss = scmh[-1]
salida["stochl_knoll_SCMH_modelo"] = float(scmh_ss)
salida["stochl_knoll_SCMH_exp"] = 4.7
salida["stochl_knoll_error_rel"] = float((scmh_ss - 4.7) / 4.7)

fig, ax = plt.subplots(figsize=(5.2, 3.4))
ax.plot(sk.data["Time"][1:] / 3600, scmh[1:], color=COLORES[0], lw=2,
        label="Modelo 1D esférico ($\\eta_w$ = 0.95)")
ax.axhline(4.7, color=COLORES[1], ls="--", lw=1.5,
           label="Stochl & Knoll (exp.) ≈ 4.7 SCMH")
ax.set_xlabel("Tiempo / h")
ax.set_ylabel("BOG / SCMH")
ax.set_ylim(0, 6)
ax.set_title(f"Validación: error {salida['stochl_knoll_error_rel']*100:.1f} %", loc="left")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2_validacion_stochl_knoll.png"), dpi=200)
plt.close(fig)

# ---------------------------------------------------------------------------
# 3. Independencia de malla (esfera LH2 de 10 000 m3, 72 h)
# ---------------------------------------------------------------------------
nodos = [11, 21, 41, 61, 81, 121]
bog_n, tbog_n = [], []
for n in nodos:
    g = SphericalTank.from_volume(10000, 1.0, LF=0.95)
    g.set_HeatTransProps(0.01, 0.01, 293.15, eta_w=0.7)
    g.cryogen = h2
    g.z_grid = np.linspace(0, 1, n)
    g.time_interval = 1800
    g.evaporate(72 * 3600)
    bog_n.append(g.data["BOG"][-1] * 3600)
    tbog_n.append(g.data["T_BOG"][-1])
bog_n, tbog_n = np.array(bog_n), np.array(tbog_n)
dev_bog = np.abs(bog_n - bog_n[-1]) / bog_n[-1] * 100
salida["malla"] = {"nodos": nodos, "BOG_kg_h": bog_n.tolist(),
                   "T_BOG_K": tbog_n.tolist(), "desv_BOG_pct": dev_bog.tolist()}

fig, ax = plt.subplots(figsize=(5.2, 3.4))
ax.plot(nodos, dev_bog, "o-", color=COLORES[0], lw=2)
ax.set_xlabel("Número de nodos en el vapor")
ax.set_ylabel("Desviación BOG vs. malla fina / %")
ax.set_yscale("log")
ax.set_title("Independencia de malla (LH2, 10 000 m³, 72 h)", loc="left")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig3_independencia_malla.png"), dpi=200)
plt.close(fig)

# ---------------------------------------------------------------------------
# 4. Balances
# ---------------------------------------------------------------------------
salida["balance_analitico"] = {k: float(v) for k, v in tk.balance_check().items()}
salida["balance_stochl_knoll"] = {k: float(v) for k, v in sk.balance_check().items()}

with open(os.path.join(RES, "verificacion.json"), "w") as f:
    json.dump(salida, f, indent=2)
print(json.dumps(salida, indent=2))
