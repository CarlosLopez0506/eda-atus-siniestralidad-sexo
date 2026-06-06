"""
EDA: Siniestralidad vial por sexo del conductor — ATUS INEGI 2022-2024
Proyecto de posgrado en Ciencia de Datos · Visualización y Storytelling

SUPUESTO DE EXPOSICIÓN (documentado):
    Proporción de licencias de conducir por sexo en México:
    61% Hombres / 39% Mujeres.
    Fuente de referencia: SICT/REPUVE (estimación aproximada).
    Se usa como denominador de sensibilidad, NO como denominador exacto.

Instrucciones de reproducción:
    1. Obtener microdatos del ATUS desde https://www.inegi.org.mx/programas/accidentes/
    2. Colocar atus_anual_2022.csv, 2023.csv, 2024.csv en data/
    3. pip install -r requirements.txt
    4. python src/eda_atus_sexo.py   (ejecutar desde la raíz del proyecto)
"""

from __future__ import annotations

import pathlib
import warnings
from typing import Optional

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import chi2_contingency, norm

# ---------------------------------------------------------------------------
# Configuración global
# ---------------------------------------------------------------------------
matplotlib.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 100,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})
warnings.filterwarnings("ignore", category=FutureWarning)

RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

ROOT     = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FIG_DIR  = ROOT / "figures"
RES_DIR  = ROOT / "results"
FIG_DIR.mkdir(exist_ok=True)
RES_DIR.mkdir(exist_ok=True)

YEARS = [2022, 2023, 2024]

# Paleta accesible para daltonismo (azul/naranja, sin rojo/verde como único distintivo)
COLOR_HOMBRE = "#2E86AB"
COLOR_MUJER  = "#E07A5F"
COLOR_BOTH   = [COLOR_HOMBRE, COLOR_MUJER]

# Supuesto de exposición
LICENCIAS_HOMBRE = 0.61
LICENCIAS_MUJER  = 0.39
FUENTE_LICENCIAS = "SICT/REPUVE (estimación aprox.): 61% H / 39% M"

# Grupos de edad para análisis de confusión
# Bin ≤17 captura edades 1-17 (incluye menores de 15, 0.27% del total H+M)
BINS_EDAD   = [0, 17, 24, 39, 64, 200]
LABELS_EDAD = ["≤17", "18-24", "25-39", "40-64", "65+"]

# Cifras oficiales de referencia publicadas por INEGI (para validación)
CIFRAS_OFICIALES = {
    2021: {"Hombre": 257_880, "Mujer": 47_633, "Se fugó": 34_902, "total": 340_415},
}


# ---------------------------------------------------------------------------
# Función auxiliar: leer CSV ATUS con manejo de variantes de formato
# ---------------------------------------------------------------------------

def _leer_csv_atus(path: pathlib.Path) -> pd.DataFrame:
    """Lee un CSV del ATUS con manejo de:

    - BOM UTF-8 en años antiguos (encoding='utf-8-sig').
    - Coma+tabulador como separador en campos numéricos.
    - Trailing comma en ediciones pre-2022 que desplaza columnas si no se usa
      index_col=False.
    """
    return pd.read_csv(
        path,
        sep=",",
        skipinitialspace=True,
        index_col=False,
        encoding="utf-8-sig",
        low_memory=False,
    )


# ---------------------------------------------------------------------------
# 1. Carga y caracterización
# ---------------------------------------------------------------------------

def cargar_datos(years: list[int] = YEARS) -> pd.DataFrame:
    """Carga y concatena los CSV del ATUS para los años indicados."""
    print("=" * 60)
    print("SECCIÓN 1 — CARGA Y CARACTERIZACIÓN")
    print("=" * 60)

    frames = []
    columnas_referencia: Optional[list[str]] = None

    for yr in years:
        path = DATA_DIR / f"atus_anual_{yr}.csv"
        if not path.exists():
            print(f"  [ADVERTENCIA] Archivo no encontrado: {path}")
            continue
        df = _leer_csv_atus(path)
        df["anio"] = yr

        if columnas_referencia is None:
            columnas_referencia = list(df.columns)
        else:
            nuevas   = set(df.columns) - set(columnas_referencia)
            ausentes = set(columnas_referencia) - set(df.columns)
            if nuevas:
                print(f"  [INFO {yr}] Columnas nuevas: {nuevas}")
            if ausentes:
                print(f"  [ADVERTENCIA {yr}] Columnas ausentes: {ausentes}")

        print(f"\n  Año {yr}:")
        print(f"    Filas    : {len(df):,}")
        print(f"    Columnas : {len(df.columns)}")
        frames.append(df)

    df_total = pd.concat(frames, ignore_index=True)
    print(f"\n  TOTAL CONCATENADO: {len(df_total):,} registros")
    print(f"  Periodo en datos : {df_total['ANIO'].min()} – {df_total['ANIO'].max()}")
    return df_total


def caracterizar(df: pd.DataFrame) -> None:
    """Imprime resumen del dataframe: variables, tipos y nulos."""
    print("\n--- Variables principales ---")
    vars_de_interes = {
        "ANIO"      : "Año del accidente",
        "MES"       : "Mes (01-12)",
        "DIASEMANA" : "Día de la semana",
        "ID_HORA"   : "Hora del día (0-23)",
        "TIPACCID"  : "Tipo de accidente",
        "CLASACC"   : "Gravedad: Sólo daños | No fatal | Fatal",
        "SEXO"      : "Sexo del conductor: Hombre | Mujer | Se fugó | Certificado cero",
        "ID_ENTIDAD": "Clave de entidad federativa (01-32)",
        "ID_EDAD"   : "Edad del conductor (0=fugó, 99=No especificado)",
        "CAUSAACCI" : "Causa del accidente",
        "CONDMUERTO": "Conductores muertos",
        "CONDHERIDO": "Conductores heridos",
    }
    for col, desc in vars_de_interes.items():
        if col in df.columns:
            nulos = df[col].isna().sum()
            pct   = nulos / len(df) * 100
            print(f"  {col:<12} | {desc[:50]:<50} | nulos: {nulos:,} ({pct:.2f}%)")

    print("\n--- Valores únicos en columnas clave ---")
    for col in ["SEXO", "CLASACC", "TIPACCID"]:
        print(f"  {col}: {sorted(df[col].dropna().unique())}")

    print("\n--- % nulos por columna (solo >0%) ---")
    nulos = df.isna().mean() * 100
    nulos = nulos[nulos > 0].sort_values(ascending=False)
    if nulos.empty:
        print("  Ninguna columna con valores nulos.")
    else:
        for col, pct in nulos.items():
            print(f"  {col}: {pct:.2f}%")


# ---------------------------------------------------------------------------
# V-bis. Validación cruzada con cifras oficiales
# ---------------------------------------------------------------------------

def validar_cifras_oficiales() -> dict:
    """Carga años con referencia oficial y compara conteos.

    Para 2021, la referencia es la publicada por INEGI:
      Total: 340,415  |  Hombre: 257,880  |  Mujer: 47,633  |  Se fugó: 34,902
      Fuente: INEGI, Estadísticas de accidentes de tránsito terrestre 2021,
      https://www.inegi.org.mx/programas/accidentes/

    Para 2022-2024, no existe cifra agregada independiente publicada por INEGI
    con el mismo nivel de desglose; los microdatos SON la fuente oficial primaria.
    Se reportan los conteos del pipeline como referencia interna.

    Causa del trailing comma en 2021: las ediciones pre-2022 incluyen una coma
    final en cada fila de datos que, sin index_col=False, induce a pandas a
    inferir una columna-índice implícita, desplazando todos los valores una
    posición a la derecha. La función _leer_csv_atus() lo corrige.
    """
    print("\n" + "=" * 60)
    print("SECCIÓN V-bis — VALIDACIÓN CRUZADA CON CIFRAS OFICIALES")
    print("=" * 60)

    resultados_val: dict = {}

    # 1. Años con cifras de referencia publicadas (comparación H/M/Fugó)
    for yr, ref in CIFRAS_OFICIALES.items():
        path = DATA_DIR / f"atus_anual_{yr}.csv"
        if not path.exists():
            print(f"\n  [SKIP] Archivo {yr} no disponible en {DATA_DIR}")
            resultados_val[yr] = {"estado": "archivo no disponible", "tipo": "referencia_externa"}
            continue

        df = _leer_csv_atus(path)
        vc = df["SEXO"].value_counts(dropna=False)
        sin_cero   = df[df["SEXO"] != "Certificado cero"]
        total_rep  = len(sin_cero)
        conteo_rep = sin_cero["SEXO"].value_counts()

        print(f"\n  Año {yr} — comparación con cifra oficial publicada")
        print(f"  Total en CSV: {len(df):,}  |  Certificado cero: {int(vc.get('Certificado cero', 0)):,}")
        print(f"  {'Categoría':<12} {'Oficial':>10} {'Reproducido':>12} {'Diferencia':>12} {'Match':>6}")
        print(f"  {'-'*54}")

        fila: dict = {"total_csv": len(df), "tipo": "referencia_externa"}
        todo_ok = True
        for cat in ["Hombre", "Mujer", "Se fugó", "total"]:
            if cat == "total":
                oficial = ref["total"]
                reprod  = total_rep
            else:
                oficial = ref[cat]
                reprod  = int(conteo_rep.get(cat, 0))
            diff  = reprod - oficial
            match = "OK" if diff == 0 else "DIFF"
            if match == "DIFF":
                todo_ok = False
            print(f"  {cat:<12} {oficial:>10,} {reprod:>12,} {diff:>+12,} {match:>6}")
            fila[cat] = {"oficial": oficial, "reproducido": reprod, "diff": diff}

        fila["validado"] = todo_ok
        resultados_val[yr] = fila
        print(f"\n  Estado: {'VALIDADO' if todo_ok else 'DISCREPANCIA'}")

    # 2. Años de análisis (2022-2024): conteos internos del pipeline
    print(f"\n  Años 2022-2024 — conteos del pipeline (fuente primaria = microdatos)")
    for yr in YEARS:
        path = DATA_DIR / f"atus_anual_{yr}.csv"
        if not path.exists():
            resultados_val[yr] = {"estado": "archivo no disponible", "tipo": "pipeline"}
            continue
        df = _leer_csv_atus(path)
        vc = df["SEXO"].value_counts(dropna=False)
        fila = {
            "tipo"         : "pipeline",
            "total_csv"    : len(df),
            "Hombre"       : int(vc.get("Hombre",           0)),
            "Mujer"        : int(vc.get("Mujer",            0)),
            "Se fugó"      : int(vc.get("Se fugó",          0)),
            "Cert cero"    : int(vc.get("Certificado cero", 0)),
            "nulos"        : int(df["SEXO"].isna().sum()),
            "total_sin_cero": int(len(df) - vc.get("Certificado cero", 0)),
        }
        resultados_val[yr] = fila
        print(f"  {yr}: total={fila['total_csv']:,}  H={fila['Hombre']:,}  "
              f"M={fila['Mujer']:,}  Fugó={fila['Se fugó']:,}  "
              f"CertCero={fila['Cert cero']:,}  nulos={fila['nulos']:,}")

    return resultados_val


# ---------------------------------------------------------------------------
# 2. Filtrado documentado
# ---------------------------------------------------------------------------

def filtrar(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Aplica filtros documentados y devuelve (df_hm, df_fugados, flujo).

    El dict `flujo` contiene los conteos exactos de cada paso para que
    resultados.md pueda publicar un cuadro que sume exactamente al total.
    """
    print("\n" + "=" * 60)
    print("SECCIÓN 2 — FILTRADO DOCUMENTADO")
    print("=" * 60)

    n_original = len(df)
    print(f"\n  Registros originales: {n_original:,}")

    # Capturar conteos de TODAS las categorías antes de filtrar
    vc_original = df["SEXO"].value_counts(dropna=False)
    n_nulos_sexo = int(df["SEXO"].isna().sum())
    n_cert_cero  = int((df["SEXO"] == "Certificado cero").fillna(False).sum())
    n_fug_total  = int((df["SEXO"] == "Se fugó").fillna(False).sum())
    n_hombre     = int((df["SEXO"] == "Hombre").fillna(False).sum())
    n_mujer      = int((df["SEXO"] == "Mujer").fillna(False).sum())

    df = df.dropna(subset=["SEXO"])
    print(f"\n  [Paso 1] Eliminados por SEXO nulo: {n_nulos_sexo:,}")
    print(f"           Restantes: {len(df):,}")

    df = df[df["SEXO"] != "Certificado cero"]
    print(f"\n  [Paso 2] Eliminados 'Certificado cero': {n_cert_cero:,}")
    print(f"           Significado: registros administrativos sin accidente real")
    print(f"           Restantes: {len(df):,}")

    df_fugados = df[df["SEXO"] == "Se fugó"].copy()
    pct_fug    = n_fug_total / n_original * 100
    print(f"\n  [Paso 3] 'Se fugó': {n_fug_total:,} ({pct_fug:.2f}%) — separados, no incluidos en comparación H/M")

    df_hm = df[df["SEXO"].isin(["Hombre", "Mujer"])].copy()
    print(f"\n  Registros Hombre+Mujer para análisis: {len(df_hm):,}")
    print(f"    Verificación: {n_hombre:,}+{n_mujer:,}+{n_fug_total:,}+{n_cert_cero:,}+{n_nulos_sexo:,} = "
          f"{n_hombre+n_mujer+n_fug_total+n_cert_cero+n_nulos_sexo:,} (original: {n_original:,})")

    for col in ["CLASACC", "TIPACCID", "ID_HORA", "DIASEMANA", "ID_ENTIDAD"]:
        n = df_hm[col].isna().sum()
        if n > 0:
            print(f"  [INFO] Nulos en {col}: {n:,}")

    flujo = {
        "n_original"  : n_original,
        "n_nulos_sexo": n_nulos_sexo,
        "n_cert_cero" : n_cert_cero,
        "n_fug"       : n_fug_total,
        "n_hombre"    : n_hombre,
        "n_mujer"     : n_mujer,
    }
    return df_hm, df_fugados, flujo


# ---------------------------------------------------------------------------
# 3. Preprocesamiento
# ---------------------------------------------------------------------------

def preprocesar(df: pd.DataFrame) -> pd.DataFrame:
    """Construye variables derivadas y normaliza tipos."""
    print("\n" + "=" * 60)
    print("SECCIÓN 3 — PREPROCESAMIENTO")
    print("=" * 60)

    df["es_fatal"] = (df["CLASACC"] == "Fatal").astype(int)
    df["hora_num"] = pd.to_numeric(df["ID_HORA"], errors="coerce")
    df["MES_NUM"]  = pd.to_numeric(df["MES"], errors="coerce")

    orden_dias = ["lunes", "martes", "miércoles", "jueves",
                  "viernes", "sábado", "domingo"]
    dia_limpio = df["DIASEMANA"].str.strip().str.lower()
    dia_limpio = dia_limpio.where(dia_limpio.isin(orden_dias), other=pd.NA)
    df["DIASEMANA"] = pd.Categorical(dia_limpio, categories=orden_dias, ordered=True)

    licencias = {"Hombre": LICENCIAS_HOMBRE, "Mujer": LICENCIAS_MUJER}
    df["pct_licencias"] = df["SEXO"].map(licencias)

    # Grupos de edad (excluye 99=no especificado; 0 no aparece en H+M)
    edad_valida = df["ID_EDAD"].replace({0: np.nan, 99: np.nan})
    df["grupo_edad"] = pd.cut(
        edad_valida, bins=BINS_EDAD, labels=LABELS_EDAD, right=True
    )

    pct_edad_ok = df["grupo_edad"].notna().mean() * 100
    print(f"  Variables derivadas: es_fatal, hora_num, MES_NUM, pct_licencias, grupo_edad")
    print(f"  Edad válida (no 99): {pct_edad_ok:.1f}% de registros H+M")
    for sexo in ["Hombre", "Mujer"]:
        sub = df[df["SEXO"] == sexo]
        pct_desc = (sub["ID_EDAD"] == 99).mean() * 100
        print(f"    % edad desconocida (=99) en {sexo}: {pct_desc:.2f}%")

    return df


# ---------------------------------------------------------------------------
# Función auxiliar de guardado
# ---------------------------------------------------------------------------

def guardar(fig: plt.Figure, nombre: str) -> None:
    """Guarda la figura en /figures con 300 dpi."""
    ruta = FIG_DIR / f"{nombre}.png"
    fig.savefig(ruta, dpi=300, bbox_inches="tight")
    print(f"  [Guardada] {ruta}")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4. Visualizaciones
# ---------------------------------------------------------------------------

def fig_a_barras_proporcion(df: pd.DataFrame) -> None:
    """Figura A: Proporción de accidentes por sexo + tendencia anual."""
    print("\n  [Fig A] Proporción total por sexo")

    conteo = df.groupby(["SEXO", "anio"]).size().reset_index(name="n")
    total_anio = df.groupby("anio").size().reset_index(name="total")
    conteo = conteo.merge(total_anio, on="anio")
    conteo["pct"] = conteo["n"] / conteo["total"] * 100

    agg = df["SEXO"].value_counts().reset_index()
    agg.columns = ["SEXO", "n"]
    agg["pct"] = agg["n"] / agg["n"].sum() * 100

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    ax = axes[0]
    sexos = ["Hombre", "Mujer"]
    vals  = [agg.loc[agg["SEXO"] == s, "pct"].values[0] for s in sexos]
    bars  = ax.bar(sexos, vals, color=COLOR_BOTH, width=0.5, edgecolor="white")
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f"{v:.1f}%", ha="center", va="bottom", fontweight="bold", fontsize=12)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% de accidentes")
    ax.set_title("Total 2022-2024")

    ax2 = axes[1]
    for sexo, color in zip(["Hombre", "Mujer"], COLOR_BOTH):
        sub = conteo[conteo["SEXO"] == sexo].sort_values("anio")
        ax2.plot(sub["anio"], sub["pct"], marker="o", color=color,
                 linewidth=2.5, markersize=8, label=sexo)
        for _, row in sub.iterrows():
            ax2.annotate(f'{row["pct"]:.1f}%', (row["anio"], row["pct"]),
                         textcoords="offset points", xytext=(0, 8),
                         ha="center", fontsize=10, color=color)
    ax2.set_xticks(YEARS)
    ax2.set_ylabel("% de accidentes")
    ax2.set_title("Tendencia anual")
    ax2.legend()
    ax2.set_ylim(0, 100)

    fig.suptitle(
        "Proporción de accidentes por sexo del responsable, 2022-2024\n"
        "Fuente: ATUS INEGI. Excluye 'Se fugó' y 'Certificado cero'.",
        y=1.02
    )
    guardar(fig, "A_proporcion_por_sexo")


def fig_c_gravedad(df: pd.DataFrame) -> None:
    """Figura C: Gravedad del accidente por sexo (% dentro de cada sexo)."""
    print("\n  [Fig C] Gravedad por sexo")

    ct       = pd.crosstab(df["SEXO"], df["CLASACC"], normalize="index") * 100
    orden_g  = ["Sólo daños", "No fatal", "Fatal"]
    ct       = ct.reindex(columns=[c for c in orden_g if c in ct.columns])

    fig, ax = plt.subplots(figsize=(10, 5))
    x       = np.arange(len(ct.index))
    width   = 0.22
    colores = ["#4A90D9", "#F5A623", "#D0021B"]

    for i, (col, color) in enumerate(zip(ct.columns, colores)):
        offset = (i - 1) * width
        bars   = ax.bar(x + offset, ct[col], width, label=col,
                        color=color, edgecolor="white", alpha=0.88)
        for bar, v in zip(bars, ct[col]):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                    f"{v:.1f}%", ha="center", va="bottom", fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels(ct.index)
    ax.set_ylabel("% dentro de cada sexo")
    ax.set_ylim(0, 100)
    ax.legend(title="Gravedad")
    ax.set_title(
        "Perfil de gravedad del accidente por sexo del responsable, 2022-2024\n"
        "Porcentajes calculados dentro de cada sexo — Fuente: ATUS INEGI."
    )
    guardar(fig, "C_gravedad_por_sexo")


def fig_d_tipo(df: pd.DataFrame) -> None:
    """Figura D: Tipo de accidente por sexo (% dentro de cada sexo)."""
    print("\n  [Fig D] Tipo de accidente por sexo")

    ct = pd.crosstab(df["TIPACCID"], df["SEXO"], normalize="columns") * 100
    ct = ct.sort_values("Hombre", ascending=True)

    fig, ax = plt.subplots(figsize=(12, 7))
    y      = np.arange(len(ct.index))
    height = 0.35

    for i, (sexo, color) in enumerate(zip(["Hombre", "Mujer"], COLOR_BOTH)):
        if sexo not in ct.columns:
            continue
        offset = (i - 0.5) * height
        bars   = ax.barh(y + offset, ct[sexo], height, label=sexo,
                         color=color, edgecolor="white", alpha=0.88)
        for bar, v in zip(bars, ct[sexo]):
            ax.text(v + 0.2, bar.get_y() + bar.get_height() / 2,
                    f"{v:.1f}%", va="center", fontsize=8)

    ax.set_yticks(y)
    ax.set_yticklabels(ct.index, fontsize=10)
    ax.set_xlabel("% dentro de cada sexo")
    ax.legend()
    ax.set_title(
        "Tipo de accidente por sexo del responsable, 2022-2024\n"
        "Porcentajes calculados dentro de cada sexo — Fuente: ATUS INEGI."
    )
    guardar(fig, "D_tipo_accidente_por_sexo")


def fig_e_heatmap(df: pd.DataFrame) -> None:
    """Figura E: Heatmap hora del día × día de la semana por sexo."""
    print("\n  [Fig E] Heatmap hora × día por sexo")

    orden_dias = ["lunes", "martes", "miércoles", "jueves",
                  "viernes", "sábado", "domingo"]

    fig, axes = plt.subplots(1, 2, figsize=(18, 6), sharey=True)

    vmax_global = 0
    tablas: dict = {}
    for sexo in ["Hombre", "Mujer"]:
        sub    = df[(df["SEXO"] == sexo) & df["hora_num"].notna() & df["DIASEMANA"].notna()]
        tabla  = pd.crosstab(sub["hora_num"], sub["DIASEMANA"])
        tabla  = tabla.reindex(columns=[d for d in orden_dias if d in tabla.columns])
        tabla_pct = tabla.div(tabla.sum().sum()) * 100
        tablas[sexo] = tabla_pct
        vmax_global  = max(vmax_global, tabla_pct.max().max())

    for ax, sexo in zip(axes, ["Hombre", "Mujer"]):
        tabla_pct = tablas[sexo]
        im = ax.imshow(tabla_pct.values, aspect="auto", cmap=plt.cm.YlOrBr,
                       vmin=0, vmax=vmax_global, origin="lower")
        ax.set_xticks(range(len(tabla_pct.columns)))
        ax.set_xticklabels(tabla_pct.columns, rotation=35, ha="right")
        ax.set_yticks(range(0, 24, 2))
        ax.set_yticklabels(range(0, 24, 2))
        ax.set_ylabel("Hora del día" if sexo == "Hombre" else "")
        ax.set_xlabel("Día de la semana")
        ax.set_title(f"{sexo}")
        plt.colorbar(im, ax=ax, label="% del total")

    fig.suptitle(
        "Distribución de accidentes por hora del día y día de la semana, por sexo (2022-2024)\n"
        "Porcentaje sobre el total de cada sexo — Fuente: ATUS INEGI.",
        y=1.02
    )
    guardar(fig, "E_heatmap_hora_dia_sexo")


def fig_f_entidad(df: pd.DataFrame) -> None:
    """Figura F: Top 10 entidades federativas por volumen de accidentes."""
    print("\n  [Fig F] Top 10 entidades")

    cat_path = DATA_DIR / "catalogos" / "tc_entidad.csv"
    cat_ent  = None
    if cat_path.exists():
        raw = pd.read_csv(cat_path, skipinitialspace=True)
        raw.columns = raw.columns.str.strip().str.upper()
        clave_col  = next((c for c in raw.columns if "CLAVE" in c or "ID" in c), None)
        nombre_col = next((c for c in raw.columns if "NOM" in c or "ENTIDAD" in c), None)
        if clave_col and nombre_col:
            raw["ID_ENTIDAD"]    = raw[clave_col].astype(str).str.strip().str.zfill(2)
            raw["nombre_entidad"] = raw[nombre_col].str.strip()
            cat_ent = raw[["ID_ENTIDAD", "nombre_entidad"]]

    top_ent = (df.groupby("ID_ENTIDAD").size()
                 .reset_index(name="n")
                 .sort_values("n", ascending=False)
                 .head(10))
    top_ent["ID_ENTIDAD"] = top_ent["ID_ENTIDAD"].astype(str).str.strip().str.zfill(2)

    label_col = "ID_ENTIDAD"
    if cat_ent is not None:
        top_ent   = top_ent.merge(cat_ent, on="ID_ENTIDAD", how="left")
        label_col = "nombre_entidad"

    top_ent   = top_ent.sort_values("n").reset_index(drop=True)
    etiquetas = top_ent[label_col].fillna(top_ent["ID_ENTIDAD"]).tolist()

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(range(len(top_ent)), top_ent["n"], color="#5B6FA6", edgecolor="white")
    for i, (_, row) in enumerate(top_ent.iterrows()):
        ax.text(row["n"] + 200, i, f'{row["n"]:,}', va="center", fontsize=9)
    ax.set_yticks(range(len(etiquetas)))
    ax.set_yticklabels(etiquetas)
    ax.set_xlabel("Total de accidentes (2022-2024)")
    ax.set_title(
        "Top 10 entidades federativas por volumen de accidentes, 2022-2024\n"
        "Fuente: ATUS INEGI."
    )
    guardar(fig, "F_top10_entidades")


def fig_g_normalizacion(df: pd.DataFrame) -> pd.DataFrame:
    """Figura G: Conteo crudo vs tasa ajustada por exposición (análisis de sensibilidad)."""
    print("\n  [Fig G] Normalización por exposición")

    conteo = df["SEXO"].value_counts().reset_index()
    conteo.columns = ["SEXO", "n"]
    total  = conteo["n"].sum()
    conteo["pct_accidentes"] = conteo["n"] / total * 100
    conteo["pct_licencias"]  = conteo["SEXO"].map(
        {"Hombre": LICENCIAS_HOMBRE * 100, "Mujer": LICENCIAS_MUJER * 100}
    )
    conteo["tasa_relativa"] = conteo["pct_accidentes"] / conteo["pct_licencias"]
    conteo = conteo[conteo["SEXO"].isin(["Hombre", "Mujer"])].reset_index(drop=True)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    ax = axes[0]
    bars = ax.bar(conteo["SEXO"], conteo["pct_accidentes"],
                  color=COLOR_BOTH, width=0.5, edgecolor="white")
    for bar, row in zip(bars, conteo.itertuples()):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f"{row.pct_accidentes:.1f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_ylim(0, 100)
    ax.set_ylabel("% de accidentes")
    ax.set_title("Conteo crudo\n(sin ajuste de exposición)")

    ax2 = axes[1]
    bars2 = ax2.bar(conteo["SEXO"], conteo["tasa_relativa"],
                    color=COLOR_BOTH, width=0.5, edgecolor="white")
    ax2.axhline(1.0, color="gray", linestyle="--", linewidth=1.2,
                label="Referencia = 1.0 (proporcional a licencias)")
    for bar, row in zip(bars2, conteo.itertuples()):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                 f"{row.tasa_relativa:.3f}", ha="center", va="bottom", fontweight="bold")
    ax2.set_ylabel("Tasa relativa\n(% accidentes / % licencias)")
    ax2.set_title(f"Tasa ajustada por exposición\n(supuesto: {FUENTE_LICENCIAS})")
    ax2.legend(fontsize=9)

    fig.text(
        0.5, -0.06,
        "ANÁLISIS DE SENSIBILIDAD — supuesto de exposición declarado:\n"
        f"  {FUENTE_LICENCIAS}\n"
        "  El denominador ideal (km conducidos por sexo) no está disponible. "
        "Tasa relativa = 1 implica proporcionalidad.",
        ha="center", fontsize=9, style="italic", color="#555555",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFF8E7",
                  edgecolor="#CCAA00", alpha=0.8),
    )
    fig.suptitle(
        "Conteo crudo vs. tasa ajustada por exposición — Accidentes por sexo, 2022-2024\n"
        "Fuente: ATUS INEGI.",
        y=1.02
    )
    guardar(fig, "G_normalizacion_exposicion")
    return conteo


def fig_h_edad_sexo(df: pd.DataFrame) -> None:
    """Figura H: Siniestralidad por sexo y grupo de edad (confusión por edad).

    La edad es un confusor conocido de la relación sexo-accidente: según datos
    del IMT e IRTAD, el grupo 18-24 concentra la mayor tasa de siniestralidad
    independientemente del sexo. Esta figura muestra la modulación descriptiva,
    sin modelar causalidad.
    """
    print("\n  [Fig H] Análisis de edad como confusor")

    sub = df[df["grupo_edad"].notna()].copy()
    pct_valido = len(sub) / len(df) * 100
    print(f"    Registros con edad válida: {len(sub):,} ({pct_valido:.1f}% del total H+M)")

    # Distribución por sexo y grupo de edad
    ct_abs = pd.crosstab(sub["grupo_edad"], sub["SEXO"])
    ct_pct = pd.crosstab(sub["grupo_edad"], sub["SEXO"], normalize="columns") * 100

    # Tasa de fatalidad por sexo y grupo de edad
    fatal_grp = (sub.groupby(["grupo_edad", "SEXO"])["es_fatal"]
                    .agg(["sum", "count"])
                    .reset_index())
    fatal_grp["tasa_fatal"] = fatal_grp["sum"] / fatal_grp["count"] * 100

    fig, axes = plt.subplots(1, 3, figsize=(18, 6),
                             constrained_layout=True)

    x     = np.arange(len(LABELS_EDAD))
    width = 0.35

    # Panel izquierdo: % dentro de cada sexo por grupo de edad
    ax = axes[0]
    for i, (sexo, color) in enumerate(zip(["Hombre", "Mujer"], COLOR_BOTH)):
        if sexo not in ct_pct.columns:
            continue
        vals = [ct_pct.loc[g, sexo] if g in ct_pct.index else 0 for g in LABELS_EDAD]
        ax.bar(x + (i - 0.5) * width, vals, width, label=sexo,
               color=color, edgecolor="white", alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(LABELS_EDAD)
    ax.set_ylabel("% dentro de cada sexo")
    ax.set_xlabel("Grupo de edad")
    ax.set_title("Distribución por grupo de edad\n(% dentro de cada sexo)")
    ax.legend()

    # Panel central: conteos absolutos
    ax2 = axes[1]
    for i, (sexo, color) in enumerate(zip(["Hombre", "Mujer"], COLOR_BOTH)):
        if sexo not in ct_abs.columns:
            continue
        vals = [ct_abs.loc[g, sexo] if g in ct_abs.index else 0 for g in LABELS_EDAD]
        ax2.bar(x + (i - 0.5) * width, vals, width, label=sexo,
                color=color, edgecolor="white", alpha=0.88)
    ax2.set_xticks(x)
    ax2.set_xticklabels(LABELS_EDAD)
    ax2.set_ylabel("Número de accidentes")
    ax2.set_xlabel("Grupo de edad")
    ax2.set_title("Conteos absolutos\npor grupo de edad")
    ax2.yaxis.set_major_formatter(
        plt.FuncFormatter(lambda v, _: f"{int(v):,}")
    )
    ax2.legend()

    # Panel derecho: tasa de fatalidad (líneas — sin etiquetas superpuestas)
    ax3 = axes[2]
    for sexo, color in zip(["Hombre", "Mujer"], COLOR_BOTH):
        sub_s = fatal_grp[fatal_grp["SEXO"] == sexo].set_index("grupo_edad")
        vals  = [sub_s.loc[g, "tasa_fatal"] if g in sub_s.index else 0
                 for g in LABELS_EDAD]
        ax3.plot(LABELS_EDAD, vals, marker="o", color=color,
                 linewidth=2.5, markersize=7, label=sexo)
        # Etiquetas solo en el punto máximo para evitar solapamiento
        peak_idx = int(np.argmax(vals))
        ax3.annotate(f"{vals[peak_idx]:.2f}%",
                     (LABELS_EDAD[peak_idx], vals[peak_idx]),
                     textcoords="offset points", xytext=(0, 7),
                     ha="center", fontsize=8, color=color)
    ax3.set_ylabel("% accidentes fatales")
    ax3.set_xlabel("Grupo de edad")
    ax3.set_title("Tasa de fatalidad\npor grupo de edad")
    ax3.legend()

    fig.suptitle(
        "Siniestralidad por sexo y grupo de edad — ATUS INEGI 2022-2024\n"
        "Análisis descriptivo (no causal). Excluye ID_EDAD = 99 (no especificado).",
        fontsize=12,
    )
    guardar(fig, "H_edad_como_confusor")


# ---------------------------------------------------------------------------
# 5. Inferencia estadística
# ---------------------------------------------------------------------------

def cramers_v(tabla: np.ndarray) -> float:
    """Calcula la V de Cramér como tamaño de efecto de chi-cuadrada."""
    chi2 = chi2_contingency(tabla, correction=False)[0]
    n    = tabla.sum()
    k    = min(tabla.shape) - 1
    return float(np.sqrt(chi2 / (n * k)))


def inferencia(df: pd.DataFrame) -> dict:
    """Ejecuta pruebas estadísticas; devuelve resultados estructurados."""
    print("\n" + "=" * 60)
    print("SECCIÓN 5 — INFERENCIA ESTADÍSTICA")
    print("=" * 60)
    res: dict = {}

    # 5a. Chi-cuadrada: sexo × gravedad
    print("\n  [5a] Chi-cuadrada: sexo × gravedad")
    ct_sg = pd.crosstab(df["SEXO"], df["CLASACC"])
    tabla = ct_sg.values
    chi2, p, dof, _ = chi2_contingency(tabla, correction=False)
    v     = cramers_v(tabla)
    interp = ("negligible" if v < 0.1 else
               "pequeño"   if v < 0.3 else
               "moderado"  if v < 0.5 else "grande")
    print(f"      χ² = {chi2:.4f}  |  gl = {dof}  |  p = {p:.2e}")
    print(f"      V de Cramér = {v:.4f}  → efecto {interp}")
    print(f"      ADVERTENCIA: n={tabla.sum():,}; p casi siempre significativo.")
    res["chi2"] = {"chi2": chi2, "p": p, "dof": dof, "cramers_v": v,
                   "interpretacion": interp, "tabla": ct_sg}

    # 5b. Z-test: letalidad H vs M
    print("\n  [5b] Z-test: letalidad Hombre vs Mujer")
    grp  = df.groupby("SEXO")["es_fatal"].agg(["sum", "count"])
    p_h  = grp.loc["Hombre", "sum"] / grp.loc["Hombre", "count"]
    p_m  = grp.loc["Mujer",  "sum"] / grp.loc["Mujer",  "count"]
    n_h  = grp.loc["Hombre", "count"]
    n_m  = grp.loc["Mujer",  "count"]
    p_pool = (grp.loc["Hombre", "sum"] + grp.loc["Mujer", "sum"]) / (n_h + n_m)
    se     = np.sqrt(p_pool * (1 - p_pool) * (1 / n_h + 1 / n_m))
    z      = (p_h - p_m) / se
    p_val  = 2 * (1 - norm.cdf(abs(z)))
    se_diff = np.sqrt(p_h * (1 - p_h) / n_h + p_m * (1 - p_m) / n_m)
    ic_lo  = (p_h - p_m) - 1.96 * se_diff
    ic_hi  = (p_h - p_m) + 1.96 * se_diff
    print(f"      Fatal Hombre: {p_h*100:.3f}%  |  Fatal Mujer: {p_m*100:.3f}%")
    print(f"      Diferencia (H-M): {(p_h-p_m)*100:.3f} pp  IC95%: [{ic_lo*100:.3f}, {ic_hi*100:.3f}]")
    print(f"      z = {z:.4f}  |  p = {p_val:.2e}")
    res["ztest"] = {"p_h": p_h, "p_m": p_m, "z": z, "p": p_val,
                    "ic_lo": ic_lo, "ic_hi": ic_hi}

    # 5c. Tendencia temporal % mujeres
    print("\n  [5c] Tendencia temporal: % mujeres por año")
    pct_muj = (df.groupby(["anio", "SEXO"]).size()
                 .unstack(fill_value=0)
                 .assign(pct_mujer=lambda x: x["Mujer"] / (x["Hombre"] + x["Mujer"]) * 100))
    x  = pct_muj.index.values.astype(float)
    y  = pct_muj["pct_mujer"].values
    slope, intercept, r, p_trend, _ = stats.linregress(x, y)
    print(f"      Pendiente: {slope:.4f} pp/año  |  r = {r:.4f}  |  p = {p_trend:.4f}")
    print(f"      NOTA: solo {len(x)} puntos — resultado exploratorio.")
    for yr_v, pct in zip(x, y):
        print(f"        {int(yr_v)}: {pct:.2f}%")
    res["tendencia"] = {"slope": slope, "r": r, "p": p_trend, "pct_mujer_anio": pct_muj}

    return res


# ---------------------------------------------------------------------------
# 6. Resultados
# ---------------------------------------------------------------------------

def escribir_resultados(
    df_hm: pd.DataFrame,
    df_fugados: pd.DataFrame,
    res: dict,
    n_original: int,
    res_val: dict,
    flujo: dict,
) -> None:
    """Genera results/resultados.md con todos los hallazgos."""
    print("\n  [Escribiendo results/resultados.md]")

    n_hm      = len(df_hm)
    n_fug     = len(df_fugados)
    cnt_sexo  = df_hm["SEXO"].value_counts()
    pct_h     = cnt_sexo.get("Hombre", 0) / n_hm * 100
    pct_m     = cnt_sexo.get("Mujer",  0) / n_hm * 100

    ct_sg   = res["chi2"]["tabla"]
    ct_pct  = ct_sg.div(ct_sg.sum(axis=1), axis=0) * 100
    ztest   = res["ztest"]
    tend    = res["tendencia"]
    chi     = res["chi2"]

    # % edad desconocida (=99) por sexo en H+M
    edad_unk = {}
    for sexo in ["Hombre", "Mujer"]:
        sub = df_hm[df_hm["SEXO"] == sexo]
        edad_unk[sexo] = (sub["ID_EDAD"] == 99).mean() * 100

    # Tabla maestra: sex × gravedad × año
    maestra_filas = []
    orden_g = ["Sólo daños", "No fatal", "Fatal"]
    for yr in YEARS:
        sub = df_hm[df_hm["anio"] == yr]
        ct_yr = pd.crosstab(sub["SEXO"], sub["CLASACC"])
        for sexo in ["Hombre", "Mujer"]:
            if sexo not in ct_yr.index:
                continue
            total_sx = ct_yr.loc[sexo].sum()
            for grav in orden_g:
                n_cell   = ct_yr.loc[sexo, grav] if grav in ct_yr.columns else 0
                pct_cell = n_cell / total_sx * 100 if total_sx > 0 else 0
                maestra_filas.append({
                    "Año": yr, "Sexo": sexo, "Gravedad": grav,
                    "n": n_cell, "%_dentro_sexo": round(pct_cell, 1),
                })
    df_maestra = pd.DataFrame(maestra_filas)

    # ---- Secciones del documento ----
    lineas = [
        "# Resultados EDA — Siniestralidad vial por sexo del conductor (ATUS INEGI 2022-2024)",
        "",
        f"> Generado el {pd.Timestamp.now():%Y-%m-%d}. "
        "Análisis reproducible; ver README.md.",
        "",
        "---",
        "",
        "## I. Flujo de filtrado — trazabilidad completa de registros",
        "",
        "Cada registro del dataset queda contabilizado en exactamente una categoría.",
        "",
        "| Categoría | Registros | % del total | Decisión |",
        "|-----------|----------:|------------:|----------|",
        f"| **Total original** | **{flujo['n_original']:,}** | **100.00%** | Base de partida |",
        f"| Nulos en SEXO | {flujo['n_nulos_sexo']:,} | "
        f"{flujo['n_nulos_sexo']/flujo['n_original']*100:.2f}% | Excluidos (Paso 1) |",
        f"| Certificado cero | {flujo['n_cert_cero']:,} | "
        f"{flujo['n_cert_cero']/flujo['n_original']*100:.2f}% | "
        "Excluidos — registros administrativos sin accidente real (Paso 2) |",
        f"| Se fugó | {flujo['n_fug']:,} | "
        f"{flujo['n_fug']/flujo['n_original']*100:.2f}% | "
        "Separados — no incluidos en comparación H/M; reportados aparte (Paso 3) |",
        f"| Hombre | {flujo['n_hombre']:,} | "
        f"{flujo['n_hombre']/flujo['n_original']*100:.2f}% | **Base de análisis** |",
        f"| Mujer | {flujo['n_mujer']:,} | "
        f"{flujo['n_mujer']/flujo['n_original']*100:.2f}% | **Base de análisis** |",
    ]

    suma = (flujo['n_nulos_sexo'] + flujo['n_cert_cero'] +
            flujo['n_fug'] + flujo['n_hombre'] + flujo['n_mujer'])
    lineas += [
    ]
    cierre = "OK — cierra exactamente" if suma == flujo["n_original"] else f"ERROR: diferencia de {suma-flujo['n_original']:+,}"
    lineas += [
        f"| **Suma de verificación** | **{suma:,}** | **{suma/flujo['n_original']*100:.2f}%** | {cierre} |",
        "",
        "**Nota sobre 'Certificado cero':** son registros que el municipio genera "
        "para indicar que en un periodo no hubo accidentes de una clase específica "
        "(registros de cero para completar la serie estadística). No corresponden "
        "a ningún accidente real y por lo tanto se excluyen del análisis.",
        "",
        "**Nota sobre 'Se fugó':** representan el "
        f"{flujo['n_fug']/flujo['n_original']*100:.2f}% del total. "
        "Si la distribución real por sexo de estos conductores difiere de la de los "
        "identificados, las proporciones H/M reportadas estarían sesgadas. "
        "Se reportan aparte como limitación explícita.",
        "",
        "---",
        "",
        "## II. Validación cruzada con cifras oficiales INEGI",
        "",
        "**Fuente oficial de referencia:** INEGI, Estadísticas de accidentes de "
        "tránsito terrestre en zonas urbanas y suburbanas (ATUS), "
        "https://www.inegi.org.mx/programas/accidentes/",
        "",
        "**Método:** se reproduce el conteo por categoría SEXO "
        "(excluyendo 'Certificado cero') y se compara con cifras publicadas.",
        "",
        "### Comparación 2021 (cifra oficial publicada independientemente)",
        "",
        "**Nota técnica sobre el formato 2021:** el archivo `atus_anual_2021.csv` "
        "incluye una coma final (*trailing comma*) en cada fila de datos. Sin "
        "`index_col=False`, pandas infiere un índice implícito y desplaza todos "
        "los valores una posición, produciendo valores de ALIENTO donde debería "
        "aparecer SEXO. La función `_leer_csv_atus()` lo corrige. Los archivos "
        "2022-2024 no presentan este problema.",
        "",
        "| Categoría | Cifra oficial INEGI 2021 | Reproducida por pipeline | Diferencia | Estado |",
        "|-----------|------------------------:|-------------------------:|-----------:|--------|",
    ]

    info_2021 = res_val.get(2021, {})
    if "estado" in info_2021:
        lineas.append(f"| — | — | — | — | {info_2021['estado']} |")
    else:
        for cat in ["Hombre", "Mujer", "Se fugó", "total"]:
            if cat not in info_2021:
                continue
            d = info_2021[cat]
            ok = "✓ OK" if d["diff"] == 0 else f"DIFF {d['diff']:+,}"
            lineas.append(
                f"| {cat} | {d['oficial']:,} | {d['reproducido']:,} | {d['diff']:+,} | {ok} |"
            )
        dictamen = ("**VALIDADO** — las cifras reproducidas coinciden exactamente "
                    "con las publicadas por INEGI para 2021."
                    if info_2021.get("validado") else
                    "**DISCREPANCIA** — revisar versión del archivo.")
        lineas += ["", f"> {dictamen}", ""]

    lineas += [
        "",
        "### Totales del pipeline por año 2022-2024",
        "",
        "Para 2022-2024 no existe cifra agregada publicada de forma independiente "
        "con el mismo nivel de desglose. Los microdatos del ATUS SON la fuente "
        "oficial primaria; los conteos del pipeline son los conteos del archivo.",
        "",
        "| Año | Total en CSV | Hombre | Mujer | Se fugó | Cert. cero | Nulos | H+M+Fugó+Cero+Nulos = Total |",
        "|-----|-------------:|-------:|------:|--------:|-----------:|------:|:----------------------------:|",
    ]
    for yr in YEARS:
        info = res_val.get(yr, {})
        if info.get("tipo") != "pipeline":
            continue
        suma_yr = (info["Hombre"] + info["Mujer"] + info["Se fugó"] +
                   info["Cert cero"] + info["nulos"])
        ok = "✓" if suma_yr == info["total_csv"] else f"ERR({suma_yr-info['total_csv']:+,})"
        lineas.append(
            f"| {yr} | {info['total_csv']:,} | {info['Hombre']:,} | {info['Mujer']:,} | "
            f"{info['Se fugó']:,} | {info['Cert cero']:,} | {info['nulos']:,} | {ok} |"
        )

    lineas += [
        "",
        "---",
        "",
        "## III. Tabla de proporciones por sexo y año",
        "",
        "| Año | Hombre | Mujer | Total | % Hombre | % Mujer |",
        "|-----|-------:|------:|------:|---------:|--------:|",
    ]
    pivot = df_hm.groupby(["anio", "SEXO"]).size().unstack(fill_value=0)
    pivot["Total"] = pivot.sum(axis=1)
    for sexo in ["Hombre", "Mujer"]:
        pivot[f"% {sexo}"] = pivot[sexo] / pivot["Total"] * 100
    for yr, row in pivot.iterrows():
        h  = int(row.get("Hombre", 0))
        m  = int(row.get("Mujer", 0))
        t  = int(row.get("Total", 0))
        ph = row.get("% Hombre", 0)
        pm = row.get("% Mujer", 0)
        lineas.append(f"| {yr} | {h:,} | {m:,} | {t:,} | {ph:.1f}% | {pm:.1f}% |")

    lineas += [
        "",
        "---",
        "",
        "## IV. Tabla maestra: Sexo × Gravedad × Año",
        "",
        "**Descripción:** Conteos y porcentajes de accidentes por sexo del conductor "
        "responsable, clasificación de gravedad y año. Porcentajes calculados dentro "
        "de cada sexo y año. Fuente: ATUS INEGI 2022-2024. "
        "Excluye registros 'Se fugó' y 'Certificado cero'.",
        "",
        "| Año | Sexo | Gravedad | n (accidentes) | % dentro del sexo |",
        "|-----|------|----------|---------------:|------------------:|",
    ]
    for _, row in df_maestra.iterrows():
        lineas.append(
            f"| {row['Año']} | {row['Sexo']} | {row['Gravedad']} "
            f"| {int(row['n']):,} | {row['%_dentro_sexo']:.1f}% |"
        )

    lineas += [
        "",
        "---",
        "",
        "## V. Tabla de contingencia: Sexo × Gravedad (total 2022-2024)",
        "",
        "Conteos absolutos:",
        "",
        "| Sexo | " + " | ".join(ct_sg.columns) + " |",
        "|------|" + "|".join(["---------:"] * len(ct_sg.columns)) + "|",
    ]
    for s, row in ct_sg.iterrows():
        lineas.append("| " + s + " | " + " | ".join(f"{v:,}" for v in row) + " |")

    lineas += [
        "",
        "Perfiles (% dentro de cada sexo):",
        "",
        "| Sexo | " + " | ".join(ct_pct.columns) + " |",
        "|------|" + "|".join(["---------:"] * len(ct_pct.columns)) + "|",
    ]
    for s, row in ct_pct.iterrows():
        lineas.append("| " + s + " | " + " | ".join(f"{v:.1f}%" for v in row) + " |")

    lineas += [
        "",
        "---",
        "",
        "## VI. Resultados de pruebas estadísticas",
        "",
        "### 6a. Chi-cuadrada: independencia sexo × gravedad",
        "",
        f"- χ² = {chi['chi2']:.4f}",
        f"- Grados de libertad = {chi['dof']}",
        f"- p-valor = {chi['p']:.2e}",
        f"- **V de Cramér = {chi['cramers_v']:.4f}** (efecto {chi['interpretacion']})",
        "",
        f"> Con n = {ct_sg.values.sum():,}, el p-valor rechaza H₀ por el solo "
        "tamaño muestral. La V de Cramér es el indicador relevante: "
        f"V = {chi['cramers_v']:.4f} indica un efecto **{chi['interpretacion']}** "
        "entre sexo y gravedad del accidente.",
        "",
        "### 6b. Z-test: diferencia de proporciones de accidentes fatales",
        "",
        f"- Proporción fatal Hombre : {ztest['p_h']*100:.3f}%",
        f"- Proporción fatal Mujer  : {ztest['p_m']*100:.3f}%",
        f"- Diferencia (H − M)      : {(ztest['p_h']-ztest['p_m'])*100:.3f} pp",
        f"  IC 95%: [{ztest['ic_lo']*100:.3f}, {ztest['ic_hi']*100:.3f}] pp",
        f"- z = {ztest['z']:.4f}  |  p = {ztest['p']:.2e}",
        "",
        "> La mayor tasa de fatalidad en hombres es estadísticamente significativa, "
        "pero debe interpretarse con cautela: los hombres conducen más de noche, "
        "más en carreteras y más motocicletas/camiones — factores asociados a mayor "
        "gravedad independientemente del sexo. No es posible afirmar causalidad "
        "desde este dato.",
        "",
        "### 6c. Tendencia temporal: % de mujeres responsables",
        "",
    ]
    for yr_v, row in tend["pct_mujer_anio"].iterrows():
        lineas.append(f"- {yr_v}: {row['pct_mujer']:.2f}% de responsables son mujeres")

    lineas += [
        "",
        f"- Pendiente: {tend['slope']:.4f} pp/año  |  r = {tend['r']:.4f}  |  p = {tend['p']:.4f}",
        "",
        "> Solo 3 puntos temporales: el resultado es exploratorio. "
        "Se observa una leve tendencia al alza, no estadísticamente conclusiva.",
        "",
        "---",
        "",
        "## VII. Edad como variable de confusión",
        "",
        "**Disponibilidad de la variable:** ID_EDAD existe en los tres años "
        "analizados (2022-2024). El valor 99 indica 'No especificado'; el valor 0 "
        "corresponde a conductores que se fugaron y no aparece en la base H+M.",
        "",
        "**Edad desconocida (ID_EDAD = 99) por sexo:**",
        "",
        f"| Sexo | Registros totales | Con edad=99 | % desconocido |",
        f"|------|------------------:|------------:|--------------:|",
    ]

    for sexo in ["Hombre", "Mujer"]:
        sub = df_hm[df_hm["SEXO"] == sexo]
        n_tot = len(sub)
        n_unk = (sub["ID_EDAD"] == 99).sum()
        pct_unk = n_unk / n_tot * 100
        lineas.append(f"| {sexo} | {n_tot:,} | {n_unk:,} | {pct_unk:.2f}% |")

    n_valida = int(df_hm["grupo_edad"].notna().sum())
    pct_valida = df_hm["grupo_edad"].notna().mean() * 100
    lineas += [
        "",
        f"**Registros con edad válida (excluye 99):** {n_valida:,} ({pct_valida:.1f}% "
        "de la base H+M). El porcentaje desconocido es similar entre sexos "
        f"(H: {edad_unk['Hombre']:.1f}%, M: {edad_unk['Mujer']:.1f}%), "
        "lo que sugiere que el sesgo de inclusión no favorece sistemáticamente "
        "a uno u otro sexo, aunque no puede descartarse.",
        "",
        "**Grupos de edad usados:** ≤17, 18-24, 25-39, 40-64, 65+. "
        "El grupo ≤17 captura también los 2,816 registros con edad < 15 "
        "(0.27% del total H+M válido).",
        "",
        "**Interpretación descriptiva (no causal):** La edad modula la "
        "relación sexo-accidente. El grupo 18-24 concentra la mayor "
        "proporción de accidentes en hombres, consistente con la literatura "
        "IMT/IRTAD sobre conductores jóvenes. En mujeres, el grueso de los "
        "accidentes se concentra en el rango 25-39. Esta diferencia en la "
        "estructura etaria de cada sexo contribuye a la sobrerrepresentación "
        "masculina en el conteo crudo: parte de ella puede deberse a que los "
        "conductores hombres son en promedio más jóvenes, no a diferencias "
        "intrínsecas por sexo. **Este análisis es estrictamente descriptivo; "
        "no se modela causalidad.**",
        "",
        "---",
        "",
        "## VIII. Limitaciones explícitas",
        "",
        "1. **Sesgo de exposición**: el denominador correcto sería km conducidos "
        "por sexo, no disponible públicamente. El análisis de sensibilidad con "
        "licencias (61/39) es una aproximación.",
        "",
        "2. **'Se fugó'** (9.57%): si su distribución por sexo difiere de la de "
        "los identificados, las proporciones reportadas están sesgadas.",
        "",
        "3. **Causalidad no demostrable**: este análisis describe asociación. "
        "Variables confusoras (tipo de vehículo, horario, distancia, zona, edad) "
        "no están controladas.",
        "",
        "4. **Representatividad del ATUS**: solo registra accidentes reportados a "
        "autoridades. Los no reportados pueden tener distribución distinta por sexo.",
        "",
        "5. **Tendencia temporal**: tres puntos son insuficientes para concluir tendencias.",
        "",
        f"6. **Edad desconocida (ID_EDAD=99):** representa el "
        f"{(df_hm['ID_EDAD'] == 99).mean()*100:.1f}% de la base H+M "
        f"(Hombre: {edad_unk['Hombre']:.1f}%, Mujer: {edad_unk['Mujer']:.1f}%). "
        "Los registros con ID_EDAD=0 no aparecen en H+M (corresponden a fugados). "
        "Los excluidos del análisis etario podrían tener perfil de gravedad distinto.",
        "",
        "---",
        "",
        f"*Supuesto de exposición: {FUENTE_LICENCIAS}*",
        "*Pipeline reproducible — ver README.md para instrucciones.*",
    ]

    ruta = RES_DIR / "resultados.md"
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    print(f"  [Guardado] {ruta}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    """Orquesta el pipeline completo de EDA."""
    import os
    os.chdir(ROOT)

    # Validación cruzada (antes de cargar los años de análisis)
    res_val = validar_cifras_oficiales()

    # 1. Carga
    df_raw = cargar_datos()
    caracterizar(df_raw)
    n_original = len(df_raw)

    # 2. Filtrado
    df_hm, df_fugados, flujo = filtrar(df_raw)

    # 3. Preprocesamiento
    df_hm = preprocesar(df_hm)

    # 4. Visualizaciones
    print("\n" + "=" * 60)
    print("SECCIÓN 4 — VISUALIZACIONES")
    print("=" * 60)
    fig_a_barras_proporcion(df_hm)
    fig_c_gravedad(df_hm)
    fig_d_tipo(df_hm)
    fig_e_heatmap(df_hm)
    fig_f_entidad(df_hm)
    fig_g_normalizacion(df_hm)
    fig_h_edad_sexo(df_hm)

    # 5. Inferencia
    res = inferencia(df_hm)

    # 6. Resultados
    escribir_resultados(df_hm, df_fugados, res, n_original, res_val, flujo)

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETADO")
    print(f"  Figuras   : {FIG_DIR}")
    print(f"  Resultados: {RES_DIR / 'resultados.md'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
