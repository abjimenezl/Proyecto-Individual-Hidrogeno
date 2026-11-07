"""
Análisis de sensibilidad del costo nivelado para un volumen de referencia por producto.

Parámetros del modelo físico (requieren nueva simulación): U, eta_w, LF0, T_air (puerto).
Parámetros económicos (no requieren simular): precio del producto, C0, exponente n,
tasa de descuento.

Uso:  python sensibilidad.py   (genera figuras/fig6_tornado_*.png y resultados/sensibilidad.csv)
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
import parametros as par                               # noqa: E402
from barrido_volumen import simular                    # noqa: E402
from costos import costo_nivelado                      # noqa: E402
from estilo import aplicar_estilo, COLORES             # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
aplicar_estilo()


def evaluar(prod, V, puerto, fis=None, eco=None):
    r = simular(prod, V, puerto, **(fis or {}))
    c = costo_nivelado(prod, V, r["BOG_ss_kg_h"], r["m_liq0_kg"], **(eco or {}))
    return r, c


def main():
    filas = []
    for prod, p in par.PRODUCTOS.items():
        V = p["V_ref"]
        puerto = par.PUERTO_BASE
        r0, c0 = evaluar(prod, V, puerto)
        base = c0["c_total"]
        s = p["sens"]
        casos = [
            ("U (aislación)", ({"U": par.U_de_volumen(prod, V, s["U"][0])}, None), ({"U": par.U_de_volumen(prod, V, s["U"][1])}, None),
             f"×{s['U'][0]} / ×{s['U'][1]}"),
            ("$\\eta_w$", ({"eta_w": s["eta_w"][0]}, None), ({"eta_w": s["eta_w"][1]}, None),
             f"{s['eta_w'][0]} / {s['eta_w'][1]}"),
            ("LF₀ (masa almacenada)", ({"LF": s["LF"][0]}, None), ({"LF": s["LF"][1]}, None),
             f"{s['LF'][0]} / {s['LF'][1]}"),
            ("Precio producto", (None, {"precio": s["precio"][0]}), (None, {"precio": s["precio"][1]}),
             f"{s['precio'][0]} / {s['precio'][1]} USD/kg"),
            ("CAPEX C₀", (None, {"C0": p["capex"]["C0"] * s["C0"][0]}),
             (None, {"C0": p["capex"]["C0"] * s["C0"][1]}), f"×{s['C0'][0]} / ×{s['C0'][1]}"),
            ("Tasa de descuento", (None, {"i": s["tasa"][0]}), (None, {"i": s["tasa"][1]}),
             f"{s['tasa'][0]*100:.0f} / {s['tasa'][1]*100:.0f} %"),
        ]
        # puerto alternativo
        otro = [k for k in par.PUERTOS if k != puerto][0]
        r_alt, c_alt = evaluar(prod, V, otro)
        res_casos = []
        for nombre, lo, hi, rango in casos:
            _, cl = evaluar(prod, V, puerto, lo[0], lo[1]) if lo[0] else (r0, costo_nivelado(
                prod, V, r0["BOG_ss_kg_h"], r0["m_liq0_kg"], **(lo[1] or {})))
            _, ch = evaluar(prod, V, puerto, hi[0], hi[1]) if hi[0] else (r0, costo_nivelado(
                prod, V, r0["BOG_ss_kg_h"], r0["m_liq0_kg"], **(hi[1] or {})))
            res_casos.append((nombre, rango, cl["c_total"], ch["c_total"]))
        res_casos.append((f"Puerto ({par.PUERTOS[otro]['nombre']})", "", c_alt["c_total"],
                          c_alt["c_total"]))

        for nombre, rango, lo, hi in res_casos:
            filas.append({"producto": prod, "V_m3": V, "parametro": nombre, "rango": rango,
                          "c_base": base, "c_bajo": lo, "c_alto": hi,
                          "var_bajo_pct": (lo / base - 1) * 100,
                          "var_alto_pct": (hi / base - 1) * 100})

        # tornado
        orden = sorted(res_casos, key=lambda x: max(abs(x[2] - base), abs(x[3] - base)))
        fig, ax = plt.subplots(figsize=(5.8, 3.4))
        for k, (nombre, rango, lo, hi) in enumerate(orden):
            ax.barh(k, (lo / base - 1) * 100, color=COLORES[0], height=0.6)
            ax.barh(k, (hi / base - 1) * 100, color=COLORES[1], height=0.6)
        ax.set_yticks(range(len(orden)))
        ax.set_yticklabels([f"{o[0]}  {o[1]}".strip() for o in orden], fontsize=8)
        ax.axvline(0, color="#1A202C", lw=0.8)
        ax.set_xlabel("Variación del costo nivelado / %")
        ax.set_title(f"Sensibilidad – {p['etiqueta']}, {V:,.0f} m³\n"
                     f"base {base:.3g} USD kg⁻¹ año⁻¹".replace(",", " "), loc="left")
        ax.grid(axis="y", visible=False)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, f"fig6_tornado_{prod}.png"), dpi=200)
        plt.close(fig)

    with open(os.path.join(RES, "sensibilidad.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    for fl in filas:
        print(f"{fl['producto']:4s} {fl['parametro']:28s} {fl['rango']:22s} "
              f"{fl['var_bajo_pct']:+7.1f} % / {fl['var_alto_pct']:+7.1f} %")


if __name__ == "__main__":
    main()
