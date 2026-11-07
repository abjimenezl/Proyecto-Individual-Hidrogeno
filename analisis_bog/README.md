# Costo del BOG vs. volumen de estanques esféricos isobáricos (LH₂ y NH₃)

Proyecto individual IIQ3843 (UC, 2026). Extensión de CryoEvap a geometría esférica y
barrido de volumen hasta estado estacionario, sin cargas ni descargas, para estimar el
costo nivelado de almacenamiento (CAPEX anualizado + producto perdido como BOG).

## Reproducir todas las figuras

Requisitos: Python ≥ 3.10, `numpy`, `scipy`, `matplotlib`, `CoolProp` (`pip install -r ../CryoEvap/requirements.txt`).

```bash
cd analisis_bog
python verificacion.py     # Fig. 1–3: solución analítica, Stochl & Knoll, malla   (~20 s)
python calibracion.py      # k_eff de LH2 con NASA LC-39; contraste LC-39B y 40 000 m³ (~15 s)
python barrido_volumen.py  # BOG estacionario vs. volumen, 2 productos × 2 puertos  (~3 min)
python costos.py           # Fig. 4–5: BOR y costo nivelado vs. volumen
python sensibilidad.py     # Fig. 6: tornados a 40 000 m³                             (~1 min)
```

Salidas: `figuras/*.png` y `resultados/*.csv|json`.

| Archivo | Contenido |
|---|---|
| `../CryoEvap/cryoevap/storage_tanks/spherical_tank.py` | Clase `SphericalTank` (modelo 1D esférico) |
| `parametros.py` | Todos los datos de entrada, con fuentes |
| `verificacion.py`, `calibracion.py` | Verificación, validación y calibración |
| `barrido_volumen.py`, `costos.py`, `sensibilidad.py` | Barrido, costo nivelado y sensibilidad |

## Modelo físico

Esfera de radio interno R, eje z desde el fondo, interfaz a altura h.

- **Líquido** saturado a P constante: `dV_L/dt = −(Q_L,in + Q_wi + Q_VL + Q_0)/(ρ_L Δh_LV)`, con `V_L(h) = π h² (R − h/3)`.
- **Vapor** 1D en z, sección `A(z) = π(2Rz − z²)`, forma conservativa por volúmenes de control:
  conducción `∂/∂z(k A ∂T/∂z)`, advección hacia arriba con flujo másico uniforme
  `ṁ = B_L (1 − ρ_V,sat/ρ_L)` (upwind) y calentamiento de pared `(1−η_w) U_o w (T_air − T)`,
  con `w = 2π R_o²/R` (área exterior por unidad de altura, constante en una esfera).
- **Grilla móvil** ζ = (z − h)/(2R − h): agrega `(1 − ζ) ḣ ∂T/∂z`.
- **Propiedades locales** con CoolProp (ρ, c_p, k en cada nodo).
- **BOG** = B_L − dm_V/dt, a la temperatura del nodo superior.
- **Aislación** como cáscara esférica de espesor t: `U_o = k_eff r_i / (r_o t)`.

Diferencias con Burton (2023): la forma conservativa evita las singularidades de `v_z` y de
`S_wall ∝ 1/r` en el polo superior (no se necesita el corte en 0.98 d_i), y el área de pared
por unidad de altura es `2πR` (superficie de revolución), no `2πr`.

## Verificación y validación

| Prueba | Resultado |
|---|---|
| Solución analítica `z_int(t)` (U_V → 0) | error máx. 2.7 × 10⁻⁴ |
| Stochl & Knoll, 4.89 m³, 3.5 W/m², LF₀ 0.95, η_w 0.95 | 4.47 vs. 4.7 SCMH (−4.9 %; std. 60 °F) |
| Malla (LH₂ 10 000 m³) | 61 nodos: < 0.02 % vs. 121 nodos |
| Balances de masa y energía (todas las corridas) | < 3 × 10⁻⁴ (criterio < 1 %) |
| Calibración NASA LC-39 (3 218 m³, 0.0625 %/d) | k_eff = 0.00272 W m⁻¹ K⁻¹ |
| Contraste LC-39B (4 732 m³, 0.048 %/d) | modelo 0.040 %/d (−17 %) |
| Contraste esfera 40 000 m³ (0.04 %/d, arXiv 2412.11720) | modelo 0.030 %/d (−25 %) |

El modelo tiende a subestimar el BOR en estanques grandes. No incluye fugas fijas de calor
(soportes, cañerías, válvulas), que no escalan con el área.

## Datos de entrada (caso base)

| Parámetro | LH₂ | NH₃ | Fuente |
|---|---|---|---|
| Fluido / T_sat a 1 atm | hydrogen / 20.4 K | ammonia / 239.8 K | CoolProp |
| Aislación | 1.2 m perlita evacuada, k_eff calibrado | 0.3 m, U_o = 0.25 W/m²K a 5 000 t | NASA LC-39; Cheresources |
| LF₀, η_w | 0.95, 0.7 | 0.95, 0.7 | caso base del proyecto |
| CAPEX | 1.3 × 7.354e4 V^0.621 USD-2023 | 40 MUSD a 54 000 m³, n = 0.6 | Restelli et al. 2025; Cardiff 2022 / IEA 2023 |
| Valor del producto | 5.0 USD/kg | 0.70 USD/kg | NASA Cold Facts 2022; IRENA 2022 |
| Tasa, vida, O&M | 8 %, 25 años, 3 %/año | ídem | Ishimoto 2020; IEA 2023 |
| T_air Magallanes / Quintero | 7 °C / 13 °C | ídem | normales climáticas (fuente secundaria) |

**Advertencias.**
- El NH₃ refrigerado a presión atmosférica se almacena en estanques cilíndricos de fondo plano
  (4,5–50 kt). Las esferas se usan solo para NH₃ semi-refrigerado o presurizado (PtX Hub 2024).
  La esfera de NH₃ es un supuesto de modelación.
- El CAPEX de NH₃ difiere ~10× entre fuentes (19,5 MUSD por 72 600 t vs. 115 MUSD por 36 700 t).
  El caso base es la media geométrica y se cubre en la sensibilidad (×0,33 a ×2,9).
- Restelli aplica además factores 1,6 (instalación) y 1,2 (localización) al CAPEX total. El
  caso alto ×2 de la sensibilidad lo cubre.

## Resultados (Magallanes, estado estacionario)

| V (m³) | BOR LH₂ (%/d) | Costo LH₂ (USD kg⁻¹ año⁻¹) | BOR NH₃ (%/d) | Costo NH₃ (USD kg⁻¹ año⁻¹) |
|---|---|---|---|---|
| 1 000 | 0.092 | 14.5 | 0.048 | 0.82 |
| 10 000 | 0.039 | 6.07 | 0.022 | 0.33 |
| 40 000 | 0.024 | 3.60 | — | — |
| 100 000 | 0.017 | 2.55 | 0.010 | 0.14 |

- El BOR escala como V^−0,37 (LH₂) y V^−0,35 (NH₃), cerca del −1/3 geométrico.
- El costo nivelado baja como ~V^−0,38 y **no tiene un mínimo interior**: CAPEX/kg (∝ V^(n−1)) y
  BOG/kg (∝ BOR) caen con exponentes casi iguales. Con estos supuestos, el estanque más grande
  que se pueda construir es el más barato. El límite práctico lo ponen la escala probada
  (LH₂: 4 732 m³ operando, 40 000 m³ ofrecido, 50 000 m³ en construcción) y la demanda.
- El BOG es ~12 % del costo en LH₂ y 14–19 % en NH₃, casi independiente del volumen.
- El valor a 6 h sobreestima el BOG estacionario hasta 7,6 % en LH₂ ≥ 10 000 m³: el vapor
  tarda 3–7 días en estabilizarse. En NH₃ el valor a 6 h difiere < 1 % hasta 10 000 m³.
- Quintero vs. Magallanes: +2,3 % BOG en LH₂ y +15 % en NH₃ (mayor ΔT relativo).
- Sensibilidad a 40 000 m³: dominan CAPEX y tasa de descuento. U, precio del producto y η_w
  mueven el costo menos de 8 % (LH₂) o 18 % (NH₃).
