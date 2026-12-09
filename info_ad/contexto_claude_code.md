# Contexto para Claude Code: TP de Machine Learning (UNLP)

## Proyecto
Profiling estadístico de desocupados para una oficina de empleo, con el panel de la EPH (INDEC). La oficina quiere priorizar a quienes tienen mayor riesgo de **no conseguir empleo formal** en el año siguiente. No estimamos efectos causales: es un problema de predicción.

Bases: individuales trimestrales `usu_individual_TQAA.txt` (separadas por `;`), desde 2003.

## Paso actual: panel anual y tasa base (hecho)
Código: `codigo/panel_anual_v2.ipynb` (opción B, la elegida). `panel_anual_v1.ipynb` es la opción A (descartada, ver abajo). Los modelos ya están entrenados en `codigo/modelos_v2.ipynb` (resultados en `info_ad/roadmap_modelos.md`).

### Definiciones (opción B)
- **Persona:** `CODUSU + NRO_HOGAR + COMPONENTE`.
- **Momento de observación:** la oficina ve a la persona **una sola vez**, en un trimestre t, cuando está desocupada. Cualquier trimestre sirve de partida.
- **Muestra:** 18 a 64 años y desocupados (`ESTADO == 2`) en t. La muestra son solo desocupados, porque es lo que ve una agencia de empleo: no se incluyen inactivos ni ocupados informales.
- **X:** solo las variables de ese trimestre t (sufijo `_t`). No hay promedios ni se usa el trimestre siguiente, porque la oficina todavía no lo conoce. La duración del desempleo entra como X (`PP10A`) y no como filtro. Además se suman las variables de la **base de hogar** de t (`usu_hogar`, pegadas por `CODUSU + NRO_HOGAR`): vivienda (`IV*`), habitabilidad (`II*`), fuentes de ingreso del hogar (`V*`) y miembros (`IX_*`).
- **Horizonte:** la persona se busca en el **mismo trimestre del año siguiente** (t+4). Por la rotación 2-2-2, solo pueden volver los que en t están en su entrevista 1 (en t+4 hacen la 3) o en su entrevista 2 (en t+4 hacen la 4). Los que están en su entrevista 3 o 4 no vuelven, por diseño.
- **Una sola fila por persona:** si está desocupada en sus entrevistas 1 y 2, se queda la primera, que es cuando la oficina la ve por primera vez.
- **Falsos matches:** se descartan solo por edad (en t+4 tiene que estar entre edad_t y edad_t + 2). El sexo **no** se usa como filtro: puede cambiar o estar mal cargado, y con la edad coherente es casi seguro la misma persona.
- **Empleo formal en t+4:**
  - asalariado (`CAT_OCUP == 3`) con descuento jubilatorio (`PP07H == 1`);
  - patrones (`CAT_OCUP == 1`): formales;
  - cuentapropistas (`CAT_OCUP == 2`): formales solo si la calificación de la ocupación es profesional o técnica (último dígito de `PP04D_COD` = 1 o 2).
  - Esta regla es la propuesta (`REGLA_FORMAL = "calificacion"`). La alternativa `"solo_asalariados"` cuenta a todo no asalariado como informal.
- **Y_formal = 1** si NO tiene empleo formal en t+4; **Y_formal = 0** si lo tiene.
- Quien no aparece en t+4, o no tiene entrevista individual (`ESTADO == 0`), se descarta porque no tiene Y. El reporte dice cuántos son y cuántos de ellos no volvían por la rotación (ya estaban en t-4).
- **Período:** solo post pandemia, por sugerencia del profesor (el mercado cambia mucho): t desde 2022T1 hasta 2025T2 (t+4 hasta 2026T2). Como robustez, el mismo panel con t desde 2016, que se genera con `ANIO_DESDE = 2016`.

### Resultados (t = 2022-2025)
- **5.461 personas**: 1.619 en 2022, 1.409 en 2023, 1.657 en 2024 y 776 en 2025 (solo T1-T2, porque 2026T3 todavía no salió).
- **Tasa base de Y_formal:** 87,7% sin ponderar y 85,3% ponderada con `PONDERA`. Con la regla `solo_asalariados`: 90,3% y 88,1%.
- **Pérdidas en cada filtro:**
  - Se parte de 17.740 desocupados de 18 a 64.
  - 11.137 no aparecen en t+4. De ellos, 4.799 no volvían por la rotación; el resto (6.338) es pérdida de panel, o rotación que no se puede identificar en 2022 porque no se leyó 2021.
  - 551 son falsos matches por edad y 12 no tienen entrevista individual.
  - 579 son la misma persona desocupada en un trimestre anterior.
- **Con t desde 2016 (robustez):** ~17.200 personas y tasa base de ~88%. Ese número es de la corrida que todavía filtraba por sexo.

### Opción A (descartada)
El esquema anterior exigía estar desocupado en dos trimestres consecutivos de t, promediar las X de los dos y medir Y en los mismos dos trimestres de t+1. Se descartó por tres motivos:
- Quedaban muy pocas observaciones: ~2.100 desde 2016 y ~590 post pandemia, con ~70 casos de Y = 0.
- Exigir que siga desocupado en el 2do trimestre usa información del futuro si la oficina lo ve en el 1ro.
- Había más selección por pérdida de panel y la Y tenía horizontes distintos.

## Metodología general (para los pasos siguientes)
- **Split temporal sin filtración (decidido):** train t = 2022T1-2023T2; test t = 2024T3-2025T2; se excluye t = 2023T3-2024T2, porque su Y (t+4) cae dentro del período de test. No hay set de validación aparte: los hiperparámetros salen de CV de 5 folds agrupada por hogar (`CODUSU + NRO_HOGAR`) dentro de train, y el AUC de test se reporta con IC por bootstrap. Robustez: mismo test, train con t desde 2016T2 hasta 2023T2.
- **PONDERA:** entrenar sin ponderar; métricas de test con y sin pesos.
- **Modelos:** logit básico, random forest, XGBoost, logit final y combinado, elastic net.
- **Métricas (decidido):**
  - **AUC** con IC: **para elegir modelo**. Evalúa todo el ranking y distingue mejor entre modelos.
  - **% de Y = 0 en el top 20% de riesgo**: **para el mensaje a la oficina** (los que se prioriza y se iban a formalizar igual). Azar 11,3% en test; cuanto más bajo, mejor. Equivale a la precisión de Y = 1 (desde 88,7%). El 20% es el grupo de alto riesgo del sistema irlandés (PEX). Top 10% y 30% como sensibilidad, con IC por bootstrap (500 remuestras de hogares).
  - Por qué el AUC pasó a ser la central: el logit básico de 5 variables ya bajó el top 10% a 1,3% (AUC 0,675). La punta de más riesgo es fácil y todos los modelos van a dar ~0, así que no sirve para compararlos.
  - **Tabla por quintiles de riesgo** con el % de Y = 0 de cada uno, como complemento.
  - No se usan accuracy ni el recall de Y = 1 en el top k%: con una tasa base de ~88% no discriminan.
- Roadmap detallado: `info_ad/roadmap_modelos.md`.

## Lo que tomamos del paper del profesor
Paper: *Who's at risk on the road* (Sarmiento Barbieri y coautores, Journal of Safety Research, 2026; accidentes de tránsito en Ecuador). Queremos replicar su estrategia de interpretación:
1. **Random forest** (y GBM) para predecir y capturar no linealidades e interacciones.
2. **Estadístico H² de Friedman y Popescu (2008)** para medir interacciones: (a) fuerza total de interacción de cada variable y (b) fuerza de cada par. Se muestra como matriz o mapa de calor. En el paper, los efectos principales explican 51% de la variabilidad predictiva y las interacciones 49%, repartidas en muchos pares chicos.
3. **Partial dependence plots** (de una y de dos variables) para los pares más fuertes.
4. **Logit con las interacciones más fuertes** sugeridas por el RF, para tener coeficientes y efectos marginales interpretables (asociaciones, no efectos causales).

Referencia de métodos: Molnar, *Interpretable Machine Learning* (capítulos de PDP, H de Friedman y SHAP).

## Estilo
Código simple y comentado, en español. Respuestas cortas.
