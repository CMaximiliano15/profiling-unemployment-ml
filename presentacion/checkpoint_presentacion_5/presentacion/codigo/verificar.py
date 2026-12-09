# -*- coding: utf-8 -*-
"""Verificación de la presentación: trazabilidad numérica, registro y densidad.

Uso: python -I verificar.py <presentacion.tex> <carpeta_insumo_txt> <carpeta_eda_out>
"""
import re
import sys
from pathlib import Path

tex = Path(sys.argv[1]).read_text(encoding="utf-8")
insumo = Path(sys.argv[2])
eda = Path(sys.argv[3])

# ---------------------------------------------------------------- fuentes
fuentes_txt = [p.read_text(encoding="utf-8", errors="ignore") for p in insumo.glob("*")]
fuentes_txt += [p.read_text(encoding="utf-8", errors="ignore")
                for p in eda.glob("*") if p.suffix in (".txt", ".csv")]
fuente = "\n".join(fuentes_txt)

valores = set()
fuente_num = re.sub(r"(?<=\d),(?=\d{3}\b)", "", fuente).replace(",", " ")
for tok in re.findall(r"-?\d+(?:\.\d+)?", fuente_num):
    x = float(tok)
    valores.update({round(x, 4), round(x, 3), round(x, 2), round(x, 1), round(x)})
    if 0 < abs(x) <= 1.5:     # proporciones -> porcentajes y lifts
        valores.update({round(x * 100, 1), round(x * 100), round(x, 2)})
# Porcentajes del reporte escritos como "61.2%"
for tok in re.findall(r"(\d+\.\d)%", fuente):
    valores.add(round(float(tok), 1))

# Números de fuentes en PDF (Guía TP, papers, consigna, clases) y del notebook,
# cotejados manualmente con el texto leído del proyecto.
LISTA_MANUAL = {
    "2-2-2": "Guía TP §3; notebook", "50": "Guía TP §3 / notebook (≈50% de superposición); consigna 50% faltantes",
    "88": "notebook §5 (88 bases)", "18": "notebook (EDAD_MIN)", "64": "notebook (EDAD_MAX)",
    "24": "Guía TP §5 (18-24)", "45": "Guía TP §5 (mayores de 45)", "10": "Guía TP §5 (unas diez preguntas); SS02 K=10",
    "5": "SS02 (K=5); Guía/notebook (T+5, secciones)", "65": "Staudt y Heredia (2021), tablas 2-4",
    "71": "Staudt y Heredia (2021), tabla 5", "84.8": "Alvarez (2025), cuadro 2", "91.6": "Alvarez (2025), cuadro 2",
    "88.0": "Alvarez (2025), cuadro 2", "7": "Alvarez (2025), 7 modelos", "0.5": "Staudt y Heredia (2021), punto de corte",
}

def normalizar(tok):
    t = tok
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):     # miles con punto: 56.494
        return float(t.replace(".", ""))
    return float(t.replace(",", "."))

# Texto sin comandos LaTeX ni parámetros de formato
limpio = re.sub(r"%.*", "", tex)
limpio = re.sub(r"\\(?:documentclass|usepackage|pgfplotsset|setbeam\w+|newcolumntype|lstset|"
                r"includegraphics|vspace|setlength|begin\{tabularx?\}|cmidrule|addlinespace|"
                r"usetikzlibrary|newcommand)(\[[^\]]*\])?(\{[^}]*\})*", " ", limpio)
limpio = re.sub(r"\{\d+(\.\d+)?(cm|pt|mm)\}|\d+(\.\d+)?(cm|pt|mm|\\textwidth|\\textheight)", " ", limpio)
limpio = re.sub(r"(text width|minimum height|right|length|width|height)=[^,\]]+", " ", limpio)
limpio = re.sub(r"(blue|orange)!\d+(!black)?", " ", limpio)
limpio = re.sub(r"\{\d+\}\{[^}]*\}", " ", limpio)
cuerpo = limpio.split(r"\begin{document}")[1]

no_encontrados = {}
for tok in re.findall(r"\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?", cuerpo):
    if re.fullmatch(r"(19|20)\d\d", tok) or tok in {"0", "1", "2", "3", "4", "6", "8", "9", "11", "12", "13", "14", "15"}:
        continue   # años, códigos y numeración de secciones/diapositivas: revisión manual
    x = normalizar(tok)
    if round(x, 1) in valores or round(x, 2) in valores or round(x) in valores and x == round(x):
        continue
    clave = tok.replace(",", ".")
    no_encontrados[tok] = LISTA_MANUAL.get(clave, LISTA_MANUAL.get(tok, "SIN RESPALDO"))

print("== Números no hallados en reporte/EDA ==")
for k, v in sorted(no_encontrados.items()):
    print(f"  {k:>8}  ->  {v}")

# ---------------------------------------------------------------- registro
visible_y_notas = cuerpo
primera = re.findall(r"\b(nosotros|nuestr[oa]s?|mi|mis|yo|hicimos|estimamos|usamos|"
                     r"armamos|proponemos|encontramos|vemos|tenemos|queremos)\b",
                     visible_y_notas, flags=re.I)
print("\n== Primera persona ==", primera or "ninguna")
valorativos = re.findall(r"\b(excelente|notable|impresionante|sorprendente|enorme|"
                         r"muy bueno|clarísimo|fundamental)\b", visible_y_notas, flags=re.I)
print("== Adjetivos valorativos ==", valorativos or "ninguno")
print("== Signos de exclamación ==", visible_y_notas.count("!") - visible_y_notas.count("!black"))

# ---------------------------------------------------------------- notas y densidad
frames = []
for trozo in cuerpo.split(r"\begin{frame}")[1:]:
    trozo = trozo.split(r"\end{frame}")[0]
    m = re.match(r"(?:\[[^\]]*\])?\{((?:[^{}]|\{[^{}]*\})*)\}", trozo)
    titulo = m.group(1) if m else "(portada)"
    frames.append((titulo, trozo[m.end():] if m else trozo))
SEG = [20, 70, 60, 90, 75, 85, 95, 75, 120, 110, 90, 90, 55, 0]
not_tot = 0
print("\n== Diapositivas ==")
print(f"{'n':>2} {'s':>4} {'notas':>6} {'obj.':>5} {'visibles':>8}  título")
tot = 0
for i, (titulo, cuerpo_f) in enumerate(frames, start=1):
    nota = re.search(r"\\note\{(.*)\}\s*$", cuerpo_f, flags=re.S)
    nota_txt = nota.group(1) if nota else ""
    visible = cuerpo_f.replace(nota.group(0), "") if nota else cuerpo_f
    visible = re.sub(r"\\fuente\{.*?\}\n", " ", visible, flags=re.S)
    visible = re.sub(r"\\begin\{tikzpicture\}.*?caja\]|\\[a-zA-Z]+|[{}\[\]&$\\_^]|\b\d+(\.\d+)?(cm|pt)\b", " ", visible, flags=re.S)
    pal_vis = len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{2,}", visible))
    pal_not = len(nota_txt.split())
    s = SEG[i - 1] if i <= len(SEG) else 0
    tot += s
    not_tot += pal_not if s else 0
    print(f"{i:>2} {s:>4} {pal_not:>6} {round(2.3 * s):>5} {pal_vis:>8}  {titulo[:70]}")
print(f"Palabras de notas (sin respaldo): {not_tot} -> {not_tot / 2.3:.0f} s a 2,3 palabras/s")
print(f"Total: {tot} s = {tot / 60:.1f} min (T_u = 1080 s; tolerancia ±10% = 972-1188 s)")
