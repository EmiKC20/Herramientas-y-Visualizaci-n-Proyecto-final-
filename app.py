# Librerías principales: interfaz web, manejo de datos y visualización
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

# Configuración general de la página: título, diseño y estado inicial del panel lateral
st.set_page_config(
    page_title="Dashboard de Marketing - Segmentación de Clientes",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Paleta de colores centralizada: se reutiliza en todos los gráficos para mantener coherencia visual
PALETTE = {
    "primary": "#1B2A4A",
    "accent": "#C0392B",
    "gold": "#D4AC0D",
    "teal": "#1ABC9C",
    "slate": "#5D6D7E",
    "light": "#ECF0F1",
    "seq": [
        "#1B2A4A", "#154360", "#1A5276", "#1F618D",
        "#2471A3", "#2E86C1", "#3498DB", "#85C1E9"
    ],
    "div": [
        "#C0392B", "#E74C3C", "#F1948A", "#FADBD8",
        "#D5F5E3", "#82E0AA", "#2ECC71", "#1ABC9C"
    ],
    "cat": [
        "#1B2A4A", "#C0392B", "#D4AC0D", "#1ABC9C",
        "#8E44AD", "#E67E22", "#2980B9", "#27AE60"
    ],
}

px.defaults.template = "plotly_white"
# Orden canónico de categorías para ejes; garantiza consistencia entre gráficos
EDU_ORDER = ["Basic", "2n Cycle", "Graduation", "Master", "PhD"]
FAMILY_ORDER = ["Sin hijos", "1 hijo", "2 hijos", "3+ hijos"]

# Estilos CSS globales: personaliza colores, métricas, sidebar y encabezados de sección
st.markdown(f"""
<style>
  [data-testid="stAppViewContainer"] {{
      background-color: #F4F6F7;
      color: {PALETTE['primary']} !important;
  }}

  .block-container {{
      color: {PALETTE['primary']} !important;
      padding-top: 2rem;
  }}

  h1, h2, h3, h4, h5, h6, p, span, label {{
      color: {PALETTE['primary']} !important;
  }}

  [data-testid="stSidebar"] {{
      background-color: {PALETTE['primary']};
  }}

  [data-testid="stSidebar"] * {{
      color: white !important;
  }}

  [data-testid="stMetric"] {{
      background: white;
      border-radius: 10px;
      padding: 14px 16px;
      box-shadow: 0 2px 8px rgba(0,0,0,.08);
      border-left: 5px solid {PALETTE['accent']};
  }}

  [data-testid="stMetricLabel"] p {{
      color: {PALETTE['slate']} !important;
      font-weight: 600;
      font-size: 0.85rem;
  }}

  [data-testid="stMetricValue"] {{
      color: {PALETTE['primary']} !important;
      font-weight: 700;
      font-size: 1.55rem;
  }}

  [data-testid="stMetricDelta"] {{
      color: {PALETTE['slate']} !important;
  }}

  .section-header {{
      background: {PALETTE['primary']};
      color: white !important;
      padding: 9px 16px;
      border-radius: 6px;
      margin: 22px 0 12px 0;
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: 0.5px;
  }}

  .section-header * {{
      color: white !important;
  }}

  [data-testid="stAlert"] {{
      color: {PALETTE['primary']} !important;
      background-color: #EAF3FF !important;
      border-radius: 8px;
  }}

  [data-testid="stAlert"] * {{
      color: {PALETTE['primary']} !important;
  }}

  [data-testid="stCaptionContainer"] {{
      color: {PALETTE['slate']} !important;
  }}
</style>
""", unsafe_allow_html=True)


# Función reutilizable que aplica el estilo corporativo a cualquier gráfico de Plotly.
# Controla tipografía, colores de fondo, cuadrícula, leyenda y márgenes de forma uniforme.
def aplicar_estilo_grafico(fig, legend_bottom=False, height=440, cartesian=True):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="#F8F9FA",
        height=height,
        font=dict(
            family="Arial",
            size=12,
            color=PALETTE["primary"]
        ),
        title=dict(
            text=fig.layout.title.text,
            font=dict(size=15, color=PALETTE["primary"]),
            x=0.02,
            xanchor="left"
        ),
        legend=dict(
            font=dict(size=11, color=PALETTE["primary"]),
            title=dict(font=dict(size=11, color=PALETTE["primary"])),
            orientation="h" if legend_bottom else "v",
            yanchor="top",
            y=-0.22 if legend_bottom else 1,
            xanchor="left",
            x=0 if legend_bottom else 1.02
        ),
        margin=dict(
            t=75,
            b=100 if legend_bottom else 65,
            l=75,
            r=45
        )
    )

    if cartesian:
        fig.update_xaxes(
            showgrid=True,
            gridcolor="#D9DEE7",
            linecolor="#AAB2BD",
            zeroline=False,
            tickfont=dict(color=PALETTE["primary"], size=11),
            title_font=dict(color=PALETTE["primary"], size=12),
            automargin=True
        )
        fig.update_yaxes(
            showgrid=True,
            gridcolor="#D9DEE7",
            linecolor="#AAB2BD",
            zeroline=False,
            tickfont=dict(color=PALETTE["primary"], size=11),
            title_font=dict(color=PALETTE["primary"], size=12),
            automargin=True
        )

    return fig


# Carga y limpieza de datos — resultado cacheado para evitar recargas innecesarias al interactuar con filtros
@st.cache_data
def load_data():
    df = pd.read_csv("marketing_campaign.csv", encoding="utf-8-sig")

    # Eliminar filas sin ingreso registrado (dato imprescindible para la segmentación)
    df = df.dropna(subset=["Income"])
    df["Dt_Customer"] = pd.to_datetime(df["Dt_Customer"])
    # Calcular edad del cliente a partir del año de nacimiento
    df["Age"] = 2024 - df["Year_Birth"]

    # Consolidar hijos en casa (menores y adolescentes) en una sola variable
    df["TotalKids"] = df["Kidhome"] + df["Teenhome"]
    df["HasChildren"] = df["TotalKids"] > 0

    # Crear etiqueta de perfil familiar legible para los gráficos
    df["FamilyProfile"] = (
        df["TotalKids"]
        .map({0: "Sin hijos", 1: "1 hijo", 2: "2 hijos"})
        .fillna("3+ hijos")
    )

    # Gasto total del cliente sumando todas las categorías de producto
    df["TotalSpend"] = (
        df["MntWines"]
        + df["MntFruits"]
        + df["MntMeatProducts"]
        + df["MntFishProducts"]
        + df["MntSweetProducts"]
        + df["MntGoldProds"]
    )

    # Gasto en categorías premium (Vinos + Gold), proxy del cliente de alto valor
    df["HighValueSpend"] = df["MntWines"] + df["MntGoldProds"]

    # Proporción de compras realizadas por web sobre el total de compras del cliente
    df["WebRatio"] = df["NumWebPurchases"] / (
        df["NumWebPurchases"] + df["NumStorePurchases"] + 0.001
    )

    # Unificar etiquetas de estado civil inconsistentes en el dataset original
    df["Marital_Clean"] = df["Marital_Status"].replace(
        {
            "Alone": "Single",
            "Absurd": "Single",
            "YOLO": "Single",
            "Together": "Married"
        }
    )

    # Contar cuántas de las 5 campañas anteriores aceptó cada cliente
    df["CampaignsAccepted"] = (
        df[["AcceptedCmp1", "AcceptedCmp2", "AcceptedCmp3",
            "AcceptedCmp4", "AcceptedCmp5"]].sum(axis=1)
    )

    # Segmentar ingreso en terciles para comparar comportamiento por nivel socioeconómico
    df["IncomeSegment"] = pd.qcut(
        df["Income"],
        q=3,
        labels=["Bajo (<$35K)", "Medio ($35K-$68K)", "Alto (>$68K)"]
    )

    return df


df = load_data()

# ── Barra lateral ────────────────────────────────────────────────────────────
# Todos los filtros globales del dashboard; afectan a todas las secciones simultáneamente
with st.sidebar:
    st.markdown("## Filtros Globales")
    st.markdown("---")

    education_opts = sorted(df["Education"].unique())
    education_sel = st.multiselect(
        "Nivel de Educación",
        education_opts,
        default=education_opts
    )

    marital_opts = sorted(df["Marital_Clean"].unique())
    marital_sel = st.multiselect(
        "Estado Civil",
        marital_opts,
        default=marital_opts
    )

    income_min, income_max = int(df["Income"].min()), int(df["Income"].max())
    income_range = st.slider(
        "Rango de Ingresos ($)",
        income_min,
        income_max,
        (income_min, income_max),
        step=1000,
        format="$%d"
    )

    kids_opts = sorted(df["TotalKids"].unique())
    kids_sel = st.multiselect(
        "Total de Hijos en el Hogar",
        kids_opts,
        default=kids_opts
    )

    response_opts = {
        "Todos": None,
        "Respondió (1)": 1,
        "No respondió (0)": 0
    }

    response_label = st.selectbox(
        "Respuesta Última Campaña",
        list(response_opts.keys())
    )

    st.markdown("---")
    st.markdown("**Proyecto Final · ADM-3083**")
    st.markdown("Análisis de Segmentación de Clientes")


# Aplicar todos los filtros seleccionados en la barra lateral al dataframe principal
fdf = df[
    df["Education"].isin(education_sel)
    & df["Marital_Clean"].isin(marital_sel)
    & df["Income"].between(income_range[0], income_range[1])
    & df["TotalKids"].isin(kids_sel)
]

if response_opts[response_label] is not None:
    fdf = fdf[fdf["Response"] == response_opts[response_label]]

if fdf.empty:
    st.warning("No hay datos para los filtros seleccionados. Ajusta los filtros del panel izquierdo.")
    st.stop()


# Encabezado principal
st.markdown(f"""
<h1 style='margin-bottom:4px;'>Dashboard de Marketing — Segmentación de Clientes</h1>
<p style='color:{PALETTE["slate"]} !important; font-size:1rem; margin-bottom:20px;'>
Inteligencia de Campañas · Perfil del Cliente de Alto Valor ·
n = {len(fdf):,} clientes filtrados de {len(df):,} totales
</p>
""", unsafe_allow_html=True)


# KPIs principales 
# Cuatro métricas clave que resumen el estado del segmento filtrado de un vistazo
k1, k2, k3, k4 = st.columns(4)

with k1:
    st.metric(
        "Clientes Analizados",
        f"{len(fdf):,}",
        delta=f"{len(fdf)-len(df):,} vs total" if len(fdf) != len(df) else None
    )

with k2:
    avg_income = fdf["Income"].mean()
    st.metric("Ingreso Promedio", f"${avg_income:,.0f}")

with k3:
    conv_rate = fdf["Response"].mean() * 100
    st.metric("Tasa de Conversión Última Campaña", f"{conv_rate:.1f}%")

with k4:
    avg_premium = fdf["HighValueSpend"].mean()
    st.metric("Gasto Premium Promedio", f"${avg_premium:,.0f}")

st.markdown("---")


# SECCIÓN 1 — PERFIL DEL CLIENTE DE ALTO VALOR
st.markdown(
    "<div class='section-header'>SECCIÓN 1 · PERFIL DEL CLIENTE DE ALTO VALOR</div>",
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:
    # Excluir el 1% superior de ingresos para evitar que valores extremos compriman la escala visual
    income_p99 = fdf["Income"].quantile(0.99)
    scatter_df = fdf[fdf["Income"] <= income_p99].copy()

    fig1 = px.scatter(
        scatter_df,
        x="Income",
        y="MntWines",
        color="FamilyProfile",
        color_discrete_sequence=PALETTE["cat"],
        size="MntGoldProds",
        size_max=12,
        opacity=0.85,
        title="Los hogares sin hijos concentran mayor gasto en vinos cuando el ingreso es alto",
        labels={
            "Income": "Ingreso Anual ($)",
            "MntWines": "Gasto en Vinos ($)",
            "FamilyProfile": "Perfil Familiar"
        },
        hover_data=["Age", "Education", "MntGoldProds"]
    )

    fig1.update_traces(
        marker=dict(line=dict(width=0.7, color="white"))
    )

    fig1 = aplicar_estilo_grafico(fig1, legend_bottom=True, height=455)
    fig1.update_xaxes(tickprefix="$", tickformat=",")
    fig1.update_yaxes(tickprefix="$", tickformat=",")

    st.plotly_chart(fig1, use_container_width=True)
    st.caption("Nota: se excluye el 1% superior de ingresos para evitar que un valor extremo distorsione la lectura.")
    st.info(
        "**Análisis:** Los clientes sin hijos y con mayor ingreso tienden a concentrar el gasto "
        "más alto en vinos. El tamaño del punto representa el gasto adicional en productos Gold."
    )

with col2:
    fig2 = px.box(
        fdf,
        x="Education",
        y="HighValueSpend",
        color="Education",
        color_discrete_sequence=PALETTE["cat"],
        title="PhD lidera el gasto en alto valor; Master y Graduation también destacan",
        labels={
            "Education": "Nivel Educativo",
            "HighValueSpend": "Gasto en Alto Valor ($)"
        },
        category_orders={
            "Education": ["Basic", "2n Cycle", "Graduation", "Master", "PhD"]
        }
    )

    fig2.update_traces(
        showlegend=False,
        marker=dict(opacity=0.75),
        line=dict(width=2)
    )

    fig2 = aplicar_estilo_grafico(fig2, legend_bottom=False, height=455)
    fig2.update_yaxes(tickprefix="$", tickformat=",")

    st.plotly_chart(fig2, use_container_width=True)
    st.info(
        "**Análisis:** PhD presenta el mayor gasto promedio y mediano en Vinos más Gold. "
        "Master también destaca, aunque Graduation mantiene una mediana similar. "
        "El nivel educativo debe cruzarse con ingreso y composición familiar antes de priorizar segmentos."
    )


# SECCIÓN 2 — COMPOSICIÓN FAMILIAR Y COMPORTAMIENTO DE COMPRA
st.markdown(
    "<div class='section-header'>SECCIÓN 2 · COMPOSICIÓN FAMILIAR Y COMPORTAMIENTO DE COMPRA</div>",
    unsafe_allow_html=True
)

col3, col4 = st.columns(2)

with col3:
    # Columnas de gasto por categoría y sus etiquetas legibles para el gráfico
    spend_cols = [
        "MntWines", "MntMeatProducts", "MntGoldProds",
        "MntFishProducts", "MntSweetProducts", "MntFruits"
    ]
    spend_labels = ["Vinos", "Carnes", "Gold/Luxury", "Pescado", "Dulces", "Frutas"]

    # Calcular gasto promedio por categoría según el perfil familiar y transformar a formato largo para graficar
    family_spend = fdf.groupby("FamilyProfile")[spend_cols].mean().reset_index()
    family_spend_melted = family_spend.melt(
        id_vars="FamilyProfile",
        var_name="Categoría",
        value_name="Gasto Promedio ($)"
    )
    family_spend_melted["Categoría"] = family_spend_melted["Categoría"].map(
        dict(zip(spend_cols, spend_labels))
    )

    fig3 = px.bar(
        family_spend_melted,
        x="Categoría",
        y="Gasto Promedio ($)",
        color="FamilyProfile",
        barmode="group",
        color_discrete_sequence=PALETTE["cat"],
        title="Los hogares sin hijos lideran el gasto en vinos y productos premium",
        labels={"FamilyProfile": "Perfil Familiar"}
    )

    fig3.update_traces(
        marker_line_color="white",
        marker_line_width=0.7
    )

    fig3 = aplicar_estilo_grafico(fig3, legend_bottom=True, height=455)
    fig3.update_yaxes(tickprefix="$", tickformat=",")

    st.plotly_chart(fig3, use_container_width=True)
    st.info(
        "**Análisis:** Los hogares sin hijos registran el mayor gasto promedio en Vinos y Gold. "
        "La diferencia es especialmente marcada frente a hogares con 2 o más hijos."
    )

with col4:
    # Agrupar por estado civil y perfil familiar para obtener gasto premium promedio y volumen de clientes por celda
    bubble_df = (
        fdf
        .groupby(["Marital_Clean", "FamilyProfile"], observed=True)
        .agg(
            AvgHighValueSpend=("HighValueSpend", "mean"),
            Clientes=("HighValueSpend", "size")
        )
        .reset_index()
    )

    # Identificar la combinación con mayor gasto premium promedio
    top_combo = bubble_df.loc[bubble_df["AvgHighValueSpend"].idxmax()]
    top_combo_label = f"{top_combo['Marital_Clean']} · {top_combo['FamilyProfile']}"

    # Identificar qué perfil familiar lidera dentro de cada estado civil
    leaders_by_marital = bubble_df.loc[
        bubble_df.groupby("Marital_Clean")["AvgHighValueSpend"].idxmax()
    ]

    if (leaders_by_marital["FamilyProfile"] == "Sin hijos").all():
        chart_title = "Sin hijos lidera el gasto premium dentro de cada estado civil"
    else:
        chart_title = "Gasto premium promedio según estado civil y perfil familiar"

    # Ordenar perfiles familiares de forma lógica
    available_family_order = [
        f for f in FAMILY_ORDER
        if f in bubble_df["FamilyProfile"].unique()
    ]

    fig4 = px.scatter(
        bubble_df,
        x="FamilyProfile",
        y="Marital_Clean",
        size="Clientes",
        color="AvgHighValueSpend",
        size_max=48,
        color_continuous_scale=["#ECF0F1", "#85C1E9", "#1B2A4A"],
        category_orders={
            "FamilyProfile": available_family_order
        },
        custom_data=["AvgHighValueSpend", "Clientes"],
        title=chart_title,
        labels={
            "FamilyProfile": "Perfil Familiar",
            "Marital_Clean": "Estado Civil",
            "AvgHighValueSpend": "Gasto Promedio Premium ($)",
            "Clientes": "N.° de Clientes"
        }
    )

    fig4.update_traces(
        marker=dict(
            line=dict(width=1, color="white"),
            opacity=0.95
        ),
        hovertemplate=(
            "<b>%{y} · %{x}</b><br>"
            "Gasto premium promedio: $%{customdata[0]:,.0f}<br>"
            "Clientes: %{customdata[1]}"
            "<extra></extra>"
        )
    )

    # Etiquetas dentro de cada burbuja con color dinámico
    annotations = []
    max_avg = bubble_df["AvgHighValueSpend"].max()

    for _, row in bubble_df.iterrows():
        text_color = (
            "white"
            if row["AvgHighValueSpend"] >= max_avg * 0.55
            else PALETTE["primary"]
        )

        annotations.append(
            dict(
                x=row["FamilyProfile"],
                y=row["Marital_Clean"],
                text=f"${row['AvgHighValueSpend']:,.0f}",
                showarrow=False,
                font=dict(
                    color=text_color,
                    size=11,
                    family="Arial"
                )
            )
        )

    fig4 = aplicar_estilo_grafico(
        fig4,
        legend_bottom=False,
        height=500
    )

    fig4.update_layout(
        annotations=annotations,
        coloraxis_colorbar=dict(
            title=dict(
                text="Gasto<br>Promedio ($)",
                font=dict(color=PALETTE["primary"])
            ),
            tickfont=dict(color=PALETTE["primary"])
        ),
        margin=dict(t=80, b=70, l=80, r=120)
    )

    fig4.update_xaxes(
        showgrid=False
    )

    fig4.update_yaxes(
        showgrid=True,
        gridcolor="#E8E8E8"
    )

    st.plotly_chart(fig4, use_container_width=True)

    st.caption(
        "Tamaño de la burbuja = número de clientes · Color = gasto promedio en Vinos + Gold"
    )

    st.info(
        f"**Análisis:** La combinación con mayor gasto premium promedio es "
        f"{top_combo_label}, con ${top_combo['AvgHighValueSpend']:,.0f} por cliente."
    )


# SECCIÓN 3 — CANAL PREFERIDO POR SEGMENTO DE INGRESO
st.markdown(
    "<div class='section-header'>SECCIÓN 3 · CANAL PREFERIDO POR SEGMENTO DE INGRESO</div>",
    unsafe_allow_html=True
)

col5, col6 = st.columns(2)

with col5:
    # Promediar compras por canal según el segmento de ingreso del cliente
    channel_df = (
        fdf
        .groupby("IncomeSegment")[["NumWebPurchases", "NumStorePurchases", "NumCatalogPurchases"]]
        .mean()
        .reset_index()
    )

    # Convertir a formato largo y renombrar canales para el eje del gráfico
    channel_melted = channel_df.melt(
        id_vars="IncomeSegment",
        var_name="Canal",
        value_name="Compras Promedio"
    )

    channel_melted["Canal"] = channel_melted["Canal"].map({
        "NumWebPurchases": "Web",
        "NumStorePurchases": "Tienda Física",
        "NumCatalogPurchases": "Catálogo"
    })

    fig5 = px.bar(
        channel_melted,
        x="IncomeSegment",
        y="Compras Promedio",
        color="Canal",
        barmode="group",
        color_discrete_sequence=[PALETTE["primary"], PALETTE["accent"], PALETTE["gold"]],
        title="A mayor ingreso, crece la preferencia por tienda física y catálogo",
        labels={
            "IncomeSegment": "Segmento de Ingreso",
            "Compras Promedio": "Número Promedio de Compras"
        }
    )

    fig5.update_traces(marker_line_color="white", marker_line_width=0.7)
    fig5 = aplicar_estilo_grafico(fig5, legend_bottom=True, height=455)

    st.plotly_chart(fig5, use_container_width=True)
    st.info(
        "**Análisis:** La tienda física es el canal con mayor número de compras en todos los "
        "segmentos. En el segmento alto, el catálogo también gana relevancia."
    )

with col6:
    # Calcular promedio de compras por canal para cada nivel educativo
    heatmap_df = fdf.groupby("Education")[[
        "NumWebPurchases", "NumStorePurchases",
        "NumCatalogPurchases", "NumDealsPurchases"
    ]].mean()

    # Reordenar filas según jerarquía educativa y renombrar columnas al español
    heatmap_df = heatmap_df.reindex(["Basic", "2n Cycle", "Graduation", "Master", "PhD"])
    heatmap_df.columns = ["Web", "Tienda Física", "Catálogo", "Descuentos"]

    z_values = heatmap_df.values
    max_value = np.nanmax(z_values)

    fig6 = go.Figure(
        data=go.Heatmap(
            z=z_values,
            x=heatmap_df.columns.tolist(),
            y=heatmap_df.index.tolist(),
            colorscale=[[0, "#ECF0F1"], [0.5, "#3498DB"], [1, "#1B2A4A"]],
            showscale=True,
            colorbar=dict(
                title=dict(
                    text="Compras<br>Promedio",
                    font=dict(color=PALETTE["primary"])
                ),
                tickfont=dict(color=PALETTE["primary"])
            ),
            hovertemplate=(
                "<b>%{y}</b><br>Canal: %{x}<br>"
                "Compras promedio: %{z:.1f}<extra></extra>"
            )
        )
    )

    # Añadir etiquetas numéricas sobre cada celda; el color del texto se adapta al fondo para garantizar legibilidad
    annotations = []
    for i, education in enumerate(heatmap_df.index):
        for j, channel in enumerate(heatmap_df.columns):
            value = z_values[i][j]
            text_color = "white" if value >= max_value * 0.55 else PALETTE["primary"]
            annotations.append(dict(
                x=channel, y=education,
                text=f"{value:.1f}",
                showarrow=False,
                font=dict(color=text_color, size=13, family="Arial")
            ))

    fig6.update_layout(
        title="La tienda física domina en todos los niveles educativos; PhD destaca en catálogo",
        xaxis_title="Canal de Compra",
        yaxis_title="Nivel Educativo",
        annotations=annotations
    )

    fig6 = aplicar_estilo_grafico(fig6, legend_bottom=False, height=455)

    st.plotly_chart(fig6, use_container_width=True)
    st.info(
        "**Análisis:** La tienda física lidera en compras para todos los niveles educativos. "
        "Los clientes con PhD también sobresalen en catálogo y web en comparación con otros grupos."
    )


# SECCIÓN 4 — EFECTIVIDAD DE LAS 5 CAMPAÑAS
st.markdown(
    "<div class='section-header'>SECCIÓN 4 · EFECTIVIDAD COMPARATIVA DE LAS 5 CAMPAÑAS</div>",
    unsafe_allow_html=True
)

col7, col8 = st.columns([1.3, 1])

with col7:
    # Columnas binarias de aceptación de cada campaña, incluyendo la última como variable objetivo
    camp_cols = [
        "AcceptedCmp1",
        "AcceptedCmp2",
        "AcceptedCmp3",
        "AcceptedCmp4",
        "AcceptedCmp5",
        "Response"
    ]

    camp_labels = [
        "Campaña 1",
        "Campaña 2",
        "Campaña 3",
        "Campaña 4",
        "Campaña 5",
        "Última Campaña"
    ]

    # Tasa de aceptación de cada campaña
    camp_rates = [fdf[c].mean() * 100 for c in camp_cols]

    camp_df = pd.DataFrame({
        "Campaña": camp_labels,
        "Tasa de Conversión": camp_rates
    })

    # Ordenar de menor a mayor para que la mejor campaña quede arriba
    camp_df_sorted = camp_df.sort_values("Tasa de Conversión", ascending=True)

    # Identificar mejor y peor campaña
    top_campaign = camp_df.loc[camp_df["Tasa de Conversión"].idxmax()]
    bottom_campaign = camp_df.loc[camp_df["Tasa de Conversión"].idxmin()]

    # Resaltar visualmente la campaña con mejor desempeño
    colors = [
        PALETTE["accent"] if campaña == top_campaign["Campaña"] else PALETTE["primary"]
        for campaña in camp_df_sorted["Campaña"]
    ]

    fig7 = go.Figure(
        go.Bar(
            x=camp_df_sorted["Tasa de Conversión"],
            y=camp_df_sorted["Campaña"],
            orientation="h",
            marker=dict(color=colors),
            text=[f"{v:.1f}%" for v in camp_df_sorted["Tasa de Conversión"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Tasa de conversión: %{x:.1f}%"
                "<extra></extra>"
            )
        )
    )

    fig7.update_layout(
        title=f"{top_campaign['Campaña']} presenta la mayor tasa de conversión",
        xaxis_title="Tasa de Conversión (%)",
        yaxis_title="",
        showlegend=False
    )

    fig7 = aplicar_estilo_grafico(
        fig7,
        legend_bottom=False,
        height=455
    )

    fig7.update_xaxes(
        ticksuffix="%",
        range=[0, max(camp_rates) * 1.25]
    )

    st.plotly_chart(fig7, use_container_width=True)

    st.info(
        f"**Hallazgo:** La campaña con mayor conversión es la {top_campaign['Campaña']} "
        f"con **{top_campaign['Tasa de Conversión']:.1f}%**, mientras que la "
        f"{bottom_campaign['Campaña']} presenta la menor tasa con "
        f"**{bottom_campaign['Tasa de Conversión']:.1f}%**."
    )

with col8:
    # Separar clientes que respondieron la última campaña de los que no lo hicieron
    responded = fdf[fdf["Response"] == 1]
    not_responded = fdf[fdf["Response"] == 0]

    categories = ["Gasto Vinos", "Gasto Gold", "Ingreso",
                  "Compras Web", "Compras Tienda", "Gasto Carnes"]

    vars_norm = ["MntWines", "MntGoldProds", "Income",
                 "NumWebPurchases", "NumStorePurchases", "MntMeatProducts"]

    # Normalizar cada variable a escala 0–10 para que sean comparables en el gráfico de radar
    def normalize(dataframe, variable, ref_max):
        if dataframe.empty or ref_max == 0:
            return 0
        return dataframe[variable].mean() / ref_max * 10

    # Calcular el valor máximo de referencia y los vectores normalizados de cada grupo
    maxvals = [fdf[v].max() for v in vars_norm]
    r1 = [normalize(responded, v, m) for v, m in zip(vars_norm, maxvals)]
    r2 = [normalize(not_responded, v, m) for v, m in zip(vars_norm, maxvals)]

    fig8 = go.Figure()

    fig8.add_trace(go.Scatterpolar(
        r=r1 + [r1[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="Respondió (1)",
        line=dict(color=PALETTE["teal"], width=2),
        fillcolor="rgba(26, 188, 156, 0.25)"
    ))

    fig8.add_trace(go.Scatterpolar(
        r=r2 + [r2[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="No respondió (0)",
        line=dict(color=PALETTE["accent"], width=2),
        fillcolor="rgba(192, 57, 43, 0.25)"
    ))

    fig8.update_layout(
        title="El cliente que convierte gasta más en Vinos, Gold y Carnes",
        polar=dict(
            bgcolor="#F8F9FA",
            radialaxis=dict(
                visible=True,
                range=[0, 10],
                gridcolor="#D9DEE7",
                linecolor="#AAB2BD",
                tickfont=dict(color=PALETTE["primary"], size=10)
            ),
            angularaxis=dict(
                gridcolor="#D9DEE7",
                linecolor="#AAB2BD",
                tickfont=dict(color=PALETTE["primary"], size=11)
            )
        )
    )

    fig8 = aplicar_estilo_grafico(fig8, legend_bottom=True, height=455, cartesian=False)

    st.plotly_chart(fig8, use_container_width=True)
    st.info(
        "**Análisis:** Los clientes que aceptaron la última campaña tienen, en promedio, "
        "mayor ingreso y más gasto en Vinos, Gold y Carnes que quienes no respondieron."
    )


# INSIGHT PRINCIPAL

st.markdown("---")

st.markdown(
    "<div class='section-header'>INSIGHT MÁS IMPORTANTE</div>",
    unsafe_allow_html=True
)

st.info(
    "**Insight principal:** El análisis muestra que los clientes de mayor valor "
    "no aparecen de forma aislada, sino que responden a un patrón consistente: concentran mayor "
    "gasto en categorías premium, suelen pertenecer a segmentos familiares y educativos específicos, "
    "y además muestran una mayor intensidad de compra y mejor respuesta a las campañas."
)

# CONCLUSIONES ESTRATÉGICAS
st.markdown("---")

st.markdown(
    "<div class='section-header'>CONCLUSIONES ESTRATÉGICAS PARA EL PRÓXIMO AÑO</div>",
    unsafe_allow_html=True
)

# Tres columnas con las conclusiones estratégicas: perfil, canal y presupuesto
c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("""
    ### Perfil del Cliente Ideal
    - **Edad:** adultos desde 50 años en adelante
    - **Educación:** PhD como grupo más fuerte; Master también relevante
    - **Ingresos:** segmento alto, por encima del tercer tercil
    - **Composición familiar:** sin hijos en casa
    - **Comportamiento:** gasto concentrado en Vinos, Gold y Carnes
    """)

with c2:
    st.markdown("""
    ### Canal Más Efectivo
    - **Tienda física** es el canal con mayor promedio de compras
    - **Catálogo** gana importancia en clientes de ingreso alto y educación PhD
    - La web es relevante, pero no supera a la tienda física en los segmentos analizados
    - Estrategia sugerida: catálogo personalizado + atención en tienda + soporte web
    """)

with c3:
    st.markdown("""
    ### Recomendaciones de Presupuesto
    - Priorizar hogares sin hijos, ingresos altos y educación PhD/Master
    - Reducir inversión en hogares con 2 o más hijos para productos Vinos y Gold
    - Tomar como referencia la última campaña
    - Personalizar mensajes por canal según el perfil de cada segmento
    """)

st.markdown("---")

st.caption(
    "Dashboard desarrollado con Python · Streamlit · Plotly · "
    "Proyecto Final ADM-3083 · Análisis de Segmentación de Clientes de Marketing"
)