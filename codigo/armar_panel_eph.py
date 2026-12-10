# -*- coding: utf-8 -*-
"""
ARMAR EL PANEL DE TRANSICIONES TRIMESTRALES DE LA EPH
======================================================

Qué hace este script, paso a paso:

  1. Busca todas las bases INDIVIDUALES trimestrales de la EPH en CARPETA_BASES
     (cualquier archivo .txt o .csv cuyo nombre contenga "individual").
     El año y el trimestre se leen de las columnas ANO4 y TRIMESTRE de cada
     archivo, no del nombre, porque el INDEC cambió la forma de nombrarlos.

  2. Recorre el calendario trimestre por trimestre. Para cada par de
     trimestres CONSECUTIVOS (t, t+1), incluido el 4T de un año con el 1T del
     siguiente, une las dos bases con un inner join por la llave de persona:
         CODUSU + NRO_HOGAR + COMPONENTE
     Si falta alguno de los dos trimestres (por ejemplo 2015-3T a 2016-1T, que
     el INDEC no publicó), ese par se saltea: no unimos trimestres que no son
     consecutivos.

  3. Se queda con los DESOCUPADOS (ESTADO == 2) de 18 a 64 años en t, y
     descarta los "falsos matches": la persona tiene que tener el mismo sexo
     (CH04) en t y en t+1, y su edad en t+1 tiene que estar entre la edad de t
     y la edad de t + 2.

  4. Arma la variable a predecir Y (ver la definición más abajo).

  5. Conserva todas las variables de t con el sufijo "_t" (son las X), el id
     de persona, el período t y la ponderación de t.

  6. Apila todas las transiciones y guarda el resultado en
     /mnt/project-files/panel/, junto con un reporte.

Por qué así (la lógica del panel de la EPH)
-------------------------------------------
La EPH tiene un esquema de rotación 2-2-2: un hogar responde dos trimestres
seguidos, sale dos trimestres y vuelve a responder otros dos. Por eso, entre
dos trimestres consecutivos se repite más o menos el 50% de la muestra, y una
misma persona aporta como máximo 2 transiciones de un trimestre al siguiente
(entrevista 1 → 2 y entrevista 3 → 4).

Definición de Y
---------------
    Y = 0  si en t+1 la persona tiene un empleo ASALARIADO FORMAL, es decir:
              ESTADO   == 1   (ocupado)
              CAT_OCUP == 3   (obrero o empleado, o sea asalariado)
              PP07H    == 1   (en ese trabajo le hacen descuento jubilatorio)
    Y = 1  en cualquier otro caso: sigue desocupado, pasó a inactivo, consiguió
           un empleo asalariado sin descuento jubilatorio (informal), o
           trabaja como cuenta propia o patrón.

Ojo: un cuentapropista con monotributo cuenta como Y = 1, porque la EPH no
pregunta el descuento jubilatorio a los no asalariados. Es una decisión para
discutir en la defensa.

Las personas con ESTADO == 0 en t+1 (entrevista individual no realizada) se
DESCARTAN: no sabemos qué les pasó, así que no podemos armar su Y.

Sobre la ponderación
--------------------
Se guarda PONDERA de t como "ponderacion". Es el peso transversal del
trimestre t, no un peso de panel (el INDEC no publica uno), así que expande a
la población de desocupados de t pero no corrige que las personas que no
volvieron a ser encuestadas puedan ser distintas de las que sí.

Cómo correrlo
-------------
    python armar_panel_eph.py

Los filtros de años y de pandemia están en la sección PARÁMETROS de abajo.
"""

from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

# =============================================================================
# PARÁMETROS (lo que se puede cambiar sin tocar el resto del código)
# =============================================================================

# Rutas relativas a la raíz del repo (este archivo está en codigo/).
RAIZ = Path(__file__).resolve().parent.parent
CARPETA_BASES = RAIZ / "bases" / "individual"   # donde están las bases individuales del INDEC
CARPETA_SALIDA = RAIZ / "output"   # donde se guarda el panel

# Rango de años de t (el trimestre de partida de la transición).
ANIO_DESDE = 2003
ANIO_HASTA = 2026

# Pandemia: las transiciones cuyo t o t+1 caen en estos trimestres llevan
# pandemia = 1. Si EXCLUIR_PANDEMIA es True, además se sacan del panel.
# Por defecto NO se sacan, así el panel queda completo y se filtra después.
EXCLUIR_PANDEMIA = False
TRIMESTRES_PANDEMIA = [(2020, 1), (2020, 2), (2020, 3), (2020, 4),
                       (2021, 1), (2021, 2), (2021, 3), (2021, 4)]

EDAD_MIN = 18
EDAD_MAX = 64
TOLERANCIA_EDAD = 2   # en t+1 la edad puede ser como máximo edad_t + 2

# Llave que identifica a una persona a lo largo del panel.
LLAVE = ["CODUSU", "NRO_HOGAR", "COMPONENTE"]

# Variables de t+1 que necesitamos (para la Y y para el chequeo de consistencia).
VARIABLES_T1 = ["ESTADO", "CAT_OCUP", "PP07H", "CH04", "CH06"]

# Columnas que siempre son texto (no se convierten a número).
COLUMNAS_TEXTO = {"CODUSU", "MAS_500", "REGION_TXT"}


# =============================================================================
# 1. ENCONTRAR Y LEER LAS BASES
# =============================================================================

def leer_csv_eph(ruta, nrows=None):
    """Lee un archivo de la EPH separado por ';' con todas las columnas como
    texto. Prueba primero utf-8 y, si falla, latin-1 (las bases viejas usan
    latin-1 por las tildes y las eñes)."""
    for codificacion in ("utf-8", "latin-1"):
        try:
            return pd.read_csv(ruta, sep=";", dtype=str, nrows=nrows,
                               encoding=codificacion, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"No se pudo leer {ruta} ni en utf-8 ni en latin-1")


def normalizar_nombres(df):
    """Pasa los nombres de columna a MAYÚSCULAS y les saca espacios, comillas
    y el BOM. Entre años el INDEC alterna mayúsculas y minúsculas (por ejemplo
    'ch04' y 'CH04'), así que esto las hace comparables."""
    df.columns = [c.replace("﻿", "").strip().strip('"').upper()
                  for c in df.columns]
    return df


def a_numero(serie):
    """Convierte una columna de texto a número. Acepta coma decimal (algunas
    bases usan '1234,5' en lugar de '1234.5')."""
    limpia = serie.str.strip().str.replace(",", ".", regex=False)
    limpia = limpia.replace({"": np.nan})
    return pd.to_numeric(limpia, errors="coerce")


def leer_base(ruta):
    """Lee una base individual completa y deja las columnas listas para usar:
    nombres normalizados, CODUSU sin espacios y el resto en número cuando la
    columna es numérica."""
    df = normalizar_nombres(leer_csv_eph(ruta))

    for col in df.columns:
        if col in COLUMNAS_TEXTO:
            df[col] = df[col].str.strip()
            continue
        convertida = a_numero(df[col])
        # Si todos los valores no vacíos se pudieron convertir, la columna es
        # numérica. Si no (por ejemplo, textos de ocupación), queda como texto.
        no_vacios = df[col].notna() & (df[col].str.strip() != "")
        if convertida[no_vacios].notna().all():
            df[col] = convertida
        else:
            df[col] = df[col].str.strip()
    return df


def periodo_de_archivo(ruta):
    """Devuelve (año, trimestre) leyendo las primeras filas del archivo."""
    muestra = normalizar_nombres(leer_csv_eph(ruta, nrows=50))
    if "ANO4" not in muestra.columns or "TRIMESTRE" not in muestra.columns:
        return None
    anio = a_numero(muestra["ANO4"]).dropna()
    trim = a_numero(muestra["TRIMESTRE"]).dropna()
    if anio.empty or trim.empty:
        return None
    return int(anio.mode()[0]), int(trim.mode()[0])


def encontrar_bases(carpeta):
    """Busca las bases individuales y arma un diccionario
    {(año, trimestre): ruta}."""
    candidatos = [p for p in carpeta.rglob("*")
                  if p.is_file()
                  and p.suffix.lower() in (".txt", ".csv")
                  and "individual" in p.name.lower()]
    bases = {}
    for ruta in sorted(candidatos):
        try:
            periodo = periodo_de_archivo(ruta)
        except Exception as error:   # archivo roto o con otro formato
            print(f"  [aviso] no pude leer {ruta.name}: {error}")
            continue
        if periodo is None:
            print(f"  [aviso] {ruta.name} no tiene ANO4/TRIMESTRE; lo salteo")
            continue
        if periodo in bases:
            print(f"  [aviso] {periodo} aparece dos veces: uso {bases[periodo].name}"
                  f" e ignoro {ruta.name}")
            continue
        bases[periodo] = ruta
    return bases


# =============================================================================
# 2. CALENDARIO
# =============================================================================

def trimestre_siguiente(anio, trim):
    """El trimestre que sigue en el calendario (4T → 1T del año siguiente)."""
    return (anio + 1, 1) if trim == 4 else (anio, trim + 1)


def etiqueta(anio, trim):
    return f"{anio}T{trim}"


# =============================================================================
# 3. ARMAR UNA TRANSICIÓN t → t+1
# =============================================================================

def armar_transicion(base_t, base_t1, periodo_t, periodo_t1):
    """Une la base de t con la de t+1 y devuelve las transiciones de los
    desocupados de t, junto con un diccionario de conteos para el reporte."""
    conteo = {"periodo_t": etiqueta(*periodo_t),
              "periodo_t1": etiqueta(*periodo_t1)}

    # --- Desocupados de 18 a 64 en t ---------------------------------------
    desocupados = base_t[(base_t["ESTADO"] == 2)
                         & base_t["CH06"].between(EDAD_MIN, EDAD_MAX)].copy()
    conteo["desocupados_t"] = len(desocupados)

    # La llave tiene que ser única dentro de un trimestre. Si hay duplicados
    # (no debería), los sacamos para no multiplicar filas en el merge.
    desocupados = desocupados.drop_duplicates(subset=LLAVE, keep=False)
    t1 = base_t1[LLAVE + VARIABLES_T1].drop_duplicates(subset=LLAVE, keep=False)

    # --- Renombrar: X de t con sufijo _t, variables de t+1 con sufijo _t1 ----
    desocupados = desocupados.rename(
        columns={c: f"{c}_t" for c in desocupados.columns if c not in LLAVE})
    t1 = t1.rename(columns={c: f"{c}_t1" for c in VARIABLES_T1})

    # --- Inner join: solo quedan los que aparecen en los dos trimestres -----
    panel = desocupados.merge(t1, on=LLAVE, how="inner", validate="one_to_one")
    conteo["encontrados_t1"] = len(panel)

    # --- Chequeo de consistencia (descarta falsos matches) -----------------
    mismo_sexo = panel["CH04_t"] == panel["CH04_t1"]
    edad_ok = ((panel["CH06_t1"] >= panel["CH06_t"])
               & (panel["CH06_t1"] <= panel["CH06_t"] + TOLERANCIA_EDAD))
    conteo["descartados_inconsistentes"] = int((~(mismo_sexo & edad_ok)).sum())
    panel = panel[mismo_sexo & edad_ok]

    # --- Sin entrevista individual en t+1: no sabemos la Y -----------------
    sin_entrevista = panel["ESTADO_t1"].isna() | (panel["ESTADO_t1"] == 0)
    conteo["descartados_sin_entrevista_t1"] = int(sin_entrevista.sum())
    panel = panel[~sin_entrevista].copy()

    # --- Variable a predecir -----------------------------------------------
    formal_t1 = ((panel["ESTADO_t1"] == 1)
                 & (panel["CAT_OCUP_t1"] == 3)
                 & (panel["PP07H_t1"] == 1))
    panel["Y"] = (~formal_t1).astype(int)

    # Estado en t+1 en palabras, útil para describir la muestra.
    panel["destino_t1"] = np.select(
        [formal_t1,
         (panel["ESTADO_t1"] == 1) & (panel["CAT_OCUP_t1"] == 3),
         panel["ESTADO_t1"] == 1,
         panel["ESTADO_t1"] == 2,
         panel["ESTADO_t1"] == 3],
        ["asalariado_formal", "asalariado_informal", "ocupado_no_asalariado",
         "desocupado", "inactivo"],
        default="otro")

    # --- Identificadores y período -------------------------------------------
    panel["id_persona"] = (panel["CODUSU"].astype(str) + "_"
                           + panel["NRO_HOGAR"].astype("Int64").astype(str) + "_"
                           + panel["COMPONENTE"].astype("Int64").astype(str))
    panel["anio_t"], panel["trimestre_t"] = periodo_t
    panel["periodo_t"] = etiqueta(*periodo_t)
    panel["periodo_t1"] = etiqueta(*periodo_t1)
    panel["ponderacion"] = panel["PONDERA_t"]
    panel["pandemia"] = int(periodo_t in TRIMESTRES_PANDEMIA
                            or periodo_t1 in TRIMESTRES_PANDEMIA)

    conteo["transiciones"] = len(panel)
    conteo["tasa_Y"] = panel["Y"].mean() if len(panel) else np.nan

    # Ordenar: primero identificadores y Y, después las X de t.
    primeras = ["id_persona", "periodo_t", "periodo_t1", "anio_t", "trimestre_t",
                "ponderacion", "pandemia", "Y", "destino_t1"]
    resto = [c for c in panel.columns if c not in primeras]
    return panel[primeras + resto], conteo


# =============================================================================
# 4. PROGRAMA PRINCIPAL
# =============================================================================

def main():
    print(f"Buscando bases individuales en {CARPETA_BASES} ...")
    bases = encontrar_bases(CARPETA_BASES)
    if not bases:
        sys.exit("No encontré ninguna base individual. Revisá CARPETA_BASES.")
    periodos = sorted(bases)
    print(f"Encontré {len(periodos)} trimestres, de {etiqueta(*periodos[0])}"
          f" a {etiqueta(*periodos[-1])}.\n")

    transiciones, conteos, salteados = [], [], []
    cache = {}   # guardamos solo la última base leída, para no leer dos veces

    for periodo_t in periodos:
        periodo_t1 = trimestre_siguiente(*periodo_t)

        # Filtros de muestra (por el año de t y por la pandemia).
        if not (ANIO_DESDE <= periodo_t[0] <= ANIO_HASTA):
            continue
        if periodo_t1 not in bases:
            salteados.append(f"{etiqueta(*periodo_t)} → {etiqueta(*periodo_t1)}")
            continue
        en_pandemia = (periodo_t in TRIMESTRES_PANDEMIA
                       or periodo_t1 in TRIMESTRES_PANDEMIA)
        if EXCLUIR_PANDEMIA and en_pandemia:
            continue

        base_t = cache.get(periodo_t)
        if base_t is None:
            base_t = leer_base(bases[periodo_t])
        base_t1 = leer_base(bases[periodo_t1])
        cache = {periodo_t1: base_t1}   # la base de t+1 será la de t en la vuelta siguiente

        # Chequeo de que estén las columnas que usamos (por si un año viene
        # con otro nombre de variable).
        faltan = ([f"{c} en t" for c in LLAVE + VARIABLES_T1 + ["PONDERA"]
                   if c not in base_t.columns]
                  + [f"{c} en t+1" for c in LLAVE + VARIABLES_T1
                     if c not in base_t1.columns])
        if faltan:
            print(f"  [aviso] {etiqueta(*periodo_t)}: faltan columnas {faltan}; lo salteo")
            continue

        panel, conteo = armar_transicion(base_t, base_t1, periodo_t, periodo_t1)
        transiciones.append(panel)
        conteos.append(conteo)
        print(f"  {conteo['periodo_t']} → {conteo['periodo_t1']}: "
              f"{conteo['desocupados_t']:>5} desocupados en t, "
              f"{conteo['transiciones']:>5} transiciones válidas, "
              f"Y = {conteo['tasa_Y']:.1%}")

    if not transiciones:
        sys.exit("No se armó ninguna transición.")

    # --- Apilar todo -----------------------------------------------------------
    panel = pd.concat(transiciones, ignore_index=True, sort=False)
    # Las columnas de texto se guardan como texto para que el parquet no falle
    # si una variable cambió de tipo entre años.
    for col in panel.columns:
        if panel[col].dtype == object:
            panel[col] = panel[col].astype("string")

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    try:
        ruta = CARPETA_SALIDA / "panel_transiciones.parquet"
        panel.to_parquet(ruta, index=False)
    except ImportError:   # sin pyarrow, guardamos csv comprimido
        ruta = CARPETA_SALIDA / "panel_transiciones.csv.gz"
        panel.to_csv(ruta, index=False)
    pd.DataFrame(conteos).to_csv(CARPETA_SALIDA / "conteos_por_trimestre.csv",
                                 index=False)

    # --- Reporte -----------------------------------------------------------
    por_anio = panel.groupby("anio_t").agg(
        transiciones=("Y", "size"),
        tasa_Y=("Y", "mean"),
        tasa_Y_ponderada=("Y", lambda y: np.average(
            y, weights=panel.loc[y.index, "ponderacion"])),
    )
    filas_por_persona = panel["id_persona"].value_counts().value_counts().sort_index()
    destinos = panel["destino_t1"].value_counts(normalize=True)

    lineas = [
        "REPORTE DEL PANEL DE TRANSICIONES (desocupados de 18 a 64 en t)",
        "=" * 64,
        f"Archivo: {ruta}",
        f"Transiciones: {len(panel):,}   Personas: {panel['id_persona'].nunique():,}",
        f"Tasa base de Y (no consigue empleo formal en t+1): "
        f"{panel['Y'].mean():.1%} sin ponderar, "
        f"{np.average(panel['Y'], weights=panel['ponderacion']):.1%} ponderada",
        "",
        "Por año de t:",
        por_anio.to_string(float_format=lambda x: f"{x:.3f}"),
        "",
        "Filas por persona (cuántas personas aportan 1, 2, ... transiciones):",
        filas_por_persona.to_string(),
        "",
        "Destino en t+1:",
        destinos.to_string(float_format=lambda x: f"{x:.1%}"),
        "",
        "Pares salteados porque falta el trimestre siguiente:",
        ", ".join(salteados) if salteados else "ninguno",
    ]
    reporte = "\n".join(lineas)
    (CARPETA_SALIDA / "reporte_panel.txt").write_text(reporte, encoding="utf-8")
    print("\n" + reporte)


if __name__ == "__main__":
    main()
