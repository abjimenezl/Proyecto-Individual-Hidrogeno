"""
Costo nivelado de almacenamiento estático vs. volumen del estanque esférico.

Para un estanque lleno a LF0 y en estado estacionario (sin cargas/descargas):

  CAPEX(V)        = C0 * (V / V0)^n                           [USD]
  Costo anual     = CAPEX * (CRF + f_OM) + BOG_ss * 8760 * p   [USD/año]
  Costo nivelado  = Costo anual / m_almacenada                 [USD/(kg·año)]

  CRF = i (1+i)^N / ((1+i)^N - 1)      factor de recuperación de capital
  p   = valor del producto perdido como BOG (venteo / antorcha)  [USD/kg]

Uso:  python costos.py   (lee resultados/barrido_volumen.csv, genera figuras y tablas)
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
import parametros as par                      # noqa: E402
from estilo import aplicar_estilo, COLOR_PRODUCTO, COLORES   # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
os.makedirs(FIG, exist_ok=True)
aplicar_estilo()


def crf(i, n):
    return i * (1 + i) ** n / ((1 + i) ** n - 1)


def capex(producto, V, C0=None, n=None):
    c = par.PRODUCTOS[producto]["capex"]
    C0 = c["C0"] if C0 is None else C0
    n = c["n"] if n is None else n
    return C0 * (V / c["V0"]) ** n


def costo_nivelado(producto, V, bog_kg_h, m_kg, precio=None, C0=None, n=None,
                   i=None, vida=None, f_om=None):
    p = par.PRODUCTOS[producto]
    precio = p["precio"] if precio is None else precio
    i = par.FIN["tasa"] if i is None else i
    vida = par.FIN["vida"] if vida is None else vida
    f_om = par.FIN["f_om"] if f_om is None else f_om
    K = capex(producto, V, C0, n)
    anual_capex = K * (crf(i, vida) + f_om)
    anual_bog = bog_kg_h * 8760 * precio
    return {
        "capex_USD": K,
        "capex_anual_USD": anual_capex,
        "bog_anual_USD": anual_bog,
        "c_capex": anual_capex / m_kg,
        "c_bog": anual_bog / m_kg,
        "c_total": (anual_capex + anual_bog) / m_kg,
        "frac_bog": anual_bog / (anual_capex + anual_bog),
    }


def leer_barrido():
    with open(os.path.join(RES, "barrido_volumen.csv")) as f:
        filas = list(csv.DictReader(f))
    for r in filas:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except ValueError:
                pass
    return filas


def main():
    filas = leer_barrido()
    tabla = []
    for r in filas:
        c = costo_nivelado(r["producto"], r["V_m3"], r["BOG_ss_kg_h"], r["m_liq0_kg"])
        tabla.append({**{k: r[k] for k in ("producto", "puerto", "V_m3", "BOG_ss_kg_h",
                                           "BOR_ss_pct_dia", "m_liq0_kg")}, **c})

    with open(os.path.join(RES, "costos_volumen.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tabla[0].keys()))
        w.writeheader()
        w.writerows(tabla)

    productos = list(par.PRODUCTOS)
    puerto_base = par.PUERTO_BASE

    # ---------------- Fig. 4: BOR vs volumen (ambos puertos) ----------------
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    for prod in productos:
        for puerto, ls in zip(par.PUERTOS, ["-", "--"]):
            sel = [r for r in filas if r["producto"] == prod and r["puerto"] == puerto]
            V = np.array([r["V_m3"] for r in sel])
            bor = np.array([r["BOR_ss_pct_dia"] for r in sel])
            ax.plot(V, bor, ls, marker="o", ms=3.5, color=COLOR_PRODUCTO[prod],
                    label=f"{par.PRODUCTOS[prod]['etiqueta']} – {par.PUERTOS[puerto]['nombre']}")
    for datos, prod, mk in [(par.DATOS_BOR_LH2, "LH2", "s"), (par.DATOS_BOR_NH3, "NH3", "D")]:
        for k, (Vd, bd, txt) in enumerate(datos):
            ax.plot(Vd, bd, mk, ms=6, mfc="white", mec=COLOR_PRODUCTO[prod], mew=1.5,
                    label=f"Datos reales/diseño {par.PRODUCTOS[prod]['etiqueta']}" if k == 0 else None)
    for Vref, txt in par.REFERENCIAS_VOLUMEN:
        ax.axvline(Vref, color="#A0AEC0", lw=0.8, ls=":")
        ax.text(Vref, 0.98, txt, rotation=90, fontsize=7,
                color="#4A5568", va="top", ha="right", transform=ax.get_xaxis_transform())
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Volumen del estanque esférico / m³")
    ax.set_ylabel("BOR en estado estacionario / % día⁻¹")
    ax.set_title("Tasa de boil-off vs. volumen", loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig4_BOR_vs_volumen.png"), dpi=200)
    plt.close(fig)

    # --------- Fig. 5: costo nivelado y su desglose, puerto base -----------
    fig, axs = plt.subplots(1, len(productos), figsize=(9.6, 3.6), sharey=False)
    resumen = {}
    for ax, prod in zip(np.atleast_1d(axs), productos):
        sel = [r for r in tabla if r["producto"] == prod and r["puerto"] == puerto_base]
        V = np.array([r["V_m3"] for r in sel])
        cc = np.array([r["c_capex"] for r in sel])
        cb = np.array([r["c_bog"] for r in sel])
        ct = cc + cb
        ax.plot(V, ct, "-o", ms=3.5, color="#1A202C", lw=2, label="Total")
        ax.plot(V, cc, "--", color=COLORES[0], lw=1.6, label="CAPEX anualizado + O&M")
        ax.plot(V, cb, "--", color=COLORES[1], lw=1.6, label="Producto perdido (BOG)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Volumen / m³")
        ax.set_ylabel("USD por kg almacenado por año")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']} – {par.PUERTOS[puerto_base]['nombre']}",
                     loc="left")
        ax.legend(frameon=False, fontsize=8)
        # rendimientos decrecientes: reducción relativa del costo por duplicar V
        logV, logc = np.log(V), np.log(ct)
        elast = np.gradient(logc, logV)            # d ln c / d ln V
        red_dup = 1 - 2 ** elast                  # reducción al duplicar volumen
        resumen[prod] = {
            "V_m3": V.tolist(), "c_total": ct.tolist(), "c_capex": cc.tolist(),
            "c_bog": cb.tolist(), "reduccion_al_duplicar": red_dup.tolist(),
        }
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig5_costo_nivelado_vs_volumen.png"), dpi=200)
    plt.close(fig)

    with open(os.path.join(RES, "resumen_costos.json"), "w") as f:
        json.dump(resumen, f, indent=2)
    print(json.dumps(resumen, indent=1))


if __name__ == "__main__":
    main()
