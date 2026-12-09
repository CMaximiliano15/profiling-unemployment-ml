# Nota metodológica de elaboración e informe de verificación

Presentación de avances (checkpoint): *Profiling estadístico de desocupados en Argentina*. Machine Learning, Maestría en Economía (UNLP). Damián Silva, Maximiliano Cardich y Lautaro Calcagno.

Versión 3 (cambios pedidos por el equipo): integrantes en la portada; títulos descriptivos, sin afirmaciones; guiones cortos en lugar de rayas y semirrayas; se elimina la filmina de alcances y problemas; la filmina final conserva solo los próximos pasos. Las fuentes al pie se quitaron de las diapositivas de texto, pero cada gráfico y cada tabla conserva su leyenda de fuente, con los datos y la indicación de elaboración propia.

## 1. Insumo analizado

| ID | Material | Uso |
|---|---|---|
| G | `Guia Tp.pdf` | Pregunta, relevancia, datos, variables objetivo, aporte, reglas de referencia, métricas, limitaciones |
| K | `ML_Project_UNLP.pdf` (consigna) | Etapa A (checkpoint), estándares mínimos (sección C), criterios de evaluación |
| N | `armar_panel_eph_v2.ipynb` y `armar_panel_eph.py` | Construcción del panel, definiciones de Y, decisiones metodológicas, fragmento de código |
| R | `reporte_panel_desempleo.txt` | Tamaño del panel, tasa base, tasa por año, filas por persona, destino en t+1 |
| D | `panel_transiciones_Y_desempleo.zip` | Base sobre la que se corre la exploración descriptiva (`eda_panel.py`) |
| P1 | Staudt y Heredia (2021) | Antecedente con EPH (logit, ridge, lasso) |
| P2 | Alvarez (2025) | Antecedente con EPH (empleo formal, 7 modelos) |
| SS01-SS03 | Clases | Validación cruzada, regularización, árboles, *bootstrap*, importancia por permutación |

Resultados nuevos: las diapositivas 6 (tasa de 94,2% y muestra sin inactivos), 8 (2026 ponderado), 9 y 10, y las notas de 12 y 13, usan cifras producidas por `eda_panel.py`, que lee la base del proyecto. Son estadísticas descriptivas sobre toda la muestra; no se estimó ningún modelo.

Elemento externo al insumo: las **etiquetas** de los códigos de `CH04`, `NIVEL_ED`, `REGION` y `PP10A` siguen el diseño de registro de la EPH (INDEC). No se usa ningún otro contenido externo.

## 2. Fuentes por diapositiva

Los gráficos y las tablas (D4 a D11) llevan su leyenda de fuente visible: datos de origen y "elaboración propia". Las diapositivas de texto no llevan fuente al pie; para todas, la trazabilidad completa queda registrada acá.

| D | Título | Fuentes |
|---|---|---|
| 1 | Portada | Guía TP (título); integrantes indicados por el equipo |
| 2 | Contexto y motivación | Guía TP, sección 2 |
| 3 | Preguntas de investigación | Guía TP, secciones 1, 4 y 5 (pregunta adaptada a `Y_desempleo`) |
| 4 | Revisión de la literatura | Guía TP, sección 2; Staudt y Heredia (2021), tablas 2 a 6; Alvarez (2025), cuadro 2 |
| 5 | Base de datos: panel de transiciones de la EPH | Notebook, secciones 1 a 5; reporte |
| 6 | Variable objetivo | Reporte (destino en t+1); Guía TP, sección 4; `eda_panel.py` (94,2%; 39.494 transiciones y 44,5% sin inactivos) |
| 7 | Decisiones metodológicas en la construcción del panel | Notebook, secciones "Parámetros", 2 y 3 |
| 8 | Tasa de `Y_desempleo` por año | Reporte (por año de t); `tasa_por_anio.csv` |
| 9 | Tasa de `Y_desempleo` por subgrupos | `tasa_por_subgrupo.csv`, `composicion_Y.csv` (sin ponderar) |
| 10 | Reglas de selección de referencia | `reglas_baseline.csv`; reglas de la Guía TP, sección 5 |
| 11 | Estrategia propuesta: modelos y conjuntos de información | Guía TP, secciones 3 y 5; SS02; SS03; Alvarez (2025) para *boosting*; consigna, sección C |
| 12 | Validación y métricas propuestas | Consigna, sección C; SS01 y SS02; SS03; Guía TP, sección 5. Partición agrupada y prueba temporal: propuesta |
| 13 | Próximos pasos | Guía TP, secciones 3 a 5; consigna, sección B; `resumen_eda.txt` (columnas de t+1 y constantes, en notas) |
| 14 | Respaldo: construcción de la variable objetivo en el código | Notebook: función `armar_transicion` (sección 3) y sección "Nueva Y (desempleo)"; se omiten las líneas de conteo |

## 3. Parámetros de la exposición

- Duración: 20 min; tiempo útil T_u = 0,90 × 20 min = 1080 s. 14 filminas: 13 de exposición y 1 de respaldo.
- Audiencia: profesor del curso; formación cuantitativa de posgrado. Español formal, registro impersonal.
- Formato: LaTeX Beamer 16:9 + PDF + guion. Variable principal: `Y_desempleo` (decisión del equipo); `Y` formal como alternativa.
- Títulos descriptivos por pedido del equipo (la skill recomienda títulos con afirmación; se priorizó el pedido).
- Evaluación del checkpoint (consigna, tabla 1): pregunta y decisión (7), procedencia y factibilidad de los datos (8), exploración inicial y estrategia de ML (10), presentación (5). Como pesan los datos y la estrategia, se usa la ponderación ajustada: **C5 = 0,20 y C4 = 0,05**.

## 4. Criterios y matriz de jerarquización

P = 0,25·C1 + 0,20·C2 + 0,20·C3 + 0,05·C4 + 0,20·C5 + 0,10·C6. Niveles: A ≥ 2,0; B 1,2 a 2,0; C 0,6 a 1,2; D < 0,6.

| ID | Elemento | C1 | C2 | C3 | C4 | C5 | C6 | P | Nivel | Ubicación |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | Pregunta general | 3 | 0 | 3 | 3 | 0 | 0 | 1,50 | A (regla) | D3 |
| G2 | Preguntas específicas | 3 | 0 | 2 | 3 | 0 | 0 | 1,30 | B | D3 |
| G3 | Problema de focalización y profiling | 3 | 0 | 3 | 3 | 0 | 0 | 1,50 | B | D2 (filmina de contexto pedida) |
| P | Literatura (M&S, S&H, Staudt, Alvarez) | 2 | 0 | 2 | 2 | 1 | 0 | 1,20 | B | D4 (pedida) |
| G4 | Vacío de la literatura | 3 | 0 | 2 | 3 | 0 | 0 | 1,30 | B | D4 |
| N1 | Pipeline del panel (rotación 2-2-2, llave, filtros) | 2 | 1 | 3 | 2 | 3 | 2 | 2,20 | A | D5 |
| N2 | Definición de `Y_desempleo` y destinos | 3 | 2 | 3 | 2 | 3 | 2 | 2,65 | A | D6 |
| R1 | Tasa base 61,2% y tamaño del panel | 3 | 3 | 3 | 3 | 1 | 1 | 2,40 | A | D5, D6 |
| N3 | `Y` formal alternativa (94,2%) | 2 | 1 | 2 | 2 | 2 | 2 | 1,80 | B | D6 |
| N4 | Falsos *matches* y sin entrevista en t+1 | 1 | 0 | 2 | 1 | 3 | 3 | 1,60 | B | D7 |
| N5 | Pandemia marcada, no excluida | 1 | 0 | 1 | 1 | 3 | 3 | 1,40 | B | D7, D13 |
| N6 | Ponderación transversal | 1 | 0 | 1 | 1 | 2 | 3 | 1,20 | B | D7 |
| N7 | Cuentapropista en `Y` formal | 1 | 0 | 1 | 1 | 2 | 2 | 1,10 | C | Notas D6 |
| R2 | Tasa por año | 2 | 2 | 1 | 2 | 1 | 2 | 1,60 | B | D8 |
| R3 | Tasa por subgrupo (EDA) | 3 | 3 | 2 | 1 | 1 | 1 | 2,10 | A | D9 |
| R4 | Reglas de referencia de la Guía (EDA) | 3 | 3 | 2 | 2 | 2 | 1 | 2,35 | A | D10 |
| R5 | Composición desocupación/inactividad; robustez | 2 | 2 | 2 | 1 | 1 | 2 | 1,75 | B | D6, D9 |
| R6 | 3.728 personas con dos transiciones | 1 | 1 | 2 | 1 | 3 | 3 | 1,80 | B | Notas D12 (filmina 11 eliminada) |
| R7 | Calidad de columnas (constantes, fuga, faltantes) | 1 | 1 | 1 | 0 | 3 | 3 | 1,55 | B | Notas D13 (filmina 11 eliminada) |
| G5 | Limitaciones de la pregunta (formulario simulado, riesgo ≠ beneficio) | 2 | 0 | 1 | 2 | 0 | 3 | 1,10 | B (C6 = 3) | Sin ubicación (filmina 11 eliminada) |
| G6 | Grilla de conjuntos de información × modelos | 3 | 0 | 2 | 3 | 3 | 1 | 2,00 | A | D11 |
| G7 | Métricas y comparación al mismo m% | 3 | 0 | 2 | 2 | 3 | 1 | 1,95 | B | D12 |
| K1 | Diseño de evaluación común; validación propuesta | 2 | 0 | 1 | 0 | 3 | 2 | 1,50 | B | D12 |
| G8 | Evidencia de Austria | 1 | 0 | 0 | 1 | 0 | 3 | 0,60 | B (C6 = 3) | Sin ubicación (filmina 11 eliminada) |
| N8 | Fragmento de código de Y | 1 | 0 | 1 | 0 | 3 | 1 | 1,15 | C | D14 (respaldo) |
| R8 | Tasas por región y por pandemia | 2 | 1 | 0 | 0 | 0 | 0 | 0,70 | C | `tasa_por_subgrupo.csv` |
| P2b | Detalle metodológico de Alvarez (CRISP-DM, MICE, WoE, optimización bayesiana) | 1 | 0 | 0 | 0 | 1 | 0 | 0,45 | D | Omitido |
| P1b | Resultados por sexo de Staudt y Heredia (lasso) | 1 | 0 | 0 | 0 | 0 | 0 | 0,25 | D | Omitido |
| N9 | Lectura de bases (codificación, nombres de columnas) | 0 | 0 | 0 | 0 | 2 | 0 | 0,40 | D | Omitido (salvo ANO4/TRIMESTRE en D5) |

Al eliminar la filmina de alcances y problemas, G5 y G8 (nivel B por C6 = 3) quedan sin ubicación: se prioriza el pedido del equipo sobre la regla de no omisión. Parte de los alcances de la base sigue visible en la columna "Implicancia" de la D7.

## 5. Presupuesto de tiempo

| Bloque | Diapositivas | Segundos | % de 1035 s |
|---|---|---|---|
| Portada | 1 | 20 | 2% |
| Motivación, pregunta y literatura | 2 a 4 | 220 | 21% |
| Datos y metodología aplicada | 5 a 7 | 255 | 25% |
| Resultados exploratorios | 8 a 10 | 305 | 29% |
| Metodología sugerida | 11 y 12 | 180 | 17% |
| Próximos pasos | 13 | 55 | 5% |
| Respaldo | 14 | - | - |

Desvíos respecto de los pisos de la skill: resultados (29% < 30%) y cierre (5% < 8%, por la eliminación de la síntesis pedida por el equipo).

## 6. Omisiones y reordenamientos

- Eliminadas por pedido del equipo: la filmina de alcances y problemas de la base y de la pregunta, y la parte de síntesis y "A discutir" de la filmina final.
- Omitidos (nivel D): detalle metodológico de Alvarez (2025), resultados por sexo de la lasso de Staudt y Heredia (2021), rutinas de lectura de las bases. Las tasas por región y por pandemia (nivel C) quedan en `tasa_por_subgrupo.csv`.
- Orden: se sigue el de la Guía. No hay reordenamientos.
- Adaptación: el subtítulo y la pregunta general dicen "seguirá sin empleo" en lugar de "no conseguirá un empleo formal", porque la variable principal es `Y_desempleo`. La aclaración, que antes iba al pie de la D3, quedó en sus notas.

## 7. Informe de verificación

| Control | Resultado |
|---|---|
| Trazabilidad numérica (`verificar.py`) | Todas las cifras de datos coinciden con `reporte_panel_desempleo.txt` o con las salidas de `eda_panel.py`. Cotejadas a mano con el texto del proyecto: 18-24 y 45 (Guía), 88 bases y 2-2-2 (notebook), 65%-71% (Staudt y Heredia), 84,8%, 91,6% y 88,0% (Alvarez), K = 5 o 10 (SS02). No quedan números sin respaldo. |
| Títulos | Los 13 títulos de contenido son descriptivos; ninguno formula una afirmación. |
| Guiones | Sin rayas ni semirrayas en diapositivas, notas ni guion; los rangos usan guion corto. Solo queda `--` como sintaxis de TikZ (flechas del diagrama), que no se imprime. |
| Leyendas de fuente | Presentes debajo de cada gráfico y tabla (D4 a D11), con los datos (microdatos de la EPH, INDEC, panel 2003T3-2026T1, o la bibliografía y el código según el caso) y la indicación de elaboración propia. Las diapositivas de texto no llevan fuente al pie. |
| Grado de certeza y causalidad | Lectura descriptiva, sin verbos causales. Las notas de D3 y D9 explicitan que no hay interpretación causal. |
| Registro | Sin primera persona, sin adjetivos valorativos, sin signos de exclamación. |
| Tiempo | 1035 s asignados (T_u ± 10% = 972 a 1188 s). Notas: 2.359 palabras ≈ 1026 s a 2,3 palabras/s. |
| Densidad | Superan 40 palabras visibles las D2, D3, D11 y D12, y las tablas D4 y D7. |
| Producción | Compila sin errores ni `Overfull \hbox`. Se revisaron las 14 páginas renderizadas. |

### [FALTA]: decisiones o datos que el insumo no contiene

1. **Tasa de emparejamiento por trimestre**: `conteos_por_trimestre.csv` no está en el proyecto. Además, en el notebook subido las celdas desde la sección 4 terminan con error (ruta de `CARPETA_BASES` inexistente) o quedaron abortadas: los resultados provienen del reporte y del CSV, no de los outputs del notebook.
2. **Composición del formulario corto** (unas diez preguntas): sin definir.
3. **Definición operativa de "baja educación"**: se usó `NIVEL_ED` ∈ {1, 2, 3, 7} (hasta secundario incompleto, incluido sin instrucción). Requiere confirmación.
4. **Variables de contexto** (desocupación del aglomerado, EMAE t-1): previstas en la Guía, todavía no están en el panel.
5. **Horizonte T+4 / T+5**: previsto en la Guía, no implementado (el panel es solo t → t+1).
6. **Pandemia**: la Guía excluye 2020; el código la marca y la conserva.

### Sugerencias para el autor (fuera del contenido afirmado)

- La partición agrupada por `id_persona` y la prueba temporal están en la D12 como **propuesta**, no como resultado.
- Tener a mano, para las preguntas, los alcances que salieron de la presentación: horizonte trimestral, desgaste sin corregir, 3.728 personas con dos transiciones, columnas con riesgo de fuga, formulario simulado sin incentivos estratégicos y riesgo ≠ beneficio de la asistencia.
- Reportar la tasa de emparejamiento y comparar las características en t de emparejados y no emparejados, para acotar el sesgo por desgaste.
- Evaluar si conviene una variable de destino con tres categorías (desocupado / inactivo / ocupado), o separar la inactividad, dado que pesa 30,1%.
- Para la entrega final (consigna B): usar rutas relativas o un parámetro de entrada en lugar de las rutas absolutas actuales, fijar la lista explícita de columnas excluidas (fuga y constantes) y documentar en el README cómo obtener las bases del INDEC.
