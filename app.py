"""Dashboard de cobertura y ejecución de Tienda Perfecta."""

from pathlib import Path

import plotly.express as px
import streamlit as st

import procesamiento as pr

CARPETA_DEMO = Path(__file__).parent / "datos_demo"
COLORES = {
    pr.PERFECTA: "#2FB67C",
    pr.DESARROLLO: "#F2C14E",
    pr.OPORTUNIDAD: "#F08A4B",
    pr.SIN_VISITA: "#64748B",
}
COLORES_REGION = ["#4C9BE8", "#C084FC", "#22D3EE", "#F472B6"]
TODAS, TODOS = "Todas", "Todos"

st.set_page_config(page_title="Control Tienda Perfecta", page_icon="📊", layout="wide")


# ----------------------------------------------------------------------------
# Datos
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Procesando la información...")
def cargar(maestra, evaluaciones):
    df_maestra = pr.leer_archivo(maestra)
    df_evaluaciones = pr.leer_archivo(evaluaciones)
    datos = pr.procesar(df_maestra, df_evaluaciones)
    return datos, pr.claves_sin_maestra(df_maestra, df_evaluaciones)


def elegir_origen():
    """Usa los datos de demostración, salvo que se suban los dos archivos."""
    with st.sidebar.expander("📂 Usar mis propios archivos"):
        maestra = st.file_uploader("Maestra de tiendas", type=["csv", "xlsx"])
        evaluaciones = st.file_uploader("Evaluaciones", type=["csv", "xlsx"])
        st.caption("Los archivos solo se usan en tu sesión. La app no los guarda en disco.")
    if maestra and evaluaciones:
        return maestra, evaluaciones, False
    if maestra or evaluaciones:
        st.sidebar.info("Sube los dos archivos para reemplazar la demostración.")
    return str(CARPETA_DEMO / "maestra.csv"), str(CARPETA_DEMO / "evaluaciones.csv"), True


# ----------------------------------------------------------------------------
# Componentes
# ----------------------------------------------------------------------------
def aplicar_estilo(fig, alto=340):
    fig.update_layout(
        height=alto,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(title="", orientation="h", y=1.12, x=0),
        font=dict(size=14),
    )
    return fig


def mostrar_kpis(actual, anterior):
    def cambio(campo, sufijo=""):
        if anterior is None:
            return None
        return f"{round(actual[campo] - anterior[campo], 1):+g}{sufijo}"

    columnas = st.columns(5)
    columnas[0].metric("Tiendas asignadas", f"{actual['tiendas']:,}")
    columnas[1].metric("Visitadas", f"{actual['visitadas']:,}", cambio("visitadas"))
    columnas[2].metric(
        "Pendientes", f"{actual['pendientes']:,}", cambio("pendientes"), delta_color="inverse"
    )
    columnas[3].metric("Cobertura", f"{actual['cobertura']:.1f} %", cambio("cobertura", " pp"))
    columnas[4].metric(
        "Nota promedio", f"{actual['nota_promedio']:.1f}", cambio("nota_promedio", " pts")
    )
    if anterior is not None:
        st.caption("Las variaciones comparan con la semana anterior. pp = puntos porcentuales.")


def grafico_evolucion(df):
    resumen = pr.resumen_por(df, ["semana", "region"])
    fig = px.line(
        resumen, x="semana", y="cobertura", color="region", markers=True,
        color_discrete_sequence=COLORES_REGION,
        labels={"semana": "", "cobertura": "Cobertura (%)", "region": "Región"},
    )
    fig.update_traces(line_width=3, marker_size=9, hovertemplate="%{x}: %{y:.1f} %")
    fig.update_yaxes(range=[0, 105], gridcolor="rgba(148,163,184,0.2)")
    fig.update_xaxes(type="category", showgrid=False)
    return aplicar_estilo(fig)


def grafico_categorias(df):
    conteo = df["categoria"].value_counts().reindex(pr.CATEGORIAS, fill_value=0).reset_index()
    conteo.columns = ["categoria", "tiendas"]
    conteo["texto"] = [f"{t}  ({t / len(df):.1%})" for t in conteo["tiendas"]]
    fig = px.bar(
        conteo, x="tiendas", y="categoria", color="categoria", text="texto",
        color_discrete_map=COLORES, labels={"tiendas": "", "categoria": ""},
    )
    fig.update_traces(textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x}")
    fig.update_xaxes(visible=False, range=[0, max(conteo["tiendas"].max() * 1.3, 1)])
    fig.update_yaxes(categoryorder="array", categoryarray=pr.CATEGORIAS[::-1])
    return aplicar_estilo(fig).update_layout(showlegend=False)


def tabla_supervisores(df):
    resumen = pr.resumen_por(df, ["supervisor", "region"]).sort_values(
        "cobertura", ascending=False
    )
    st.dataframe(
        resumen[["supervisor", "region", "tiendas", "visitadas", "pendientes",
                 "cobertura", "nota_promedio"]],
        hide_index=True,
        width="stretch",
        column_config={
            "supervisor": "Supervisor",
            "region": "Región",
            "tiendas": "Tiendas",
            "visitadas": "Visitadas",
            "pendientes": "Pendientes",
            "cobertura": st.column_config.ProgressColumn(
                "Cobertura", format="%.1f %%", min_value=0, max_value=100
            ),
            "nota_promedio": st.column_config.NumberColumn("Nota promedio", format="%.1f"),
        },
    )


def tabla_detalle(df, semana):
    detalle = df[["codigo", "tienda", "cadena", "region", "supervisor", "nota", "categoria"]]
    st.dataframe(
        detalle.sort_values("nota"),
        hide_index=True,
        width="stretch",
        column_config={
            "codigo": "Código", "tienda": "Tienda", "cadena": "Cadena", "region": "Región",
            "supervisor": "Supervisor", "categoria": "Categoría",
            "nota": st.column_config.ProgressColumn(
                "Nota", format="%.1f", min_value=0, max_value=100
            ),
        },
    )
    st.download_button(
        "⬇️ Descargar detalle (CSV)",
        detalle.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"tienda_perfecta_{semana}.csv",
        mime="text/csv",
    )


# ----------------------------------------------------------------------------
# Página
# ----------------------------------------------------------------------------
def main():
    st.title("📊 Control de Tienda Perfecta")
    maestra, evaluaciones, es_demo = elegir_origen()

    try:
        datos, sin_maestra = cargar(maestra, evaluaciones)
    except pr.ArchivoInvalido as error:
        st.error(str(error))
        st.stop()

    if es_demo:
        st.caption("Datos ficticios de demostración: tiendas, cadenas y personas inventadas.")
    if sin_maestra:
        st.warning(f"{sin_maestra} tiendas evaluadas no están en la maestra y no se cuentan.")

    st.sidebar.header("Filtros")
    semanas = sorted(datos["semana"].unique(), reverse=True)
    semana = st.sidebar.selectbox("Semana", semanas)
    region = st.sidebar.selectbox("Región", [TODAS, *sorted(datos["region"].unique())])
    if region != TODAS:
        datos = datos[datos["region"] == region]
    supervisor = st.sidebar.selectbox(
        "Supervisor", [TODOS, *sorted(datos["supervisor"].unique())]
    )
    if supervisor != TODOS:
        datos = datos[datos["supervisor"] == supervisor]

    actual = datos[datos["semana"] == semana]
    posicion = semanas.index(semana)
    anterior = None
    if posicion + 1 < len(semanas):
        anterior = pr.indicadores(datos[datos["semana"] == semanas[posicion + 1]])

    mostrar_kpis(pr.indicadores(actual), anterior)

    izquierda, derecha = st.columns(2, gap="large")
    with izquierda:
        st.subheader("Cobertura semanal por región")
        st.plotly_chart(grafico_evolucion(datos), width="stretch")
    with derecha:
        st.subheader(f"Tiendas por categoría · {semana}")
        st.plotly_chart(grafico_categorias(actual), width="stretch")

    st.subheader("Avance por supervisor")
    tabla_supervisores(actual)

    st.subheader("Detalle por tienda")
    categorias = st.multiselect(
        "Categorías", pr.CATEGORIAS, placeholder="Todas las categorías"
    )
    detalle = actual[actual["categoria"].isin(categorias)] if categorias else actual
    tabla_detalle(detalle, semana)

    with st.expander("¿Cómo se clasifica una tienda?"):
        st.markdown(
            f"- **{pr.PERFECTA}:** nota de {pr.UMBRAL_PERFECTA} a más\n"
            f"- **{pr.DESARROLLO}:** de {pr.UMBRAL_DESARROLLO} a menos de {pr.UMBRAL_PERFECTA}\n"
            f"- **{pr.OPORTUNIDAD}:** más de 0 y menos de {pr.UMBRAL_DESARROLLO}\n"
            f"- **{pr.SIN_VISITA}:** sin evaluación en la semana"
        )


main()
