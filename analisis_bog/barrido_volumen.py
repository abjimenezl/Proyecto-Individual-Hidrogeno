"""
Barrido de volumen de estanques esféricos isobáricos (LH2 y NH3 refrigerado)
hasta estado estacionario, SIN cargas ni descargas.

Para cada producto, puerto y volumen:
  * simula la evaporación isobárica desde LF0 (vapor inicial a T_sat),
  * registra el BOG a 6 h (referencia) y en estado estacionario,
    definido como el primer instante en que el BOG varía menos que TOL_SS
    (relativo) en las siguientes VENTANA_SS horas,
  * guarda resultados en resultados/barrido_volumen.csv

Uso:  python barrido_volumen.py
"""
import os
import sys
import time
import csv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "CryoEvap"))
from cryoevap.storage_tanks.spherical_tank import SphericalTank  # noqa: E402
from cryoevap.cryogens.cryogen import Cryogen                     # noqa: E402
import parametros as par                                          # noqa: E402

RES = os.path.join(HERE, "resultados")
os.makedirs(RES, exist_ok=True)

TOL_SS = 1e-3          # variación relativa máxima del BOG para declarar estado estacionario
VENTANA_SS = 6.0       # h, ventana sobre la que se evalúa la variación
T_SIM = 10 * 24.0      # h, horizonte máximo simulado


def tiempo_estacionario(t_h, bog):
    """Primer t a partir del cual TODA ventana de VENTANA_SS horas cambia el BOG
    menos que TOL_SS (relativo). Evita detectar mesetas transitorias tempranas."""
    n = len(t_h)
    cambio = np.full(n, np.inf)
    for i in range(n):
        j = np.searchsorted(t_h, t_h[i] + VENTANA_SS)
        if j < n:
            cambio[i] = abs(bog[j] - bog[i]) / bog[i]
    ok = cambio < TOL_SS
    validos = np.where(np.isfinite(cambio))[0]
    if len(validos) == 0 or not ok[validos[-1]]:
        return np.nan, bog[-1]
    # último índice que falla dentro del tramo evaluable
    fallas = np.where(~ok[validos])[0]
    i_ss = validos[fallas[-1] + 1] if len(fallas) else validos[0]
    return t_h[i_ss], bog[i_ss]


def simular(producto, V, puerto, U=None, eta_w=None, LF=None, esp=None):
    p = par.PRODUCTOS[producto]
    U = par.U_de_volumen(producto, V) if U is None else U
    eta_w = par.ETA_W if eta_w is None else eta_w
    LF = par.LF0 if LF is None else LF
    esp = p["espesor_aislacion"] if esp is None else esp

    c = Cryogen(p["fluido"])
    c.set_coolprops(par.P_OP)
    tk = SphericalTank.from_volume(V, esp, LF=LF)
    tk.set_HeatTransProps(U, U, par.PUERTOS[puerto]["T_air"], eta_w=eta_w)
    tk.cryogen = c
    tk.z_grid = np.linspace(0, 1, par.N_NODOS)
    tk.time_interval = 900
    t0 = time.time()
    tk.evaporate(T_SIM * 3600)
    cpu = time.time() - t0

    d = tk.data
    t_h = d["Time"] / 3600
    bog = d["BOG"]
    i6 = np.argmin(np.abs(t_h - 6.0))
    t_ss, bog_ss = tiempo_estacionario(t_h, bog)
    i_ss = np.argmin(np.abs(t_h - t_ss)) if np.isfinite(t_ss) else -1
    bal = tk.balance_check()
    m0 = d["m_L"][0]
    return {
        "producto": producto, "puerto": puerto, "V_m3": V,
        "d_i_m": tk.d_i, "d_o_m": tk.d_o, "U_W_m2K": U, "eta_w": eta_w, "LF0": LF,
        "T_air_K": tk.T_air, "T_sat_K": c.T_sat,
        "m_liq0_kg": m0,
        "Q_tot_W": d["Q_tot"][i_ss],
        "BOG_6h_kg_h": bog[i6] * 3600,
        "BOG_ss_kg_h": bog_ss * 3600,
        "t_ss_h": t_ss,
        "dif_6h_vs_ss_pct": (bog[i6] - bog_ss) / bog_ss * 100,
        "BOR_ss_pct_dia": bog_ss * 86400 / d["m_L"][i_ss] * 100,
        "T_BOG_ss_K": d["T_BOG"][i_ss],
        "Q_VL_ss_W": d["Q_VL"][i_ss],
        "err_masa": bal["mass_rel_error"],
        "err_energia": bal["energy_rel_error"],
        "cpu_s": cpu,
    }


def main():
    filas = []
    for producto, p in par.PRODUCTOS.items():
        for puerto in par.PUERTOS:
            for V in p["volumenes"]:
                r = simular(producto, V, puerto)
                filas.append(r)
                print(f"{producto:4s} {puerto:10s} V={V:>8.0f} m3  "
                      f"BOG_ss={r['BOG_ss_kg_h']:9.3f} kg/h  BOR={r['BOR_ss_pct_dia']:.4f} %/d  "
                      f"t_ss={r['t_ss_h']:6.1f} h  6h vs ss={r['dif_6h_vs_ss_pct']:+.2f} %  "
                      f"errE={r['err_energia']:.1e}")
    ruta = os.path.join(RES, "barrido_volumen.csv")
    with open(ruta, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    print("Guardado:", ruta)


if __name__ == "__main__":
    main()
