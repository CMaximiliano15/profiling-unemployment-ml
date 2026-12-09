# Revisión de literatura

## 1. Staudt y Heredia (2021): el antecedente más cercano
*Predicción de la probabilidad de inserción ocupacional de los desocupados en Argentina (2003-2019).* Visión de Futuro, 25(2), 1-21.

**Qué hacen:**
- Usan la EPH de 2003 a 2019, con desocupados de 15 a 59 años en t (15.268 observaciones). Las X son solo de t.
- Siguen a cada persona hasta su último trimestre observado, en el año siguiente.
- **Y:** conseguir **cualquier** empleo (transición del desempleo al empleo).
- **Modelos:** logit, ridge y LASSO (glmnet, λ por CV de 10 folds).
- **Evaluación:** accuracy con corte en 0,5 y matrices de confusión. El split es aleatorio 80/20, más una cohorte por año como validación.

**Resultados:**
- La accuracy es de 65-71% y casi igual entre modelos. LASSO mejora muy poco al logit.
- Los modelos casi nunca predicen la clase chica: aciertan solo el 1-12% de los que no consiguen empleo.
- **Predictores:**
  - las mujeres tienen menos chances, y las casadas todavía menos;
  - más tiempo buscando o más tiempo desde el último trabajo bajan la probabilidad;
  - ser jefe o jefa de hogar la sube;
  - el método de búsqueda importa: contactos y entrevistas funcionan mejor que mandar CV o anotarse en bolsas de trabajo.
- Entre las X usan el **número de asalariados registrados del hogar**.

**Diferencias con nuestro trabajo:**

| | Staudt y Heredia | Nosotros |
|---|---|---|
| Y | Cualquier empleo | **Empleo formal** |
| Inactividad | No la contemplan (lo reconocen en la nota 16) | Cuenta como "no se formalizó" |
| Métrica | Accuracy con corte 0,5 | **AUC** y % de Y=0 en el top k% |
| Split | Aleatorio | **Temporal y agrupado por hogar**, sin filtración |
| Modelos | Logit, ridge, LASSO | Más RF, XGBoost, H² de Friedman y PDP |

**Para la presentación:**
- Su problema con la accuracy (no detectan la clase chica) justifica que usemos AUC.
- Coinciden con nuestro logit básico: las mujeres y quienes buscan hace más tiempo tienen más riesgo.
- Respaldan haber sumado la situación laboral del hogar (`n_formales_hogar`).

## 2. Alvarez (2025): mismo objetivo, otra muestra
*Predicción del empleo formal en la Argentina aplicando algoritmos de aprendizaje automático.* 54 JAIIO, SIE 2025, pp. 168-179.

**Qué hace:**
- Usa la EPH de 2016 a 2024. Toma a **todas** las personas que siguen en el panel de un año al otro (~260 mil): ocupados, desocupados e inactivos.
- **Y:** estar en empleo formal en t+1. La tasa base es **43,5%**.
- Compara 7 modelos: logit, Naive Bayes, árbol, RF, XGBoost, SVM y redes neuronales.
- Los hiperparámetros salen de optimización bayesiana sobre el AUC. El split es aleatorio 70/30.
- Imputa con MICE y transforma las categóricas con WoE.

**Resultados:**
- **XGBoost:** AUC 0,916.
- **RF:** 0,912.
- **Logit:** 0,880.
- Las variables más importantes son el **tamaño de la empresa**, el ingreso real, el sector de actividad y el sector público. Todas son características del **empleo actual**.

**Diferencias con nuestro trabajo:**
- Él incluye a quienes **ya son formales en t**, así que buena parte de lo que predice es **persistencia**: el formal de hoy sigue siendo formal. Es lo que el profesor nos pidió evitar.
- Nosotros predecimos solo entre **desocupados**, que es el caso difícil y el que le importa a una oficina de empleo. Por eso nuestro AUC (~0,68-0,73) es más bajo. No es que el modelo sea peor: es otro problema.
- También usa AUC para optimizar y comparar, lo que respalda nuestra elección de métrica.

## 3. Profiling estadístico en servicios públicos de empleo
Sirve para justificar el enfoque de la "oficina" y el tamaño del grupo priorizado (top k%).

- **Irlanda (modelo PEX):** predice la probabilidad de seguir desempleado a 12 meses, que es muy parecido a nuestra Y. Ordena a los nuevos solicitantes con un puntaje de 1 a 100 en tres grupos. En promedio, **20% de alto riesgo**, 60% medio y 20% bajo (dato de 2015). El ESRI lo recalibró en 2022.
- **Estados Unidos (WPRS):** ordena a los beneficiarios del seguro de desempleo por riesgo de agotar el beneficio y los deriva a servicios en ese orden hasta llenar la capacidad de las oficinas. En 2002-2006 se derivó en promedio al **~15%** de los perfilados.
- **Austria (algoritmo AMS):** tres grupos según umbrales de probabilidad. El grupo de buen pronóstico (más de 66% de conseguir empleo) recibe menos apoyo, y el AMS planea concentrar recursos en el grupo medio.
- **OCDE (2019):** revisión comparada de herramientas de profiling. Los describe como instrumentos para dirigir los servicios más costosos a quienes tienen más riesgo.

**Decisión que sale de acá:** el **k principal es 20%**, el tamaño del grupo de alto riesgo en el sistema irlandés. El 10% y el 30% van como sensibilidad.

### Fuentes
- [Oireachtas (Irlanda), respuesta parlamentaria de 2015 sobre PEX](https://www.oireachtas.ie/en/debates/question/2015-12-17/82/)
- [ESRI: recalibración del modelo PEX](https://www.esri.ie/node/9222)
- [Washington ESD: Worker profiling and reemployment services](https://esd.wa.gov/node/189)
- [DOL: WPRS workgroup report](https://dol.gov/sites/dolgov/files/ETA/publications/wprswkgr.pdf)
- [Análisis del algoritmo AMS (Frontiers in Big Data, 2020)](https://frontiersin.org/articles/10.3389/fdata.2020.00005/pdf)
- [OCDE: Statistical profiling in public employment services](https://www.oecd.org/en/publications/statistical-profiling-in-public-employment-services_b5e5f16e-en.html)

## Nuestro aporte: medir interacciones
- **Ningún antecedente sobre empleo en Argentina mide interacciones:**
  - Staudt y Heredia usan modelos lineales (logit, ridge, LASSO) e interpretan coeficientes;
  - Alvarez usa XGBoost y RF, pero solo reporta importancia (gain, cover, frequency).
- **Nosotros aplicamos el H² de Friedman sobre el RF, como en el paper del profesor:**
  - **15% de la predicción viene de interacciones** y 85% de efectos principales. En accidentes de tránsito era 49/51.
  - Ningún par se destaca: el más fuerte tiene H² = 0,007.
  - Coincide con que un XGBoost sin interacciones (profundidad 1) predice igual que el RF.
- **Mensaje:** en la formalización de desocupados, los factores actúan principalmente por separado, a diferencia del caso de accidentes. Eso justifica que la herramienta para la oficina sea un formulario simple, un logit con efectos principales.

## 4. Paper del profesor (estrategia de interpretación)
Sarmiento Barbieri y coautores (2026), *Who's at risk on the road*, Journal of Safety Research.
- RF/GBM para predecir.
- **H² de Friedman y Popescu (2008)** para medir interacciones. En su caso, 51% son efectos principales y 49% interacciones.
- PDP de los pares más fuertes.
- Logit con esas interacciones, para tener coeficientes interpretables.
