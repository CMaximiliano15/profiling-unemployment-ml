# Metodología del panel anual (v2)

Notebook: `codigo/panel_anual_v2.ipynb`

## La idea en una frase
La oficina de empleo ve a la persona **una sola vez**, cuando está desocupada, y queremos predecir si **dentro de un año** va a tener empleo formal.

## Cómo se arma el panel

1. **Bases.** Se usan las bases individuales y de hogar trimestrales de la EPH (`usu_individual_TQAA.txt` y `usu_hogar_TQAA.txt`). El año y el trimestre se leen de las columnas `ANO4` y `TRIMESTRE`, no del nombre del archivo.

2. **Muestra.** En cada trimestre t se toma a los **desocupados** (`ESTADO == 2`) de **18 a 64 años**. Ese es el momento en que la oficina los observa. Solo se usan desocupados, no inactivos ni ocupados informales, porque son los que llegan a una agencia de empleo.

3. **Variables explicativas (X).** Son las variables de **ese único trimestre t** y llevan el sufijo `_t`. No hay promedios ni se mira el trimestre siguiente, porque la oficina todavía no lo conoce. La duración del desempleo no es un filtro: entra como X (`PP10A`, hace cuánto busca trabajo).

4. **Variables del hogar.** A cada persona se le pegan las variables de **su hogar en el mismo trimestre t** (base `usu_hogar`, por `CODUSU + NRO_HOGAR`). También llevan sufijo `_t`. Son:
   - vivienda: tipo, materiales, ubicación (`IV*`);
   - habitabilidad: cantidad de ambientes, baño, agua, combustible para cocinar (`II*`);
   - fuentes de ingreso del hogar: jubilaciones, subsidios, ayuda de terceros, alquileres, etc. (`V1` a `V19`);
   - cantidad de miembros: total, menores de 10 y de 10 o más (`IX_TOT`, `IX_MEN10`, `IX_MAYEQ10`).

   Solo se agregan las columnas que la base individual no tiene ya (`REGION`, `PONDERA`, `ITF` e `IPCF` ya vienen ahí). Todas las personas del panel tienen datos de hogar.

5. **Seguimiento.** Cada persona se busca en el **mismo trimestre del año siguiente** (t+4 trimestres) con la llave `CODUSU + NRO_HOGAR + COMPONENTE`. Se descartan los falsos matches por **edad**: en t+4 tiene que tener entre edad_t y edad_t + 2. El sexo **no** se usa como filtro, porque puede cambiar o estar mal cargado, y con la edad coherente es casi seguro la misma persona.

6. **Variable a predecir.** Se arma `Y_formal` con lo que hace la persona en t+4 (ver abajo).

7. **Una sola fila por persona.** Si alguien está desocupado en dos trimestres de partida (sus entrevistas 1 y 2), se queda la primera, que es cuando la oficina lo vio por primera vez.

## Por qué la mitad de los desocupados no aparece en t+4
La EPH tiene un esquema de rotación **2-2-2**: cada hogar responde dos trimestres seguidos, sale dos y vuelve a responder dos más. Después deja la encuesta para siempre. Las entrevistas son en los trimestres q, q+1, q+4 y q+5.

| Si en t la persona está en su... | ¿Aparece en t+4? |
|---|---|
| Entrevista 1 | Sí, ahí hace la 3 |
| Entrevista 2 | Sí, ahí hace la 4 |
| Entrevista 3 | No: hace la 4 en t+1 y sale |
| Entrevista 4 | No: ya terminó |

Cada trimestre la encuesta renueva un cuarto de los hogares, así que **en cualquier trimestre** (no solo al principio de los datos) más o menos la mitad de la muestra está en su segundo y último año. Lo verificamos con los datos: de los encuestados en 2023, ~40% estaba en 2022, ~37% está en 2024 y **nadie está en los dos**.

## Definición de Y_formal
Hay empleo formal en t+4 si la persona está ocupada (`ESTADO == 1`) y además:
- es **asalariada** (`CAT_OCUP == 3`) con **descuento jubilatorio** (`PP07H == 1`); o
- es **patrón** (`CAT_OCUP == 1`); o
- es **cuentapropista** (`CAT_OCUP == 2`) con ocupación de calificación **profesional o técnica** (último dígito de `PP04D_COD` = 1 o 2).

Para no asalariados la EPH no pregunta el descuento jubilatorio, así que la regla para patrones y cuentapropistas es una aproximación: un profesional independiente suele estar inscripto (monotributo o autónomos), un cuentapropista de calificación operativa o no calificada, no. Con `REGLA_FORMAL = "solo_asalariados"` se cuenta a todo no asalariado como informal.

- **Y_formal = 1** si NO tiene empleo formal en t+4.
- **Y_formal = 0** si lo tiene.

Quien no aparece en t+4, o no tiene entrevista individual (`ESTADO == 0`), se descarta porque no tiene Y. El reporte dice cuántos son.

## Período
**Solo post pandemia**, por sugerencia del profesor: t desde 2022T1 hasta 2025T2, con t+4 hasta 2026T2, el último trimestre publicado. Como chequeo de robustez se puede armar el mismo panel desde 2016 cambiando `ANIO_DESDE = 2016`. No se puede ir más atrás porque en 2016 cambia el formato del `CODUSU`.

## Resultados (t = 2022-2025)
- **5.461 personas**: 1.619 en 2022, 1.409 en 2023, 1.657 en 2024 y 776 en 2025. 2025 tiene solo T1 y T2, porque 2026T3 todavía no salió.
- **Tasa base de Y_formal: 87,7% sin ponderar y 85,3% ponderada** con `PONDERA`. Con la regla de solo asalariados sube a 90,3% y 88,1%.
- **Pérdidas en cada filtro:**

| Paso | Personas |
|---|---|
| Desocupados de 18 a 64 en t (sumando trimestres) | 17.740 |
| No aparecen en t+4 | −11.137 |
| · ya estaban en t-4 (entrevista 3 o 4, no volvían) | 4.799 |
| · resto (pérdida de panel, o rotación no identificable en 2022) | 6.338 |
| Falso match por edad | −551 |
| Sin entrevista individual en t+4 | −12 |
| Misma persona desocupada en un trimestre anterior | −579 |
| **Personas en el panel** | **5.461** |

- **Destino en t+4:**
  - inactivo 28,1%;
  - asalariado informal 25,7%;
  - desocupado 19,7%;
  - cuentapropista no calificado 14,0%;
  - **asalariado formal 9,7%**;
  - cuentapropista calificado 1,9%;
  - patrón 0,7%.

## Ponderación
Se guarda `PONDERA` del trimestre t como `ponderacion`. Es un peso transversal, no un peso de panel (el INDEC no publica uno). Se entrena sin ponderar y las métricas de test se reportan con y sin pesos.

## Para los pasos siguientes
- **Split temporal, sin filtración:**
  - **Train:** t = 2022T1 a 2023T2 (~2.300 personas). Su Y se observa hasta 2024T2.
  - **Test:** t = 2024T3 a 2025T2 (~1.600 personas, ~180 con Y = 0).
  - **Se excluye** t = 2023T3 a 2024T2: su Y cae dentro del período de test, así que meterlos en train sería usar resultados que todavía no se conocían.
  - No hay set de validación aparte: los hiperparámetros se eligen con CV de 5 folds **agrupada por hogar** dentro de train. El AUC de test se reporta con intervalos por bootstrap.
  - Train y test quedan más o menos 60/40. La proporción no se eligió: sale de cortar por fechas. No usamos un 70/30 aleatorio porque queremos simular el uso real (entrenar con el pasado y predecir el futuro) sin filtración.
  - Robustez desde 2016: mismo test, train con t desde 2016T2 hasta 2023T2.
- **Métricas:** AUC para elegir modelo y % de Y = 0 en el top 20% de riesgo para el mensaje a la oficina (azar: 11,3%). Con una tasa base de ~88% no se usan accuracy ni el recall de Y = 1. Detalle en `info_ad/roadmap_modelos.md`.
- Antes de entrenar hay que **sacar las columnas de texto libre** (`IV1_ESP`, `II7_ESP`, etc.), los identificadores y las variables que no sirven como X.

## Cómo correrlo
Abrir `codigo/panel_anual_v2.ipynb` y ajustar las rutas en la celda de **Parámetros** (`CARPETA_BASES`, `CARPETA_SALIDA`). Tarda unos 3 minutos post pandemia. Genera en `output/`:
- `panel_anual_v2.parquet` (o `.csv.gz` si no está instalado `pyarrow`): el panel, una fila por persona;
- `conteos_panel_anual_v2.csv`: los conteos de cada trimestre de partida;
- `reporte_panel_anual_v2.txt`: el reporte con todo lo de arriba.
