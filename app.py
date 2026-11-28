import os
import tempfile
import uuid
import cv2
import streamlit as st
from analyzer import analyze_dog_behavior

if "GEMINI_API_KEY" in st.secrets:
    os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]

st.set_page_config(
    page_title="Dog Body Language Analyzer v3 (free)",
    page_icon="🐕",
    layout="wide",
)

# --- FREE TIER GUARDRAIL ---
MAX_DURATION_SECONDS = 30.0

# --- TRANSLATION DICTIONARY ---
TRANSLATIONS = {
    "English": {
        "title": "🐕 Dog Body Language Analyzer v3 (free)",
        "config_header": "Configuration",
        "mock_mode": "Use Mock Mode (Bypass API Quota)",
        "free_access_info": "🆓 **Free Access Active**\n\n• Max video length: **{length}s**\n• No subscription required",
        "app_intro": "Upload a short video of your dog to analyze posture, ears, tail signals, and emotional state.",
        "uploader_label": "Choose a video file (.mp4, .mov, .avi)",
        "uploaded_video_header": "Uploaded Video",
        "detected_length": "⏱️ Detected Length: **{duration:.1f}s** | Limit: **{limit}s**",
        "report_header": "Behavioral Analysis Report",
        "clip_exceeds": "⚠️ **Clip exceeds the {limit}s limit!**\n\nThis video is **{duration:.1f} seconds long**, which is longer than the current **{limit}s** limit. Please upload a shorter clip to proceed.",
        "btn_analyze": "Analyze Behavior",
        "initializing_pipeline": "Initializing Analysis Pipeline...",
        "analysis_complete": "Analysis Complete!",
        "analysis_failed": "Analysis Failed",
        "upload_prompt": "Please upload a video file to get started.",
        "disclaimer": "⚠️ **Disclaimer:** This application uses AI models to evaluate visual cues in video clips for educational and informational purposes only. It is not a substitute for professional veterinary advice, formal behavioral diagnosis, or certified dog training consultation. If your dog exhibits severe anxiety, aggression, or sudden behavioral changes, please consult a qualified veterinary behaviorist or certified professional trainer.",
    },
    "Français": {
        "title": "🐕 Dog Body Language Analyzer v3 (free)",
        "config_header": "Configuration",
        "mock_mode": "Utiliser le mode simulation (Bypass API)",
        "free_access_info": "🆓 **Accès gratuit actif**\n\n• Durée max de la vidéo : **{length}s**\n• Aucun abonnement requis",
        "app_intro": "Téléchargez une courte vidéo de votre chien pour analyser sa posture, ses oreilles, sa queue et son état émotionnel.",
        "uploader_label": "Choisissez un fichier vidéo (.mp4, .mov, .avi)",
        "uploaded_video_header": "Vidéo téléchargée",
        "detected_length": "⏱️ Durée détectée : **{duration:.1f}s** | Limite : **{limit}s**",
        "report_header": "Rapport d'analyse comportementale",
        "clip_exceeds": "⚠️ **La vidéo dépasse la limite de {limit}s !**\n\nCette vidéo dure **{duration:.1f} secondes**, ce qui dépasse la limite actuelle de **{limit} secondes**. Veuillez télécharger un extrait plus court.",
        "btn_analyze": "Analyser le comportement",
        "initializing_pipeline": "Initialisation de l'analyse...",
        "analysis_complete": "Analyse terminée !",
        "analysis_failed": "Échec de l'analyse",
        "upload_prompt": "Veuillez télécharger une vidéo pour commencer.",
        "disclaimer": "⚠️ **Avertissement :** Cette application utilise des modèles d'IA à des fins éducatives et informatives uniquement. Elle ne remplace en aucun cas les conseils d'un vétérinaire ou d'un éducateur canin certifié en cas de changements comportementaux soudains.",
    },
    "Español": {
        "title": "🐕 Dog Body Language Analyzer v3 (free)",
        "config_header": "Configuración",
        "mock_mode": "Usar Modo Simulación (Bypass API)",
        "free_access_info": "🆓 **Acceso gratuito activo**\n\n• Duración máx. del video: **{length}s**\n• No requiere suscripción",
        "app_intro": "Sube un video corto de tu perro para analizar su postura, orejas, señales de la cola y estado emocional.",
        "uploader_label": "Selecciona un archivo de video (.mp4, .mov, .avi)",
        "uploaded_video_header": "Video Subido",
        "detected_length": "⏱️ Duración detectada: **{duration:.1f}s** | Límite: **{limit}s**",
        "report_header": "Informe de Análisis de Comportamiento",
        "clip_exceeds": "⚠️ **¡El video excede el límite de {limit}s!**\n\nEste video dura **{duration:.1f} segundos**, lo cual supera el límite actual de **{limit} segundos**. Sube un clip más corto para continuar.",
        "btn_analyze": "Analizar Comportamiento",
        "initializing_pipeline": "Iniciando análisis...",
        "analysis_complete": "¡Análisis completado!",
        "analysis_failed": "Error en el análisis",
        "upload_prompt": "Por favor, sube un video para comenzar.",
        "disclaimer": "⚠️ **Aviso legal:** Esta aplicación utiliza inteligencia artificial solo con fines educativos e informativos. No sustituye el diagnóstico ni la consulta de un veterinario o entrenador canin profesional.",
    },
}


# --- HELPER FUNCTIONS ---
def downsample_video(input_path: str, target_fps: int = 10, max_height: int = 720) -> str:
    cap = cv2.VideoCapture(input_path)
    original_fps = cap.get(cv2.CAP_PROP_FPS)
    if original_fps <= 0:
        original_fps = 30.0

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    if height > max_height:
        scale = max_height / height
        new_height = max_height
        new_width = int(width * scale)
    else:
        new_height = height
        new_width = width

    skip_ratio = max(1, int(round(original_fps / target_fps)))

    output_tfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    output_path = output_tfile.name

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, target_fps, (new_width, new_height))

    frame_idx = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % skip_ratio == 0:
            if new_height != height or new_width != width:
                frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
            out.write(frame)

        frame_idx += 1

    cap.release()
    out.release()
    return output_path


# --- LANGUAGE SELECTOR ---
selected_lang = st.sidebar.selectbox("🌐 Language / Langue / Idioma", ["English", "Français", "Español"])
t = TRANSLATIONS[selected_lang]

st.title(t["title"])

# --- SESSION STATE ---
if "analysis_report" not in st.session_state:
    st.session_state.analysis_report = None

# --- SIDEBAR CONFIGURATION ---
st.sidebar.header(t["config_header"])
use_mock_mode = st.sidebar.checkbox(t["mock_mode"], value=False)
st.sidebar.info(t["free_access_info"].format(length=int(MAX_DURATION_SECONDS)))

# --- MAIN WORKFLOW ---
st.markdown(t["app_intro"])

uploaded_file = st.file_uploader(t["uploader_label"], type=["mp4", "mov", "avi"])

if uploaded_file is not None:
    file_extension = os.path.splitext(uploaded_file.name)[1]
    if not file_extension:
        file_extension = ".mp4"
    raw_filename = f"temp_raw_{uuid.uuid4().hex}{file_extension}"
    optimized_filename = None

    try:
        with open(raw_filename, "wb") as f:
            f.write(uploaded_file.getbuffer())

        with st.spinner("Optimizing video stream for fast AI processing..."):
            optimized_filename = downsample_video(raw_filename, target_fps=10, max_height=720)

        cap = cv2.VideoCapture(optimized_filename)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        cap.release()

        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader(t["uploaded_video_header"])
            st.video(uploaded_file)
            st.caption(t["detected_length"].format(duration=duration, limit=int(MAX_DURATION_SECONDS)))

        with col2:
            st.subheader(t["report_header"])

            if duration > MAX_DURATION_SECONDS:
                st.warning(
                    t["clip_exceeds"].format(duration=duration, limit=int(MAX_DURATION_SECONDS))
                )
            else:
                if st.button(t["btn_analyze"], type="primary"):
                    with st.status(t["initializing_pipeline"], expanded=True) as status_box:
                        def update_status_ui(msg):
                            status_box.write(f"👉 {msg}")

                        try:
                            report = analyze_dog_behavior(
                                optimized_filename,
                                use_mock=use_mock_mode,
                                status_callback=update_status_ui,
                                language=selected_lang,
                            )
                            status_box.update(label=t["analysis_complete"], state="complete", expanded=False)
                            st.session_state.analysis_report = report
                            st.rerun()
                        except Exception as e:
                            status_box.update(label=t["analysis_failed"], state="error", expanded=True)
                            st.error(f"An error occurred during analysis: {e}")

            if st.session_state.analysis_report:
                st.markdown(st.session_state.analysis_report)

    finally:
        if os.path.exists(raw_filename):
            os.remove(raw_filename)
        if optimized_filename and os.path.exists(optimized_filename):
            os.remove(optimized_filename)

    st.markdown("---")
    st.caption(t["disclaimer"])

else:
    st.info(t["upload_prompt"])
