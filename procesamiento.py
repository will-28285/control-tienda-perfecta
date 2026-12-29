"""Lectura, validación y cálculo de los indicadores de Tienda Perfecta.

Este módulo no depende de Streamlit, así que se puede probar por separado.
"""

from __future__ import annotations

import pandas as pd

# ----------------------------------------------------------------------------
# Reglas de negocio
# ----------------------------------------------------------------------------
PERFECTA = "Tienda Perfecta"
DESARROLLO = "En desarrollo"
OPORTUNIDAD = "Con oportunidad"
SIN_VISITA = "Sin visita"
CATEGORIAS = [PERFECTA, DESARROLLO, OPORTUNIDAD, SIN_VISITA]

UMBRAL_PERFECTA = 80
UMBRAL_DESARROLLO = 60

# Dos cadenas pueden usar el mismo número de local. El prefijo evita que se crucen.
PREFIJOS_CADENA = {"PLAZA ANDINA": "P"}

# Nombres de columna aceptados para cada campo.
ALIAS_MAESTRA = {
    "codigo": ["codigo", "código", "cod_tienda"],
    "tienda": ["tienda", "local"],
    "cadena": ["cadena", "formato"],
    "region": ["region", "región", "zona"],
    "supervisor": ["supervisor", "responsable"],
}
ALIAS_EVALUACIONES = {
    "semana": ["semana", "periodo"],
    "codigo": ["codigo", "código", "cod_tienda"],
    "cadena": ["cadena", "formato"],
    "nota": ["nota", "nota_final", "puntaje"],
}


class ArchivoInvalido(ValueError):
    """El archivo no tiene la estructura esperada."""


# ----------------------------------------------------------------------------
# Lectura
# ----------------------------------------------------------------------------
def leer_archivo(origen, nombre: str | None = None) -> pd.DataFrame:
    """Lee un CSV o Excel. En los CSV detecta la codificación y el separador."""
    nombre = (nombre or getattr(origen, "name", str(origen))).lower()
    if nombre.endswith((".xlsx", ".xlsm")):
        return pd.read_excel(origen, dtype=str)

    for codificacion in ("utf-8-sig", "latin-1"):
        try:
            if hasattr(origen, "seek"):
                origen.seek(0)
            return pd.read_csv(
                origen, sep=None, engine="python", encoding=codificacion, dtype=str
            )
        except UnicodeDecodeError:
            continue
        except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
            raise ArchivoInvalido(f"No se pudo leer el archivo: {error}") from error
    raise ArchivoInvalido("No se reconoce la codificación del archivo.")


def normalizar_columnas(df: pd.DataFrame, alias: dict, archivo: str) -> pd.DataFrame:
    """Renombra las columnas según sus alias y avisa cuáles faltan."""
    disponibles = {str(c).strip().lower(): c for c in df.columns}
    seleccion, faltantes = {}, []
    for campo, opciones in alias.items():
        original = next((disponibles[o] for o in opciones if o in disponibles), None)
        if original is None:
            faltantes.append(campo)
        else:
            seleccion[original] = campo
    if faltantes:
        raise ArchivoInvalido(
            f"Al archivo de {archivo} le faltan estas columnas: {', '.join(faltantes)}."
        )
    return df[list(seleccion)].rename(columns=seleccion)


# ----------------------------------------------------------------------------
# Transformación
# ----------------------------------------------------------------------------
def crear_clave(codigo, cadena) -> str:
    """Une código y cadena en una clave única por tienda."""
    if pd.isna(codigo) or not str(codigo).strip():
        return ""
    codigo = str(codigo).strip().upper().removesuffix(".0")
    prefijo = PREFIJOS_CADENA.get(str(cadena).strip().upper(), "")
    return codigo if codigo.startswith(prefijo) else f"{prefijo}{codigo}"


def convertir_nota(serie: pd.Series) -> pd.Series:
    """Convierte notas como '85%', '85,5' o '0.85' a una escala de 0 a 100."""
    texto = serie.astype("string").str.strip()
    con_simbolo = texto.str.contains("%", regex=False).fillna(False).any()
    numeros = pd.to_numeric(
        texto.str.replace("%", "", regex=False).str.replace(",", ".", regex=False),
        errors="coerce",
    ).astype(float)
    if not con_simbolo and numeros.max() <= 1:
        numeros = numeros * 100
    return numeros.clip(0, 100).round(1)


def clasificar(nota: float) -> str:
    if pd.isna(nota) or nota <= 0:
        return SIN_VISITA
    if nota >= UMBRAL_PERFECTA:
        return PERFECTA
    if nota >= UMBRAL_DESARROLLO:
        return DESARROLLO
    return OPORTUNIDAD


def procesar(maestra: pd.DataFrame, evaluaciones: pd.DataFrame) -> pd.DataFrame:
    """Devuelve una fila por tienda y semana, incluso si la tienda no fue visitada."""
    maestra = normalizar_columnas(maestra, ALIAS_MAESTRA, "maestra")
    evaluaciones = normalizar_columnas(evaluaciones, ALIAS_EVALUACIONES, "evaluaciones")

    maestra["clave"] = [
        crear_clave(c, k) for c, k in zip(maestra["codigo"], maestra["cadena"])
    ]
    maestra = maestra[maestra["clave"] != ""].drop_duplicates("clave")
    for columna in ("region", "supervisor", "cadena", "tienda"):
        maestra[columna] = maestra[columna].fillna("Sin dato").astype(str).str.strip()

    evaluaciones["clave"] = [
        crear_clave(c, k) for c, k in zip(evaluaciones["codigo"], evaluaciones["cadena"])
    ]
    evaluaciones["nota"] = convertir_nota(evaluaciones["nota"])
    # Si una tienda se evaluó más de una vez en la semana, cuenta su mejor nota.
    mejores = evaluaciones.dropna(subset=["semana"]).groupby(
        ["clave", "semana"], as_index=False
    )["nota"].max()
    if mejores.empty:
        raise ArchivoInvalido("El archivo de evaluaciones no tiene ninguna semana.")

    base = maestra.merge(mejores[["semana"]].drop_duplicates(), how="cross")
    datos = base.merge(mejores, on=["clave", "semana"], how="left")
    datos["nota"] = datos["nota"].fillna(0)
    datos["categoria"] = datos["nota"].map(clasificar)
    datos["visitada"] = datos["categoria"] != SIN_VISITA
    return datos.sort_values(["semana", "supervisor", "tienda"], ignore_index=True)


def claves_sin_maestra(maestra: pd.DataFrame, evaluaciones: pd.DataFrame) -> int:
    """Cuenta las tiendas evaluadas que no existen en la maestra."""
    m = normalizar_columnas(maestra, ALIAS_MAESTRA, "maestra")
    e = normalizar_columnas(evaluaciones, ALIAS_EVALUACIONES, "evaluaciones")
    conocidas = {crear_clave(c, k) for c, k in zip(m["codigo"], m["cadena"])}
    evaluadas = {crear_clave(c, k) for c, k in zip(e["codigo"], e["cadena"])}
    return len(evaluadas - conocidas - {""})


# ----------------------------------------------------------------------------
# Indicadores
# ----------------------------------------------------------------------------
def indicadores(df: pd.DataFrame) -> dict:
    total, visitadas = len(df), int(df["visitada"].sum())
    perfectas = int((df["categoria"] == PERFECTA).sum())
    return {
        "tiendas": total,
        "visitadas": visitadas,
        "pendientes": total - visitadas,
        "cobertura": round(visitadas / total * 100, 1) if total else 0.0,
        "nota_promedio": round(df.loc[df["visitada"], "nota"].mean(), 1) if visitadas else 0.0,
        "perfectas": perfectas,
    }


def resumen_por(df: pd.DataFrame, columnas: list[str]) -> pd.DataFrame:
    """Tiendas, visitas, cobertura y nota promedio para cada grupo."""
    resumen = df.groupby(columnas, as_index=False).agg(
        tiendas=("clave", "count"), visitadas=("visitada", "sum")
    )
    notas = (
        df[df["visitada"]].groupby(columnas, as_index=False)["nota"].mean()
        .rename(columns={"nota": "nota_promedio"})
    )
    resumen = resumen.merge(notas, on=columnas, how="left")
    resumen["pendientes"] = resumen["tiendas"] - resumen["visitadas"]
    resumen["cobertura"] = (resumen["visitadas"] / resumen["tiendas"] * 100).round(1)
    resumen["nota_promedio"] = resumen["nota_promedio"].fillna(0).round(1)
    return resumen
