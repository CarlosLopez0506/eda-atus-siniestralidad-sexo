"""
Figuras de presentación — EDA ATUS INEGI 2022-2024
Paleta de marca aplicada; sin títulos embebidos; fondo transparente.

Genera 5 PNG en figures_presentacion/ sin modificar figuras del reporte.
Ejecutar desde la raíz del proyecto:
    python src/figuras_slide.py
"""

from __future__ import annotations

import pathlib

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paleta de marca
# ---------------------------------------------------------------------------
ACENTO  = "#E5683C"   # serie / dato clave a resaltar
MARINO  = "#14233F"   # serie comparada
GRIS    = "#7C828C"   # ejes, texto secundario
HAIRLINE = "#D5D1C7"  # grids, líneas tenues

# Hombre = ACENTO (dato que desmonta el estereotipo), Mujer = MARINO
C_HOMBRE = ACENTO
C_MUJER  = MARINO

# Colores para gravedad: Fatal=ACENTO (alerta), No fatal=MARINO, Sólo daños=GRIS
C_FATAL   = ACENTO
C_NO_FATAL = MARINO
C_SOLO_DA  = GRIS

# ---------------------------------------------------------------------------
# rcParams globales para slides (+20 % de fuente respecto al reporte)
# ---------------------------------------------------------------------------
BASE_FONT  = 13    # era 11
TITLE_FONT = 16    # era 13

matplotlib.rcParams.update({
    "font.family"          : "DejaVu Sans",
    "font.size"            : BASE_FONT,
    "axes.titlesize"       : TITLE_FONT,
    "axes.titleweight"     : "bold",
    "axes.labelsize"       : BASE_FONT,
    "xtick.labelsize"      : BASE_FONT,
    "ytick.labelsize"      : BASE_FONT,
    "legend.fontsize"      : BASE_FONT,
    "axes.spines.top"      : False,
    "axes.spines.right"    : False,
    "axes.edgecolor"       : GRIS,
    "axes.labelcolor"      : GRIS,
    "xtick.color"          : GRIS,
    "ytick.color"          : GRIS,
    "axes.grid"            : True,
    "grid.color"           : HAIRLINE,
    "grid.linewidth"       : 0.6,
    "grid.linestyle"       : "-",
    "axes.axisbelow"       : True,
    "figure.dpi"           : 100,
    "savefig.dpi"          : 300,
    "savefig.bbox"         : "tight",
    "savefig.transparent"  : True,
    "savefig.pad_inches"   : 0.05,
})

ROOT    = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_DIR  = ROOT / "figures_presentacion"
OUT_DIR.mkdir(exist_ok=True)

YEARS      = [2022, 2023, 2024]
BINS_EDAD  = [0, 17, 24, 39, 64, 200]
LABELS_EDAD = ["≤17", "18-24", "25-39", "40-64", "65+"]


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------

def cargar() -> pd.DataFrame:
    """Carga y preprocesa los datos para las 5 figuras de slide."""
    frames = []
    for yr in YEARS:
        path = DATA_DIR / f"atus_anual_{yr}.csv"
        df = pd.read_csv(path, sep=",", skipinitialspace=True,
                         index_col=False, encoding="utf-8-sig", low_memory=False)
        df["anio"] = yr
        frames.append(df)

    df = pd.concat(frames, ignore_index=True)
    df = df[df["SEXO"].isin(["Hombre", "Mujer"])].copy()
    df["es_fatal"] = (df["CLASACC"] == "Fatal").astype(int)
    df["hora_num"] = pd.to_numeric(df["ID_HORA"], errors="coerce")

    orden_dias = ["lunes", "martes", "miércoles", "jueves",
                  "viernes", "sábado", "domingo"]
    dia = df["DIASEMANA"].str.strip().str.lower()
    dia = dia.where(dia.isin(orden_dias), other=pd.NA)
    df["DIASEMANA"] = pd.Categorical(dia, categories=orden_dias, ordered=True)

    edad_val = df["ID_EDAD"].replace({0: np.nan, 99: np.nan})
    df["grupo_edad"] = pd.cut(edad_val, bins=BINS_EDAD,
                               labels=LABELS_EDAD, right=True)
    return df


# ---------------------------------------------------------------------------
# Auxiliar de guardado
# ---------------------------------------------------------------------------

def guardar(fig: plt.Figure, nombre: str) -> None:
    """Guarda PNG con fondo transparente en figures_presentacion/."""
    ruta = OUT_DIR / f"{nombre}.png"
    fig.savefig(ruta, dpi=300, bbox_inches="tight",
                transparent=True, facecolor="none")
    print(f"  [slide] {ruta}")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figura A — Proporción por sexo
# ---------------------------------------------------------------------------

def slide_a(df: pd.DataFrame) -> None:
    """A: barras de proporción total + líneas de tendencia anual."""
    conteo = df.groupby(["SEXO", "anio"]).size().reset_index(name="n")
    total_anio = df.groupby("anio").size().reset_index(name="total")
    conteo = conteo.merge(total_anio, on="anio")
    conteo["pct"] = conteo["n"] / conteo["total"] * 100

    agg = df["SEXO"].value_counts().reset_index()
    agg.columns = ["SEXO", "n"]
    agg["pct"] = agg["n"] / agg["n"].sum() * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5),
                                   facecolor="none",
                                   constrained_layout=True)

    # Panel izquierdo: barras totales
    sexos  = ["Hombre", "Mujer"]
    colores = [C_HOMBRE, C_MUJER]
    vals   = [agg.loc[agg["SEXO"] == s, "pct"].values[0] for s in sexos]
    bars   = ax1.bar(sexos, vals, color=colores, width=0.45, edgecolor="none")
    for bar, v in zip(bars, vals):
        ax1.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 1.0,
                 f"{v:.1f}%", ha="center", va="bottom",
                 fontsize=BASE_FONT + 1, fontweight="bold",
                 color=MARINO)
    ax1.set_ylim(0, 100)
    ax1.set_ylabel("% de accidentes")
    ax1.tick_params(axis="x", length=0)

    # Panel derecho: tendencia anual
    for sexo, color in zip(sexos, colores):
        sub = conteo[conteo["SEXO"] == sexo].sort_values("anio")
        ax2.plot(sub["anio"], sub["pct"], marker="o", color=color,
                 linewidth=2.5, markersize=9, label=sexo)
        for _, row in sub.iterrows():
            ax2.annotate(f'{row["pct"]:.1f}%',
                         (row["anio"], row["pct"]),
                         textcoords="offset points", xytext=(0, 9),
                         ha="center", fontsize=BASE_FONT - 1, color=color,
                         fontweight="bold")
    ax2.set_xticks(YEARS)
    ax2.set_ylabel("% de accidentes")
    ax2.legend()
    ax2.set_ylim(0, 100)

    guardar(fig, "A_proporcion_por_sexo_slide")


# ---------------------------------------------------------------------------
# Figura C — Gravedad por sexo
# ---------------------------------------------------------------------------

def slide_c(df: pd.DataFrame) -> None:
    """C: barras agrupadas de perfil de gravedad por sexo."""
    ct    = pd.crosstab(df["SEXO"], df["CLASACC"], normalize="index") * 100
    orden = ["Sólo daños", "No fatal", "Fatal"]
    ct    = ct.reindex(columns=[c for c in orden if c in ct.columns])

    colores_grav = {"Sólo daños": C_SOLO_DA, "No fatal": C_MUJER, "Fatal": C_FATAL}

    fig, ax = plt.subplots(figsize=(10, 5.5), facecolor="none",
                           constrained_layout=True)
    x     = np.arange(len(ct.index))
    width = 0.22

    for i, col in enumerate(ct.columns):
        offset = (i - 1) * width
        color  = colores_grav.get(col, GRIS)
        bars   = ax.bar(x + offset, ct[col], width, label=col,
                        color=color, edgecolor="none", alpha=0.92)
        for bar, v in zip(bars, ct[col]):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.4,
                    f"{v:.1f}%", ha="center", va="bottom",
                    fontsize=BASE_FONT - 1, color=MARINO)

    ax.set_xticks(x)
    ax.set_xticklabels(ct.index)
    ax.set_ylabel("% dentro de cada sexo")
    ax.set_ylim(0, 100)
    ax.tick_params(axis="x", length=0)
    ax.legend(title="Gravedad", title_fontsize=BASE_FONT - 1)

    guardar(fig, "C_gravedad_por_sexo_slide")


# ---------------------------------------------------------------------------
# Figura E — Heatmap hora × día
# ---------------------------------------------------------------------------

def slide_e(df: pd.DataFrame) -> None:
    """E: heatmap hora del día × día de la semana, escala HAIRLINE → ACENTO."""
    orden_dias = ["lunes", "martes", "miércoles", "jueves",
                  "viernes", "sábado", "domingo"]

    # Colormap secuencial de claro (HAIRLINE) a oscuro (ACENTO oscuro)
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "slide_heat",
        [HAIRLINE, ACENTO, "#7A2910"],   # claro → acento → acento oscuro
        N=256,
    )

    fig, axes = plt.subplots(1, 2, figsize=(18, 6), sharey=True,
                             facecolor="none", constrained_layout=True)

    vmax_global = 0
    tablas: dict = {}
    for sexo in ["Hombre", "Mujer"]:
        sub   = df[(df["SEXO"] == sexo) & df["hora_num"].notna()
                   & df["DIASEMANA"].notna()]
        tabla = pd.crosstab(sub["hora_num"], sub["DIASEMANA"])
        tabla = tabla.reindex(
            columns=[d for d in orden_dias if d in tabla.columns]
        )
        tabla_pct      = tabla.div(tabla.sum().sum()) * 100
        tablas[sexo]   = tabla_pct
        vmax_global    = max(vmax_global, tabla_pct.max().max())

    for ax, sexo in zip(axes, ["Hombre", "Mujer"]):
        tabla_pct = tablas[sexo]
        im = ax.imshow(tabla_pct.values, aspect="auto", cmap=cmap,
                       vmin=0, vmax=vmax_global, origin="lower")
        ax.set_xticks(range(len(tabla_pct.columns)))
        ax.set_xticklabels(tabla_pct.columns, rotation=35, ha="right",
                           color=GRIS)
        ax.set_yticks(range(0, 24, 2))
        ax.set_yticklabels(range(0, 24, 2), color=GRIS)
        if sexo == "Hombre":
            ax.set_ylabel("Hora del día")
        ax.set_xlabel("Día de la semana")
        ax.set_title(sexo, color=MARINO, fontsize=TITLE_FONT)
        cb = plt.colorbar(im, ax=ax)
        cb.set_label("% del total", color=GRIS)
        cb.ax.yaxis.set_tick_params(color=GRIS, labelcolor=GRIS)

    guardar(fig, "E_heatmap_hora_dia_sexo_slide")


# ---------------------------------------------------------------------------
# Figura G — Normalización por exposición
# ---------------------------------------------------------------------------

def slide_g(df: pd.DataFrame) -> None:
    """G: conteo crudo vs tasa ajustada por exposición (análisis de sensibilidad)."""
    LIC_H = 0.61
    LIC_M = 0.39

    conteo = df["SEXO"].value_counts().reset_index()
    conteo.columns = ["SEXO", "n"]
    total  = conteo["n"].sum()
    conteo["pct_acc"] = conteo["n"] / total * 100
    conteo["pct_lic"] = conteo["SEXO"].map(
        {"Hombre": LIC_H * 100, "Mujer": LIC_M * 100}
    )
    conteo["tasa"] = conteo["pct_acc"] / conteo["pct_lic"]
    conteo = conteo[conteo["SEXO"].isin(["Hombre", "Mujer"])].reset_index(drop=True)

    colores = [C_HOMBRE, C_MUJER]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5),
                                   facecolor="none", constrained_layout=True)

    # Panel izquierdo: conteo crudo
    bars = ax1.bar(conteo["SEXO"], conteo["pct_acc"],
                   color=colores, width=0.45, edgecolor="none")
    for bar, row in zip(bars, conteo.itertuples()):
        ax1.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.8,
                 f"{row.pct_acc:.1f}%", ha="center", va="bottom",
                 fontsize=BASE_FONT + 1, fontweight="bold", color=MARINO)
    ax1.set_ylim(0, 100)
    ax1.set_ylabel("% de accidentes")
    ax1.tick_params(axis="x", length=0)

    # Panel derecho: tasa ajustada
    bars2 = ax2.bar(conteo["SEXO"], conteo["tasa"],
                    color=colores, width=0.45, edgecolor="none")
    ax2.axhline(1.0, color=HAIRLINE, linestyle="--", linewidth=1.5,
                label="Proporcional a licencias")
    for bar, row in zip(bars2, conteo.itertuples()):
        ax2.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.015,
                 f"{row.tasa:.3f}", ha="center", va="bottom",
                 fontsize=BASE_FONT + 1, fontweight="bold", color=MARINO)
    ax2.set_ylabel("Tasa relativa\n(% accidentes / % licencias)")
    ax2.tick_params(axis="x", length=0)
    ax2.legend()

    guardar(fig, "G_normalizacion_exposicion_slide")


# ---------------------------------------------------------------------------
# Figura H — Edad como confusor
# ---------------------------------------------------------------------------

def slide_h(df: pd.DataFrame) -> None:
    """H: distribución y tasa de fatalidad por sexo y grupo de edad."""
    sub = df[df["grupo_edad"].notna()].copy()

    ct_abs   = pd.crosstab(sub["grupo_edad"], sub["SEXO"])
    ct_pct   = pd.crosstab(sub["grupo_edad"], sub["SEXO"],
                            normalize="columns") * 100
    fatal_grp = (sub.groupby(["grupo_edad", "SEXO"])["es_fatal"]
                    .agg(["sum", "count"]).reset_index())
    fatal_grp["tasa_fatal"] = fatal_grp["sum"] / fatal_grp["count"] * 100

    fig, axes = plt.subplots(1, 3, figsize=(18, 6),
                             facecolor="none", constrained_layout=True)

    x      = np.arange(len(LABELS_EDAD))
    width  = 0.35
    sexos  = ["Hombre", "Mujer"]
    colores = [C_HOMBRE, C_MUJER]

    # Panel izquierdo: % dentro de cada sexo
    ax = axes[0]
    for i, (sexo, color) in enumerate(zip(sexos, colores)):
        if sexo not in ct_pct.columns:
            continue
        vals = [ct_pct.loc[g, sexo] if g in ct_pct.index else 0
                for g in LABELS_EDAD]
        ax.bar(x + (i - 0.5) * width, vals, width, label=sexo,
               color=color, edgecolor="none", alpha=0.92)
    ax.set_xticks(x)
    ax.set_xticklabels(LABELS_EDAD)
    ax.set_ylabel("% dentro de cada sexo")
    ax.set_xlabel("Grupo de edad")
    ax.legend()

    # Panel central: conteos absolutos
    ax2 = axes[1]
    for i, (sexo, color) in enumerate(zip(sexos, colores)):
        if sexo not in ct_abs.columns:
            continue
        vals = [ct_abs.loc[g, sexo] if g in ct_abs.index else 0
                for g in LABELS_EDAD]
        ax2.bar(x + (i - 0.5) * width, vals, width, label=sexo,
                color=color, edgecolor="none", alpha=0.92)
    ax2.set_xticks(x)
    ax2.set_xticklabels(LABELS_EDAD)
    ax2.set_ylabel("Número de accidentes")
    ax2.set_xlabel("Grupo de edad")
    ax2.yaxis.set_major_formatter(
        plt.FuncFormatter(lambda v, _: f"{int(v):,}")
    )
    ax2.legend()

    # Panel derecho: tasa de fatalidad (líneas)
    ax3 = axes[2]
    for sexo, color in zip(sexos, colores):
        sub_s = fatal_grp[fatal_grp["SEXO"] == sexo].set_index("grupo_edad")
        vals  = [sub_s.loc[g, "tasa_fatal"] if g in sub_s.index else 0
                 for g in LABELS_EDAD]
        ax3.plot(LABELS_EDAD, vals, marker="o", color=color,
                 linewidth=2.5, markersize=8, label=sexo)
        peak_idx = int(np.argmax(vals))
        ax3.annotate(f"{vals[peak_idx]:.2f}%",
                     (LABELS_EDAD[peak_idx], vals[peak_idx]),
                     textcoords="offset points", xytext=(0, 8),
                     ha="center", fontsize=BASE_FONT - 1,
                     color=color, fontweight="bold")
    ax3.set_ylabel("% accidentes fatales")
    ax3.set_xlabel("Grupo de edad")
    ax3.legend()

    guardar(fig, "H_edad_como_confusor_slide")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    """Carga datos y genera las 5 figuras de presentación."""
    import os
    os.chdir(ROOT)

    print("Cargando datos...")
    df = cargar()
    print(f"  Registros H+M: {len(df):,}")

    print("\nGenerando figuras de presentación...")
    slide_a(df)
    slide_c(df)
    slide_e(df)
    slide_g(df)
    slide_h(df)

    print(f"\nListo — 5 PNG en {OUT_DIR}")


if __name__ == "__main__":
    main()
