# analisis_bog — instrucciones de ejecución

Scripts que generan todos los resultados y figuras del proyecto. El modelo esférico está en
`../CryoEvap/cryoevap/storage_tanks/spherical_tank.py` (clase `SphericalTank`); el resto de
CryoEvap no se modificó.

## Entorno

Probado con Python 3.13 en un entorno virtual limpio (también funciona con Python ≥ 3.10).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r ../CryoEvap/requirements.txt   # numpy, scipy, matplotlib, CoolProp
```

## Reproducir todo

```bash
cd analisis_bog
python run_all.py                  # todos los pasos en orden (~15 min)
python run_all.py umbral_sobrecosto esfera_vs_cilindro   # sólo algunos pasos
```

Los scripts escriben las figuras en `figuras/` y las tablas en `resultados/`. Cada script
también se puede ejecutar solo (`python <script>.py`), respetando el orden de la tabla.

## Pasos, entradas y salidas

| # | Script | Lee | Genera |
|---|---|---|---|
| 1 | `verificacion.py` | — | `fig1_verificacion_analitica`, `fig2_validacion_stochl_knoll`, `fig3_independencia_malla`; `verificacion.json` (errores de balance de masa y energía) |
| 2 | `calibracion.py` | — | `calibracion.json` (k_eff de LH₂ con NASA LC-39) |
| 3 | `calibracion_perdidas_fijas.py` | — | `fig16_calibracion_perdidas_fijas`; `calibracion_perdidas_fijas.json` |
| 4 | `barrido_volumen.py` | — | `barrido_volumen.csv` |
| 5 | `costos.py` | 4 | `fig4_BOR_vs_volumen`, `fig5_costo_nivelado_vs_volumen`; `costos_volumen.csv`, `resumen_costos.json` |
| 6 | `sensibilidad.py` | 4 | `fig6_tornado_LH2`, `fig6_tornado_NH3`; `sensibilidad.csv` |
| 7 | `horizontes_payback.py` | 4 | `fig7_costo_BOR_horizonte`, `fig8_payback_relicuefactor`; `horizontes_payback.csv`, `validacion_atajo_LF.json`, `sensibilidad_payback.csv` |
| 8 | `recomendacion_escala.py` | 7 | `fig9_duracion_minima_vs_escala`; `recomendacion_*.csv` |
| 9 | `configuraciones_200k.py` | 4 | `fig10`–`fig15` (200 000 m³); `configuraciones_200k*.csv`, `optimo_por_horizonte_200k.csv`, `inversion_justificable_200k.csv` |
| 10 | `umbral_sobrecosto.py` | 3, 9 | `fig17_umbral_sobrecosto_200k`; `umbral_sobrecosto.csv`, `umbral_sobrecosto_200k.csv` |
| 11 | `esfera_vs_cilindro.py` | — | `fig18_esfera_vs_cilindro`; `esfera_vs_cilindro.csv` (caso base vs. caso nuevo) |
| 12 | `figuras_cr2.py` | 9 | `cr2_*.png` (versiones para diapositivas) |

Módulos de apoyo: `parametros.py` (todos los datos de entrada, con sus fuentes en el
docstring) y `estilo.py` (formato común de las figuras).

## Cachés

`configuraciones_200k.py` guarda en `configuraciones_200k_bog.csv` las corridas a llenado
reducido, y `esfera_vs_cilindro.py` guarda cada caso en `esfera_vs_cilindro.csv`. Si se cambia
un parámetro físico en `parametros.py`, borrar esos archivos (o usar
`python esfera_vs_cilindro.py --forzar`) antes de volver a ejecutar.

## Verificación rápida

`python run_all.py verificacion` (~30 s) debe reproducir `resultados/verificacion.json`:
error de la solución analítica ≈ 2.7·10⁻⁴ y errores de balance de masa y energía < 3·10⁻⁵
(criterio del curso: < 1 %).
