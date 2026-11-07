"""Estilo común de las figuras del informe."""
import matplotlib.pyplot as plt

# Paleta categórica (azul, naranjo, verde azulado, gris)
COLORES = ["#2B6CB0", "#DD6B20", "#2C7A7B", "#718096", "#805AD5"]
COLOR_PRODUCTO = {"LH2": "#2B6CB0", "NH3": "#DD6B20"}


def aplicar_estilo():
    plt.rcParams.update({
        "font.size": 10,
        "axes.titlesize": 10.5,
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.8,
        "legend.fontsize": 9,
        "figure.dpi": 110,
    })
