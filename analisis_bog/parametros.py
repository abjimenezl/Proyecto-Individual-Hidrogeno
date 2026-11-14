"""
Parámetros del barrido de volumen y del modelo de costos.

Fuentes (ver README.md, sección "Datos de entrada"):
  [NASA21]  DOE/NASA (2021) New LH2 sphere, LC-39B. NER LC-39 = 0.0625 %/d (3 218 m3);
            LC-39B = 0.048 %/d (4 732 m3 útiles). energy.gov/sites/default/files/2021-10/new-lh2-sphere.pdf
  [KHI]     Kawasaki, Kobe LH2 terminal 2 500 m3, BOR <= 0.1 %/d.
  [CBI22]   CB&I, DOE LH2 workshop 2022: esferas 40 000 m3 ofrecidas, BOR estado del arte < 0.05 %/d.
  [PtX24]   PtX Hub (2024) Ammonia transport and storage: NH3 refrigerado (-33 °C) en
            estanques cilíndricos de fondo plano 4.5–50 kt; esferas sólo semi-refrigerado/presurizado.
  [CHE]     Cheresources: estanque NH3 5 000 t, BOR de diseño < 0.04 %/d.
  [IEA23]   IEA Global Hydrogen Review 2023, Assumptions Annex (BOR NH3 0.01 %/d, LH2 0.07 %/d,
            O&M 3 %/año, costo estanque NH3 115 MUSD / 36 700 t).
  [REST25]  Restelli et al., Energy (2025): C = 7.354e4 V^0.621 USD-2023 (×1.3 instalación).
  [CARD]    Cardiff/ORCA: estanque NH3 72 600 t, 19.5 MUSD (2022).
  [IRENA22] IRENA Innovation Outlook Ammonia (2022); [NASA22] NASA Cold Facts (LH2 5.2 USD/kg).
  [ISH20]   Ishimoto et al. IJHE (2020): tasa 7.5 %, vida 25 años, n = 0.67.
"""
import numpy as np

P_OP = 101325.0     # Pa, presión de operación (isobárica, venteo atmosférico)
LF0 = 0.95          # llenado inicial (llenado máximo de operación típico)
ETA_W = 0.7         # fracción de calor de pared de vapor que va a la interfaz (caso base del proyecto)
N_NODOS = 61        # nodos en el vapor (independencia de malla < 0.02 %)

PUERTOS = {
    "magallanes": {"nombre": "Magallanes", "T_air": 273.15 + 7.0},   # media anual Punta Arenas ~6.9 °C
    "quintero":   {"nombre": "Quintero",   "T_air": 273.15 + 13.0},  # media anual Quintero ~12.8 °C
}
PUERTO_BASE = "magallanes"

FIN = {"tasa": 0.08, "vida": 25, "f_om": 0.03}

# ---------------------------------------------------------------------------
# Aislación: cáscara esférica de espesor t y conductividad efectiva k_eff.
# Conducción radial:  Q = 4 pi k r_i r_o (T_air - T) / t
# => coeficiente global referido al área EXTERIOR:  U_o = k_eff r_i / (r_o t)
# Así, con espesor fijo, U_o crece levemente con el tamaño (r_i/r_o -> 1).
# ---------------------------------------------------------------------------
# k_eff de LH2 calibrado con NASA LC-39 (3 218 m3, 1.2 m perlita, NER 0.0625 %/d)
K_LH2_CALIBRADO = 0.002723    # W m-1 K-1 (resultado de calibracion.py)


def radios(V, t):
    r_i = (3 * V / (4 * np.pi)) ** (1 / 3)
    return r_i, r_i + t


def U_de_volumen(producto, V, factor=1.0):
    """Coeficiente global (área exterior) para una esfera de volumen V / W m-2 K-1."""
    p = PRODUCTOS[producto]
    r_i, r_o = radios(V, p["espesor_aislacion"])
    return factor * p["k_eff"] * r_i / (r_o * p["espesor_aislacion"])


_C_LH2_50k = 1.3 * 7.354e4 * 50000 ** 0.621   # USD-2023 a 50 000 m3 [REST25]

# NH3: k_eff tal que U_o = 0.25 W/m2K en un estanque de 5 000 t (≈7 330 m3) con 0.3 m [CHE]
_ri, _ro = radios(5000 / 0.682, 0.3)
_K_NH3 = 0.25 * _ro * 0.3 / _ri

PRODUCTOS = {
    "LH2": {
        "fluido": "hydrogen",
        "etiqueta": "LH₂",
        "k_eff": K_LH2_CALIBRADO,
        "espesor_aislacion": 1.2,            # m, perlita evacuada (LC-39 ~1.2 m)
        "volumenes": [100, 300, 1000, 2500, 3218, 4732, 10000, 20000, 40000,
                      50000, 100000, 200000],
        "V_ref": 40000,
        "capex": {"C0": _C_LH2_50k, "V0": 50000.0, "n": 0.621},
        "precio": 5.0,                       # USD/kg, LCOH + licuefacción [NASA22]
        "sens": {"U": (0.6, 1.6), "eta_w": (0.5, 0.95), "LF": (0.5, 0.95),
                 "precio": (3.0, 8.0), "C0": (0.8, 2.0), "tasa": (0.05, 0.15)},
    },
    "NH3": {
        "fluido": "ammonia",
        "etiqueta": "NH₃",
        "k_eff": _K_NH3,                     # W m-1 K-1 efectivo (PUR + puentes + radiación solar)
        "espesor_aislacion": 0.3,            # m
        "volumenes": [100, 300, 1000, 3000, 10000, 30000, 54000, 100000],
        "V_ref": 40000,
        "capex": {"C0": 40e6, "V0": 54000.0, "n": 0.6},   # base: media geométrica [CARD]–[IEA23]
        "precio": 0.70,                      # USD/kg [IRENA22]
        "sens": {"U": (0.6, 1.4), "eta_w": (0.5, 0.95), "LF": (0.5, 0.95),
                 "precio": (0.40, 1.40), "C0": (0.33, 2.9), "tasa": (0.05, 0.15)},
    },
}

# Volúmenes de referencia (líneas verticales en las figuras)
REFERENCIAS_VOLUMEN = [
    (2500, "Kobe 2 500 m³"),
    (4732, "NASA LC-39B"),
    (40000, "CB&I 40 000 m³"),
]

# Datos de BOR de estanques reales/diseños para contraste (LH2)
DATOS_BOR_LH2 = [
    # (V m3, BOR %/d, etiqueta)
    (3218, 0.0625, "NASA LC-39 (perlita)"),
    (4732, 0.048, "NASA LC-39B (microesferas)"),
    (2500, 0.10, "Kobe (≤)"),
    (40000, 0.04, "Modelo 40 000 m³ (arXiv 2412.11720)"),
]
DATOS_BOR_NH3 = [
    (5000 / 0.682, 0.04, "Diseño 5 000 t (≤)"),
    (48400 / 0.682, 0.02, "48 400 t (Cardiff)"),
]

# ---------------------------------------------------------------------------
# Horizontes de almacenamiento sin carga/descarga y relicuefacción del BOG
# ---------------------------------------------------------------------------
HORIZONTES_D = [7, 15, 30]

PRECIO_ELECTRICIDAD = 0.10      # USD/kWh; ~90 CLP/kWh industrial Chile, feb-2026 (Intratec)
CEPCI = {2016: 541.7, 2022: 816.0, 2023: 797.9}

# Relicuefactor, CAPEX = C0 * (X / X0)^n * (CEPCI_2023 / CEPCI_base) * f_BOG
#   LH2: X = capacidad (t/d de BOG). Curva DOE de licuefactores: 30 MUSD a 6 t/d y
#        490 MUSD a 200 t/d (USD-2016)  ->  n = ln(490/30)/ln(200/6) = 0.80.
#        Extrapolada bajo 6 t/d (las capacidades de BOG aquí son 0.02–1.8 t/d).
#        Consumo 8.22–10.80 kWh/kg para relicuefacción de BOG (Energies 14 (2021) 4566).
#   NH3: X = potencia de compresión (kW) = BOG * SEC. Cardiff/ORCA (2022): compresor
#        67 kW 0.4 MUSD + condensador 0.3 MUSD; SEC 51.1 kW / 9.28 t/d = 0.132 kWh/kg.
# ---------------------------------------------------------------------------
# Comparación de configuraciones a capacidad fija
# ---------------------------------------------------------------------------
V_TOTAL = 200000.0               # m3, capacidad total de referencia (estanque mayor de LH2)
# Mayor tamaño con precedente construido (referencia y umbral de prima "primero en su tipo")
#   LH2: NASA LC-39B, 4 732 m3 útiles (2022).
#   NH3: estanques refrigerados de hasta ~50 kt (≈ 73 300 m3) [PtX24]; se usa 54 000 m3,
#        el mayor volumen simulado dentro de ese rango.
V_PROBADO = {"LH2": 4732.0, "NH3": 73300.0}
V_REFERENCIA = {"LH2": 4732.0, "NH3": 54000.0}
F_OM_TANQUES = 0.03              # fracción del CAPEX de estanques por año (sólo en sensibilidad)

RELICUEFACCION = {
    "LH2": {"C0": 30e6, "X0": 6.0, "n": 0.80, "anio": 2016, "f_BOG": 1.0,
            "SEC": 9.0, "SEC_rango": (8.22, 10.80), "f_om": 0.04, "margen": 1.2},
    "NH3": {"C0": 0.7e6, "X0": 67.0, "n": 0.60, "anio": 2022, "f_BOG": 1.0,
            "SEC": 0.132, "SEC_rango": (0.132, 0.30), "f_om": 0.04, "margen": 1.2},
}
