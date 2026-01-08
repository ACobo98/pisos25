import streamlit as st
import math
from PIL import Image, ImageDraw
from datetime import datetime
import os

# --- Page Configuration ---
st.set_page_config(page_title="Diseñador de Pisos Modulares", layout="wide")
st.title("🟦 Diseñador de Pisos: Moneda, Laminado y Cuadro")

# --- Product Constants ---
TAMANO_BALDOSA_M = 0.33   # <--- Actualizado a 33cm
TIPOS_PISO = ["Moneda", "Laminado", "Cuadro"]

# --- Sidebar: Selección de Tipo de Piso ---
st.sidebar.header("1. Tipo de Piso")
tipo_piso = st.sidebar.selectbox("Seleccione el modelo", TIPOS_PISO)

# --- Sidebar: Input Parameters ---
st.sidebar.header("2. Dimensiones del Área")
modo = st.sidebar.radio("Modo de entrada", ["Metros", "Piezas"])

if modo == "Metros":
    ancho_m = st.sidebar.number_input("Ancho deseado (m)", min_value=0.1, step=0.1, value=5.0)
    largo_m = st.sidebar.number_input("Largo deseado (m)", min_value=0.1, step=0.1, value=6.0)
else:
    piezas_ancho_in = st.sidebar.number_input("Piezas de ancho", min_value=1, step=1, value=15)
    piezas_largo_in = st.sidebar.number_input("Piezas de largo", min_value=1, step=1, value=18)
    ancho_m = piezas_ancho_in * TAMANO_BALDOSA_M
    largo_m = piezas_largo_in * TAMANO_BALDOSA_M

# --- Sidebar: Prices and Colors ---
st.sidebar.header("3. Precios y Colores")
precio_m2 = st.sidebar.number_input("Precio por m² ($)", min_value=0.0, step=0.5, value=20.00)

# Paleta de colores actualizada
PALETA = ["Negro", "Gris", "Rojo", "Azul", "Amarillo", "Naranja", "Blanco", "Terra"]
color_principal = st.sidebar.selectbox("Color base del piso", PALETA)

# --- Main Calculation Logic ---
# Calculamos cuántas baldosas enteras caben
baldosas_enteras_ancho = math.floor(ancho_m / TAMANO_BALDOSA_M)
espacio_cubierto_ancho = baldosas_enteras_ancho * TAMANO_BALDOSA_M
espacio_sobrante_ancho = ancho_m - espacio_cubierto_ancho

baldosas_enteras_largo = math.floor(largo_m / TAMANO_BALDOSA_M)
espacio_cubierto_largo = baldosas_enteras_largo * TAMANO_BALDOSA_M
espacio_sobrante_largo = largo_m - espacio_cubierto_largo

st.sidebar.header("4. Ajustes de Corte")
st.sidebar.markdown(f"**Ancho:** {baldosas_enteras_ancho} baldosas ({espacio_cubierto_ancho:.2f}m). Faltan **{espacio_sobrante_ancho*100:.1f} cm**.")

# Opciones simplificadas (Sin Filos)
opciones_acabado = ["Dejar espacio libre", "Completar con Pieza Cortada"]

col_izq, col_der = st.sidebar.columns(2)
acabado_izquierdo = col_izq.selectbox("Izquierda", opciones_acabado, key="acabado_izq")
acabado_derecho = col_der.selectbox("Derecha", opciones_acabado, key="acabado_der")

st.sidebar.markdown(f"**Largo:** {baldosas_enteras_largo} baldosas ({espacio_cubierto_largo:.2f}m). Faltan **{espacio_sobrante_largo*100:.1f} cm**.")
col_arr, col_abj = st.sidebar.columns(2)
acabado_arriba = col_arr.selectbox("Arriba", opciones_acabado, key="acabado_arr")
acabado_abajo = col_abj.selectbox("Abajo", opciones_acabado, key="acabado_abj")

# --- Calculate pieces to dispatch and final dimensions ---
piezas_ancho_despachar = baldosas_enteras_ancho
dim_final_ancho = espacio_cubierto_ancho
ancho_necesita_corte = False

# Lógica Ancho
if acabado_izquierdo == "Completar con Pieza Cortada":
    piezas_ancho_despachar += 1
    ancho_necesita_corte = True
if acabado_derecho == "Completar con Pieza Cortada" and acabado_izquierdo != "Completar con Pieza Cortada":
    piezas_ancho_despachar += 1
    ancho_necesita_corte = True
# Si se corta, la dimensión cubierta es la total solicitada por el usuario (o casi)
if ancho_necesita_corte: 
    dim_final_ancho = ancho_m

# Lógica Largo
piezas_largo_despachar = baldosas_enteras_largo
dim_final_largo = espacio_cubierto_largo
largo_necesita_corte = False

if acabado_arriba == "Completar con Pieza Cortada":
    piezas_largo_despachar += 1
    largo_necesita_corte = True
if acabado_abajo == "Completar con Pieza Cortada" and acabado_arriba != "Completar con Pieza Cortada":
    piezas_largo_despachar += 1
    largo_necesita_corte = True

if largo_necesita_corte: 
    dim_final_largo = largo_m

# --- Color Grid Logic (State Management) ---
piezas_ancho = piezas_ancho_despachar
piezas_largo = piezas_largo_despachar

grid_shape_actual = (piezas_largo, piezas_ancho)

# Inicializar o Resetear Grid si cambian dimensiones
if ("grid_colors" not in st.session_state) or \
   ("grid_shape" not in st.session_state) or \
   (st.session_state["grid_shape"] != grid_shape_actual):
    st.session_state["grid_colors"] = [[color_principal for _ in range(piezas_ancho)] for _ in range(piezas_largo)]
    st.session_state["grid_shape"] = grid_shape_actual
    st.session_state.color_base_actual = color_principal

# Si el usuario cambia el color base principal, actualizamos todo (a menos que esté en modo manual)
elif ("color_base_actual" in st.session_state and st.session_state.color_base_actual != color_principal) and not st.session_state.get("manual_mode_active", False):
    st.session_state["grid_colors"] = [[color_principal for _ in range(piezas_ancho)] for _ in range(piezas_largo)]
    st.session_state.color_base_actual = color_principal

# --- Standard Designs and Manual Editing Section ---
st.sidebar.header("5. Diseños y Personalización")

# Funciones de diseño (Lógica de matriz)
def aplicar_ajedrez(grid, nrows, ncols, c_impar, c_par):
    for r in range(nrows):
        for c in range(ncols):
            grid[r][c] = c_impar if ((r + c) % 2 == 0) else c_par

def rellenar_base(grid, nrows, ncols, c_base):
    for r in range(nrows):
        for c in range(ncols):
            grid[r][c] = c_base

def trazar_marco_interno(grid, nrows, ncols, c_marco):
    if nrows < 3 or ncols < 3: return False
    for i in range(1, nrows - 1):
        grid[i][1] = c_marco
        grid[i][ncols - 2] = c_marco
    for j in range(1, ncols - 1):
        grid[1][j] = c_marco
        grid[nrows - 2][j] = c_marco
    return True

def trazar_marco_externo(grid, nrows, ncols, c_marco):
    for i in range(nrows):
        grid[i][0] = c_marco
        grid[i][ncols - 1] = c_marco
    for j in range(ncols):
        grid[0][j] = c_marco
        grid[nrows - 1][j] = c_marco

# UI de Diseños
preset_enabled = st.sidebar.checkbox("Usar diseño estándar", value=False)
if preset_enabled:
    st.session_state.manual_mode_active = True
    preset_name = st.sidebar.selectbox(
        "Diseño", 
        ["Ajedrez", "Ajedrez + marco interno", "Marco con base uniforme", "Marco doble con base uniforme"]
    )

    if preset_name == "Ajedrez":
        c1 = st.sidebar.selectbox("Color 1", PALETA, index=PALETA.index(color_principal))
        def_c2 = [c for c in PALETA if c != c1][0]
        c2 = st.sidebar.selectbox("Color 2", PALETA, index=PALETA.index(def_c2))
        if st.sidebar.button("Aplicar Ajedrez"):
            aplicar_ajedrez(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c1, c2)

    elif "Ajedrez + marco interno" in preset_name:
        c1 = st.sidebar.selectbox("Color 1 (Ajedrez)", PALETA, index=PALETA.index(color_principal))
        def_c2 = [c for c in PALETA if c != c1][0]
        c2 = st.sidebar.selectbox("Color 2 (Ajedrez)", PALETA, index=PALETA.index(def_c2))
        c_marco = st.sidebar.selectbox("Color Marco", PALETA, index=0)
        if st.sidebar.button("Aplicar"):
            aplicar_ajedrez(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c1, c2)
            trazar_marco_interno(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c_marco)

    elif "Marco con base uniforme" in preset_name:
        c_base = st.sidebar.selectbox("Fondo", PALETA, index=PALETA.index(color_principal))
        c_marco = st.sidebar.selectbox("Marco", PALETA, index=0)
        if st.sidebar.button("Aplicar"):
            rellenar_base(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c_base)
            trazar_marco_interno(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c_marco)
            
    elif "Marco doble con base uniforme" in preset_name:
        c_base = st.sidebar.selectbox("Fondo", PALETA, index=PALETA.index(color_principal))
        c_ext = st.sidebar.selectbox("Marco Exterior", PALETA, index=0)
        c_int = st.sidebar.selectbox("Marco Interior", PALETA, index=1)
        if st.sidebar.button("Aplicar"):
            rellenar_base(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c_base)
            trazar_marco_externo(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c_ext)
            trazar_marco_interno(st.session_state["grid_colors"], piezas_largo, piezas_ancho, c_int)

# Edición Manual
manual_mode = st.sidebar.checkbox("Activar edición manual (celda por celda)", value=False)
if manual_mode:
    st.session_state.manual_mode_active = True
    st.sidebar.markdown("##### Pintar celdas individuales")
    fila_sel = st.sidebar.number_input("Fila (1=arriba)", 1, piezas_largo, 1)
    col_sel = st.sidebar.number_input("Columna (1=izq)", 1, piezas_ancho, 1)
    color_celda = st.sidebar.selectbox("Color a pintar", PALETA)
    
    col_btn1, col_btn2 = st.sidebar.columns(2)
    if col_btn1.button("Pintar celda"):
        st.session_state["grid_colors"][fila_sel - 1][col_sel - 1] = color_celda
    
    if col_btn2.button("🔄 Resetear Todo"):
        st.session_state["grid_colors"] = [[color_principal for _ in range(piezas_ancho)] for _ in range(piezas_largo)]

# --- Result and Quotation ---
st.subheader("📐 Resultado del Diseño")
st.write(f"**Piso Seleccionado:** {tipo_piso}")
st.write(f"**Dimensión final cubierta:** {dim_final_ancho:.2f} m × {dim_final_largo:.2f} m")

total_baldosas = piezas_ancho_despachar * piezas_largo_despachar
precio_por_baldosa = precio_m2 * (TAMANO_BALDOSA_M ** 2)
costo_total = total_baldosas * precio_por_baldosa

st.success(f"**Total Baldosas:** {total_baldosas} u. | **Costo Estimado:** ${costo_total:,.2f}")

# --- Photorealistic Preview with Pillow ---
st.subheader("🖼️ Vista Previa del Diseño")

@st.cache_data
def load_images(tipo_piso_sel, color_palette):
    """
    Carga dinámicamente las imágenes basadas en el tipo de piso.
    Estructura esperada: Imagenes/{tipo_piso}/{color}.png
    Convierte el nombre del color a minúsculas para coincidir con archivos.
    """
    images = {}
    
    # Manejo de error por si faltan carpetas
    folder_path = os.path.join("Imagenes", tipo_piso_sel)
    if not os.path.exists(folder_path):
        st.error(f"No se encuentra la carpeta de imágenes: {folder_path}")
        return None

    try:
        for color_name in color_palette:
            # Asumimos que el archivo es "rojo.png", "negro.png" (minusculas)
            filename = f"{color_name.lower()}.png"
            filepath = os.path.join(folder_path, filename)
            
            if os.path.exists(filepath):
                images[color_name] = Image.open(filepath).convert("RGBA")
            else:
                # Fallback: crear un cuadrado de color solido si falta la imagen
                # para que el programa no se rompa
                st.warning(f"Falta imagen: {filepath}. Usando color sólido.")
                color_map = {"Negro":(20,20,20), "Gris":(128,128,128), "Rojo":(200,50,50), "Azul":(50,50,200), "Amarillo":(255,255,0), "Naranja":(255,165,0), "Blanco":(250,250,250), "Terra":(139,69,19)}
                rgb = color_map.get(color_name, (100,100,100))
                images[color_name] = Image.new("RGBA", (100,100), (*rgb, 255))

        # Cargar marca de agua
        wm_path = os.path.join("Imagenes", "marca_de_agua", "logo_marca.png")
        if os.path.exists(wm_path):
            images["marca_de_agua"] = Image.open(wm_path).convert("RGBA")
        else:
            images["marca_de_agua"] = None
            
        return images
    except Exception as e:
        st.error(f"Error cargando imágenes: {e}")
        return None

def draw_dashed_line(draw, start_pos, end_pos, color="red", width=5, dash_length=15):
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    distance = math.sqrt(dx**2 + dy**2)
    if distance == 0: return
    dash_count = int(distance / dash_length)
    for i in range(0, dash_count, 2):
        start_dash_x = start_pos[0] + (dx * i * dash_length / distance)
        start_dash_y = start_pos[1] + (dy * i * dash_length / distance)
        end_dash_x = start_pos[0] + (dx * (i + 1) * dash_length / distance)
        end_dash_y = start_pos[1] + (dy * (i + 1) * dash_length / distance)
        draw.line([(start_dash_x, start_dash_y), (end_dash_x, end_dash_y)], fill=color, width=width)

# Cargamos imagenes del TIPO seleccionado
loaded_images = load_images(tipo_piso, PALETA)

if loaded_images:
    # Usamos una imagen de referencia para obtener tamaño en pixeles
    ref_img = list(loaded_images.values())[0] # Primera imagen disponible
    tile_w, tile_h = ref_img.size
    
    grid_w_px = piezas_ancho * tile_w
    grid_h_px = piezas_largo * tile_h
    
    # Lienzo
    canvas = Image.new("RGBA", (grid_w_px, grid_h_px), (255, 255, 255, 255))
    
    # 1. Dibujar Baldosas
    for r in range(piezas_largo):
        for c in range(piezas_ancho):
            tile_color_name = st.session_state["grid_colors"][r][c]
            if tile_color_name in loaded_images:
                tile_img = loaded_images[tile_color_name]
                # Redimensionar si la imagen cargada no coincide con referencia (seguridad)
                if tile_img.size != (tile_w, tile_h):
                    tile_img = tile_img.resize((tile_w, tile_h))
                    
                pos_x = c * tile_w
                pos_y = r * tile_h
                canvas.paste(tile_img, (pos_x, pos_y), tile_img)
    
    # 2. Dibujar Líneas de Corte
    draw = ImageDraw.Draw(canvas)
    
    # Corte Derecha
    if acabado_derecho == "Completar con Pieza Cortada":
        cut_x = (piezas_ancho - 1) * tile_w + (tile_w / 2) # Asumimos corte al medio como indicativo
        draw_dashed_line(draw, (cut_x, 0), (cut_x, grid_h_px))
    
    # Corte Izquierda
    if acabado_izquierdo == "Completar con Pieza Cortada":
        cut_x = (tile_w / 2)
        draw_dashed_line(draw, (cut_x, 0), (cut_x, grid_h_px))

    # Corte Abajo
    if acabado_abajo == "Completar con Pieza Cortada":
        cut_y = (piezas_largo - 1) * tile_h + (tile_h / 2)
        draw_dashed_line(draw, (0, cut_y), (grid_w_px, cut_y))

    # Corte Arriba
    if acabado_arriba == "Completar con Pieza Cortada":
        cut_y = (tile_h / 2)
        draw_dashed_line(draw, (0, cut_y), (grid_w_px, cut_y))
    
    # 3. Marca de Agua
    if loaded_images.get("marca_de_agua"):
        watermark = loaded_images["marca_de_agua"]
        wm_w, wm_h = watermark.size
        # Escalar al 80% del ancho del canvas
        scale_factor = 0.5
        target_w = int(grid_w_px * scale_factor)
        target_h = int(target_w * (wm_h / wm_w)) 
        resized_wm = watermark.resize((target_w, target_h), Image.Resampling.LANCZOS)
        
        pos_wm_x = (grid_w_px - target_w) // 2
        pos_wm_y = (grid_h_px - target_h) // 2
        canvas.paste(resized_wm, (pos_wm_x, pos_wm_y), resized_wm)
    
    # Display in Streamlit
    st.image(canvas, caption="Diseño generado")
    
    # Botón de Descarga
    from io import BytesIO
    buf = BytesIO()
    canvas.save(buf, format="PNG")
    byte_im = buf.getvalue()
    st.download_button(
        label="⬇️ Descargar Imagen del Diseño",
        data=byte_im,
        file_name=f"diseño_{tipo_piso}_{datetime.now().strftime('%H%M')}.png",
        mime="image/png"
    )

# --- Dispatch Breakdown and Export Section ---
st.markdown("---")
st.subheader("📋 Cotización y Desglose")

tile_counts = {}
for row in st.session_state["grid_colors"]:
    for c in row:
        tile_counts[c] = tile_counts.get(c, 0) + 1

desglose_texto = ""
for c, cant in tile_counts.items():
    desglose_texto += f"- {tipo_piso} color {c}: {cant} unidades\n"

now = datetime.now()
fecha_cotizacion = now.strftime("%Y-%m-%d %H:%M:%S")

texto_cotizacion = f"""
========================================
COTIZACIÓN - PISO {tipo_piso.upper()}
========================================
Fecha: {fecha_cotizacion}
----------------------------------------
DIMENSIONES
----------------------------------------
- Cubierto: {dim_final_ancho:.2f} m x {dim_final_largo:.2f} m
- Área Total: {(dim_final_ancho * dim_final_largo):.2f} m²
----------------------------------------
MATERIALES ({tipo_piso} - 33x33cm)
----------------------------------------
{desglose_texto}
TOTAL UNIDADES: {total_baldosas}
----------------------------------------
COSTO ESTIMADO: ${costo_total:,.2f}
========================================
"""

colA, colB = st.columns(2)
with colA:
    st.text_area("Texto para copiar:", texto_cotizacion, height=300)
with colB:
    st.markdown("**Resumen Visual**")
    if tile_counts:
        st.table({"Color": list(tile_counts.keys()), "Cantidad": list(tile_counts.values())})