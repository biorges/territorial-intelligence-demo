import streamlit as st
import pandas as pd
import geopandas as gpd
import folium
from branca.colormap import LinearColormap
from pathlib import Path
from streamlit_folium import st_folium

# 1. Configuración de página
st.set_page_config(
    page_title="PROSPECTiA | IPDP CDMX (Demo)",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Cargar estilos externos
def inyectar_estilos():
    css_path = Path("data/styles.css")
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

inyectar_estilos()

# 3. Carga de Datos Inteligente Adaptada para el Demo Sanitizado
@st.cache_data
def cargar_datos():
    # Leemos el archivo geográfico recortado públicamente
    gdf = gpd.read_file("data/df_final_con_ids.geojson")

    # Conversión obligatoria para la API de Leaflet/Folium (WGS84)
    gdf = gdf.to_crs(epsg=4326)

    # Forzamos los tipos correctos utilizando los nombres sanitizados
    gdf["CVEGEO"] = gdf["CVEGEO"].astype(str)
    gdf["Indice_Presion"] = gdf["Indice_Presion"].astype(float)
    gdf["CAGR"] = gdf["CAGR"].astype(float)
    gdf["Tasa_Viviendas"] = gdf["Tasa_Viviendas"].astype(float)
    
    return gdf

# Ejecución de la carga de datos
df_mapa = cargar_datos()

# 4. Interfaz del Dashboard en Streamlit
st.title("🏙️ PROSPECTiA: Inteligencia Territorial CDMX")
st.subheader("Demo Público Avanzado - Alcaldía Miguel Hidalgo")
st.markdown("---")

# Layout de dos columnas para visualización interactiva
col_mapa, col_inspector = st.columns([2, 1])

with col_mapa:
    st.write("### Monitor de Tensión Territorial")
    
    # Capa de visualización seleccionada por el usuario
    capa = st.selectbox(
        "Selecciona la capa analítica visible:",
        ["Índice de Presión Especulativa", "Aceleración de Precios (CAGR)", "Tasa de Extracción Airbnb"]
    )
    
    # Mapeo de variables según opción del usuario
    col_analisis = {
        "Índice de Presión Especulativa": "Indice_Presion",
        "Aceleración de Precios (CAGR)": "CAGR",
        "Tasa de Extracción Airbnb": "Tasa_Viviendas"
    }[capa]

    # Configuración de paleta térmica inteligente (Verde -> Amarillo -> Rojo)
    min_val = float(df_mapa[col_analisis].min())
    max_val = float(df_mapa[col_analisis].max())
    
    escala_presion = LinearColormap(
        colors=["#22c55e", "#eab308", "#ef4444"],
        vmin=min_val,
        vmax=max_val,
        caption=capa
    )

    def estilo_poligono(feature):
        val = feature["properties"].get(col_analisis, min_val)
        return {
            "fillColor": escala_presion(val),
            "color": "#ffffff",
            "weight": 1,
            "fillOpacity": 0.75
        }

    # Inicializar mapa centrado en Miguel Hidalgo
    lat_centro = df_mapa.geometry.centroid.y.mean()
    lon_centro = df_mapa.geometry.centroid.x.mean()
    m = folium.Map(location=[lat_centro, lon_centro], zoom_start=13, tiles="cartodbpositron")

    # Inyección de GeoJSON dinámico
    folium.GeoJson(
        df_mapa.__geo_interface__,
        name="AGEBs Demo",
        style_function=estilo_poligono,
        highlight_function=lambda _: {"weight": 2, "color": "#111827", "fillOpacity": 0.95},
        tooltip=folium.GeoJsonTooltip(
            fields=["CVEGEO", col_analisis],
            aliases=["CVEGEO:", f"{capa}:"],
            localize=True,
            sticky=False
        ),
    ).add_to(m)
    escala_presion.add_to(m)

    mapa_interactivo = st_folium(m, width=700, height=500, returned_objects=["last_active_drawing"])

with col_inspector:
    st.write("### Ficha Técnica de Inspección Territorial")
    
    # Lógica de detección mediante clics sobre el mapa
    if mapa_interactivo.get("last_active_drawing"):
        datos_ageb = mapa_interactivo["last_active_drawing"]["properties"]
        cvegeo_seleccionado = str(datos_ageb.get("CVEGEO", ""))
        
        fila = df_mapa.loc[df_mapa["CVEGEO"] == cvegeo_seleccionado]
        
        if not fila.empty:
            fila_real = fila.iloc[0]
            st.success(f"**AGEB Seleccionada:** {fila_real['CVEGEO']}")
            st.metric("Índice de Presión Especulativa", f"{fila_real['Indice_Presion']:.3f}")
            st.metric("Tasa de Crecimiento Anual Compuesta (CAGR)", f"{fila_real['CAGR']:.2%}")
            st.metric("Tasa de Extracción Habitacional (Airbnb/km²)", f"{fila_real['Tasa_Viviendas']:.3f}")
        else:
            st.info("Selecciona un polígono válido en el mapa interactivo para desplegar su ficha analítica.")
    else:
        st.info("Haz clic sobre cualquier AGEB en el mapa para auditar sus variables inmobiliarias.")
