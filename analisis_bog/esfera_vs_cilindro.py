"""
Caso base vs. caso nuevo: estanque CILÍNDRICO vertical (CryoEvap original, clase Tank, sin
modificar) frente a estanque ESFÉRICO (SphericalTank, modificación de este proyecto) del
mismo volumen interno.

Condiciones comunes (las mismas del barrido de volumen)
  * Mismo volumen interno V, llenado inicial LF0 = 0.95, P = 1 atm, eta_w = 0.7,
    Magallanes (T_air = 7 °C), estado estacionario sin cargas ni descargas.
  * Misma aislación: espesor t del producto y el MISMO coeficiente global U_o (área
    exterior) en ambas geometrías, U_o = par.U_de_volumen(producto, V). Así la diferencia
    de BOG se debe sólo a la geometría (área expuesta y forma del espacio de vapor).
  * Cilindro con H/D = 1 (mínima área para un cilindro): d_i = (4 V / pi)^(1/3),
    d_o = d_i + 2 t.

Cómo se usa el Tank original (sin tocar su código)
  * Paredes: Tank calcula Q_L y Q_V con el área lateral exterior pi d_o l.
  * Fondo: Q_b_fixed = U_o A_tapa (T_air - T_sat), con A_tapa = pi d_o^2 / 4.
  * Techo: Tank no modela el calor del techo en el balance del vapor (U_roof = 0, como en el
    ejemplo oficial tests/LH2_example.py; con U_roof > 0 la condición inicial de Robin del
    nodo superior es dimensionalmente inconsistente y genera T_V > T_air). Su calor se
    reparte como el de la pared de vapor: la fracción eta_w llega a la interfaz y se suma a
    Q_b_fixed; la fracción (1 - eta_w) calentaría el vapor y no se incluye. Esto subestima
    levemente la temperatura del BOG del cilindro, no su caudal.

Salidas: resultados/esfera_vs_cilindro.csv, figuras/fig18_esfera_vs_cilindro.png
Uso:  python esfera_vs_cilindro.py            (~2 min; usa caché)
      python esfera_vs_cilindro.py --forzar   (re-simula todos los casos)
"""
import os
import sys
import csv
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "CryoEvap"))
sys.path.insert(0, HERE)
from cryoevap.storage_tanks.tank import Tank          # noqa: E402  (CryoEvap original)
from cryoevap.cryogens.cryogen import Cryogen         # noqa: E402
import parametros as par                              # noqa: E402
import barrido_volumen as bv                          # noqa: E402
from estilo import aplicar_estilo, COLOR_PRODUCTO     # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
RUTA = os.path.join(RES, "esfera_vs_cilindro.csv")
PUERTO = par.PUERTO_BASE
T_SIM_H = {"LH2": 10 * 24.0, "NH3": 3 * 24.0}   # NH3 llega a estado estacionario en < 1 d
DZ_MIN = 0.05        # m, espaciado mínimo de la grilla del cilindro (ver simular_cilindro)
CASOS = {"LH2": [1000, 4732, 40000, 200000],
         "NH3": [1000, 10000, 54000]}


# ---------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------
def area_exterior_esfera(V, t):
    r_o = (3 * V / (4 * np.pi)) ** (1 / 3) + t
    return 4 * np.pi * r_o ** 2


def geometria_cilindro(V, t):
    """Cilindro vertical H/D = 1: diámetros, altura y área exterior total (manto + 2 tapas)."""
    d_i = (4 * V / np.pi) ** (1 / 3)
    d_o = d_i + 2 * t
    l = V / (np.pi * d_i ** 2 / 4)
    A_o = np.pi * d_o * l + 2 * np.pi * d_o ** 2 / 4
    return d_i, d_o, l, A_o


# ---------------------------------------------------------------------------
# Simulaciones
# ---------------------------------------------------------------------------
def simular_cilindro(producto, V):
    p = par.PRODUCTOS[producto]
    t = p["espesor_aislacion"]
    d_i, d_o, _, _ = geometria_cilindro(V, t)
    U = par.U_de_volumen(producto, V)              # mismo U_o que la esfera
    T_air = par.PUERTOS[PUERTO]["T_air"]

    c = Cryogen(p["fluido"])
    c.set_coolprops(par.P_OP)
    A_tapa = np.pi * d_o ** 2 / 4
    Q_fondo = U * A_tapa * (T_air - c.T_sat)
    Q_techo_interfaz = par.ETA_W * U * A_tapa * (T_air - c.T_sat)

    tk = Tank(d_i, d_o, V, par.LF0)
    tk.set_HeatTransProps(U, U, T_air, Q_b_fixed=Q_fondo + Q_techo_interfaz, eta_w=par.ETA_W)
    tk.U_roof = 0.0                                 # como en tests/LH2_example.py
    tk.cryogen = c
    # Tank integra con RK45 (explícito): con espacios de vapor cortos y 61 nodos el paso
    # estable es de segundos. Como en tests/LH2_example.py, la grilla se define por el
    # espaciado: dz >= DZ_MIN, entre 11 y N_NODOS nodos. Para NH3 1 000 m3, 11 y 21 nodos
    # dan el mismo BOG (diferencia 0.01 %).
    n_z = int(np.clip(1 + round(tk.l_V / DZ_MIN), 11, par.N_NODOS))
    tk.z_grid = np.linspace(0, 1, n_z)
    tk.time_interval = 900
    t0 = time.time()
    tk.evaporate(T_SIM_H[producto] * 3600)
    cpu = time.time() - t0

    d = tk.data
    t_h = d["Time"] / 3600
    t_ss, bog_ss = bv.tiempo_estacionario(t_h, d["BOG"])
    i_ss = np.argmin(np.abs(t_h - t_ss)) if np.isfinite(t_ss) else -1
    m_L = c.rho_L * d["V_L"][i_ss]
    return {"BOG_ss_kg_h": bog_ss * 3600, "BOR_ss_pct_dia": bog_ss * 86400 / m_L * 100,
            "T_BOG_ss_K": d["T_BOG"][i_ss], "t_ss_h": t_ss, "cpu_s": cpu, "U_W_m2K": U,
            "n_nodos": n_z}


def caso(producto, V):
    t = par.PRODUCTOS[producto]["espesor_aislacion"]
    esf = bv.simular(producto, V, PUERTO)           # SphericalTank, mismas condiciones
    cil = simular_cilindro(producto, V)
    _, _, l, A_cil = geometria_cilindro(V, t)
    A_esf = area_exterior_esfera(V, t)
    dif = lambda a, b: (a - b) / b * 100           # caso nuevo (esfera) vs. caso base (cilindro)
    return {
        "producto": producto, "V_m3": V, "U_W_m2K": cil["U_W_m2K"],
        "A_ext_cilindro_m2": A_cil, "A_ext_esfera_m2": A_esf,
        "dif_area_pct": dif(A_esf, A_cil),
        "BOG_cilindro_kg_h": cil["BOG_ss_kg_h"], "BOG_esfera_kg_h": esf["BOG_ss_kg_h"],
        "dif_BOG_pct": dif(esf["BOG_ss_kg_h"], cil["BOG_ss_kg_h"]),
        "BOR_cilindro_pct_d": cil["BOR_ss_pct_dia"], "BOR_esfera_pct_d": esf["BOR_ss_pct_dia"],
        "T_BOG_cilindro_K": cil["T_BOG_ss_K"], "T_BOG_esfera_K": esf["T_BOG_ss_K"],
        "t_ss_cilindro_h": cil["t_ss_h"], "t_ss_esfera_h": esf["t_ss_h"],
        "n_nodos_cilindro": cil["n_nodos"], "err_energia_esfera": esf["err_energia"],
        "cpu_cilindro_s": cil["cpu_s"], "cpu_esfera_s": esf["cpu_s"],
    }


def figura(filas):
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.8))
    for prod in CASOS:
        sel = sorted([f for f in filas if f["producto"] == prod], key=lambda f: f["V_m3"])
        V = [f["V_m3"] for f in sel]
        col = COLOR_PRODUCTO[prod]
        et = par.PRODUCTOS[prod]["etiqueta"]
        axs[0].plot(V, [f["BOR_cilindro_pct_d"] for f in sel], "--s", ms=4, color=col, lw=1.4,
                    mfc="white", label=f"{et} cilindro H/D = 1 (base)")
        axs[0].plot(V, [f["BOR_esfera_pct_d"] for f in sel], "-o", ms=4, color=col, lw=2,
                    label=f"{et} esfera (nuevo)")
        axs[1].plot(V, [f["dif_BOG_pct"] for f in sel], "-o", ms=4, color=col, lw=2,
                    label=f"{et}: BOG")
    t_ref = par.PRODUCTOS["LH2"]["espesor_aislacion"]
    Vg = np.logspace(3, np.log10(2e5), 50)
    axs[1].plot(Vg, [(area_exterior_esfera(v, t_ref) / geometria_cilindro(v, t_ref)[3] - 1) * 100
                     for v in Vg], ":", color="#4A5568", lw=1.4,
                label="Área exterior (t = 1.2 m)")
    axs[1].plot(Vg, [(area_exterior_esfera(v, 0.3) / geometria_cilindro(v, 0.3)[3] - 1) * 100
                     for v in Vg], "-.", color="#A0AEC0", lw=1.2, label="Área exterior (t = 0.3 m)")
    axs[0].set_yscale("log")
    axs[0].set_ylabel("BOR estacionario / % día⁻¹")
    axs[0].set_title("BOR: cilindro (base) vs. esfera (nuevo)", loc="left")
    axs[1].axhline(0, color="#1A202C", lw=0.8)
    axs[1].set_ylabel("(esfera − cilindro) / cilindro / %")
    axs[1].set_title("Diferencia relativa de BOG y de área", loc="left")
    axs[1].set_ylim(-16, 1)                        # espacio inferior para la leyenda
    for ax, loc in zip(axs, ["upper right", "lower center"]):
        ax.set_xscale("log")
        ax.set_xlabel("Volumen interno / m³")
        ax.legend(frameon=False, fontsize=7.5, loc=loc, ncol=1 if ax is axs[0] else 2)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig18_esfera_vs_cilindro.png"), dpi=200)
    plt.close(fig)


def main():
    aplicar_estilo()
    forzar = "--forzar" in sys.argv
    previas = {}
    if os.path.exists(RUTA) and not forzar:
        with open(RUTA) as f:
            for r in csv.DictReader(f):
                previas[(r["producto"], float(r["V_m3"]))] = {
                    k: (v if k == "producto" else float(v)) for k, v in r.items()}
    filas = []
    for prod, vols in CASOS.items():
        for V in vols:
            if (prod, float(V)) in previas:
                filas.append(previas[(prod, float(V))])
                continue
            print(f"Simulando {prod} {V} m3 (esfera y cilindro)...", flush=True)
            filas.append(caso(prod, V))
            with open(RUTA, "w", newline="") as f:      # guarda tras cada caso (caché)
                w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
    figura(filas)
    print(f"{'prod':4s} {'V m3':>8s} {'BOG cil':>9s} {'BOG esf':>9s} {'dBOG %':>7s} "
          f"{'dA %':>6s} {'T_BOG cil':>9s} {'T_BOG esf':>9s}")
    for f in filas:
        print(f"{f['producto']:4s} {f['V_m3']:8.0f} {f['BOG_cilindro_kg_h']:9.3f} "
              f"{f['BOG_esfera_kg_h']:9.3f} {f['dif_BOG_pct']:7.1f} {f['dif_area_pct']:6.1f} "
              f"{f['T_BOG_cilindro_K']:9.2f} {f['T_BOG_esfera_K']:9.2f}")


if __name__ == "__main__":
    main()
