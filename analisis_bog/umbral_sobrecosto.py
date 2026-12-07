"""
Umbral de sobrecosto: cuánto más caro puede ser un estanque grande, respecto de lo que
predice la correlación de CAPEX, y seguir conviniendo frente a la configuración de
referencia (compromiso de la CR2).

Definición
  Para una configuración de N estanques de volumen V (capacidad total 200 000 m3) y un
  horizonte H, el costo total descontado es
      CT(V, H, p) = N C_t(V; n) (1 + p) + C_reliq(BOG_total) + OPEX(V) a(i, H),
      a(i, H) = (1 - (1 + i)^-H) / i
  donde p es el sobrecosto de cada estanque sobre la correlación. El umbral p_max es el
  sobrecosto con el que la configuración iguala a la referencia (que no lleva sobrecosto,
  porque su tamaño ya se construyó):
      p_max = [CT_ref(H) - C_reliq - OPEX a(i, H)] / (N C_t(V; n)) - 1
  p_max > 0: la configuración conviene aunque cueste hasta p_max más que la correlación.
  p_max < 0: no conviene ni siquiera al precio de la correlación.

Barrido: exponente de escala n (base de cada producto, 0.75, 0.90, 1.00), horizontes
  1–25 años, todas las configuraciones más grandes que la referencia.
Sensibilidad: BOG de LH2 con la k_eff de la calibración conjunta (calibracion_perdidas_fijas.py,
  BOG ∝ k_eff en estado estacionario).

Requiere: resultados/configuraciones_200k_bog.csv (configuraciones_200k.py).
Salidas: resultados/umbral_sobrecosto.csv, resultados/umbral_sobrecosto_200k.csv,
         figuras/fig17_umbral_sobrecosto_200k.png

Uso:  python umbral_sobrecosto.py      (< 5 s)
"""
import os
import sys
import csv
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parametros as par                                         # noqa: E402
from configuraciones_200k import (costos, capex_tanque, anualidad,  # noqa: E402
                                  HORIZONTES_A)
from estilo import aplicar_estilo, COLORES                       # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
I = par.FIN["tasa"]
EXPONENTES = [None, 0.75, 0.90, 1.00]          # None = exponente base de cada producto


def leer_configuraciones(factor_BOG=None):
    """Configuraciones a 200 000 m3 (BOG ya simulado). factor_BOG escala el BOG por producto."""
    with open(os.path.join(RES, "configuraciones_200k_bog.csv")) as f:
        filas = list(csv.DictReader(f))
    cfgs = []
    for r in filas:
        c = {"producto": r["producto"], "V_m3": float(r["V_m3"]), "N": int(r["N"]),
             "BOG_total_kg_h": float(r["BOG_total_kg_h"])}
        if factor_BOG:
            c["BOG_total_kg_h"] *= factor_BOG.get(c["producto"], 1.0)
        cfgs.append(c)
    return cfgs


def umbral(cfg, ref, n, H):
    """Sobrecosto máximo p_max (fracción) de cada estanque de cfg frente a la referencia."""
    k = costos(cfg, n=n)                 # sin sobrecosto (p = 0)
    k_ref = costos(ref, n=n)
    a = anualidad(I, H)
    CT_ref = k_ref["capex_total_USD"] + k_ref["opex_USD_a"] * a
    return (CT_ref - k["capex_reliq_USD"] - k["opex_USD_a"] * a) / k["capex_tanques_USD"] - 1


def tabla(cfgs, escenario):
    out = []
    for prod in par.PRODUCTOS:
        sel = [c for c in cfgs if c["producto"] == prod]
        ref = [c for c in sel if c["V_m3"] == par.V_REFERENCIA[prod]][0]
        n_base = par.PRODUCTOS[prod]["capex"]["n"]
        for n in EXPONENTES:
            nn = n_base if n is None else n
            for c in sel:
                if c["V_m3"] <= ref["V_m3"]:
                    continue
                fila = {"escenario": escenario, "producto": prod, "n": nn,
                        "n_es_base": n is None, "V_m3": c["V_m3"], "N": c["N"],
                        "capex_tanque_correlacion_MUSD": capex_tanque(prod, c["V_m3"], n) / 1e6}
                for H in HORIZONTES_A:
                    fila[f"p_max_{H}a_pct"] = umbral(c, ref, n, H) * 100
                out.append(fila)
    return out


def guardar(filas, nombre):
    with open(os.path.join(RES, nombre), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)


def figura(filas):
    """p_max del estanque de 200 000 m3 vs. horizonte, por exponente n."""
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.8))
    for ax, prod in zip(axs, par.PRODUCTOS):
        sel = [f for f in filas if f["producto"] == prod and f["V_m3"] == par.V_TOTAL
               and f["escenario"] == "base"]
        for k, f in enumerate(sel):
            y = [f[f"p_max_{H}a_pct"] for H in HORIZONTES_A]
            lab = f"n = {f['n']:.2f}" + (" (base)" if f["n_es_base"] else "")
            ax.plot(HORIZONTES_A, y, "-o", ms=3.5, lw=2 if f["n_es_base"] else 1.5,
                    color=COLORES[k], label=lab)
        if prod == "LH2":
            sens = [f for f in filas if f["producto"] == prod and f["V_m3"] == par.V_TOTAL
                    and f["escenario"] != "base" and f["n_es_base"]]
            for f in sens:
                ax.plot(HORIZONTES_A, [f[f"p_max_{H}a_pct"] for H in HORIZONTES_A], ":",
                        color=COLORES[0], lw=1.4, label="n base, k_eff conjunta")
        ax.axhline(0, color="#1A202C", lw=0.8)
        ax.set_xlabel("Horizonte del proyecto / años")
        ax.set_ylabel("Sobrecosto máximo tolerable / %")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']}: 1 × 200 000 m³ vs. "
                     f"{par.V_REFERENCIA[prod]:,.0f} m³".replace(",", " "), loc="left")
        ax.set_ylim(0, ax.get_ylim()[1] * 1.35)       # espacio para la leyenda
        ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig17_umbral_sobrecosto_200k.png"), dpi=200)
    plt.close(fig)


def main():
    aplicar_estilo()
    filas = tabla(leer_configuraciones(), "base")
    # Sensibilidad: k_eff de la calibración conjunta (sólo cambia el BOG de LH2)
    ruta_cal = os.path.join(RES, "calibracion_perdidas_fijas.json")
    if os.path.exists(ruta_cal):
        with open(ruta_cal) as f:
            s = json.load(f)["adoptado"]["factor_sobre_LC39"]
        filas += [f for f in tabla(leer_configuraciones({"LH2": s}), f"k_eff conjunta (x{s:.3f})")
                  if f["producto"] == "LH2"]
    guardar(filas, "umbral_sobrecosto.csv")
    resumen = [f for f in filas if f["V_m3"] == par.V_TOTAL]
    guardar(resumen, "umbral_sobrecosto_200k.csv")
    figura(filas)

    print("Sobrecosto máximo tolerable del estanque de 200 000 m3 (%):")
    print(f"{'escenario':28s} {'prod':4s} {'n':>5s} " + " ".join(f"{H:>6d}a" for H in HORIZONTES_A))
    for f in resumen:
        print(f"{f['escenario']:28s} {f['producto']:4s} {f['n']:5.2f} " +
              " ".join(f"{f[f'p_max_{H}a_pct']:7.0f}" for H in HORIZONTES_A))


if __name__ == "__main__":
    main()
