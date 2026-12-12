# Profiling estadístico de desocupados en Argentina

Damián Silva, Maximiliano Cardich y Lautaro Calcagno. Machine Learning, Maestría en Economía (UNLP).

La pregunta es si, el día que una oficina de empleo recibe a un desocupado, se puede predecir si va a tener empleo formal dentro de un año. Para eso armamos un panel anual con la EPH: tomamos a los desocupados de 18 a 64 años en un trimestre y los buscamos en el mismo trimestre del año siguiente. La variable a predecir es `Y_formal`, que vale 1 si la persona no tiene empleo formal un año después.

Comparamos un logit simple, random forest y XGBoost contra lo que se suele hacer hoy: priorizar a los jóvenes de 18 a 24 años con hasta secundario completo. Después armamos un formulario de 11 preguntas con las variables más importantes, para ver si alcanza con lo que la persona declara al inscribirse.

## Qué hay en el repo

```
codigo/
  panel_anual_v2.ipynb   arma el panel (desocupados en t, empleo formal en t+4)
  modelos_v2.ipynb       modelos, métricas, bootstrap e interpretación
  descargar_bases_eph.R  baja las bases de la EPH a bases/ (opcional, en R)
presentacion/
  Calcagno_Cardich_Silva_Profiling_Desempleo.pdf   filminas de la presentación final
  figuras/               figuras de las filminas (las genera modelos_v2)
requirements.txt         librerías con las versiones que usamos
```

Las carpetas `bases/` y `output/` no están subidas: la primera es para las bases del INDEC y la segunda se crea sola al correr los notebooks.

## Datos

Los microdatos de la EPH no están en el repo. Se bajan de la página del INDEC:
<https://www.indec.gob.ar/indec/web/Institucional-Indec-BasesDeDatos>

Hay que bajar las bases individuales y de hogar de cada trimestre, en formato `.txt`, desde 2022T1 hasta 2026T2, y descomprimirlas dentro de una carpeta `bases/` en la raíz del repo. No importa si quedan en subcarpetas: el notebook las busca solo. Tampoco importa cómo se llamen, siempre que el nombre tenga `individual` o `hogar` (como los originales, `usu_individual_T125.txt`), porque el año y el trimestre se leen de adentro del archivo. Si en `bases/` hay trimestres posteriores a 2026T2, el notebook los ignora (parámetro `ULTIMO_T1`), así el panel es el mismo de las filminas.

También se pueden bajar con R. Desde la raíz del repo, `Rscript codigo/descargar_bases_eph.R` (o abrirlo en RStudio y hacer *Source*). Usa los paquetes `eph` y `data.table` (los instala si faltan), baja las bases individuales y de hogar de 2022T1 a 2026T2 a `bases/`, con los nombres del INDEC, y deja un registro en `bases/registro_descarga_eph.csv`. Lo corrimos con R 4.6.2, `eph` 1.0.2 y `data.table` 1.18.6.1. El paquete `eph` puede tomar las bases de una copia en su propio repositorio en lugar del sitio del INDEC, así que después de correr el panel hay que controlar que el reporte diga 5.461 personas.

## Instalación

Usamos Python 3.14. También lo corrimos con Python 3.15 en Windows y todas las cifras de las filminas dan igual. Desde la raíz del repo:

```
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Los notebooks se pueden abrir con VS Code o con Jupyter (`pip install jupyter`).

## Cómo correrlo

Primero `codigo/panel_anual_v2.ipynb` y después `codigo/modelos_v2.ipynb`, cada uno de principio a fin.

Desde la terminal, con Jupyter instalado, es lo mismo:

```
cd codigo
jupyter nbconvert --to notebook --execute --inplace panel_anual_v2.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 modelos_v2.ipynb
```

El primero lee las bases y guarda el panel en `output/panel_anual_v2.csv.gz`, junto con un reporte de cuántas personas se pierden en cada paso. Si se quiere el panel desde 2016, alcanza con cambiar `ANIO_DESDE = 2016` en la celda de parámetros (y bajar las bases desde 2016).

El segundo lee ese panel y hace todo lo demás:

- corta train (t = 2022T1-2023T2) y test (t = 2024T3-2025T2), dejando afuera el período del medio porque su Y cae dentro del test;
- elige los hiperparámetros con validación cruzada agrupada por hogar, solo en train;
- evalúa en test, con intervalos por bootstrap de hogares (500 réplicas);
- calcula la importancia por permutación, el H² de Friedman y los PDP.

Las tablas quedan en `output/resultados_modelos_v2/` y las figuras en `presentacion/figuras/`. Las semillas están fijas, así que tendría que dar lo mismo que en las filminas. En una computadora de 2 núcleos, `modelos_v2` tarda unos 4 minutos, sobre todo por el bootstrap y el H².

## Cómo medimos

Como casi 9 de cada 10 desocupados no consiguen empleo formal en un año, la accuracy no sirve. Elegimos los modelos con la PR-AUC, tomando como clase positiva a los que sí se formalizan, que son pocos. El azar da 0,113 en test.

Para la agencia miramos otra cosa: le damos a cada modelo el mismo cupo que la regla de jóvenes (307 personas, el 19,7% del test) y contamos cuántos de los priorizados se iban a formalizar igual. Con la regla son el 7,5%.

## Referencias

- Staudt y Heredia (2021). Predicción de la probabilidad de inserción ocupacional de los desocupados en Argentina (2003-2019). *Visión de Futuro*, 25(2), 1-21. Es el antecedente más cercano: también trabaja con desocupados de la EPH.
- Alvarez (2025). Predicción del empleo formal en la Argentina aplicando algoritmos de aprendizaje automático. *54 JAIIO, SIE 2025*, 168-179. Predice empleo formal sobre toda la población; coincidimos en que el tamaño de la empresa es de las variables más importantes.
- Sarmiento Barbieri y coautores (2026). Who's at risk on the road. *Journal of Safety Research*. Seguimos su estrategia de interpretación: random forest, H² de Friedman para las interacciones y PDP de los pares más fuertes.
- Friedman y Popescu (2008). Predictive learning via rule ensembles. *The Annals of Applied Statistics*, 2(3), 916-954. Es donde se define el estadístico H.
