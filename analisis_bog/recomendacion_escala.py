"""
Escala de almacenamiento recomendada según la duración del proyecto (relicuefacción del BOG).

Criterio de rentabilidad: el relicuefactor es rentable en un proyecto de duración T si su
payback descontado (tasa FIN["tasa"]) es <= T, es decir VPN(T) >= 0.
  * Pregunta directa:   duración T -> volumen mínimo V_min(T) con payback <= T.
  * Pregunta inversa:   volumen V  -> duración mínima del proyecto T_min(V) = payback(V).

Entradas: BOG estacionario (kg/h, cantidad absoluta) del horizonte de 30 d
(resultados/horizontes_payback.csv). El costo energético es BOG * 8760 * SEC * p_elec.
Entre volúmenes simulados el BOG se interpola en log-log (sin extrapolar).

Uso:  python recomendacion_escala.py
"""
import os
import sys
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parametros as par                                      # noqa: E402
from horizontes_payback import payback                        # noqa: E402
from estilo import aplicar_estilo, COLOR_PRODUCTO             # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
aplicar_estilo()
DURACIONES = [1, 3, 5, 10, 15, 20, 25]
ESCENARIOS = {"base": 1.0, "CAPEX relicuefactor ×0.5": 0.5}


def cargar():
    with open(os.path.join(RES, "horizontes_payback.csv")) as f:
        filas = [r for r in csv.DictReader(f) if r["H_d"] == "30"]
    datos = {}
    for prod in par.PRODUCTOS:
        sel = [r for r in filas if r["producto"] == prod]
        datos[prod] = (np.array([float(r["V_m3"]) for r in sel]),
                       np.array([float(r["BOG_kg_h"]) for r in sel]))
    return datos


def curva(prod, V, bog, f_BOG, n=200):
    Vd = np.logspace(np.log10(V[0]), np.log10(V[-1]), n)
    bd = np.exp(np.interp(np.log(Vd), np.log(V), np.log(bog)))
    pb = np.array([payback(prod, b, f_BOG=f_BOG)["payback_desc_a"] for b in bd])
    pbs = np.array([payback(prod, b, f_BOG=f_BOG)["payback_simple_a"] for b in bd])
    return Vd, bd, pb, pbs


def v_min(Vd, pb, T):
    ok = np.where(pb <= T)[0]
    if len(ok) == 0:
        return np.nan, "ninguno"
    # payback decrece con V: el primer volumen que cumple
    i = ok[0]
    if i == 0:
        return Vd[0], f"todos (≥ {Vd[0]:.0f})"
    return Vd[i], f"≥ {Vd[i]:,.0f}".replace(",", " ")


def main():
    datos = cargar()
    tabla_dir, tabla_inv = [], []
    curvas = {}
    for prod, (V, bog) in datos.items():
        for esc, f in ESCENARIOS.items():
            Vd, bd, pb, pbs = curva(prod, V, bog, f)
            curvas[(prod, esc)] = (Vd, pb)
            for T in DURACIONES:
                vm, txt = v_min(Vd, pb, T)
                tabla_dir.append({"producto": prod, "escenario": esc, "duracion_a": T,
                                  "V_min_m3": vm, "texto": txt})
            for Vi, bi in zip(V, bog):
                p = payback(prod, bi, f_BOG=f)
                tabla_inv.append({"producto": prod, "escenario": esc, "V_m3": Vi,
                                  "BOG_kg_h": bi, "BOG_t_a": bi * 8.76,
                                  "energia_kUSD_a": p["energia_anual_USD"] / 1e3,
                                  "valor_BOG_kUSD_a": p["valor_BOG_anual_USD"] / 1e3,
                                  "capex_reliq_kUSD": p["capex_reliq_USD"] / 1e3,
                                  "T_min_simple_a": p["payback_simple_a"],
                                  "T_min_desc_a": p["payback_desc_a"]})
    for nombre, t in [("recomendacion_duracion_a_escala.csv", tabla_dir),
                      ("recomendacion_escala_a_duracion.csv", tabla_inv)]:
        with open(os.path.join(RES, nombre), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(t[0].keys()))
            w.writeheader()
            w.writerows(t)
    for r in tabla_dir:
        print(f"{r['producto']} {r['escenario']:26s} T={r['duracion_a']:>2d} a -> V {r['texto']}")
    for r in tabla_inv:
        if r["escenario"] == "base":
            print(f"{r['producto']} V={r['V_m3']:>7.0f}  BOG {r['BOG_t_a']:7.1f} t/a  energía "
                  f"{r['energia_kUSD_a']:7.1f} kUSD/a  T_min desc {r['T_min_desc_a']:.2f} a")

    # Figura: duración mínima del proyecto vs volumen (zona rentable arriba de la curva)
    fig, ax = plt.subplots(figsize=(6.0, 3.8))
    for (prod, esc), (Vd, pb) in curvas.items():
        y = np.where(np.isfinite(pb), pb, np.nan)
        ls = "-" if esc == "base" else "--"
        ax.plot(Vd, y, ls, color=COLOR_PRODUCTO[prod], lw=2 if esc == "base" else 1.4,
                label=f"{par.PRODUCTOS[prod]['etiqueta']} – {esc}")
    ax.axhline(par.FIN["vida"], color="#A0AEC0", ls=":", lw=1)
    ax.text(105, par.FIN["vida"] * 1.07, f"vida útil {par.FIN['vida']} años", fontsize=7, color="#4A5568")
    for T in (3, 10):
        ax.axhline(T, color="#CBD5E0", lw=0.8)
        ax.text(105, T * 1.07, f"proyecto de {T} años", fontsize=7, color="#4A5568")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(0.2, 60)
    ax.set_xlabel("Volumen del estanque / m³")
    ax.set_ylabel("Duración mínima del proyecto / años\n(payback descontado 8 %)")
    ax.set_title("Rentable si la duración del proyecto está sobre la curva", loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="center right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig9_duracion_minima_vs_escala.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
