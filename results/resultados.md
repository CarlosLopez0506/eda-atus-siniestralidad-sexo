# Resultados EDA — Siniestralidad vial por sexo del conductor (ATUS INEGI 2022-2024)

> Generado el 2026-06-05. Análisis reproducible; ver README.md.

---

## I. Flujo de filtrado — trazabilidad completa de registros

Cada registro del dataset queda contabilizado en exactamente una categoría.

| Categoría | Registros | % del total | Decisión |
|-----------|----------:|------------:|----------|
| **Total original** | **1,179,965** | **100.00%** | Base de partida |
| Nulos en SEXO | 0 | 0.00% | Excluidos (Paso 1) |
| Certificado cero | 46,737 | 3.96% | Excluidos — registros administrativos sin accidente real (Paso 2) |
| Se fugó | 108,461 | 9.19% | Separados — no incluidos en comparación H/M; reportados aparte (Paso 3) |
| Hombre | 839,563 | 71.15% | **Base de análisis** |
| Mujer | 185,204 | 15.70% | **Base de análisis** |
| **Suma de verificación** | **1,179,965** | **100.00%** | OK — cierra exactamente |

**Nota sobre 'Certificado cero':** son registros que el municipio genera para indicar que en un periodo no hubo accidentes de una clase específica (registros de cero para completar la serie estadística). No corresponden a ningún accidente real y por lo tanto se excluyen del análisis.

**Nota sobre 'Se fugó':** representan el 9.19% del total. Si la distribución real por sexo de estos conductores difiere de la de los identificados, las proporciones H/M reportadas estarían sesgadas. Se reportan aparte como limitación explícita.

---

## II. Validación cruzada con cifras oficiales INEGI

**Fuente oficial de referencia:** INEGI, Estadísticas de accidentes de tránsito terrestre en zonas urbanas y suburbanas (ATUS), https://www.inegi.org.mx/programas/accidentes/

**Método:** se reproduce el conteo por categoría SEXO (excluyendo 'Certificado cero') y se compara con cifras publicadas.

### Comparación 2021 (cifra oficial publicada independientemente)

**Nota técnica sobre el formato 2021:** el archivo `atus_anual_2021.csv` incluye una coma final (*trailing comma*) en cada fila de datos. Sin `index_col=False`, pandas infiere un índice implícito y desplaza todos los valores una posición, produciendo valores de ALIENTO donde debería aparecer SEXO. La función `_leer_csv_atus()` lo corrige. Los archivos 2022-2024 no presentan este problema.

| Categoría | Cifra oficial INEGI 2021 | Reproducida por pipeline | Diferencia | Estado |
|-----------|------------------------:|-------------------------:|-----------:|--------|
| Hombre | 257,880 | 257,880 | +0 | ✓ OK |
| Mujer | 47,633 | 47,633 | +0 | ✓ OK |
| Se fugó | 34,902 | 34,902 | +0 | ✓ OK |
| total | 340,415 | 340,415 | +0 | ✓ OK |

> **VALIDADO** — las cifras reproducidas coinciden exactamente con las publicadas por INEGI para 2021.


### Totales del pipeline por año 2022-2024

Para 2022-2024 no existe cifra agregada publicada de forma independiente con el mismo nivel de desglose. Los microdatos del ATUS SON la fuente oficial primaria; los conteos del pipeline son los conteos del archivo.

| Año | Total en CSV | Hombre | Mujer | Se fugó | Cert. cero | Nulos | H+M+Fugó+Cero+Nulos = Total |
|-----|-------------:|-------:|------:|--------:|-----------:|------:|:----------------------------:|
| 2022 | 392,710 | 280,531 | 59,571 | 37,129 | 15,479 | 0 | ✓ |
| 2023 | 396,628 | 281,028 | 63,725 | 36,295 | 15,580 | 0 | ✓ |
| 2024 | 390,627 | 278,004 | 61,908 | 35,037 | 15,678 | 0 | ✓ |

---

## III. Tabla de proporciones por sexo y año

| Año | Hombre | Mujer | Total | % Hombre | % Mujer |
|-----|-------:|------:|------:|---------:|--------:|
| 2022 | 280,531 | 59,571 | 340,102 | 82.5% | 17.5% |
| 2023 | 281,028 | 63,725 | 344,753 | 81.5% | 18.5% |
| 2024 | 278,004 | 61,908 | 339,912 | 81.8% | 18.2% |

---

## IV. Tabla maestra: Sexo × Gravedad × Año

**Descripción:** Conteos y porcentajes de accidentes por sexo del conductor responsable, clasificación de gravedad y año. Porcentajes calculados dentro de cada sexo y año. Fuente: ATUS INEGI 2022-2024. Excluye registros 'Se fugó' y 'Certificado cero'.

| Año | Sexo | Gravedad | n (accidentes) | % dentro del sexo |
|-----|------|----------|---------------:|------------------:|
| 2022 | Hombre | Sólo daños | 226,103 | 80.6% |
| 2022 | Hombre | No fatal | 51,085 | 18.2% |
| 2022 | Hombre | Fatal | 3,343 | 1.2% |
| 2022 | Mujer | Sólo daños | 49,890 | 83.7% |
| 2022 | Mujer | No fatal | 9,399 | 15.8% |
| 2022 | Mujer | Fatal | 282 | 0.5% |
| 2023 | Hombre | Sólo daños | 227,142 | 80.8% |
| 2023 | Hombre | No fatal | 50,816 | 18.1% |
| 2023 | Hombre | Fatal | 3,070 | 1.1% |
| 2023 | Mujer | Sólo daños | 53,518 | 84.0% |
| 2023 | Mujer | No fatal | 9,926 | 15.6% |
| 2023 | Mujer | Fatal | 281 | 0.4% |
| 2024 | Hombre | Sólo daños | 225,941 | 81.3% |
| 2024 | Hombre | No fatal | 48,920 | 17.6% |
| 2024 | Hombre | Fatal | 3,143 | 1.1% |
| 2024 | Mujer | Sólo daños | 52,142 | 84.2% |
| 2024 | Mujer | No fatal | 9,502 | 15.3% |
| 2024 | Mujer | Fatal | 264 | 0.4% |

---

## V. Tabla de contingencia: Sexo × Gravedad (total 2022-2024)

Conteos absolutos:

| Sexo | Fatal | No fatal | Sólo daños |
|------|---------:|---------:|---------:|
| Hombre | 9,556 | 150,821 | 679,186 |
| Mujer | 827 | 28,827 | 155,550 |

Perfiles (% dentro de cada sexo):

| Sexo | Fatal | No fatal | Sólo daños |
|------|---------:|---------:|---------:|
| Hombre | 1.1% | 18.0% | 80.9% |
| Mujer | 0.4% | 15.6% | 84.0% |

---

## VI. Resultados de pruebas estadísticas

### 6a. Chi-cuadrada: independencia sexo × gravedad

- χ² = 1392.6367
- Grados de libertad = 2
- p-valor = 3.92e-303
- **V de Cramér = 0.0369** (efecto negligible)

> Con n = 1,024,767, el p-valor rechaza H₀ por el solo tamaño muestral. La V de Cramér es el indicador relevante: V = 0.0369 indica un efecto **negligible** entre sexo y gravedad del accidente.

### 6b. Z-test: diferencia de proporciones de accidentes fatales

- Proporción fatal Hombre : 1.138%
- Proporción fatal Mujer  : 0.447%
- Diferencia (H − M)      : 0.692 pp
  IC 95%: [0.654, 0.730] pp
- z = 26.9033  |  p = 0.00e+00

> La mayor tasa de fatalidad en hombres es estadísticamente significativa, pero debe interpretarse con cautela: los hombres conducen más de noche, más en carreteras y más motocicletas/camiones — factores asociados a mayor gravedad independientemente del sexo. No es posible afirmar causalidad desde este dato.

### 6c. Tendencia temporal: % de mujeres responsables

- 2022: 17.52% de responsables son mujeres
- 2023: 18.48% de responsables son mujeres
- 2024: 18.21% de responsables son mujeres

- Pendiente: 0.3487 pp/año  |  r = 0.6978  |  p = 0.5084

> Solo 3 puntos temporales: el resultado es exploratorio. Se observa una leve tendencia al alza, no estadísticamente conclusiva.

---

## VII. Edad como variable de confusión

**Disponibilidad de la variable:** ID_EDAD existe en los tres años analizados (2022-2024). El valor 99 indica 'No especificado'; el valor 0 corresponde a conductores que se fugaron y no aparece en la base H+M.

**Edad desconocida (ID_EDAD = 99) por sexo:**

| Sexo | Registros totales | Con edad=99 | % desconocido |
|------|------------------:|------------:|--------------:|
| Hombre | 839,563 | 143,615 | 17.11% |
| Mujer | 185,204 | 27,653 | 14.93% |

**Registros con edad válida (excluye 99):** 853,499 (83.3% de la base H+M). El porcentaje desconocido es similar entre sexos (H: 17.1%, M: 14.9%), lo que sugiere que el sesgo de inclusión no favorece sistemáticamente a uno u otro sexo, aunque no puede descartarse.

**Grupos de edad usados:** ≤17, 18-24, 25-39, 40-64, 65+. El grupo ≤17 captura también los 2,816 registros con edad < 15 (0.27% del total H+M válido).

**Interpretación descriptiva (no causal):** La edad modula la relación sexo-accidente. El grupo 18-24 concentra la mayor proporción de accidentes en hombres, consistente con la literatura IMT/IRTAD sobre conductores jóvenes. En mujeres, el grueso de los accidentes se concentra en el rango 25-39. Esta diferencia en la estructura etaria de cada sexo contribuye a la sobrerrepresentación masculina en el conteo crudo: parte de ella puede deberse a que los conductores hombres son en promedio más jóvenes, no a diferencias intrínsecas por sexo. **Este análisis es estrictamente descriptivo; no se modela causalidad.**

---

## VIII. Limitaciones explícitas

1. **Sesgo de exposición**: el denominador correcto sería km conducidos por sexo, no disponible públicamente. El análisis de sensibilidad con licencias (61/39) es una aproximación.

2. **'Se fugó'** (9.57%): si su distribución por sexo difiere de la de los identificados, las proporciones reportadas están sesgadas.

3. **Causalidad no demostrable**: este análisis describe asociación. Variables confusoras (tipo de vehículo, horario, distancia, zona, edad) no están controladas.

4. **Representatividad del ATUS**: solo registra accidentes reportados a autoridades. Los no reportados pueden tener distribución distinta por sexo.

5. **Tendencia temporal**: tres puntos son insuficientes para concluir tendencias.

6. **Edad desconocida (ID_EDAD=99):** representa el 16.7% de la base H+M (Hombre: 17.1%, Mujer: 14.9%). Los registros con ID_EDAD=0 no aparecen en H+M (corresponden a fugados). Los excluidos del análisis etario podrían tener perfil de gravedad distinto.

---

*Supuesto de exposición: SICT/REPUVE (estimación aprox.): 61% H / 39% M*
*Pipeline reproducible — ver README.md para instrucciones.*