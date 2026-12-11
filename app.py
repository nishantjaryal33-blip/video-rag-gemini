import os
import time
import tempfile
import mimetypes
from pathlib import Path

import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv

# ---------------------------------------------------------
# App configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Video RAG with Gemini",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_dotenv()

MODEL_NAME = "gemini-3-flash-preview"
MAX_VIDEO_SIZE_MB = 100
PROCESSING_TIMEOUT_SECONDS = 600
POLL_INTERVAL_SECONDS = 2


# ---------------------------------------------------------
# Gemini video processor
# ---------------------------------------------------------
class VideoProcessor:
    def __init__(self, api_key: str):
        if not api_key or not api_key.strip():
            raise ValueError("Gemini API key is missing.")

        self.api_key = api_key.strip()
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(MODEL_NAME)

    def upload_video(self, video_path: str, display_name: str):
        """Upload a local video file to Gemini."""
        return genai.upload_file(
            path=video_path,
            display_name=display_name or "uploaded_video",
        )

    def wait_for_file_processing(self, video_file):
        """Wait until Gemini finishes processing the uploaded video."""
        started_at = time.time()

        while True:
            state = getattr(video_file.state, "name", str(video_file.state))

            if state == "ACTIVE":
                return video_file

            if state == "FAILED":
                raise RuntimeError(
                    "Gemini could not process this video. Try another supported video."
                )

            if state != "PROCESSING":
                raise RuntimeError(f"Unexpected Gemini file state: {state}")

            if time.time() - started_at > PROCESSING_TIMEOUT_SECONDS:
                raise TimeoutError(
                    "Video processing took too long. Please try again with a smaller video."
                )

            time.sleep(POLL_INTERVAL_SECONDS)
            video_file = genai.get_file(video_file.name)

    def ask_about_video(self, video_file, prompt: str) -> str:
        """Ask Gemini a question about the uploaded video."""
        response = self.model.generate_content(
            [video_file, prompt],
            request_options={"timeout": 300},
        )

        answer = getattr(response, "text", None)
        if not answer:
            raise RuntimeError(
                "Gemini returned an empty response. Please try a different question."
            )
        return answer


# ---------------------------------------------------------
# Session state
# ---------------------------------------------------------
DEFAULTS = {
    "messages": [],
    "video_file": None,
    "video_processor": None,
    "video_name": None,



