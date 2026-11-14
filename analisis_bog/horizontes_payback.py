"""
Costo del BOR por horizonte de almacenamiento y payback de un relicuefactor.

Procedimiento (sin cargas ni descargas, eta_w = 0.7):
  1. Con LF0 = 0.95 se simula hasta estado estacionario -> t_ss(V) y BOR_0.95(V)
     (resultados/barrido_volumen.csv).
  2. Para cada horizonte H se estima el LF medio del período con ese BOR:
        LF_fin   = LF0 * exp(-BOR_0.95 * H)        (pérdida de masa líquida)
        LF_medio = (LF0 + LF_fin) / 2
  3. Se simula UNA vez a LF_medio, sólo hasta t_ss + ventana, y se toma el BOG
     estacionario: BOG_H. Masa evaporada en el horizonte: m_BOG = BOG_H * 24 H.
     Costo del BOR del horizonte = m_BOG * precio del producto.
  4. Relicuefactor dimensionado para margen * BOG_H. Ahorro anual =
     (precio - SEC * p_elec) * BOG_H * 8760 - f_om * CAPEX.
     Payback simple = CAPEX / ahorro; payback descontado a la tasa FIN["tasa"].
  5. Validación del atajo: simulación transiente completa de 30 d desde LF0 = 0.95
     para cuatro estanques, comparando la masa evaporada acumulada.

Uso:  python horizontes_payback.py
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
sys.path.insert(0, os.path.join(HERE, "..", "CryoEvap"))
sys.path.insert(0, HERE)
from cryoevap.storage_tanks.spherical_tank import SphericalTank  # noqa: E402
from cryoevap.cryogens.cryogen import Cryogen                     # noqa: E402
import parametros as par                                          # noqa: E402
import barrido_volumen as bv                                      # noqa: E402
from estilo import aplicar_estilo, COLOR_PRODUCTO, COLORES        # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
aplicar_estilo()
PUERTO = par.PUERTO_BASE


# ---------------------------------------------------------------------------
# Relicuefactor
# ---------------------------------------------------------------------------
def capex_relicuefactor(prod, bog_kg_h, f_BOG=None):
    r = par.RELICUEFACCION[prod]
    f_BOG = r["f_BOG"] if f_BOG is None else f_BOG
    diseno = r["margen"] * bog_kg_h
    X = diseno * 24 / 1000 if prod == "LH2" else diseno * r["SEC"]   # t/d o kW
    esc = par.CEPCI[2023] / par.CEPCI[r["anio"]]
    return r["C0"] * (X / r["X0"]) ** r["n"] * esc * f_BOG


def payback(prod, bog_kg_h, precio=None, SEC=None, p_elec=None, f_BOG=None, tasa=None):
    r = par.RELICUEFACCION[prod]
    precio = par.PRODUCTOS[prod]["precio"] if precio is None else precio
    SEC = r["SEC"] if SEC is None else SEC
    p_elec = par.PRECIO_ELECTRICIDAD if p_elec is None else p_elec
    tasa = par.FIN["tasa"] if tasa is None else tasa
    K = capex_relicuefactor(prod, bog_kg_h, f_BOG)
    m_anual = bog_kg_h * 8760
    valor = m_anual * precio
    energia = m_anual * SEC * p_elec
    om = r["f_om"] * K
    ahorro = valor - energia - om
    pb = K / ahorro if ahorro > 0 else np.inf
    # descontado: n tal que ahorro * (1 - (1+i)^-n)/i = K
    x = 1 - K * tasa / ahorro if ahorro > 0 else -1
    pb_desc = -np.log(x) / np.log(1 + tasa) if x > 0 else np.inf
    return {"capex_reliq_USD": K, "valor_BOG_anual_USD": valor,
            "energia_anual_USD": energia, "om_anual_USD": om, "ahorro_anual_USD": ahorro,
            "payback_simple_a": pb, "payback_desc_a": pb_desc,
            "costo_relicuefaccion_USD_kg": (K * par.FIN["tasa"] / (1 - (1 + par.FIN["tasa"]) ** -par.FIN["vida"])
                                             + energia + om) / m_anual}


# ---------------------------------------------------------------------------
# Paso 2–3: LF medio por horizonte y simulación corta
# ---------------------------------------------------------------------------
def lf_medio(bor_pct_d, H):
    lf_fin = par.LF0 * np.exp(-bor_pct_d / 100 * H)
    return 0.5 * (par.LF0 + lf_fin), lf_fin


def correr_horizontes():
    with open(os.path.join(RES, "barrido_volumen.csv")) as f:
        base = [r for r in csv.DictReader(f) if r["puerto"] == PUERTO]
    filas = []
    for r in base:
        prod, V = r["producto"], float(r["V_m3"])
        t_ss = float(r["t_ss_h"])
        bor95 = float(r["BOR_ss_pct_dia"])
        for H in par.HORIZONTES_D:
            lfm, lff = lf_medio(bor95, H)
            # sólo hasta t_ss(LF0) + ventana de chequeo; si a LF_medio aún no hay
            # estado estacionario (más espacio de vapor), se extiende ×1.5 hasta 3 veces
            T = t_ss + bv.VENTANA_SS + 6.0
            for intento in range(4):
                bv.T_SIM = T
                s = bv.simular(prod, V, PUERTO, LF=lfm)
                if np.isfinite(s["t_ss_h"]):
                    break
                T *= 1.5
            bog = s["BOG_ss_kg_h"]
            m_bog = bog * 24 * H
            precio = par.PRODUCTOS[prod]["precio"]
            pb = payback(prod, bog)
            filas.append({
                "producto": prod, "V_m3": V, "H_d": H, "t_ss_LF095_h": t_ss,
                "LF_medio": lfm, "LF_fin": lff, "alcanzo_ss": bool(np.isfinite(s["t_ss_h"])),
                "t_ss_LFmedio_h": s["t_ss_h"], "T_simulado_h": T, "extensiones": intento,
                "BOG_kg_h": bog, "BOR_pct_d": s["BOR_ss_pct_dia"],
                "m_liq_kg": s["m_liq0_kg"], "m_BOG_H_kg": m_bog,
                "frac_perdida_H_pct": m_bog / s["m_liq0_kg"] * 100,
                "costo_BOR_H_USD": m_bog * precio,
                "costo_BOR_H_USD_por_t": m_bog * precio / (s["m_liq0_kg"] / 1000),
                **pb,
            })
            print(f"{prod} V={V:>7.0f} H={H:>2d} d  LF_med={lfm:.4f}  BOG={bog:8.3f} kg/h  "
                  f"costo BOR={m_bog*precio/1e3:9.1f} kUSD  payback={pb['payback_simple_a']:.2f} a")
    with open(os.path.join(RES, "horizontes_payback.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    return filas


# ---------------------------------------------------------------------------
# Paso 5: validación del atajo contra transiente completo de 30 d
# ---------------------------------------------------------------------------
def validar(filas):
    casos = [("LH2", 1000), ("LH2", 40000), ("NH3", 1000), ("NH3", 54000)]
    out = []
    for prod, V in casos:
        p = par.PRODUCTOS[prod]
        c = Cryogen(p["fluido"])
        c.set_coolprops(par.P_OP)
        tk = SphericalTank.from_volume(V, p["espesor_aislacion"], LF=par.LF0)
        tk.set_HeatTransProps(par.U_de_volumen(prod, V), par.U_de_volumen(prod, V),
                              par.PUERTOS[PUERTO]["T_air"], eta_w=par.ETA_W)
        tk.cryogen = c
        tk.z_grid = np.linspace(0, 1, par.N_NODOS)
        tk.time_interval = 1800
        tk.evaporate(30 * 86400)
        d = tk.data
        for H in par.HORIZONTES_D:
            m_full = d["m_L"][0] + d["m_V"][0] - (np.interp(H * 86400, d["Time"], d["m_L"])
                                                  + np.interp(H * 86400, d["Time"], d["m_V"]))
            f = [x for x in filas if x["producto"] == prod and x["V_m3"] == V and x["H_d"] == H][0]
            out.append({"producto": prod, "V_m3": V, "H_d": H,
                        "m_BOG_transiente_kg": m_full, "m_BOG_atajo_kg": f["m_BOG_H_kg"],
                        "error_atajo_pct": (f["m_BOG_H_kg"] / m_full - 1) * 100,
                        "LF_fin_transiente": d["V_L"][np.argmin(abs(d["Time"] - H * 86400))] / tk.V,
                        "LF_fin_atajo": f["LF_fin"],
                        "balance_E": tk.balance_check()["energy_rel_error"]})
            print(f"validación {prod} {V:>6.0f} H={H:>2d}: transiente {m_full/1e3:8.2f} t, "
                  f"atajo {f['m_BOG_H_kg']/1e3:8.2f} t, error {out[-1]['error_atajo_pct']:+.2f} %")
    with open(os.path.join(RES, "validacion_atajo_LF.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    return out


# ---------------------------------------------------------------------------
# Sensibilidad del payback (40 000 m3 LH2 y 54 000 m3 NH3, H = 30 d)
# ---------------------------------------------------------------------------
def sensibilidad_payback(filas):
    res = []
    for prod, V in [("LH2", 40000), ("NH3", 54000)]:
        f = [x for x in filas if x["producto"] == prod and x["V_m3"] == V and x["H_d"] == 30][0]
        bog = f["BOG_kg_h"]
        r = par.RELICUEFACCION[prod]
        pr = par.PRODUCTOS[prod]["sens"]["precio"]
        base = payback(prod, bog)["payback_simple_a"]
        casos = [
            ("Precio producto", f"{pr[0]} / {pr[1]} USD/kg",
             payback(prod, bog, precio=pr[1]), payback(prod, bog, precio=pr[0])),
            ("CAPEX relicuefactor", "×0.5 / ×2",
             payback(prod, bog, f_BOG=0.5), payback(prod, bog, f_BOG=2.0)),
            ("Consumo específico", f"{r['SEC_rango'][0]} / {r['SEC_rango'][1]} kWh/kg",
             payback(prod, bog, SEC=r["SEC_rango"][0]), payback(prod, bog, SEC=r["SEC_rango"][1])),
            ("Precio electricidad", "0.06 / 0.15 USD/kWh",
             payback(prod, bog, p_elec=0.06), payback(prod, bog, p_elec=0.15)),
        ]
        for nombre, rango, lo, hi in casos:
            res.append({"producto": prod, "V_m3": V, "parametro": nombre, "rango": rango,
                        "payback_base_a": base, "payback_favorable_a": lo["payback_simple_a"],
                        "payback_desfavorable_a": hi["payback_simple_a"]})
    with open(os.path.join(RES, "sensibilidad_payback.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
        w.writeheader()
        w.writerows(res)
    for x in res:
        print(f"{x['producto']} {x['parametro']:22s} {x['rango']:24s} base {x['payback_base_a']:.2f} a  "
              f"[{x['payback_favorable_a']:.2f}, {x['payback_desfavorable_a']:.2f}]")
    return res


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def figuras(filas):
    prods = list(par.PRODUCTOS)
    # Fig. 7: costo del BOR por horizonte, USD por tonelada almacenada
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.6))
    for ax, prod in zip(axs, prods):
        for k, H in enumerate(par.HORIZONTES_D):
            sel = [x for x in filas if x["producto"] == prod and x["H_d"] == H]
            V = [x["V_m3"] for x in sel]
            ax.plot(V, [x["costo_BOR_H_USD_por_t"] for x in sel], "-o", ms=3.5,
                    color=COLORES[k], lw=1.8, label=f"{H} d")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Volumen / m³")
        ax.set_ylabel("Costo del BOR / USD por t almacenada")
        ax.set_title(f"{par.PRODUCTOS[prod]['etiqueta']} – costo del BOR por horizonte", loc="left")
        ax.legend(frameon=False, title="Horizonte", fontsize=8, title_fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig7_costo_BOR_horizonte.png"), dpi=200)
    plt.close(fig)

    # Fig. 8: payback del relicuefactor vs volumen (H = 30 d)
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    for prod in prods:
        sel = [x for x in filas if x["producto"] == prod and x["H_d"] == 30]
        V = [x["V_m3"] for x in sel]
        ax.plot(V, [x["payback_simple_a"] for x in sel], "-o", ms=3.5,
                color=COLOR_PRODUCTO[prod], lw=2, label=f"{par.PRODUCTOS[prod]['etiqueta']} simple")
        pd_ = [x["payback_desc_a"] if np.isfinite(x["payback_desc_a"]) else np.nan for x in sel]
        ax.plot(V, pd_, "--", color=COLOR_PRODUCTO[prod], lw=1.4,
                label=f"{par.PRODUCTOS[prod]['etiqueta']} descontado (8 %)")
    ax.text(1500, 45, "LH₂ descontado: no se recupera\n(ahorro anual < CAPEX × tasa) bajo 100 000 m³",
            fontsize=7, color=COLOR_PRODUCTO["LH2"])
    ax.axhline(par.FIN["vida"], color="#A0AEC0", ls=":", lw=1)
    ax.text(110, par.FIN["vida"] * 1.08, f"vida útil {par.FIN['vida']} años", fontsize=7, color="#4A5568")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Volumen del estanque / m³")
    ax.set_ylabel("Payback del relicuefactor / años")
    ax.set_title("Payback del relicuefactor (horizonte 30 d, Magallanes)", loc="left")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig8_payback_relicuefactor.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    filas = correr_horizontes()
    validar(filas)
    sensibilidad_payback(filas)
    figuras(filas)
