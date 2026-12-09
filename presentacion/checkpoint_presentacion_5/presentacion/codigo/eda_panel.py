# -*- coding: utf-8 -*-
"""
Exploración descriptiva del panel de transiciones (Y_desempleo) para la
presentación del checkpoint.

Uso:
    python -I eda_panel.py <ruta_panel_csv> <carpeta_salida>

Lee panel_transiciones_Y_desempleo.csv (generado por armar_panel_eph_v2.ipynb)
y produce tablas (.csv/.txt) y figuras (.pdf/.png). Todo es descriptivo,
sobre la muestra completa: no hay estimación de modelos ni partición
entrenamiento/prueba.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUTA = Path(sys.argv[1])
SALIDA = Path(sys.argv[2])
SALIDA.mkdir(parents=True, exist_ok=True)

AZUL = "#257de0"     # Y_desempleo = 1
NARANJA = "#f47230"  # Y_desempleo = 0
TEXTO = "#191919"
TEXTO2 = "#666666"
GRILLA = "#e0e0e0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.edgecolor": TEXTO2, "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False,
})

df = pd.read_csv(RUTA, low_memory=False)
y = "Y_desempleo"
w = "ponderacion"
lineas = []


def tasa(sub):
    """Tasa de Y_desempleo sin ponderar y ponderada (PONDERA de t)."""
    return pd.Series({
        "n": len(sub),
        "pct_muestra": len(sub) / len(df),
        "tasa_Y": sub[y].mean(),
        "tasa_Y_pond": np.average(sub[y], weights=sub[w]),
    })


# ---------------------------------------------------------------------------
# 1. Resumen general
# ---------------------------------------------------------------------------
n = len(df)
personas = df["id_persona"].nunique()
filas_persona = df["id_persona"].value_counts().value_counts().sort_index()
filas_en_personas_2 = int((df["id_persona"].map(df["id_persona"].value_counts()) == 2).sum())
lineas += [
    f"Transiciones: {n}",
    f"Personas: {personas}",
    f"Columnas del panel: {df.shape[1]}",
    f"Períodos t distintos: {df['periodo_t'].nunique()} ({df['periodo_t'].min()} a {df['periodo_t'].max()})",
    f"Tasa Y_desempleo sin ponderar: {df[y].mean():.4f}",
    f"Tasa Y_desempleo ponderada: {np.average(df[y], weights=df[w]):.4f}",
    f"Tasa Y (sin empleo formal) sin ponderar: {df['Y'].mean():.4f}",
    f"Filas por persona: {filas_persona.to_dict()}",
    f"Filas de personas con 2 transiciones: {filas_en_personas_2} ({filas_en_personas_2 / n:.4f})",
    f"Transiciones con pandemia = 1: {int(df['pandemia'].sum())} ({df['pandemia'].mean():.4f})",
]

# ---------------------------------------------------------------------------
# 2. Tasa de Y_desempleo por subgrupos (variables de t)
# ---------------------------------------------------------------------------
# Etiquetas según el diseño de registro de la EPH (INDEC).
edad = pd.cut(df["CH06_t"], [17, 24, 34, 44, 64],
              labels=["18-24", "25-34", "35-44", "45-64"])
educ = df["NIVEL_ED_t"].map({7: "Hasta secundario incompleto", 1: "Hasta secundario incompleto",
                            2: "Hasta secundario incompleto", 3: "Hasta secundario incompleto",
                            4: "Secundario completo", 5: "Superior incompleto",
                            6: "Superior completo"})
region = df["REGION_t"].map({1: "GBA", 40: "NOA", 41: "NEA", 42: "Cuyo",
                             43: "Pampeana", 44: "Patagonia"})
sexo = df["CH04_t"].map({1: "Varón", 2: "Mujer"})
busqueda = df["PP10A_t"].map({1: "Menos de 1 mes", 2: "1 a 3 meses", 3: "3 a 6 meses",
                              4: "6 a 12 meses", 5: "Más de 1 año"})
pandemia = df["pandemia"].map({0: "No", 1: "Sí"})

grupos = {"Sexo": sexo, "Edad": edad, "Nivel educativo": educ,
          "Región": region, "Tiempo de búsqueda": busqueda, "Pandemia": pandemia}
filas = []
for nombre, serie in grupos.items():
    for cat, sub in df.groupby(serie, observed=True):
        r = tasa(sub)
        r["variable"], r["categoria"] = nombre, cat
        filas.append(r)
sub_tab = pd.DataFrame(filas)[["variable", "categoria", "n", "pct_muestra", "tasa_Y", "tasa_Y_pond"]]
sub_tab.to_csv(SALIDA / "tasa_por_subgrupo.csv", index=False, float_format="%.6f")

# ---------------------------------------------------------------------------
# 3. Reglas de selección baseline de la Guía TP (sobre toda la muestra)
#    Precisión = tasa de Y = 1 entre los elegidos; recall = % de los Y = 1
#    que quedan elegidos; m% = proporción elegida.
# ---------------------------------------------------------------------------
baja_educ = df["NIVEL_ED_t"].isin([1, 2, 3, 7])
reglas = {
    "18-24 con hasta secundario incompleto": df["CH06_t"].between(18, 24) & baja_educ,
    "45 y más con hasta secundario incompleto": (df["CH06_t"] >= 45) & baja_educ,
    "Edad 18-24 (todas)": df["CH06_t"].between(18, 24),
    "Hasta secundario incompleto (todas las edades)": baja_educ,
}
total_pos = df[y].sum()
filas = []
for nombre, sel in reglas.items():
    filas.append({
        "regla": nombre,
        "m_pct": sel.mean(),
        "precision": df.loc[sel, y].mean(),
        "recall": df.loc[sel, y].sum() / total_pos,
        "lift": df.loc[sel, y].mean() / df[y].mean(),
    })
filas.append({"regla": "Aleatorio (cualquier m%)", "m_pct": np.nan,
              "precision": df[y].mean(), "recall": np.nan, "lift": 1.0})
reg_tab = pd.DataFrame(filas)
reg_tab.to_csv(SALIDA / "reglas_baseline.csv", index=False, float_format="%.6f")

# ---------------------------------------------------------------------------
# 4. Calidad de la base: columnas y fuga de información
# ---------------------------------------------------------------------------
cols = list(df.columns)
admin = ["id_persona", "periodo_t", "anio_t", "trimestre_t", "ponderacion", "pandemia",
         "CODUSU", "NRO_HOGAR", "COMPONENTE"]
futuro = [c for c in cols if c.endswith("_t1")] + ["Y", y]
constantes = [c for c in cols if df[c].nunique(dropna=True) <= 1]
faltantes = df.isna().mean()
candidatas = [c for c in cols if c not in admin + futuro + constantes]
mas50 = [c for c in candidatas if faltantes[c] > 0.5]
# Columnas que existen solo en parte del período (faltante estructural por año)
cobertura = df.groupby("anio_t").apply(lambda g: g.notna().any(), include_groups=False)
parciales = [c for c in candidatas if not cobertura[c].all()]
lineas += [
    "",
    f"Columnas administrativas/identificadores: {len(admin)}",
    f"Columnas medidas en t+1 o variables objetivo (fuga si se usan como X): {len(futuro)} -> {futuro}",
    f"Columnas constantes en la muestra de desocupados: {len(constantes)}",
    f"Columnas candidatas a predictor: {len(candidatas)}",
    f"  de ellas con más de 50% de faltantes: {len(mas50)}",
    f"  de ellas ausentes en al menos un año: {len(parciales)}",
]

# ---------------------------------------------------------------------------
# 5. Figura: tasa de Y_desempleo por año de t (con n)
# ---------------------------------------------------------------------------
anual = df.groupby("anio_t").apply(tasa, include_groups=False)
anual.to_csv(SALIDA / "tasa_por_anio.csv", float_format="%.6f")
fig, ax = plt.subplots(figsize=(6.2, 2.9))
x = anual.index.astype(int)
ax.plot(x, anual["tasa_Y"] * 100, color=AZUL, lw=2, marker="o", ms=4,
        label="Sin ponderar")
ax.plot(x, anual["tasa_Y_pond"] * 100, color=NARANJA, lw=2, marker="s", ms=4,
        ls="--", label="Ponderada (PONDERA de t)")
ax.axhline(df[y].mean() * 100, color=TEXTO2, lw=1, ls=":")
ax.text(2022.2, df[y].mean() * 100 + 0.5, "promedio 61,2%", color=TEXTO2, fontsize=8)
ax.axvspan(2019.5, 2021.5, color=GRILLA, alpha=0.6, lw=0)
ax.text(2020.5, 50.8, "pandemia", ha="center", color=TEXTO2, fontsize=8)
ax.set_ylim(50, 70)
ax.set_yticks(range(50, 71, 5))
ax.set_ylabel("% con Y_desempleo = 1")
ax.set_xticks(range(2003, 2027, 2))
ax.grid(axis="y", color=GRILLA, lw=0.8)
ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)
fig.tight_layout()
fig.savefig(SALIDA / "fig_tasa_anual.pdf")
fig.savefig(SALIDA / "fig_tasa_anual.png", dpi=200)
plt.close(fig)

# ---------------------------------------------------------------------------
# 6. Figura: destino en t+1
# ---------------------------------------------------------------------------
dest = df["destino_t1"].value_counts(normalize=True)
orden = ["desocupado", "inactivo", "asalariado_informal", "ocupado_no_asalariado",
         "asalariado_formal"]
etiquetas = ["Desocupado", "Inactivo", "Asalariado informal",
             "Ocupado no asalariado", "Asalariado formal"]
vals = [dest[o] * 100 for o in orden]
colores = [AZUL, AZUL, NARANJA, NARANJA, NARANJA]
fig, ax = plt.subplots(figsize=(4.6, 3.1))
yy = np.arange(len(orden))[::-1]
ax.barh(yy, vals, color=colores, height=0.62, linewidth=0)
for yi, v in zip(yy, vals):
    ax.text(v + 0.6, yi, f"{v:.1f}%".replace(".", ","), va="center", color=TEXTO, fontsize=9)
ax.set_yticks(yy)
ax.set_yticklabels(etiquetas)
ax.set_xlim(0, 40)
ax.set_xlabel("% de las transiciones")
ax.grid(axis="x", color=GRILLA, lw=0.8)
ax.set_axisbelow(True)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=AZUL, label="Y_desempleo = 1 (61,2%)"),
                   Patch(color=NARANJA, label="Y_desempleo = 0 (38,8%)")],
          frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(0.3, 1.0), ncol=2)
fig.tight_layout()
fig.savefig(SALIDA / "fig_destinos.pdf", bbox_inches="tight")
fig.savefig(SALIDA / "fig_destinos.png", dpi=200, bbox_inches="tight")
plt.close(fig)

(SALIDA / "resumen_eda.txt").write_text("\n".join(lineas), encoding="utf-8")
print("\n".join(lineas))
print()
print(sub_tab.to_string(float_format=lambda v: f"{v:.4f}"))
print()
print(reg_tab.to_string(float_format=lambda v: f"{v:.4f}"))
print()
print(anual.to_string(float_format=lambda v: f"{v:.4f}"))

# ---------------------------------------------------------------------------
# 7. Composición de Y_desempleo: destino en t+1 por subgrupo y muestra de
#    robustez de la Guía TP (excluye a quienes pasan a la inactividad)
# ---------------------------------------------------------------------------
comp = []
for nombre, serie in {"Sexo": sexo, "Edad": edad, "Nivel educativo": educ,
                      "Tiempo de búsqueda": busqueda}.items():
    ct = pd.crosstab(serie, df["destino_t1"], normalize="index")
    sin_inac = df["destino_t1"] != "inactivo"
    rob = df[sin_inac].groupby(serie[sin_inac], observed=True)[y].mean()
    for cat in ct.index:
        comp.append({"variable": nombre, "categoria": cat,
                     "pct_desocupado": ct.loc[cat, "desocupado"],
                     "pct_inactivo": ct.loc[cat, "inactivo"],
                     "tasa_Y_sin_inactivos": rob.loc[cat]})
comp_tab = pd.DataFrame(comp)
comp_tab.to_csv(SALIDA / "composicion_Y.csv", index=False, float_format="%.6f")
rob_total = df.loc[df["destino_t1"] != "inactivo", y].mean()
n_rob = int((df["destino_t1"] != "inactivo").sum())
with open(SALIDA / "resumen_eda.txt", "a", encoding="utf-8") as f:
    f.write(f"\nMuestra sin inactivos en t+1: {n_rob}; tasa Y_desempleo (= sigue desocupado): {rob_total:.4f}\n")
print()
print(comp_tab.to_string(float_format=lambda v: f"{v:.4f}"))
print(f"Muestra sin inactivos: {n_rob}; tasa: {rob_total:.4f}")
