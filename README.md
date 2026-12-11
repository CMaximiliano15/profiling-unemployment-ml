# Profiling estadístico de desocupados en Argentina

Damián Silva, Maximiliano Cardich y Lautaro Calcagno. Machine Learning, Maestría en Economía (UNLP).

Con el panel anual de la EPH, se predice qué desocupados **no** tendrán empleo formal un año después (`Y_formal = 1`). El objetivo es ordenarlos por riesgo, para que una agencia de empleo priorice su ayuda. Los modelos se comparan contra la regla que prioriza a los jóvenes de 18 a 24 años con hasta secundario completo.

## Estructura

```
codigo/
  panel_anual_v2.ipynb   1. Arma el panel: desocupados en t → empleo formal en t+4
  modelos_v2.ipynb       2. Modelos, métricas, bootstrap e interpretación
info_ad/
  metodologia_panel_anual_v2.md   Decisiones del panel (Y, llaves, filtros, período)
  revision_literatura.md          Antecedentes
presentacion/
  Calcagno_Cardich_Silva_Profiling_Desempleo.pdf   Filminas de la presentación final
  figuras/               Figuras de la presentación (las regenera modelos_v2)
requirements.txt         Dependencias con versiones fijas
bases/                   Bases de la EPH (no incluidas, ver abajo)
output/                  Panel y resultados (se generan al correr)
```

## Datos

Los microdatos de la EPH no se incluyen en el repositorio. Se descargan de la web del INDEC:
<https://www.indec.gob.ar/indec/web/Institucional-Indec-BasesDeDatos>

1. Bajar las bases **individuales** y de **hogar** de cada trimestre, en formato `.txt` (separado por `;`), desde 2022T1 hasta 2026T2 (para la robustez, desde 2016T1).
2. Descomprimirlas en cualquier lugar dentro de `bases/`; se buscan en subcarpetas.

El notebook identifica cada archivo por las columnas `ANO4` y `TRIMESTRE`, no por el nombre. El nombre solo tiene que contener `individual` o `hogar`, como en los archivos del INDEC (`usu_individual_T125.txt`, `usu_hogar_T125.txt`).

## Requisitos

Python 3.14 (versión con la que se obtuvieron los resultados). Desde la raíz del repo:

```
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` fija las versiones exactas. Los notebooks se pueden abrir con VS Code o con Jupyter (`pip install jupyter`).

## Cómo reproducir

Correr los notebooks en orden, de principio a fin:

1. **`codigo/panel_anual_v2.ipynb`** lee las bases de `bases/` y guarda `output/panel_anual_v2.csv.gz` y un reporte de los filtros. Para la robustez desde 2016, cambiar `ANIO_DESDE = 2016` en la celda de parámetros.
2. **`codigo/modelos_v2.ipynb`** lee el panel, hace el split temporal (train t = 2022T1–2023T2; test t = 2024T3–2025T2), elige hiperparámetros con CV agrupada por hogar y evalúa en test con bootstrap de hogares (500 réplicas). Guarda las tablas en `output/resultados_modelos_v2/` y las figuras en `presentacion/figuras/`.

Las semillas están fijas (`SEMILLA = 42`). El notebook de modelos tarda varios minutos, sobre todo por el bootstrap y el H² de Friedman.

## Métricas

- **PR-AUC con `Y = 0` (se formaliza) como clase positiva:** qué tan bien ordena el modelo. El azar da la tasa base, 0,113 en test.
- **% de `Y = 0` entre los priorizados:** cada modelo prioriza a la misma cantidad de personas que la regla (los 307 de mayor riesgo, el 19,7% de test). Mide la ayuda que va a personas que igual se iban a formalizar.
