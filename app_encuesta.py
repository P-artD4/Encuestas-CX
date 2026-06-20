# ============================================================
# ENCUESTA CX — ENTEL DIGITAL
# Página pública donde el cliente responde NPS/CSAT
# Recibe parámetros por URL: ?cliente=X&interaccion=Y&encuesta=Z&etapa=W
# Ejecutar: streamlit run app_encuesta.py
# ============================================================

import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Encuesta CX — Entel Digital",
    page_icon="📋",
    layout="centered",
    initial_sidebar_state="collapsed"
)

GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/1fr63q7FIJ-Ra44z8bCG5bw5hayYYIAKZIgmlHw786PM/edit"

SCOPES = ["https://www.googleapis.com/auth/spreadsheets",
          "https://www.googleapis.com/auth/drive"]

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .block-container { padding-top: 2rem; max-width: 640px; }

    .header-box {
        background: linear-gradient(135deg, #0F1F38 0%, #1F497D 100%);
        padding: 28px 32px; border-radius: 14px;
        color: white; margin-bottom: 28px; text-align:center;
    }
    .header-box h1 { margin:0; font-size:22px; font-weight:700; color:white; }
    .header-box p  { margin:6px 0 0; color:#CBD5E1; font-size:13px; }

    .nps-scale { display:flex; gap:6px; justify-content:center; flex-wrap:wrap; }

    .gracias-box {
        background: #F0F8EC; border: 1.5px solid #70AD47;
        border-radius: 14px; padding: 32px; text-align:center;
    }

    footer {visibility: hidden;}
    #MainMenu {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
# CONEXIÓN A GOOGLE SHEETS
# ════════════════════════════════════════════════════════════
@st.cache_resource(show_spinner=False)
def conectar_sheets():
    creds_dict = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    return gspread.authorize(creds)


def obtener_hoja(nombre):
    cliente = conectar_sheets()
    sheet = cliente.open_by_url(GOOGLE_SHEET_URL)
    return sheet.worksheet(nombre)


def obtener_preguntas_etapa(etapa):
    """Lee las preguntas correspondientes a la etapa desde la hoja Preguntas."""
    ws = obtener_hoja('Preguntas')
    datos = ws.get_all_records()
    return [p for p in datos if p.get('Etapa') == etapa]


def registrar_respuestas(n_cliente, id_interaccion, id_encuesta, etapa, respuestas):
    """Escribe cada respuesta como una fila en la hoja Respuestas
    y actualiza el estado de la encuesta a Respondida."""

    ws_resp = obtener_hoja('Respuestas')
    headers_resp = ws_resp.row_values(1)

    filas_nuevas = []
    for id_pregunta, tipo_metrica, valor in respuestas:
        fila = []
        for h in headers_resp:
            if h == 'ID_Encuesta':      fila.append(id_encuesta)
            elif h == 'ID_Interaccion': fila.append(id_interaccion)
            elif h == 'N_Cliente':      fila.append(n_cliente)
            elif h == 'ID_Pregunta':    fila.append(id_pregunta)
            elif h == 'Etapa':          fila.append(etapa)
            elif h == 'Tipo_Metrica':   fila.append(tipo_metrica)
            elif h == 'Respuesta':      fila.append(valor)
            else: fila.append('')
        filas_nuevas.append(fila)

    ws_resp.append_rows(filas_nuevas)

    # Actualizar estado de la encuesta
    ws_enc = obtener_hoja('Encuestas')
    datos_enc = ws_enc.get_all_values()
    headers_enc = datos_enc[0]
    idx_id = headers_enc.index('ID_Encuesta')
    idx_estado = headers_enc.index('Estado') if 'Estado' in headers_enc else None
    idx_fecha_resp = (headers_enc.index('Fecha_Respuesta')
                      if 'Fecha_Respuesta' in headers_enc else None)

    for i, fila in enumerate(datos_enc[1:], start=2):
        if fila[idx_id] == id_encuesta:
            if idx_estado is not None:
                ws_enc.update_cell(i, idx_estado+1, 'Respondida')
            if idx_fecha_resp is not None:
                ws_enc.update_cell(i, idx_fecha_resp+1,
                                   datetime.now().strftime('%Y-%m-%d %H:%M'))
            break


ETAPAS_TEXTO = {
    'Comercializacion': 'tu proceso de contratación',
    'Implementacion':   'la implementación del servicio',
    'Incidente':         'la atención de tu incidente reciente',
    'Baja de servicio':  'tu experiencia general',
}


# ════════════════════════════════════════════════════════════
# LEER PARÁMETROS DE LA URL
# ════════════════════════════════════════════════════════════
params = st.query_params
n_cliente      = params.get('cliente', None)
id_interaccion = params.get('interaccion', None)
id_encuesta    = params.get('encuesta', None)
etapa          = params.get('etapa', None)

st.markdown("""
<div class="header-box">
    <h1>📋 Tu opinión nos importa</h1>
    <p>Entel Digital — Experiencia de Cliente</p>
</div>
""", unsafe_allow_html=True)

if not all([n_cliente, id_interaccion, id_encuesta, etapa]):
    st.warning("⚠️ Este link de encuesta no es válido o está incompleto. "
              "Por favor verifica el link recibido por correo.")
    st.stop()

if 'enviado' not in st.session_state:
    st.session_state['enviado'] = False

if st.session_state['enviado']:
    st.markdown("""
    <div class="gracias-box">
        <h2 style="color:#2E7D32; margin:0 0 8px;">✅ ¡Gracias por tu respuesta!</h2>
        <p style="color:#3A700E; font-size:14px; margin:0;">
            Tu opinión ha sido registrada y nos ayuda a mejorar
            nuestro servicio. Puedes cerrar esta ventana.
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

with st.spinner("Cargando encuesta..."):
    try:
        preguntas = obtener_preguntas_etapa(etapa)
    except Exception as e:
        st.error(f"No se pudo cargar la encuesta: {e}")
        st.stop()

if not preguntas:
    st.warning("No hay preguntas configuradas para esta etapa.")
    st.stop()

etapa_desc = ETAPAS_TEXTO.get(etapa, etapa)
st.markdown(f"Queremos saber cómo fue **{etapa_desc}**. "
           f"Esto te tomará menos de 2 minutos.")
st.markdown("---")

with st.form("form_encuesta"):
    respuestas_capturadas = []

    for p in preguntas:
        id_pregunta = p.get('ID_Pregunta')
        texto       = p.get('Texto_Pregunta', p.get('Texto', ''))
        tipo        = p.get('Tipo_Metrica')

        st.markdown(f"**{texto}**")

        if tipo == 'NPS':
            valor = st.slider("", 0, 10, 5, key=f"nps_{id_pregunta}",
                              label_visibility="collapsed")
            st.caption("0 = Nada probable · 10 = Muy probable")
            respuestas_capturadas.append((id_pregunta, tipo, valor))

        elif tipo == 'CSAT':
            valor = st.radio("", [1,2,3,4,5],
                             format_func=lambda x: "⭐"*x,
                             horizontal=True, key=f"csat_{id_pregunta}",
                             label_visibility="collapsed")
            respuestas_capturadas.append((id_pregunta, tipo, valor))

        elif tipo == 'Categoria':
            opciones = ['Técnico - Conectividad','Técnico - Cloud','Comercial',
                       'Facturación','Seguridad','Otro']
            valor = st.selectbox("", opciones, key=f"cat_{id_pregunta}",
                                 label_visibility="collapsed")
            respuestas_capturadas.append((id_pregunta, tipo, valor))

        elif tipo == 'Binaria':
            valor = st.radio("", ['Sí','No'], horizontal=True,
                             key=f"bin_{id_pregunta}", label_visibility="collapsed")
            respuestas_capturadas.append((id_pregunta, tipo, valor))

        elif tipo == 'Abierta':
            valor = st.text_area("", key=f"abierta_{id_pregunta}",
                                 label_visibility="collapsed",
                                 placeholder="Escribe tu comentario aquí (opcional)")
            if valor:
                respuestas_capturadas.append((id_pregunta, tipo, valor))

        st.markdown("")

    enviado = st.form_submit_button("Enviar respuestas", use_container_width=True, type="primary")

    if enviado:
        with st.spinner("Registrando tus respuestas..."):
            try:
                registrar_respuestas(n_cliente, id_interaccion, id_encuesta,
                                    etapa, respuestas_capturadas)
                st.session_state['enviado'] = True
                st.rerun()
            except Exception as e:
                st.error(f"❌ Ocurrió un error al registrar tu respuesta: {e}")
                st.info("Por favor intenta nuevamente o contacta a tu ejecutivo.")
