"""
Versiones para diapositivas (CR2) de figuras ya calculadas, con tipografía grande.

  cr2_validacion.png : validación Stochl & Knoll (misma corrida que verificacion.py)
  cr2_escala.png     : BOG total y CAPEX total vs. volumen individual a 200 000 m3
                       (lee resultados/configuraciones_200k.csv)

Uso:  python figuras_cr2.py
"""
import os
import sys
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "CryoEvap"))
sys.path.insert(0, HERE)
from cryoevap.storage_tanks.spherical_tank import SphericalTank  # noqa: E402
from cryoevap.cryogens.cryogen import Cryogen                     # noqa: E402
import parametros as par                                          # noqa: E402

FIG = os.path.join(HERE, "figuras")
FONDO = "#FBFBF8"
TINTA = "#14213D"
SUAVE = "#4A5568"
AZUL, NARANJO = "#2B6CB0", "#DD6B20"

plt.rcParams.update({
    "font.size": 15, "axes.labelsize": 15, "axes.titlesize": 16, "legend.fontsize": 13,
    "xtick.labelsize": 13, "ytick.labelsize": 13,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": SUAVE, "axes.labelcolor": TINTA, "xtick.color": SUAVE, "ytick.color": SUAVE,
    "axes.grid": True, "grid.color": "#E2E8F0", "grid.linewidth": 0.8,
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
})


def validacion():
    h2 = Cryogen("hydrogen")
    h2.set_coolprops(par.P_OP)
    T_amb = 294.0
    U = 3.5 / (T_amb - h2.T_sat)
    sk = SphericalTank(2.106, 2.106, LF=0.95)
    sk.set_HeatTransProps(U, U, T_amb, eta_w=0.95)
    sk.cryogen = h2
    sk.time_interval = 300
    sk.evaporate(50 * 3600)
    rho_std = 101325 * h2.MW / (8.314 * 288.71)
    scmh = sk.data["BOG"] * 3600 / rho_std
    err = (scmh[-1] - 4.7) / 4.7 * 100
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    ax.plot(sk.data["Time"][1:] / 3600, scmh[1:], color=AZUL, lw=3, label="Modelo 1D esférico")
    ax.axhline(4.7, color=NARANJO, ls="--", lw=2.2, label="Experimento NASA (Stochl & Knoll)")
    ax.set_xlabel("Tiempo / h")
    ax.set_ylabel("Boil-off / SCMH")
    ax.set_ylim(0, 6)
    ax.set_xlim(0, 50)
    ax.text(49, 3.55, ("error " + f"{err:+.1f}".replace("-", "−").replace(".", ",") + " %"), ha="right", color=TINTA, fontsize=17, fontweight="bold")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "cr2_validacion.png"), dpi=200)
    plt.close(fig)
    return err


def escala():
    with open(os.path.join(HERE, "resultados", "configuraciones_200k.csv")) as f:
        filas = list(csv.DictReader(f))
    fig, axs = plt.subplots(1, 2, figsize=(11.2, 4.6))
    for prod, color in [("LH2", AZUL), ("NH3", NARANJO)]:
        sel = [r for r in filas if r["producto"] == prod]
        V = np.array([float(r["V_m3"]) for r in sel])
        bog = np.array([float(r["BOG_total_t_a"]) for r in sel]) / 1000
        cap = np.array([float(r["capex_total_USD"]) for r in sel]) / 1e6
        et = par.PRODUCTOS[prod]["etiqueta"]
        axs[0].plot(V, bog, "-o", ms=5, lw=3, color=color, label=et)
        axs[1].plot(V, cap, "-o", ms=5, lw=3, color=color, label=et)
    for ax in axs:
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Volumen de cada estanque / m³")
        ax.legend(frameon=False, loc="upper right")
    axs[0].set_ylabel("BOG total / kt año⁻¹")
    axs[1].set_ylabel("Inversión total / MUSD")
    axs[0].set_title("Evaporación para guardar 200 000 m³", loc="left", color=TINTA)
    axs[1].set_title("Inversión para guardar 200 000 m³", loc="left", color=TINTA)
    fig.tight_layout(w_pad=3)
    fig.savefig(os.path.join(FIG, "cr2_escala.png"), dpi=200)
    plt.close(fig)


def barras_realistas():
    """Inversión (estanques + relicuefactor) y BOG total de LH2 para 200 000 m3 con
    tamaños de estanque con respaldo real: el mayor construido, 10 000, 40 000 (ofrecido
    comercialmente) y 200 000 m3 (concepto)."""
    with open(os.path.join(HERE, "resultados", "configuraciones_200k.csv")) as f:
        filas = {float(r["V_m3"]): r for r in csv.DictReader(f) if r["producto"] == "LH2"}
    casos = [(4732.0, "43 × 4 732 m³\nmayor\nconstruido"), (10000.0, "20 × 10 000 m³"),
             (40000.0, "5 × 40 000 m³\nofrecido\nhoy"), (200000.0, "1 × 200 000 m³\nconcepto")]
    x = np.arange(len(casos))
    k_t = np.array([float(filas[v]["capex_tanques_USD"]) for v, _ in casos]) / 1e6
    k_r = np.array([float(filas[v]["capex_reliq_USD"]) for v, _ in casos]) / 1e6
    bog = np.array([float(filas[v]["BOG_total_t_a"]) for v, _ in casos])
    alfa = [1.0, 1.0, 1.0, 0.45]
    fig, axs = plt.subplots(1, 2, figsize=(11.2, 4.6))
    for i in range(len(casos)):
        axs[0].bar(x[i], k_t[i], 0.62, color=AZUL, alpha=alfa[i],
                   label="Estanques" if i == 0 else None)
        axs[0].bar(x[i], k_r[i], 0.62, bottom=k_t[i], color=NARANJO, alpha=alfa[i],
                   label="Relicuefactor" if i == 0 else None)
        axs[0].text(x[i], k_t[i] + k_r[i] + 18, f"{k_t[i] + k_r[i]:.0f}", ha="center",
                    fontsize=15, fontweight="bold", color=TINTA)
        axs[1].bar(x[i], bog[i], 0.62, color=AZUL, alpha=alfa[i])
        axs[1].text(x[i], bog[i] + 55, f"{bog[i]:,.0f}".replace(",", " "), ha="center",
                    fontsize=15, fontweight="bold", color=TINTA)
    for ax in axs:
        ax.set_xticks(x)
        ax.set_xticklabels([c[1].replace(" × ", " ×\n", 1) for c in casos], fontsize=12.5)
        ax.grid(axis="x", visible=False)
    axs[0].set_ylim(0, 960)
    axs[1].set_ylim(0, 2900)
    axs[0].set_ylabel("Inversión total / MUSD")
    axs[1].set_ylabel("Evaporación (BOG) / t año⁻¹")
    axs[0].set_title("Inversión total", loc="left", color=TINTA)
    axs[1].set_title("Evaporación total", loc="left", color=TINTA)
    axs[0].legend(frameon=False, loc="upper right")
    fig.tight_layout(w_pad=3)
    fig.savefig(os.path.join(FIG, "cr2_capex_bog_realista.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    print("error Stochl & Knoll:", validacion())
    escala()
    barras_realistas()
