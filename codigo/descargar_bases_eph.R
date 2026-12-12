# =============================================================================
# DESCARGAR LAS BASES DE LA EPH (INDIVIDUAL Y HOGAR) CON EL PAQUETE eph
# =============================================================================
#
# Qué hace este script, paso a paso:
#
#   1. Encuentra la raíz del repo (la carpeta que contiene
#      codigo/panel_anual_v2.ipynb) y usa la carpeta bases/ de esa raíz, que
#      es donde la busca el notebook del panel. bases/ está en .gitignore.
#
#   2. Mira qué trimestres ya están en bases/ (leyendo ANO4 y TRIMESTRE de
#      adentro de cada archivo, igual que el notebook) para no bajarlos de
#      nuevo ni dejar el mismo trimestre dos veces.
#
#   3. Para cada trimestre que falta, baja la base individual y la de hogar con
#      eph::get_microdata(), de a una por vez (si se piden varias juntas, el
#      paquete las apila y se pierde de qué trimestre es cada fila).
#
#   4. Controla cada base antes de guardarla: que ANO4 y TRIMESTRE sean los
#      pedidos, que estén las columnas que usa el panel y que la llave de
#      persona (o de hogar) no esté duplicada.
#
#   5. La guarda como .txt separado por ";" con el nombre que usa el INDEC
#      (usu_individual_T125.txt, usu_hogar_T125.txt). El notebook las reconoce
#      porque el nombre contiene "individual" u "hogar" y lee el período de
#      adentro del archivo. Se escribe primero un archivo parcial, se relee y
#      se compara con lo descargado, y recién ahí se renombra: si la descarga
#      se corta, en bases/ no queda un .txt incompleto.
#
#   6. Deja un registro (bases/registro_descarga_eph.csv) con lo que se hizo
#      en cada trimestre y un resumen en la consola.
#
# De dónde salen los datos
# ------------------------
# get_microdata() primero intenta bajar una copia .RDS de la base desde el
# repositorio de GitHub del paquete (holatam/data) y, si no está, baja el .zip
# del INDEC y lee el .txt original (sep = ";", dec = ","). No es un producto
# oficial del INDEC. Las filminas se hicieron con los .txt del INDEC, así que
# después de correr el panel hay que comprobar que dé lo mismo (5.461 personas
# para t = 2022T1-2025T2; ver el reporte que genera panel_anual_v2.ipynb).
#
# Cómo correrlo
# -------------
#   Desde RStudio: abrir el archivo y "Source" (Ctrl+Shift+S).
#   Desde la terminal, en la raíz del repo:  Rscript codigo/descargar_bases_eph.R
#
# Después: correr codigo/panel_anual_v2.ipynb de principio a fin.
# =============================================================================


# =============================================================================
# PARÁMETROS (lo que se puede cambiar sin tocar el resto del código)
# =============================================================================

# Primer y último trimestre a bajar, como c(año, trimestre).
# El panel de las filminas usa t = 2022T1-2025T2 y t+4 hasta 2026T2.
# Para el chequeo de robustez desde 2016 poner DESDE <- c(2016, 2): 2016T1 no
# se publicó (emergencia estadística) y el notebook no va más atrás por el
# cambio de formato del CODUSU.
DESDE <- c(2022, 1)
HASTA <- c(2026, 2)

# Tipos de base: el panel necesita las dos.
TIPOS <- c("individual", "hogar")

# TRUE vuelve a bajar los trimestres que ya están en bases/ (y reemplaza los
# archivos que tengan el mismo nombre). Por defecto no se tocan. Ojo: si en
# bases/ hay originales del INDEC con otro nombre o en subcarpetas, con TRUE el
# trimestre queda dos veces y el notebook usa uno solo (avisa cuál).
SOBRESCRIBIR <- FALSE

# Si la búsqueda automática de la raíz del repo falla, poner acá la ruta, con
# "/" en lugar de "\", por ejemplo:
# RAIZ_MANUAL <- "C:/ruta/a/profiling-unemployment-ml"
RAIZ_MANUAL <- NULL

# Trimestres que el INDEC no publicó: no se piden.
NO_PUBLICADOS <- c("2007T3", "2015T3", "2015T4", "2016T1")

# Columnas que usa panel_anual_v2.ipynb (si falta alguna, el notebook saltea el
# trimestre). Se controlan antes de guardar.
COLUMNAS_NECESARIAS <- list(
  individual = c("CODUSU", "NRO_HOGAR", "COMPONENTE", "ANO4", "TRIMESTRE",
                 "ESTADO", "CAT_OCUP", "PP07H", "PP04D_COD", "CH03", "CH04",
                 "CH06", "PONDERA"),
  hogar = c("CODUSU", "NRO_HOGAR", "ANO4", "TRIMESTRE", "PONDERA")
)

# Llave que identifica una fila en cada tipo de base.
LLAVES <- list(
  individual = c("CODUSU", "NRO_HOGAR", "COMPONENTE"),
  hogar = c("CODUSU", "NRO_HOGAR")
)


# =============================================================================
# 0. PAQUETES Y OPCIONES
# =============================================================================

paquetes <- c("eph", "data.table")
faltan <- paquetes[!vapply(paquetes, requireNamespace, logical(1), quietly = TRUE)]
if (length(faltan) > 0) {
  message("Instalando: ", paste(faltan, collapse = ", "))
  install.packages(faltan)
}

# Los .zip del INDEC pesan varios MB: el límite por defecto de R (60 segundos)
# puede cortar la descarga.
options(timeout = max(600, getOption("timeout")))


# =============================================================================
# 1. CARPETAS
# =============================================================================

encontrar_raiz <- function() {
  # Busca, subiendo desde varios puntos de partida, la carpeta que contiene
  # codigo/panel_anual_v2.ipynb (la misma marca que usan los notebooks).
  marca <- file.path("codigo", "panel_anual_v2.ipynb")
  inicios <- character(0)

  # a) Rscript codigo/descargar_bases_eph.R
  arg_file <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
  if (length(arg_file) > 0) {
    inicios <- c(inicios, dirname(sub("^--file=", "", arg_file[1])))
  }
  # b) source("descargar_bases_eph.R")
  ofile <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
  if (!is.null(ofile)) inicios <- c(inicios, dirname(ofile))
  # c) RStudio, con el archivo abierto en el editor
  if (requireNamespace("rstudioapi", quietly = TRUE) &&
      isTRUE(tryCatch(rstudioapi::isAvailable(), error = function(e) FALSE))) {
    ruta <- tryCatch(rstudioapi::getSourceEditorContext()$path,
                     error = function(e) "")
    if (nzchar(ruta)) inicios <- c(inicios, dirname(ruta))
  }
  # d) la carpeta de trabajo actual
  inicios <- c(inicios, getwd())

  for (inicio in inicios) {
    carpeta <- normalizePath(inicio, winslash = "/", mustWork = FALSE)
    repeat {
      if (file.exists(file.path(carpeta, marca))) return(carpeta)
      padre <- dirname(carpeta)
      if (identical(padre, carpeta)) break
      carpeta <- padre
    }
  }
  stop("No encontré la carpeta del repo (la que contiene ", marca, "). ",
       "Poné la ruta a mano en RAIZ_MANUAL.", call. = FALSE)
}

RAIZ <- if (is.null(RAIZ_MANUAL)) encontrar_raiz() else
  normalizePath(RAIZ_MANUAL, winslash = "/", mustWork = TRUE)
CARPETA_BASES <- file.path(RAIZ, "bases")
dir.create(CARPETA_BASES, showWarnings = FALSE, recursive = TRUE)

cat("Raíz del repo:   ", RAIZ, "\n")
cat("Carpeta de bases:", CARPETA_BASES, "\n")
cat("Paquete eph:     ", as.character(utils::packageVersion("eph")), "\n\n")


# =============================================================================
# 2. FUNCIONES AUXILIARES
# =============================================================================

etiqueta <- function(anio, trim) sprintf("%dT%d", anio, trim)

calendario <- function(desde, hasta) {
  # Todos los trimestres entre desde y hasta, en orden.
  i0 <- desde[1] * 4 + desde[2] - 1
  i1 <- hasta[1] * 4 + hasta[2] - 1
  if (i1 < i0) stop("HASTA es anterior a DESDE.", call. = FALSE)
  indices <- i0:i1
  data.frame(anio = indices %/% 4, trimestre = indices %% 4 + 1)
}

a_numero <- function(x) {
  # Texto a número aceptando coma decimal (como a_numero() del notebook).
  suppressWarnings(as.numeric(gsub(",", ".", trimws(as.character(x)), fixed = TRUE)))
}

normalizar_nombres <- function(nombres) {
  # Mayúsculas, sin espacios, comillas ni BOM (como el notebook).
  nombres <- gsub("\ufeff", "", nombres, fixed = TRUE)
  toupper(gsub('^"|"$', "", trimws(nombres)))
}

periodo_de_archivo <- function(ruta) {
  # (año, trimestre) leyendo las primeras filas, como periodo_de_archivo() del
  # notebook. Devuelve NULL si no se puede leer.
  muestra <- tryCatch(
    data.table::fread(ruta, sep = ";", nrows = 50, colClasses = "character",
                      showProgress = FALSE),
    error = function(e) NULL)
  if (is.null(muestra)) return(NULL)
  names(muestra) <- normalizar_nombres(names(muestra))
  if (!all(c("ANO4", "TRIMESTRE") %in% names(muestra))) return(NULL)
  anio <- a_numero(muestra$ANO4)
  trim <- a_numero(muestra$TRIMESTRE)
  anio <- anio[!is.na(anio)]
  trim <- trim[!is.na(trim)]
  if (length(anio) == 0 || length(trim) == 0) return(NULL)
  moda <- function(v) as.numeric(names(which.max(table(v))))
  c(moda(anio), moda(trim))
}

bases_existentes <- function(carpeta, tipo) {
  # Etiquetas de los trimestres que ya hay en la carpeta para un tipo de base,
  # con el mismo criterio que encontrar_bases() del notebook.
  archivos <- list.files(carpeta, recursive = TRUE, full.names = TRUE)
  archivos <- archivos[grepl("\\.(txt|csv)$", archivos, ignore.case = TRUE) &
                       grepl(tipo, basename(archivos), ignore.case = TRUE)]
  periodos <- character(0)
  for (ruta in archivos) {
    p <- periodo_de_archivo(ruta)
    if (!is.null(p)) periodos[etiqueta(p[1], p[2])] <- ruta
  }
  periodos   # vector con nombre = etiqueta y valor = ruta
}

descargar <- function(anio, trim, tipo) {
  # Baja una sola base. Devuelve la base (o NULL) y los avisos del paquete.
  avisos <- character(0)
  datos <- withCallingHandlers(
    tryCatch(
      eph::get_microdata(year = anio, period = trim, type = tipo, vars = "all"),
      error = function(e) {
        avisos <<- c(avisos, conditionMessage(e))
        NULL
      }),
    warning = function(w) {
      avisos <<- c(avisos, conditionMessage(w))
      invokeRestart("muffleWarning")
    },
    message = function(m) {
      avisos <<- c(avisos, trimws(conditionMessage(m)))
      invokeRestart("muffleMessage")
    })
  list(datos = datos, avisos = avisos)
}

preparar <- function(df) {
  # Data frame plano con nombres en mayúsculas. Si alguna columna viniera con
  # etiquetas (haven_labelled) se guarda el código numérico, no la etiqueta.
  df <- as.data.frame(df, stringsAsFactors = FALSE)
  names(df) <- normalizar_nombres(names(df))
  for (col in names(df)) {
    x <- df[[col]]
    if (inherits(x, "haven_labelled")) x <- as.vector(unclass(x))
    if (is.factor(x)) {
      warning("La columna ", col, " vino como factor; se guarda su texto.",
              call. = FALSE)
      x <- as.character(x)
    }
    df[[col]] <- x
  }
  df
}

controlar <- function(df, anio, trim, tipo) {
  # Devuelve un vector de problemas (vacío si está todo bien) y la cantidad de
  # llaves duplicadas.
  problemas <- character(0)

  faltan <- setdiff(COLUMNAS_NECESARIAS[[tipo]], names(df))
  if (length(faltan) > 0) {
    problemas <- c(problemas, paste("faltan columnas:", paste(faltan, collapse = ", ")))
  }

  if (all(c("ANO4", "TRIMESTRE") %in% names(df))) {
    a <- a_numero(df$ANO4)
    t <- a_numero(df$TRIMESTRE)
    if (all(is.na(a)) || any(a != anio, na.rm = TRUE) ||
        all(is.na(t)) || any(t != trim, na.rm = TRUE)) {
      problemas <- c(problemas, sprintf(
        "ANO4/TRIMESTRE no coinciden con %s (vinieron %s)", etiqueta(anio, trim),
        paste(unique(paste0(a, "T", t)), collapse = ", ")))
    }
  }

  duplicados <- NA_integer_
  llave <- LLAVES[[tipo]]
  if (all(llave %in% names(df))) {
    duplicados <- sum(duplicated(df[, llave, drop = FALSE]))
  }
  list(problemas = problemas, duplicados = duplicados)
}

guardar_y_verificar <- function(df, ruta_final) {
  # Escribe en un archivo parcial, lo relee y lo compara con df; si coincide lo
  # renombra al nombre final. Devuelve un vector de problemas.
  ruta_parcial <- paste0(ruta_final, ".parcial")
  on.exit(if (file.exists(ruta_parcial)) file.remove(ruta_parcial), add = TRUE)

  # Textos en UTF-8 (el notebook prueba utf-8 primero). Se convierte acá y no
  # con el argumento encoding de fwrite, que no existe antes de data.table 1.15.
  for (col in names(df)) {
    if (is.character(df[[col]])) df[[col]] <- enc2utf8(df[[col]])
  }
  data.table::fwrite(df, ruta_parcial, sep = ";", dec = ".", na = "",
                     quote = "auto", scipen = 100L, bom = FALSE,
                     showProgress = FALSE)

  releido <- data.table::fread(ruta_parcial, sep = ";", colClasses = "character",
                               na.strings = NULL, encoding = "UTF-8",
                               showProgress = FALSE)
  problemas <- character(0)
  if (nrow(releido) != nrow(df)) {
    problemas <- c(problemas, sprintf("filas: %d escritas, %d releídas",
                                      nrow(df), nrow(releido)))
  }
  if (!identical(names(releido), names(df))) {
    problemas <- c(problemas, "los nombres de columna cambiaron al releer")
  }
  if (length(problemas) == 0) {
    # Que los números no se hayan deformado al escribir (separador decimal,
    # notación científica): la suma del ponderador tiene que ser la misma.
    suma_original <- sum(a_numero(df$PONDERA), na.rm = TRUE)
    suma_releida <- sum(a_numero(releido$PONDERA), na.rm = TRUE)
    if (abs(suma_releida - suma_original) > 1e-9 * max(1, abs(suma_original))) {
      problemas <- c(problemas, "la suma de PONDERA cambió al releer")
    }
    # Que la llave de vivienda se conserve tal cual (texto).
    if (!identical(trimws(as.character(df$CODUSU)), trimws(releido$CODUSU))) {
      problemas <- c(problemas, "CODUSU cambió al releer")
    }
  }

  if (length(problemas) == 0) {
    if (file.exists(ruta_final)) file.remove(ruta_final)
    if (!file.rename(ruta_parcial, ruta_final)) {
      problemas <- c(problemas, "no se pudo renombrar el archivo parcial")
    }
  }
  problemas
}


# =============================================================================
# 3. DESCARGA
# =============================================================================

trimestres <- calendario(DESDE, HASTA)
trimestres <- trimestres[!etiqueta(trimestres$anio, trimestres$trimestre) %in%
                           NO_PUBLICADOS, ]

registro <- list()

for (tipo in TIPOS) {
  cat("Bases de tipo", tipo, "\n")
  existentes <- if (SOBRESCRIBIR) character(0) else
    bases_existentes(CARPETA_BASES, tipo)

  for (i in seq_len(nrow(trimestres))) {
    anio <- trimestres$anio[i]
    trim <- trimestres$trimestre[i]
    periodo <- etiqueta(anio, trim)
    archivo <- sprintf("usu_%s_T%d%02d.txt", tipo, trim, anio %% 100)
    ruta <- file.path(CARPETA_BASES, archivo)

    fila <- list(periodo = periodo, tipo = tipo, archivo = NA_character_,
                 estado = NA_character_, filas = NA_integer_,
                 columnas = NA_integer_, llaves_duplicadas = NA_integer_,
                 detalle = "")

    # --- Ya está en bases/ -------------------------------------------------
    if (periodo %in% names(existentes)) {
      fila$archivo <- substring(existentes[[periodo]], nchar(CARPETA_BASES) + 2)
      fila$estado <- "ya_estaba"
      cat(sprintf("  %s: ya estaba (%s)\n", periodo, fila$archivo))
      registro[[length(registro) + 1]] <- fila
      next
    }

    # --- Descargar ---------------------------------------------------------
    cat(sprintf("  %s: descargando ... ", periodo))
    bajada <- descargar(anio, trim, tipo)
    fila$detalle <- paste(unique(bajada$avisos), collapse = " | ")

    if (is.null(bajada$datos) || nrow(bajada$datos) == 0) {
      fila$estado <- "no_disponible"
      cat("no disponible\n")
      registro[[length(registro) + 1]] <- fila
      next
    }

    df <- preparar(bajada$datos)
    fila$filas <- nrow(df)
    fila$columnas <- ncol(df)

    # --- Controlar ---------------------------------------------------------
    control <- controlar(df, anio, trim, tipo)
    fila$llaves_duplicadas <- control$duplicados
    if (length(control$problemas) > 0) {
      fila$estado <- "rechazada"
      fila$detalle <- paste(c(control$problemas, fila$detalle[nzchar(fila$detalle)]),
                            collapse = " | ")
      cat("RECHAZADA:", paste(control$problemas, collapse = "; "), "\n")
      registro[[length(registro) + 1]] <- fila
      next
    }

    # --- Guardar -----------------------------------------------------------
    problemas <- guardar_y_verificar(df, ruta)
    if (length(problemas) > 0) {
      fila$estado <- "error_al_guardar"
      fila$detalle <- paste(c(problemas, fila$detalle[nzchar(fila$detalle)]),
                            collapse = " | ")
      cat("ERROR AL GUARDAR:", paste(problemas, collapse = "; "), "\n")
    } else {
      fila$estado <- "descargada"
      fila$archivo <- archivo
      cat(sprintf("%s filas, %s columnas%s\n",
                  format(nrow(df), big.mark = ".", decimal.mark = ","), ncol(df),
                  if (isTRUE(control$duplicados > 0))
                    sprintf(" (ojo: %d llaves duplicadas)", control$duplicados)
                  else ""))
    }
    registro[[length(registro) + 1]] <- fila
  }
  cat("\n")
}


# =============================================================================
# 4. REGISTRO Y RESUMEN
# =============================================================================

registro <- data.table::rbindlist(registro, use.names = TRUE)
# El nombre no contiene "individual" ni "hogar": el notebook no lo confunde
# con una base.
data.table::fwrite(registro, file.path(CARPETA_BASES, "registro_descarga_eph.csv"),
                   sep = ";", bom = TRUE)

completos <- registro[estado %in% c("ya_estaba", "descargada"),
                      .(tipos = data.table::uniqueN(tipo)), by = periodo]
periodos_completos <- completos[tipos == length(TIPOS), periodo]
periodos_pedidos <- etiqueta(trimestres$anio, trimestres$trimestre)
incompletos <- setdiff(periodos_pedidos, periodos_completos)

cat("RESUMEN\n")
cat("=======\n")
print(registro[, .N, by = .(tipo, estado)], row.names = FALSE)
cat(sprintf("\nTrimestres con base individual y de hogar: %d de %d (%s a %s)\n",
            length(periodos_completos), length(periodos_pedidos),
            periodos_pedidos[1], periodos_pedidos[length(periodos_pedidos)]))
if (length(incompletos) > 0) {
  cat("Faltan bases en:", paste(incompletos, collapse = ", "), "\n")
  cat("Ver el detalle en bases/registro_descarga_eph.csv. Si el paquete no\n",
      "las encuentra, se pueden bajar a mano de la página del INDEC y\n",
      "descomprimir en bases/ (ver el README).\n", sep = "")
}
cat("\nRegistro guardado en", file.path(CARPETA_BASES, "registro_descarga_eph.csv"), "\n")
cat("Siguiente paso: correr codigo/panel_anual_v2.ipynb de principio a fin y\n",
    "controlar en el reporte que el panel tenga las 5.461 personas de las filminas.\n",
    sep = "")

