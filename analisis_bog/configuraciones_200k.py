"""
Comparación de configuraciones de estanques esféricos a capacidad total fija (200 000 m3).

1. Normalización de capacidad
   N(V) = ceil(V_TOTAL / V) estanques de volumen V. Se conserva la MASA almacenada
   (la de V_TOTAL con LF0 = 0.95): cuando N*V > V_TOTAL, todos los estanques se llenan
   al mismo LF reducido  LF = 0.95 * V_TOTAL / (N V)  y se re-simulan a ese LF.
2. BOG total = N * BOG(V, LF) en estado estacionario (sin cargas/descargas, eta_w = 0.7,
   Magallanes). Se reporta en t/año y como tasa relativa a la masa almacenada (%/d).
3. CAPEX = N * C_tanque(V) * (1 + prima si V > V_PROBADO) + C_relicuefactor(BOG total).
   Un relicuefactor central para toda la configuración (margen 1.2).
4. OPEX de gestión del BOG = energía (BOG * SEC * p_elec) + O&M del relicuefactor.
   (El O&M de los estanques, F_OM_TANQUES * CAPEX, se evalúa sólo como sensibilidad.)
5. Frente a la configuración de referencia (V_REFERENCIA): ΔCAPEX, ahorro anual ΔOPEX,
   payback simple y descontado, VAN(H) de las diferencias y la configuración de mínimo
   costo total descontado CAPEX + OPEX * a(i, H) para cada horizonte H.

Escenarios paramétricos (no hay datos de CAPEX de esferas sobre ~5 000 m3 de LH2):
   exponente de escala de estanques n y prima "primero en su tipo" sobre V_PROBADO.

Uso:  python configuraciones_200k.py
"""
import os
import sys
import csv
import json
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parametros as par                                     # noqa: E402
import barrido_volumen as bv                                 # noqa: E402
from horizontes_payback import capex_relicuefactor           # noqa: E402
from estilo import aplicar_estilo, COLOR_PRODUCTO, COLORES   # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
aplicar_estilo()
PUERTO = par.PUERTO_BASE
I = par.FIN["tasa"]
HORIZONTES_A = [1, 3, 5, 10, 15, 20, 25]
EXPONENTES = [None, 0.75, 0.90, 1.00]          # None = exponente base de cada producto
PRIMAS = [0.0, 0.5, 1.0, 2.0]


def anualidad(i, H):
    return (1 - (1 + i) ** -H) / i


# ---------------------------------------------------------------------------
# 1–2. Configuraciones y BOG
# ---------------------------------------------------------------------------
def configuraciones():
    with open(os.path.join(RES, "barrido_volumen.csv")) as f:
        base = {(r["producto"], float(r["V_m3"])): r for r in csv.DictReader(f)
                if r["puerto"] == PUERTO}
    cache = os.path.join(RES, "configuraciones_200k_bog.csv")
    previos = {}
    if os.path.exists(cache):
        with open(cache) as f:
            previos = {(r["producto"], float(r["V_m3"])): r for r in csv.DictReader(f)}
    filas = []
    for prod, p in par.PRODUCTOS.items():
        vols = sorted(set(p["volumenes"] + [par.V_TOTAL]))
        for V in vols:
            N = math.ceil(par.V_TOTAL / V - 1e-9)
            LF = par.LF0 * par.V_TOTAL / (N * V)
            if abs(LF - par.LF0) < 1e-9 and (prod, V) in base:
                r = base[(prod, V)]
                bog, mliq, t_ss, fuente = (float(r["BOG_ss_kg_h"]), float(r["m_liq0_kg"]),
                                           float(r["t_ss_h"]), "barrido LF 0.95")
            elif (prod, V) in previos and abs(float(previos[(prod, V)]["LF"]) - LF) < 1e-9:
                r = previos[(prod, V)]
                bog, mliq, t_ss, fuente = (float(r["BOG_tanque_kg_h"]), float(r["m_liq_tanque_kg"]),
                                           float(r["t_ss_h"]), r["fuente"])
            else:
                bv.T_SIM = 10 * 24.0
                s = bv.simular(prod, V, PUERTO, LF=LF)
                bog, mliq, t_ss = s["BOG_ss_kg_h"], s["m_liq0_kg"], s["t_ss_h"]
                fuente = f"simulado a LF {LF:.4f}"
                print(f"  simulado {prod} {V:.0f} m3 a LF {LF:.4f}: BOG {bog:.3f} kg/h")
            filas.append({"producto": prod, "V_m3": V, "N": N, "LF": LF,
                          "capacidad_instalada_m3": N * V, "fuente": fuente,
                          "BOG_tanque_kg_h": bog, "m_liq_tanque_kg": mliq, "t_ss_h": t_ss,
                          "BOG_total_kg_h": N * bog, "BOG_total_t_a": N * bog * 8.76,
                          "m_liq_total_t": N * mliq / 1000,
                          "BOR_total_pct_d": N * bog * 24 / (N * mliq) * 100})
    with open(cache, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    return filas


# ---------------------------------------------------------------------------
# 3–4. Costos
# ---------------------------------------------------------------------------
def capex_tanque(prod, V, n=None, prima=0.0):
    c = par.PRODUCTOS[prod]["capex"]
    n = c["n"] if n is None else n
    C = c["C0"] * (V / c["V0"]) ** n
    return C * (1 + prima) if V > par.V_PROBADO[prod] + 1e-6 else C


def costos(cfg, n=None, prima=0.0, om_tanques=False, p_elec=None, SEC=None):
    prod = cfg["producto"]
    r = par.RELICUEFACCION[prod]
    p_elec = par.PRECIO_ELECTRICIDAD if p_elec is None else p_elec
    SEC = r["SEC"] if SEC is None else SEC
    c_t = capex_tanque(prod, cfg["V_m3"], n, prima)
    K_t = cfg["N"] * c_t
    K_r = capex_relicuefactor(prod, cfg["BOG_total_kg_h"])
    energia = cfg["BOG_total_kg_h"] * 8760 * SEC * p_elec
    om_r = r["f_om"] * K_r
    om_t = par.F_OM_TANQUES * K_t if om_tanques else 0.0
    return {"capex_tanque_USD": c_t, "capex_tanques_USD": K_t, "capex_reliq_USD": K_r,
            "capex_total_USD": K_t + K_r, "energia_USD_a": energia, "om_reliq_USD_a": om_r,
            "om_tanques_USD_a": om_t, "opex_USD_a": energia + om_r + om_t}


def comparar(cfgs, prod, **kw):
    """Diferencias frente a la referencia y óptimo por horizonte."""
    sel = [c for c in cfgs if c["producto"] == prod]
    cst = [costos(c, **kw) for c in sel]
    iref = [k for k, c in enumerate(sel) if c["V_m3"] == par.V_REFERENCIA[prod]][0]
    ref = cst[iref]
    out = []
    for c, k in zip(sel, cst):
        dK = k["capex_total_USD"] - ref["capex_total_USD"]
        ahorro = ref["opex_USD_a"] - k["opex_USD_a"]
        if c["V_m3"] == par.V_REFERENCIA[prod]:
            caso, pb, pbd = "referencia", np.nan, np.nan
        elif dK <= 0 and ahorro >= 0:
            caso, pb, pbd = "dominante (menor CAPEX y OPEX)", 0.0, 0.0
        elif dK >= 0 and ahorro <= 0:
            caso, pb, pbd = "dominada (mayor CAPEX y OPEX)", np.inf, np.inf
        elif dK > 0 and ahorro > 0:
            caso = "mayor CAPEX, menor OPEX"
            pb = dK / ahorro
            x = 1 - dK * I / ahorro
            pbd = -math.log(x) / math.log(1 + I) if x > 0 else np.inf
        else:   # menor CAPEX, mayor OPEX: la referencia "recupera" su CAPEX extra
            caso = "menor CAPEX, mayor OPEX"
            pb = dK / ahorro          # positivo: tiempo en que la referencia la alcanza
            x = 1 - dK * I / ahorro
            pbd = -math.log(x) / math.log(1 + I) if x > 0 else np.inf
        van = {f"VAN_{H}a_USD": -dK + ahorro * anualidad(I, H) for H in HORIZONTES_A}
        tc = {f"CT_{H}a_USD": k["capex_total_USD"] + k["opex_USD_a"] * anualidad(I, H)
              for H in HORIZONTES_A}
        out.append({**c, **k, "dCAPEX_USD": dK, "ahorro_USD_a": ahorro, "caso": caso,
                    "payback_simple_a": pb, "payback_desc_a": pbd, **van, **tc})
    optimo = {}
    for H in HORIZONTES_A:
        j = int(np.argmin([o[f"CT_{H}a_USD"] for o in out]))
        optimo[H] = out[j]["V_m3"]
    return out, optimo


# ---------------------------------------------------------------------------
# 6. Figuras
# ---------------------------------------------------------------------------
def figuras(base, cfgs):
    prods = list(par.PRODUCTOS)
    exact = lambda o: abs(o["LF"] - par.LF0) < 1e-9

    # Fig. 10: BOG total (absoluto y relativo)
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.6))
    for prod in prods:
        o = base[prod]
        V = np.array([x["V_m3"] for x in o])
        for ax, key, lab in [(axs[0], "BOG_total_t_a", "BOG total / t año⁻¹"),
                             (axs[1], "BOR_total_pct_d", "BOR de la configuración / % día⁻¹")]:
            y = np.array([x[key] for x in o])
            ax.plot(V, y, "-", color=COLOR_PRODUCTO[prod], lw=2,
                    label=par.PRODUCTOS[prod]["etiqueta"])
            m = np.array([exact(x) for x in o])
            ax.plot(V[m], y[m], "o", ms=4, color=COLOR_PRODUCTO[prod])
            ax.plot(V[~m], y[~m], "o", ms=5, mfc="white", mec=COLOR_PRODUCTO[prod], mew=1.4)
            ax.set_ylabel(lab)
    for ax in axs:
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Volumen de cada estanque / m³")
    axs[0].plot([], [], "o", mfc="white", mec="#4A5568", label="N·V > 200 000 m³ (LF reducido)")
    axs[0].legend(frameon=False, fontsize=8)
    axs[0].set_title("BOG total para almacenar 200 000 m³", loc="left")
    axs[1].set_title("BOG relativo a la masa almacenada", loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig10_BOG_total_200k.png"), dpi=200)
    plt.close(fig)

    # Fig. 11: CAPEX total (estanques + relicuefactor)
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.6))
    for ax, prod in zip(axs, prods):
        o = base[prod]
        V = [x["V_m3"] for x in o]
        ax.plot(V, [x["capex_total_USD"] / 1e6 for x in o], "-o", ms=3.5, color="#1A202C", lw=2,
                label="Total")
        ax.plot(V, [x["capex_tanques_USD"] / 1e6 for x in o], "--", color=COLORES[0], lw=1.6,
                label="Estanques (N × costo unitario)")
        ax.plot(V, [x["capex_reliq_USD"] / 1e6 for x in o], "--", color=COLORES[1], lw=1.6,
                label="Relicuefactor central")
        ax2 = ax.twinx()
        ax2.plot(V, [x["capex_tanque_USD"] / 1e6 for x in o], ":", color=COLORES[2], lw=1.4)
        ax2.set_ylabel("Costo de UN estanque / MUSD", color=COLORES[2], fontsize=8)
        ax2.set_yscale("log")
        ax2.tick_params(axis="y", colors=COLORES[2], labelsize=8)
        ax2.spines["right"].set_visible(True)
        ax2.grid(False)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Volumen de cada estanque / m³")
        ax.set_ylabel("CAPEX de la configuración / MUSD")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']} – CAPEX para 200 000 m³", loc="left")
        ax.plot([], [], ":", color=COLORES[2], lw=1.4, label="Costo de UN estanque (eje der.)")
        ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    fig.set_size_inches(9.6, 4.4)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig11_CAPEX_total_200k.png"), dpi=200)
    plt.close(fig)

    # Fig. 12: costo anual de relicuación
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    for prod in prods:
        o = base[prod]
        V = [x["V_m3"] for x in o]
        ax.plot(V, [x["energia_USD_a"] / 1e6 for x in o], "-o", ms=3.5, color=COLOR_PRODUCTO[prod],
                lw=2, label=f"{par.PRODUCTOS[prod]['etiqueta']} – energía")
        ax.plot(V, [x["opex_USD_a"] / 1e6 for x in o], "--", color=COLOR_PRODUCTO[prod], lw=1.4,
                label=f"{par.PRODUCTOS[prod]['etiqueta']} – energía + O&M relicuefactor")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Volumen de cada estanque / m³")
    ax.set_ylabel("Costo anual de relicuación / MUSD año⁻¹")
    ax.set_title("Costo anual de gestión del BOG (200 000 m³)", loc="left")
    ax.legend(frameon=False, fontsize=7.5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig12_costo_relicuacion_200k.png"), dpi=200)
    plt.close(fig)

    # Fig. 13: costo total acumulado vs tiempo (caso base, sin descontar)
    t = np.linspace(0, 25, 101)
    sel_V = {"LH2": [300, 1000, 4732, 20000, 50000, 200000],
             "NH3": [300, 1000, 10000, 54000, 100000, 200000]}
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.6))
    for ax, prod in zip(axs, prods):
        for k, V in enumerate(sel_V[prod]):
            x = [o for o in base[prod] if o["V_m3"] == V][0]
            ref = V == par.V_REFERENCIA[prod]
            ax.plot(t, (x["capex_total_USD"] + x["opex_USD_a"] * t) / 1e6,
                    color=plt.cm.viridis(k / (len(sel_V[prod]) - 1)), lw=2.4 if ref else 1.6,
                    label=f"{x['N']} × {V:,.0f} m³".replace(",", " ") + (" (ref.)" if ref else ""))
        ax.set_yscale("log")
        ax.set_xlabel("Tiempo de operación / años")
        ax.set_ylabel("CAPEX + OPEX acumulado / MUSD")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']} – costo acumulado (caso base)", loc="left")
        ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.set_size_inches(9.6, 4.4)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig13_costo_acumulado_200k.png"), dpi=200)
    plt.close(fig)


def figuras_escenarios(escen):
    """Fig. 14: ahorro acumulado vs referencia (caso base); Fig. 15: payback vs inversión adicional."""
    prods = list(par.PRODUCTOS)
    t = np.linspace(0, 25, 101)
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.4))
    for ax, prod in zip(axs, prods):
        out = escen[prod][(None, 0.0)]["out"]
        otras = [o for o in out if o["V_m3"] != par.V_REFERENCIA[prod] and o["V_m3"] >= 1000]
        for k, o in enumerate(otras):
            y = (-o["dCAPEX_USD"] + o["ahorro_USD_a"] * t) / 1e6
            ax.plot(t, y, color=plt.cm.viridis(k / max(len(otras) - 1, 1)), lw=1.8,
                    label=f"{o['N']} × {o['V_m3']:,.0f} m³".replace(",", " "))
        ax.axhline(0, color="#1A202C", lw=0.8)
        ax.set_xlabel("Tiempo de operación / años")
        ax.set_ylabel("Ahorro acumulado vs. referencia / MUSD")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']} – vs. {par.V_REFERENCIA[prod]:,.0f} m³ "
                     "(caso base)".replace(",", " "), loc="left")
        ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig14_ahorro_acumulado_200k.png"), dpi=200)
    plt.close(fig)

    # Fig. 15: payback descontado en función de la inversión adicional (% del CAPEX de referencia)
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.4))
    for ax, prod in zip(axs, prods):
        out = escen[prod][(None, 0.0)]["out"]
        Kref = [o for o in out if o["V_m3"] == par.V_REFERENCIA[prod]][0]["capex_total_USD"]
        grandes = [o for o in out if o["V_m3"] > par.V_REFERENCIA[prod]]
        xmax = 5.0 if prod == "LH2" else 0.25
        x = np.linspace(xmax / 400, xmax, 400)
        for k, o in enumerate(grandes):
            dK = x / 100 * Kref
            arg = 1 - dK * I / o["ahorro_USD_a"]
            pbd = np.where(arg > 0, -np.log(np.clip(arg, 1e-12, None)) / np.log(1 + I), np.nan)
            ax.plot(x, pbd, color=plt.cm.viridis(k / max(len(grandes) - 1, 1)), lw=1.8,
                    label=f"{o['N']} × {o['V_m3']:,.0f} m³".replace(",", " "))
        ax.axhline(par.FIN["vida"], color="#A0AEC0", ls=":", lw=1)
        ax.set_ylim(0, 30)
        ax.set_xlim(0, xmax)
        ax.set_xlabel(f"Inversión adicional sobre la referencia / % del CAPEX de {par.V_REFERENCIA[prod]:,.0f} m³"
                      .replace(",", " "), fontsize=8.5)
        ax.set_ylabel("Payback descontado (8 %) / años")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']} – cuánta inversión extra paga el ahorro de BOG",
                     loc="left")
        ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig15_payback_vs_inversion_adicional_200k.png"), dpi=200)
    plt.close(fig)


def main():
    cfgs = configuraciones()
    base, escen, resumen = {}, {}, []
    for prod in par.PRODUCTOS:
        base[prod], opt = comparar(cfgs, prod)
        escen[prod] = {}
        for n in EXPONENTES:
            for prima in PRIMAS:
                out, op = comparar(cfgs, prod, n=n, prima=prima)
                nn = par.PRODUCTOS[prod]["capex"]["n"] if n is None else n
                escen[prod][(round(nn, 3) if n is not None else None, prima)] = {"out": out, "opt": op}
                if n is not None:
                    escen[prod][(n, prima)] = {"out": out, "opt": op}
                resumen.append({"producto": prod, "n": nn, "prima": prima,
                                **{f"optimo_{H}a_m3": op[H] for H in HORIZONTES_A}})
        # sensibilidad: con O&M de estanques
        _, op_om = comparar(cfgs, prod, om_tanques=True)
        resumen.append({"producto": prod, "n": par.PRODUCTOS[prod]["capex"]["n"], "prima": "base + O&M estanques",
                        **{f"optimo_{H}a_m3": op_om[H] for H in HORIZONTES_A}})

    campos = [k for k in base["LH2"][0].keys()]
    with open(os.path.join(RES, "configuraciones_200k.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for prod in base:
            w.writerows(base[prod])
    with open(os.path.join(RES, "optimo_por_horizonte_200k.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(resumen[0].keys()))
        w.writeheader()
        w.writerows(resumen)

    for prod in base:
        print(f"\n=== {prod} (caso base, ref. {par.V_REFERENCIA[prod]:.0f} m3) ===")
        for o in base[prod]:
            print(f"{o['N']:>5d} × {o['V_m3']:>7.0f}  LF {o['LF']:.3f}  BOG {o['BOG_total_t_a']:8.1f} t/a  "
                  f"BOR {o['BOR_total_pct_d']:.4f} %/d  CAPEX {o['capex_total_USD']/1e6:8.1f} M "
                  f"(est. {o['capex_tanques_USD']/1e6:7.1f}, reliq {o['capex_reliq_USD']/1e6:5.1f})  "
                  f"OPEX {o['opex_USD_a']/1e6:6.2f} M/a  {o['caso']}")
    print("\nÓptimo por horizonte (V de cada estanque, m3):")
    for r in resumen:
        print(f"{r['producto']} n={r['n']} prima={r['prima']}: " +
              "  ".join(f"{H}a:{r[f'optimo_{H}a_m3']:.0f}" for H in HORIZONTES_A))
    figuras(base, cfgs)
    figuras_escenarios(escen)


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Inversión adicional máxima que el ahorro de BOG justifica (VAN = 0 en H años)
# ---------------------------------------------------------------------------
def inversion_justificable():
    with open(os.path.join(RES, "configuraciones_200k.csv")) as f:
        filas = list(csv.DictReader(f))
    out = []
    for prod in par.PRODUCTOS:
        sel = [r for r in filas if r["producto"] == prod]
        ref = [r for r in sel if float(r["V_m3"]) == par.V_REFERENCIA[prod]][0]
        Kref = float(ref["capex_total_USD"])
        for r in sel:
            V = float(r["V_m3"])
            if V <= par.V_REFERENCIA[prod]:
                continue
            ahorro = float(ref["opex_USD_a"]) - float(r["opex_USD_a"])
            ahorro_e = float(ref["energia_USD_a"]) - float(r["energia_USD_a"])
            fila = {"producto": prod, "V_m3": V, "N": int(r["N"]),
                    "ahorro_opex_MUSD_a": ahorro / 1e6, "ahorro_energia_MUSD_a": ahorro_e / 1e6,
                    "dCAPEX_base_MUSD": float(r["dCAPEX_USD"]) / 1e6}
            for H in HORIZONTES_A:
                J = ahorro * anualidad(I, H)
                fila[f"justificable_{H}a_MUSD"] = J / 1e6
                fila[f"justificable_{H}a_pct_ref"] = J / Kref * 100
            out.append(fila)
    with open(os.path.join(RES, "inversion_justificable_200k.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    for o in out:
        print(f"{o['producto']} {o['N']} x {o['V_m3']:.0f}: ahorro {o['ahorro_opex_MUSD_a']:.2f} M/a "
              f"(energía {o['ahorro_energia_MUSD_a']:.2f})  dCAPEX base {o['dCAPEX_base_MUSD']:.0f} M  "
              f"justificable 5a {o['justificable_5a_MUSD']:.1f} M ({o['justificable_5a_pct_ref']:.1f} %)  "
              f"25a {o['justificable_25a_MUSD']:.1f} M ({o['justificable_25a_pct_ref']:.1f} %)")
    return out


if __name__ == "__main__":
    inversion_justificable()
