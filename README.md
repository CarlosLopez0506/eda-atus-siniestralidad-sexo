# Siniestralidad vial por sexo del conductor — EDA ATUS INEGI 2022-2024

Análisis exploratorio de datos (EDA) de los microdatos del ATUS (Accidentes de
Tránsito en Zonas Urbanas y Suburbanas) del INEGI, centrado en contrastar el
estereotipo "las mujeres manejan peor" contra evidencia estadística. El análisis
distingue cuidadosamente entre lo que los datos **sí** muestran (proporciones,
asociación, gravedad) y lo que **no** pueden demostrar (causalidad, habilidad).

**Proyecto de posgrado — Ciencia de Datos, Visualización y Storytelling.**

---

## Fuente de datos

| Campo | Detalle |
|-------|---------|
| Nombre | ATUS — Accidentes de Tránsito Terrestre en Zonas Urbanas y Suburbanas |
| Institución | INEGI (Instituto Nacional de Estadística y Geografía) |
| URL | https://www.inegi.org.mx/programas/accidentes/ |
| Años analizados | 2022, 2023, 2024 |
| Año para validación | 2021 (cifras oficiales publicadas por INEGI) |
| Variable clave | `SEXO`: Hombre / Mujer / Se fugó / Certificado cero |

Los microdatos **no están incluidos** en este repositorio (archivos de ~100 MB c/u).
Ver instrucciones de descarga más abajo.

---

## Hallazgos principales

- Los hombres representan **~82.5%** de los accidentes con responsable identificado
  (hombre o mujer), frente al ~17.5% de las mujeres.
- Ajustando por el supuesto de exposición (61/39 en licencias), la tasa relativa
  de hombres es ~1.35 y la de mujeres ~0.45 — sobrerrepresentación masculina incluso
  con el ajuste, aunque el denominador exacto (km conducidos) es desconocido.
- La asociación entre sexo y gravedad del accidente existe pero es de **efecto
  negligible** (V de Cramér ≈ 0.037).
- La tasa de fatalidad es mayor en hombres (1.14% vs 0.45%), diferencia
  estadísticamente significativa pero con fuertes confusores (tipo de vehículo,
  conducción nocturna, motocicletas).
- La **edad es un confusor relevante**: los hombres que conducen son en promedio
  más jóvenes, y el grupo 18-24 concentra la mayor proporción de accidentes.
- El pipeline reproduce exactamente las cifras oficiales de INEGI para 2021
  (validación cruzada disponible en `results/resultados.md`).

> Este análisis describe **asociación y proporciones**. No demuestra causalidad
> ni mide habilidad de conducción.

---

## Estructura del repositorio

```
.
├── src/
│   └── eda_atus_sexo.py        # Script principal — pipeline completo
├── data/                       # Microdatos (NO versionados; ver instrucciones)
│   ├── .gitkeep
│   ├── INSTRUCCIONES.txt       # Cómo descargar los CSV
│   └── catalogos/
│       └── tc_entidad.csv      # Catálogo de entidades (sí versionado)
├── figures/                    # Figuras generadas (PNG 300 dpi, sí versionadas)
│   ├── A_proporcion_por_sexo.png
│   ├── C_gravedad_por_sexo.png
│   ├── D_tipo_accidente_por_sexo.png
│   ├── E_heatmap_hora_dia_sexo.png
│   ├── F_top10_entidades.png
│   ├── G_normalizacion_exposicion.png
│   └── H_edad_como_confusor.png
├── results/
│   └── resultados.md           # Hallazgos, tablas y resultados de tests
├── .gitignore
├── LICENSE                     # MIT
├── README.md
└── requirements.txt
```

---

## Cómo reproducir

### 1. Clonar el repositorio

```bash
git clone <url-del-repo>
cd <nombre-del-repo>
```

### 2. Obtener los microdatos

1. Ir a https://www.inegi.org.mx/programas/accidentes/
2. Hacer clic en **"Microdatos"** → descargar
   `conjunto_de_datos_atus_anual_csv.zip`
3. Extraer del ZIP los archivos:
   - `atus_anual_2022.csv`
   - `atus_anual_2023.csv`
   - `atus_anual_2024.csv`
   - (opcional para validación) `atus_anual_2021.csv`
4. Colocar los CSV extraídos en la carpeta `data/`

La estructura esperada después de este paso:

```
data/
├── atus_anual_2021.csv   ← opcional, para validación
├── atus_anual_2022.csv
├── atus_anual_2023.csv
├── atus_anual_2024.csv
└── catalogos/
    └── tc_entidad.csv    ← ya incluido en el repo
```

### 3. Crear entorno e instalar dependencias

```bash
python -m venv venv
source venv/bin/activate      # Linux/Mac
# venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

### 4. Ejecutar el pipeline

```bash
# Desde la raíz del proyecto
python src/eda_atus_sexo.py
```

El script imprime trazabilidad completa en stdout e imprime cada decisión de
filtrado. Al terminar genera o actualiza:

- `figures/` — 7 PNG a 300 dpi
- `results/resultados.md` — tablas, tests y limitaciones

**Semilla aleatoria:** `RANDOM_SEED = 42`  
**Rutas:** todas relativas a la raíz del proyecto; el script es portable.

---

## Figuras generadas

| Archivo | Descripción |
|---------|-------------|
| `A_proporcion_por_sexo.png` | Proporción total + tendencia anual por sexo |
| `C_gravedad_por_sexo.png` | Perfil de gravedad por sexo (% dentro de cada sexo) |
| `D_tipo_accidente_por_sexo.png` | Tipo de accidente por sexo |
| `E_heatmap_hora_dia_sexo.png` | Heatmap hora × día de la semana por sexo |
| `F_top10_entidades.png` | Top 10 entidades por volumen |
| `G_normalizacion_exposicion.png` | Conteo crudo vs tasa ajustada por exposición |
| `H_edad_como_confusor.png` | Siniestralidad por sexo y grupo de edad |

---

## Supuesto de exposición (documentado)

Para el análisis de sensibilidad (Figura G) se usa:

> **61% Hombres / 39% Mujeres** en licencias de conducir  
> Fuente de referencia: SICT/REPUVE (estimación aproximada)

Se trata como supuesto declarado. El denominador ideal (km conducidos por sexo)
no está disponible en fuentes públicas mexicanas. Una tasa relativa = 1 implica
proporcionalidad a licencias, no equivalencia de habilidad.

---

## Decisiones metodológicas clave

| Decisión | Criterio |
|----------|----------|
| Excluir 'Certificado cero' | Son registros administrativos sin accidente real |
| Separar 'Se fugó' (9.57%) | Introduce incertidumbre sobre el reparto por sexo; se reporta aparte |
| No usar ID_EDAD = 0 ó 99 | 0 = conductor fugado, 99 = no especificado |
| `index_col=False` en CSV | El archivo 2021 tiene trailing comma que desplaza columnas sin este parámetro |
| V de Cramér sobre p-valor | Con n > 1M, p casi siempre rechaza H₀; el tamaño de efecto es el indicador relevante |

---

## Entorno

| Paquete | Versión |
|---------|---------|
| pandas | 2.2.3 |
| numpy | 1.26.4 |
| matplotlib | 3.9.4 |
| scipy | 1.13.1 |

---

## Licencia

MIT — ver `LICENSE`.
