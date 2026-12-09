# Roadmap de modelos (en el orden de la exposición)

Panel: `output/ultimo panel/panel_anual_v2.csv.gz`. Notebook: `codigo/modelos_v2.ipynb`.

## El hilo en tres frases
1. Una oficina de empleo quiere saber, el día que recibe a un desocupado, quién **no** va a conseguir empleo formal en un año, para priorizarlo.
2. El machine learning **mejora significativamente** a un modelo de sentido común, y casi todo lo que aprende son **efectos por separado**, no interacciones.
3. Por eso, un **formulario de 12 preguntas** (un logit) ordena a los desocupados **tan bien como un random forest con 133 variables**.

---

## 1. El problema
- **Quiénes:** desocupados de 18 a 64 años, el día que la oficina los ve (trimestre t).
- **Qué predecimos:** **Y_formal = 1** si **no** tiene empleo formal un año después (t+4); **Y_formal = 0** si lo tiene.
- **Tasa base: 87,7%.** Casi 9 de cada 10 desocupados no tienen empleo formal un año después. La clase rara, y la interesante, es Y=0.
- Es un problema de **predicción**, no causal.

## 2. Datos y diseño
- Panel EPH post pandemia, desde 2022: **5.461 personas**, una fila por persona, 133 X del individuo y del hogar en t. Detalle en `info_ad/metodologia_panel_anual_v2.md`.
- **Split temporal sin filtración** (simula el uso real: entrenar con el pasado y predecir el futuro):
  - train: t = 2022T1 a 2023T2 (2.365 personas, 300 con Y=0);
  - test: t = 2024T3 a 2025T2 (1.562 personas, 176 con Y=0);
  - se excluye t = 2023T3 a 2024T2, porque su Y cae dentro del período de test.
- **Hiperparámetros:** con CV de 5 folds **agrupada por hogar**, solo dentro de train.
- **Test se mira una sola vez por modelo.**

## 3. Cómo medimos
- **Para elegir modelo: AUC.** Evalúa todo el ranking, no depende de la tasa base (el constante da 0,5) y distingue bien entre modelos.
- **Para hablarle a la oficina: % de Y=0 en el top 20% de riesgo.** De los que la oficina priorizaría, mide cuántos se iban a formalizar igual (la ayuda "desperdiciada").
  - Azar: 11,3%; cuanto más bajo, mejor.
  - El 20% es el tamaño del grupo de alto riesgo en el sistema irlandés de profiling (PEX). El 10% y el 30% van como sensibilidad.
- **No usamos accuracy:** el constante ya acierta 88%.
- **No rebalanceamos clases:** las métricas son de ordenamiento.
- **Intervalos de confianza:** bootstrap de hogares del test (500 remuestras).

## 4. Punto de partida: constante y logit básico
- **Constante:** a todos la misma probabilidad. AUC 0,5 y 11,3% de Y=0 en cualquier top.
- **Logit básico:** 5 variables que cualquiera elegiría (sexo, edad, educación, tiempo buscando y región).
  - **AUC 0,675.** En el top 20%, 4,2% de Y=0: menos de la mitad que el azar.
  - **Coeficientes con sentido:** las mujeres tienen más riesgo; NOA, Cuyo y Pampeana más que GBA; buscar hace más de un año suma riesgo; a más educación, menos riesgo.
  - Es el **piso de sentido común** que el ML tiene que superar.

## 5. ¿El ML mejora? Random forest y XGBoost
Con las 133 X:

| Modelo | AUC test (CV) | % Y=0 top 10% | **top 20%** | top 30% |
|---|---|---|---|---|
| Constante | 0,500 | 11,3% | 11,3% | 11,3% |
| Logit básico | 0,675 | 1,3% | 4,2% | 5,8% |
| Random forest (`sqrt`, hoja mín. 20) | 0,731 (0,691) | 3,2% | 3,8% | 4,3% |
| XGBoost (lr 0,1, profundidad 1, 100 árboles) | 0,727 (0,689) | 2,6% | 2,9% | 4,1% |

- **Los árboles mejoran el AUC en ~5,5 puntos.** La diferencia entre RF y XGBoost es ruido.
- **El top 10% no distingue entre modelos:** la punta de más riesgo es "fácil" y todos quedan cerca de 0. Por eso elegimos con el AUC.
- **La grilla de XGBoost:** la primera eligió los valores más simples, en el borde. La ampliamos y la CV eligió **profundidad 1**, el mínimo posible.
- **Mejor árbol para interpretar: RF.** Empatan en CV, y el RF puede capturar interacciones; el XGBoost de profundidad 1, no.

## 6. ¿Qué aprendió el modelo?
**Importancia por permutación (RF):** cuánto cae el AUC si se desordena cada variable. Agrupada por bloques:

| Bloque | Variables (puesto) |
|---|---|
| **Último empleo** | tamaño de la empresa del último empleo `PP11C` (1º), obra social `CH08` (7º), aportes en el último empleo `PP11N` (9º) |
| **Educación** | `NIVEL_ED` (2º), `CH12` (3º) |
| **Lugar** | `REGION` (5º), `AGLOMERADO` (13º) |
| **Pobreza del hogar** | combustible para cocinar `II8` (4º), cielorraso `IV5` (11º), formales en el hogar `n_formales_hogar` (15º) |
| **Búsqueda** | bolsas de empleo `PP02C6` (6º), mandar CV `PP02C2` (12º), tiempo buscando `PP10A` (14º) |
| **Sexo** | `CH04` (8º) |
| **Otras ocupaciones** | ingresos por changas u otras ocupaciones `TOT_P12` (10º) |

- **Mensaje:** lo que más predice es **el pasado laboral formal y la educación**, después el lugar y la pobreza del hogar.
- **Coincide con la bibliografía:** el tamaño de la empresa es la variable 1 en Alvarez (2025); el método de búsqueda es lo que destacan Staudt y Heredia (2021).
- **Cuidado:** las caídas son chicas (0,002 a 0,012). Ninguna variable domina, y las variables correlacionadas se reparten la importancia.

**PDP (partial dependence plots):** cómo cambia el riesgo predicho al mover una variable, dejando todo lo demás igual.

| Variable | Forma | Efecto |
|---|---|---|
| Educación | Plana hasta secundaria incompleta; baja al terminar la secundaria y sobre todo con superior completo | ~4,5 pp |
| Tamaño de la empresa del último empleo | Cae fuerte entre microemprendimiento (hasta 5 personas) y empresa de 41-100 | ~3,5 pp |
| Decil de ingreso | Más riesgo en los deciles bajos; baja del decil 5 al 8 | ~2,5 pp |
| Tiempo buscando | Casi plana | ~0,5 pp |

## 7. ¿Hay interacciones? (nuestro aporte)
- **Evidencia indirecta:** XGBoost con profundidad 1 (un corte por árbol, así que **no puede usar interacciones**) predice igual que el RF (CV 0,689 contra 0,691). Con profundidad 2 dio peor (0,678).
- **Evidencia directa: H² de Friedman sobre el RF.** **85% de la predicción son efectos principales y 15% interacciones.** En el paper del profesor (accidentes en Ecuador) era 51/49.
- **Ningún par se destaca:**

| Par | H² |
|---|---|
| Obra social × sexo | 0,007 |
| Nivel educativo cursado × región | 0,006 |
| Tamaño de la empresa del último empleo × obra social | 0,005 |
| Educación × región | 0,004 |
| Obra social × aportes en el último empleo | 0,003 |

  Una interacción "chica pero visible" sería 0,05 o más; "moderada", desde 0,1.
- **Aporte:** los antecedentes sobre empleo en Argentina no miden interacciones. Encontramos que **los factores actúan principalmente por separado**, y eso habilita un formulario simple.

## 8. El formulario
Logits con las variables más importantes del RF, simplificadas como preguntas:

| Modelo | Variables | AUC | % Y=0 top 20% |
|---|---|---|---|
| Logit final | 10 del top del RF | 0,718 | 4,5% |
| **Logit combinado** | **las 10 + edad + tiempo buscando = 12** | **0,723** | **3,2%** |
| Elastic net sobre el combinado | las mismas 12, penalizadas | 0,723 | 3,2% |

- **Las 12 preguntas del combinado:**
  - tamaño de la empresa del último empleo;
  - educación;
  - gas de red;
  - región;
  - se anotó en bolsas de empleo;
  - obra social;
  - sexo;
  - aportes en el último empleo;
  - ingresos de otras ocupaciones;
  - cielorraso;
  - edad;
  - tiempo buscando.
- **Recupera ~86% de la ganancia del RF** sobre el logit básico, con 12 preguntas en lugar de 133 variables.
- **El elastic net da igual que el logit sin penalizar:** no hay sobreajuste, y se usa el logit, que tiene coeficientes legibles. El elastic net baja el tiempo de búsqueda, coherente con su PDP plano.

## 9. ¿Las diferencias son reales? Bootstrap
| Modelo | AUC [IC 95%] | % Y=0 top 20% [IC 95%] |
|---|---|---|
| Logit básico | 0,675 [0,635; 0,716] | 4,2% [1,6%; 6,4%] |
| Random forest | 0,731 [0,691; 0,766] | 3,8% [1,6%; 6,1%] |
| XGBoost | 0,728 [0,691; 0,765] | 2,9% [1,3%; 4,8%] |
| Logit final | 0,718 [0,679; 0,755] | 4,5% [2,6%; 6,8%] |
| **Logit combinado** | **0,723 [0,685; 0,759]** | **3,2% [1,6%; 4,9%]** |
| Elastic net | 0,723 [0,685; 0,759] | 3,2% [1,6%; 5,2%] |

- **RF − logit básico: +0,056 [+0,018; +0,091].** No incluye 0: **el ML mejora de verdad.**
- **RF − logit combinado: +0,008 [−0,017; +0,033].** Incluye 0: **el formulario no es peor que el RF.**
- **Top 20%:** todos muy por debajo del azar (11,3%), con intervalos que se superponen. Todos sirven a la oficina.

## 10. Cierre
- **Para la oficina:** con 12 preguntas, en el 20% que priorizaría solo ~3% se iba a formalizar igual, contra 11% al azar.
- **Robustez: entrenar desde 2016.** Mismo test; train 2016T2–2023T2. Panel de 17.434 personas.

| Train | Personas (Y=0) | Logit básico | Random forest | Logit combinado |
|---|---|---|---|---|
| Post pandemia (2022T1–2023T2) | 2.319 (296) | 0,676 | 0,732 | 0,723 |
| Desde 2016, sin pandemia | 8.487 (1.060) | 0,691 | 0,730 | 0,731 |
| Desde 2016, con pandemia | 14.338 (1.706) | 0,692 | 0,731 | 0,733 |

- **Con 3 a 6 veces más casos, el AUC en test no cambia.** RF: −0,003 [−0,020; +0,016]; combinado: +0,008 [−0,008; +0,023] (bootstrap por hogar).
- **Las conclusiones se mantienen:** RF − básico = +0,039 [+0,010; +0,066]; RF − combinado = −0,001 [−0,023; +0,021].
- **El techo está en la información de la EPH, no en la cantidad de datos.** Quedarse con post pandemia no le cuesta nada al trabajo.
- En top 20%, todos los modelos quedan entre 2,6% y 4,2%.
- Lo corrí aparte, sin tocar los notebooks: `panel_anual_v2` con `ANIO_DESDE = 2016` y `modelos_v2` (RF, logit básico, logit final y combinado). "Sin pandemia" excluye a quienes tienen t o t+4 en 2020–2021.
- **Limitaciones:**
  - pocos eventos (300 Y=0 en train), aunque con 1.700 el resultado no cambia;
  - AUC ~0,72: la EPH no mide redes, motivación ni historia laboral completa;
  - asociaciones, no causas.
- **Trabajo futuro:**
  - actividad económica (EMAE) para calibrar, con el panel desde 2016;
  - tabla por quintiles de riesgo (opcional, pendiente).

## Qué va a las slides (~14)
| Bloque | Slides | Contenido |
|---|---|---|
| Problema y datos (secciones 1-2) | 3-4 | Oficina, Y, tasa base, panel y split |
| Métricas (3) | 1 | AUC contra top 20% |
| Resultados (4-5) | 2 | Tabla de modelos; árboles contra logit básico |
| Interpretación (6) | 2 | Importancia por bloques; PDP |
| Interacciones (7) | 1 | XGBoost con profundidad 1 = RF; H² 85/15 contra 51/49 del paper; mapa de calor |
| Formulario y bootstrap (8-9) | 2 | Las 12 preguntas; intervalos y diferencias |
| Cierre (10) | 1 | Mensaje, limitaciones, trabajo futuro |

---

## Apéndice A: detalles técnicos
**Parámetros vs. hiperparámetros:**
- **Parámetros:** lo que el modelo aprende de los datos (cortes y hojas de los árboles, coeficientes del logit).
- **Hiperparámetros:** las reglas fijadas antes de entrenar. En RF son `min_samples_leaf` y `max_features`; en XGBoost, `max_depth`, `learning_rate` y `n_estimators`. La grilla la elegimos nosotros; cuál gana lo decide la CV.

**La secuencia, igual para cada modelo:**
1. **En train, con CV (`GridSearchCV`):** en cada combinación de la grilla, el modelo aprende con 4 folds y se evalúa en el 5to, rotando 5 veces. Gana el mejor AUC promedio.
2. **En train completo:** con esos hiperparámetros, aprende los parámetros definitivos.
3. **En test:** solo predice, y se calculan las métricas.

**Importancia por permutación contra PDP:**

| | Importancia por permutación | PDP |
|---|---|---|
| Pregunta | **¿Cuánto** importa? | **¿Cómo** afecta? |
| Qué hace | Desordena la variable y mira cuánto cae el AUC | Fija la variable en cada valor y promedia la predicción |
| ¿Dice la dirección? | No | Sí |

**Limpieza de las X:** de 336 columnas a 133. Se sacan identificadores, pesos, texto libre (`*_ESP`), códigos crudos (`*_COD`) y columnas con más de 50% de faltantes o constantes en train.

**Recodificación de códigos EPH:**
- **El problema:** los árboles leen los códigos como números ordenados. En la primera corrida, "sin instrucción" (7) aparecía con el riesgo de un universitario, y "no sabe" (99) como la empresa más grande.
- **La solución:** sin instrucción → 0; "no sabe" y "sin dato" (9, 99, 12) → faltante.
- **El efecto:** los PDP quedaron bien y las métricas casi no cambiaron.

**Variables del hogar agregadas al panel:** `n_ocupados_hogar`, `n_formales_hogar` y `jefe_formal`, calculadas con la base individual de t, sin filtración.

## Apéndice B: preguntas probables de la defensa
**¿Por qué la CV está agrupada por hogar?**
- Algunos hogares tienen varios desocupados, por ejemplo hermanos, que comparten X y destinos.
- Sin agrupar, uno queda en entrenamiento y otro en evaluación, el modelo "reconoce" el hogar y el AUC de CV se infla.
- Agrupando, todo el hogar cae en el mismo fold, como en la vida real.
- Entre train y test no hace falta: el split temporal ya separa los hogares.

**¿Por qué el AUC de test (0,73) es mayor que el de CV (0,69)?**
- Ruido: cada fold tiene ~60 Y=0 y test tiene 176.
- El test puede ser un período más fácil.
- Lo preocupante sería lo contrario, porque indicaría sobreajuste.

**¿Por qué cambiaron la métrica central del top 10% al AUC?**
- El logit básico ya bajó el top 10% a 1,3% (2 de ~156 personas) con un AUC de solo 0,675.
- La punta de más riesgo es fácil: todos los modelos quedan cerca de 0, y son muy pocas personas.

**¿Por qué no un LASSO con todas las variables?**
- Lo no lineal aporta poco (XGBoost con profundidad 1 = RF).
- En la corrida exploratoria dio AUC 0,706.

**¿Por qué no un split 70/30 aleatorio?**
- Mezclaría pasado y futuro, y hogares entre train y test.
- El temporal simula el uso real.

**¿Por qué no incluyeron el EMAE (actividad económica)?**
- Es igual para todos en un mismo trimestre, así que no ayuda a ordenar y el AUC casi no cambiaría.
- Train tiene solo 6 trimestres: hay riesgo de una relación espuria.
- El test incluye la recesión de 2024, que habría que extrapolar.
- En Alvarez (2025), el PBI tiene importancia mínima (gain 0,01).
- El mercado local ya lo capturan `REGION` y `AGLOMERADO`.
- Queda como trabajo futuro con el panel desde 2016.

**¿Por qué no rebalancear clases?**
- Las métricas son de ordenamiento, y rebalancear no cambia el orden.
- Además, distorsiona las probabilidades.

**¿Por qué las comparaciones y elecciones se hacen en CV y no en test?**
- El test es la parte de los datos que se dejó oculta: vale porque el modelo nunca la vio. En nuestro caso, además, es posterior en el tiempo, así que se parece al uso real con desocupados nuevos.
- Si se usa el test para elegir modelos o hiperparámetros, deja de estar oculto. Gana la opción que mejor le pegó a esas 1.562 personas, en parte por suerte (solo hay 176 Y=0), y el AUC reportado queda inflado.
- Por eso todo se decide dentro de train con CV: hiperparámetros, profundidad 1 de XGBoost y RF como árbol para interpretar. El test se mira una vez al final, para reportar y comparar modelos ya terminados, sin ajustar nada.

**¿Por qué XGBoost con profundidad 1 no puede usar interacciones?**
- Cada árbol hace un solo corte sobre una sola variable. La suma de 100 árboles queda como riesgo = f(educación) + g(región) + h(sexo) + …: un modelo aditivo.
- Una interacción ("terminar la secundaria ayuda más en GBA que en el NOA") necesita preguntar dos cosas en cadena dentro del mismo árbol, es decir, al menos profundidad 2.
- La CV podía elegir profundidad 2 o más y eligió 1. Ese modelo predice igual que el RF (AUC test 0,727 contra 0,731; CV 0,689 contra 0,691), así que las interacciones no aportan.

**¿Por qué se excluye un período entre train y test?**
- Ejemplo: Ana está desocupada en 2023T1 (train) y su Y se conoce en 2024T1. Beto está en 2024T1 (excluido) y su Y se conoce en 2025T1. Carla llega en 2024T3, que es el primer trimestre del test.
- Cuando la oficina tiene que predecir a Carla, ya sabe qué le pasó a Ana, pero no a Beto: su resultado todavía no ocurrió.
- Entrenar con Beto sería usar información del futuro (filtración). Por eso se excluye t = 2023T3–2024T2.

**¿El AUC no es lo mismo que accuracy?**
- No. Accuracy usa un corte, clasifica a todos y cuenta aciertos. Con 88% de Y=1, decir "nadie se formaliza" ya acierta 88%.
- El AUC no usa corte: es la probabilidad de que el modelo le dé más riesgo a alguien que no se formaliza que a alguien que sí. El modelo que dice "nadie se formaliza" da AUC 0,5.
- Accuracy mide si acierta la etiqueta; el AUC mide si ordena bien, que es lo que le sirve a la oficina.

**¿Qué métrica es el % de Y=0 en el top 20%?**
- Es la precisión en el top 20% (precision@k) expresada como su complemento: entre los que la oficina priorizaría, la proporción que se iba a formalizar igual.
- Se muestra así porque se lee mejor: ~3 de cada 100 con el combinado, contra 11 al azar. En precisión sería 96,8% contra 88,7%.
- No es recall, que era la métrica del checkpoint.

**¿Por qué 5 folds y no 10, como decía el checkpoint?**
- Train tiene 300 Y=0: con 10 folds, cada uno queda con ~30 y el AUC de validación se vuelve muy ruidoso.
- La CV solo elige hiperparámetros y la grilla da resultados parejos: con 10 lo más probable es que elija lo mismo.
- El test no depende de K, y la robustez desde 2016 muestra que ni con mucho más datos cambia el AUC.

**¿Por qué no usar el panel desde 2003?**
- Ampliar a 2016 (6 veces más casos) no cambió el AUC en test: el techo está en lo que mide la EPH.
- En 2016 cambia el formato del `CODUSU`, y faltan las bases de 2015T3 a 2016T1.
- Los datos de 2007–2015 son del período de la intervención del INDEC, con calidad cuestionada.
- El mercado laboral de 2003–2007, a la salida de la crisis, es muy distinto: entrenar con eso probablemente empeore la predicción de 2024–2025.
