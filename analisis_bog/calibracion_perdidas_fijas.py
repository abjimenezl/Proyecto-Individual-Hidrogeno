"""
Calibración conjunta de la aislación (k_eff) y de las pérdidas fijas de calor (Q_extra)
con los dos estanques esféricos de LH2 de NASA (compromiso de la CR2).

Problema
  La calibración simple (calibracion.py) ajusta sólo k_eff con LC-39 y deja Q_extra = 0.
  Con esa k_eff el modelo subestima el BOR de LC-39B en 17 %. Aquí se buscan los dos
  parámetros (k_eff, Q_extra) que minimizan el mayor error relativo en ambos estanques:

      min_{k_eff > 0, Q_extra >= 0}  max_i | BOR_i(k_eff, Q_extra) / BOR_i,ref - 1 |

  Q_extra es un flujo de calor constante por estanque (soportes, cañerías, válvulas) que
  entra directamente al líquido (atributo Q_extra de SphericalTank).

Método
  En estado estacionario el BOR es casi lineal en k_eff (U_o es proporcional a k_eff) y en
  Q_extra. Para cada estanque se simulan 3 puntos (base, k_eff + 20 %, Q_extra = 200 W) y se
  arma un modelo lineal BOR_i = b_i + a_i (s - 1) + g_i Q_extra, con s = k_eff / k_eff,LC-39.
  El minimax se resuelve sobre ese modelo y el punto adoptado se verifica con simulación completa.

Resultado: las sensibilidades de ambos estanques a k_eff y a Q_extra son casi paralelas, así
  que los dos datos NO permiten separar aislación de pérdidas fijas (el ajuste exacto da
  k_eff < 0). Todo un valle de pares (k_eff, Q_extra) deja el error máximo en ~9 %. Se adopta
  Q_extra = 0 con k_eff reajustado (+9 %); ver resultados/calibracion_perdidas_fijas.json.

Datos (DOE/NASA 2021, ver parametros.py):
  LC-39  : 3 218 m3, perlita 1.2 m, NER 0.0625 %/d (medido)
  LC-39B : D_int 21.8 m, D_ext 25.3 m, 4 732 m3 útiles, NER 0.048 %/d (máximo de diseño)
  Ambos en Florida (T_air = 22 °C), eta_w = 0.7, misma k_eff para ambas aislaciones.

Salidas: resultados/calibracion_perdidas_fijas.json, figuras/fig16_calibracion_perdidas_fijas.png

Uso:  python calibracion_perdidas_fijas.py      (~1 min)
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
sys.path.insert(0, HERE)
from cryoevap.storage_tanks.spherical_tank import SphericalTank  # noqa: E402
from cryoevap.cryogens.cryogen import Cryogen                     # noqa: E402
import parametros as par                                          # noqa: E402
from estilo import aplicar_estilo, COLORES                        # noqa: E402

RES = os.path.join(HERE, "resultados")
FIG = os.path.join(HERE, "figuras")
os.makedirs(RES, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

T_FLORIDA = 273.15 + 22.0
HORAS_SS = 120.0          # h simuladas; el BOR de LH2 se estabiliza en 3–5 días
META_ERROR = 0.10         # meta comprometida en la CR2: error < 10 % en ambos estanques
DQ = 200.0                # W, perturbación de Q_extra para el modelo lineal
DS = 0.20                 # perturbación relativa de k_eff para el modelo lineal


def d_de_V(V):
    return 2 * (3 * V / (4 * np.pi)) ** (1 / 3)


# Estanques de calibración: geometría, llenado y NER de referencia
_d39 = d_de_V(3218.0)
_V39B_bruto = 4 / 3 * np.pi * (21.8 / 2) ** 3
ESTANQUES = {
    "LC-39": {"d_i": _d39, "d_o": _d39 + 2 * 1.2, "LF": par.LF0, "BOR_ref": 0.0625},
    "LC-39B": {"d_i": 21.8, "d_o": 25.3, "LF": 4732.0 / _V39B_bruto, "BOR_ref": 0.048},
}


def U_cascara(k_eff, d_i, d_o):
    """Coeficiente global (área exterior) de una cáscara esférica: U_o = k r_i / (r_o t)."""
    t = (d_o - d_i) / 2
    return k_eff * (d_i / 2) / ((d_o / 2) * t)


def bor_estacionario(est, k_eff, Q_extra):
    """BOR estacionario (%/d) de un estanque de calibración, LH2 a 1 atm."""
    e = ESTANQUES[est]
    h2 = Cryogen("hydrogen")
    h2.set_coolprops(par.P_OP)
    U = U_cascara(k_eff, e["d_i"], e["d_o"])
    tk = SphericalTank(e["d_i"], e["d_o"], LF=e["LF"])
    tk.set_HeatTransProps(U, U, T_FLORIDA, eta_w=par.ETA_W, Q_extra=Q_extra)
    tk.cryogen = h2
    tk.z_grid = np.linspace(0, 1, par.N_NODOS)
    tk.time_interval = 1800
    tk.evaporate(HORAS_SS * 3600)
    return tk.data["BOR_day"][-1] * 100


def modelo_lineal(k0):
    """Coeficientes b_i, a_i, g_i del modelo BOR_i = b_i + a_i (s - 1) + g_i Q."""
    coef = {}
    for est in ESTANQUES:
        b = bor_estacionario(est, k0, 0.0)
        a = (bor_estacionario(est, k0 * (1 + DS), 0.0) - b) / DS
        g = (bor_estacionario(est, k0, DQ) - b) / DQ
        coef[est] = {"b": b, "a": a, "g": g}
        print(f"  {est}: BOR base {b:.5f} %/d, dBOR/ds {a:.5f}, dBOR/dQ {g:.3e} %/d/W")
    return coef


def errores(coef, s, Q):
    """Errores relativos (modelo lineal) en cada estanque para s = k/k0 y Q_extra = Q."""
    return {est: (c["b"] + c["a"] * (s - 1) + c["g"] * Q) / ESTANQUES[est]["BOR_ref"] - 1
            for est, c in coef.items()}


def main():
    aplicar_estilo()
    k0 = par.K_LH2_CALIBRADO
    print("Modelo lineal alrededor de k_eff(LC-39) =", k0)
    coef = modelo_lineal(k0)
    ests = list(ESTANQUES)

    # (1) Ajuste exacto de las 2 ecuaciones con 2 incógnitas (puede dar valores no físicos)
    M = np.array([[coef[e]["a"], coef[e]["g"]] for e in ests])
    r = np.array([ESTANQUES[e]["BOR_ref"] - coef[e]["b"] + coef[e]["a"] for e in ests])
    s_ex, Q_ex = np.linalg.solve(M, r)
    print(f"Ajuste exacto: k_eff = {s_ex * k0:.5f} W/mK (s = {s_ex:.3f}), Q_extra = {Q_ex:.0f} W")

    # (2) Minimax con restricciones físicas k_eff > 0, Q_extra >= 0 (búsqueda en grilla fina).
    #     Si las dos filas de M son casi paralelas, el óptimo no es único: hay un "valle" de
    #     pares (k_eff, Q_extra) con el mismo error. Se reporta el valle y se adopta el punto
    #     con Q_extra = 0 (el más simple y el conservador respecto de la ventaja de escala:
    #     unas pérdidas fijas por estanque penalizarían aún más a los estanques pequeños).
    S = np.linspace(0.05, 1.6, 1551)
    Qs = np.linspace(0.0, 1000.0, 1001)
    SS, QQ = np.meshgrid(S, Qs)
    E = errores(coef, SS, QQ)
    emax = np.maximum(np.abs(E[ests[0]]), np.abs(E[ests[1]]))
    # Identificabilidad: si LC-39B responde a k_eff y a Q_extra en la misma proporción que
    # LC-39, ambos parámetros mueven los dos BOR igual y no se pueden separar.
    razon_k = coef[ests[1]]["a"] / coef[ests[0]]["a"]
    razon_Q = coef[ests[1]]["g"] / coef[ests[0]]["g"]
    print(f"Respuesta LC-39B / LC-39: a k_eff {razon_k:.3f}, a Q_extra {razon_Q:.3f} "
          "(iguales = no identificable)")
    valle = []
    for Qv in [0, 200, 400, 600, 800, 1000]:
        iq = int(np.argmin(np.abs(Qs - Qv)))
        js = int(np.argmin(emax[iq]))
        valle.append({"Q_extra_W": float(Qs[iq]), "k_eff_W_mK": float(S[js] * k0),
                      "error_max_rel_lineal": float(emax[iq, js])})
    for v in valle:
        print(f"  valle: Q_extra {v['Q_extra_W']:6.0f} W -> k_eff {v['k_eff_W_mK']:.5f} W/mK, "
              f"error máx. {v['error_max_rel_lineal']*100:.2f} %")
    s_opt, Q_opt = valle[0]["k_eff_W_mK"] / k0, 0.0

    # (3) Verificación con simulación completa: punto adoptado y un punto del valle
    k_opt = s_opt * k0
    verif = {e: bor_estacionario(e, k_opt, Q_opt) for e in ests}
    err_v = {e: verif[e] / ESTANQUES[e]["BOR_ref"] - 1 for e in ests}
    for e in ests:
        print(f"  adoptado {e}: BOR modelo {verif[e]:.5f} vs. ref. {ESTANQUES[e]['BOR_ref']} %/d "
              f"({err_v[e]*100:+.2f} %)")
    v4 = valle[2]
    err_v4 = {e: bor_estacionario(e, v4["k_eff_W_mK"], v4["Q_extra_W"])
              / ESTANQUES[e]["BOR_ref"] - 1 for e in ests}
    print(f"  valle Q = {v4['Q_extra_W']:.0f} W (simulado): " +
          ", ".join(f"{e} {x*100:+.2f} %" for e, x in err_v4.items()))
    cumple = all(abs(x) < META_ERROR for x in err_v.values())

    res = {
        "k_eff_LC39_W_mK": k0,
        "modelo_lineal": coef,
        "razon_sensibilidad_k_LC39B_LC39": razon_k,
        "razon_sensibilidad_Q_LC39B_LC39": razon_Q,
        "ajuste_exacto": {"k_eff_W_mK": s_ex * k0, "Q_extra_W": Q_ex,
                          "fisico": bool(s_ex > 0 and Q_ex >= 0)},
        "valle_minimax": valle,
        "valle_verificado_Q400": {"k_eff_W_mK": v4["k_eff_W_mK"], "Q_extra_W": v4["Q_extra_W"],
                                  "error_rel": err_v4},
        "adoptado": {"k_eff_W_mK": k_opt, "factor_sobre_LC39": s_opt, "Q_extra_W": Q_opt,
                     "BOR_modelo_pct_d": verif, "error_rel": err_v,
                     "error_max_rel": max(abs(x) for x in err_v.values()),
                     "cumple_meta_10pct": cumple},
        "base_LC39_solo": {"error_rel": {e: coef[e]["b"] / ESTANQUES[e]["BOR_ref"] - 1
                                         for e in ests}},
    }
    with open(os.path.join(RES, "calibracion_perdidas_fijas.json"), "w") as f:
        json.dump(res, f, indent=2)

    # Figura: mapa del error máximo en (k_eff, Q_extra)
    fig, ax = plt.subplots(figsize=(6.0, 4.0))
    cs = ax.contourf(SS * k0 * 1e3, QQ, emax * 100, levels=[0, 5, 10, 15, 20, 30, 40, 60],
                     cmap="Blues_r")
    ax.contour(SS * k0 * 1e3, QQ, emax * 100, levels=[10], colors="#1A202C", linewidths=1.4)
    fig.colorbar(cs, ax=ax, label="Mayor error relativo |BOR/BOR_ref − 1| / %")
    ax.plot(k0 * 1e3, 0, "s", color=COLORES[1], ms=7, label="Calibración sólo LC-39")
    ax.plot([v["k_eff_W_mK"] * 1e3 for v in valle], [v["Q_extra_W"] for v in valle], "--",
            color="#1A202C", lw=1, label="Valle de mínimo error (no identificable)")
    ax.plot(k_opt * 1e3, Q_opt, "o", color=COLORES[2], mec="white", ms=8,
            label=f"Adoptado (Q_extra = 0): error máx. {res['adoptado']['error_max_rel']*100:.1f} %")
    ax.set_xlabel("k_eff de la aislación / mW m⁻¹ K⁻¹")
    ax.set_ylabel("Q_extra por estanque / W")
    ax.set_title("Calibración conjunta con NASA LC-39 y LC-39B (línea: error 10 %)", loc="left")
    ax.legend(frameon=True, fontsize=8, loc="upper right")
    ax.grid(False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig16_calibracion_perdidas_fijas.png"), dpi=200)
    plt.close(fig)
    print(json.dumps(res["adoptado"], indent=2))


if __name__ == "__main__":
    main()
