import os
import cv2
from PIL import Image
from google import genai
from google.genai import types

DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


def _notify(status_callback, message: str):
    if callable(status_callback):
        status_callback(message)


def extract_frames(video_path, frame_rate=1.0, max_frames=15, resize_dim=(640, 360)):
    """
    Extracts frames from video, downsampling FPS, capping total frame count,
    and downscaling resolution to optimize payload size and processing speed.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0

    total_video_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Calculate step based on requested frame rate
    frame_interval = max(1, int(fps * frame_rate))

    # Safeguard: If interval yields more than max_frames, adjust interval step
    estimated_frames = total_video_frames // frame_interval if total_video_frames > 0 else 1
    if estimated_frames > max_frames and total_video_frames > 0:
        frame_interval = max(1, total_video_frames // max_frames)

    frames_data = []
    frame_count = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        if frame_count % frame_interval == 0:
            # Resize resolution to lower network payload & speed up Gemini processing
            if resize_dim:
                frame = cv2.resize(frame, resize_dim, interpolation=cv2.INTER_AREA)

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb_frame)
            timestamp = frame_count / fps
            frames_data.append((timestamp, pil_img))

            if len(frames_data) >= max_frames:
                break

        frame_count += 1

    cap.release()
    return frames_data


def analyze_dog_behavior(
    video_path,
    use_mock=False,
    status_callback=None,
    language="English",
    model=None,
):
    """
    Analyzes dog behavior frames using Gemini or returns mock data in the requested language.
    """
    if use_mock:
        _notify(status_callback, "Using Mock Data (Bypassing Gemini API)...")
        if language == "Français":
            return (
                "### 1. État émotionnel global (DONNÉES SIMULÉES)\n"
                "- **État :** Légèrement en alerte / Curieux\n"
                "- **Confiance :** Élevée\n\n"
                "### 2. Chronologie\n"
                "- **0.0s - 2.0s :** Oreilles vers l'avant, yeux doux, posture de queue souple indiquant un engagement calme.\n"
                "- **3.0s - 5.0s :** Bref moment de léchage de museau et rotation de la tête, suggérant un comportement d'apaisement.\n\n"
                "### 3. Conseils pratiques\n"
                "- Donnez de l'espace au chien si les signaux d'apaisement persistent.\n"
                "- Maintenez un environnement calme et à faible pression."
            )
        elif language == "Español":
            return (
                "### 1. Estado Emocional General (DATOS SIMULADOS)\n"
                "- **Estado:** Ligeramente en alerta / Curioso\n"
                "- **Confianza:** Alta\n\n"
                "### 2. Desglose de Línea de Tiempo\n"
                "- **0.0s - 2.0s:** Orejas hacia adelante, ojos suaves, postura de cola suelta que indica compromiso tranquilo.\n"
                "- **3.0s - 5.0s:** Breve momento de lamido de hocico y giro de cabeza, sugiriendo comportamiento de apaciguamiento.\n\n"
                "### 3. Consejos Prácticos\n"
                "- Dale espacio al perro si continúan las señales de apaciguamiento.\n"
                "- Mantén un ambiente tranquilo y de baja presión."
            )
        else:
            return (
                "### 1. Overall Mood / Emotional State (MOCK DATA)\n"
                "- **State:** Mildly Alert / Curious\n"
                "- **Confidence:** High\n\n"
                "### 2. Timeline Breakdown\n"
                "- **0.0s - 2.0s:** Ears forward, soft eyes, loose tail posture indicating calm engagement.\n"
                "- **3.0s - 5.0s:** Brief moment of lip licking and head turn, suggesting mild appeasement behavior.\n\n"
                "### 3. Actionable Advice\n"
                "- Give the dog space if appeasement signals continue.\n"
                "- Maintain a calm, low-pressure environment."
            )

    try:
        target_model = model or os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
        _notify(status_callback, "Extracting and optimizing video frames (1 FPS downsampled)...")

        frames_data = extract_frames(video_path, frame_rate=1.0, max_frames=15, resize_dim=(640, 360))
        if not frames_data:
            return "No frames could be extracted from the video."

        _notify(status_callback, f"Extracted {len(frames_data)} keyframes. Formatting request for Gemini...")

        contents = [
            f"You are an expert certified veterinary behaviorist (IAABC/CBCC-KA). "
            f"Analyze the micro-body language signals across these frames (ear posture, tail movement, whale eye, mouth tension).\n\n"
            f"Provide a structured analysis for a NEW DOG OWNER with:\n"
            f"1. **Overall Mood / Emotional State**\n"
            f"2. **Timeline Breakdown**\n"
            f"3. **Actionable Advice**\n\n"
            f"CRITICAL: Write the entire final report strictly in {language}."
        ]

        for timestamp, img in frames_data:
            contents.append(f"\n--- Frame at {timestamp:.1f} seconds ---")
            contents.append(img)

        _notify(status_callback, f"Consulting AI Behaviorist in {language} ({target_model})...")

        client = genai.Client()
        response = client.models.generate_content(
            model=target_model,
            contents=contents,
            config=types.GenerateContentConfig(temperature=0.2),
        )
        return response.text

    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "ResourceExhausted" in error_msg:
            return (
                "⚠️ **API Quota Exceeded (Rate Limit Reached)**\n\n"
                "The Gemini API rate limit was hit. Try enabling **Mock Mode** (`use_mock=True`) "
                "to continue testing your pipeline and frontend without consuming quota."
            )
        return f"❌ **An error occurred during analysis:** {error_msg}"
