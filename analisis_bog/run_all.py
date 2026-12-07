"""
Reproduce todos los resultados y figuras del proyecto, en el orden de dependencia.

Uso:
  python run_all.py                       # todo (~15 min la primera vez)
  python run_all.py verificacion umbral_sobrecosto   # sólo los pasos nombrados

Cada paso es un script independiente de esta carpeta; sus entradas y salidas están
descritas en su docstring y en README.md.
"""
import os
import sys
import time
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))

# (script, qué produce, tiempo aproximado). El orden respeta las dependencias.
PASOS = [
    ("verificacion", "Fig. 1–3: solución analítica, Stochl & Knoll, malla, balances", "30 s"),
    ("calibracion", "k_eff de LH2 con NASA LC-39; contraste LC-39B y 40 000 m³", "15 s"),
    ("calibracion_perdidas_fijas", "Fig. 16: calibración conjunta k_eff + Q_extra (LC-39 y LC-39B)", "25 s"),
    ("barrido_volumen", "BOG estacionario vs. volumen (2 productos × 2 puertos)", "3 min"),
    ("costos", "Fig. 4–5: BOR y costo nivelado vs. volumen", "5 s"),
    ("sensibilidad", "Fig. 6: tornados de sensibilidad", "1 min"),
    ("horizontes_payback", "Fig. 7–8: costo del BOR por horizonte y payback del relicuefactor", "3 min"),
    ("recomendacion_escala", "Fig. 9: duración mínima del proyecto vs. escala", "5 s"),
    ("configuraciones_200k", "Fig. 10–15: configuraciones a 200 000 m³ (BOG, CAPEX, OPEX, VAN)", "1 min"),
    ("umbral_sobrecosto", "Fig. 17: sobrecosto máximo tolerable por horizonte y exponente n", "5 s"),
    ("esfera_vs_cilindro", "Fig. 18: caso base (cilindro) vs. caso nuevo (esfera)", "2 min"),
    ("figuras_cr2", "Figuras de la charla CR2", "30 s"),
]


def main():
    pedidos = sys.argv[1:]
    nombres = [p[0] for p in PASOS]
    for n in pedidos:
        if n not in nombres:
            sys.exit(f"Paso desconocido: {n}. Opciones: {', '.join(nombres)}")
    t_total = time.time()
    for script, desc, aprox in PASOS:
        if pedidos and script not in pedidos:
            continue
        print(f"\n=== {script}.py — {desc} (~{aprox}) ===", flush=True)
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.join(HERE, f"{script}.py")], cwd=HERE)
        if r.returncode != 0:
            sys.exit(f"Falló {script}.py (código {r.returncode}); se detiene la ejecución.")
        print(f"--- {script}.py terminado en {time.time() - t0:.0f} s", flush=True)
    print(f"\nListo en {(time.time() - t_total) / 60:.1f} min. "
          "Figuras en figuras/, tablas en resultados/.")


if __name__ == "__main__":
    main()
