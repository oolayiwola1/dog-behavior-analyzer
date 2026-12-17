# 🐕 Dog Body Language Analyzer v3 (free)

A Streamlit web application that extracts video keyframes with OpenCV and uses Gemini models via the `google-genai` SDK to interpret canine micro-body language—such as ear posture, tail movement, whale eye, and mouth tension—into structured guidance for dog owners.

## Features

- **Micro-Body Language Reports:** Generates an overall emotional state summary, a timestamped timeline breakdown, and practical next steps.
- **Free-Tier Clip Guardrail:** Supports video uploads (`.mp4`, `.mov`, `.avi`) up to **30 seconds** with automatic downsampling for faster processing.
- **Model Selection & Mock Mode:** Choose a supported Gemini model in the sidebar (defaulting to `gemini-3.8-flash`, with options like `gemini-3.5-flash-lite` and `gemini-3.6-flash`) or toggle **Mock Mode** to test the UI without using API quota.
- **Multilingual Output:** Generate reports and UI text in **English**, **Français**, or **Español**.

## Project Structure

```text
├── app.py                  # Streamlit UI, video duration check, and session handling
├── analyzer.py             # OpenCV frame extraction, mock mode, and Gemini analysis
├── requirements.txt        # Python dependencies
└── .streamlit/
    └── secrets.toml        # Local API key configuration (do not commit)
