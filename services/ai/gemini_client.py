
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Lokasi utama project Lumiva
BASE_DIR = Path(__file__).resolve().parents[2]

# Membaca konfigurasi .env
load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

def generate_response(prompt):
    """
    Mengirim prompt ke Google Gemini
    dan mengembalikan jawaban dalam bentuk teks.
    """

    if not API_KEY:
        raise ValueError("GEMINI_API_KEY belum dikonfigurasi.")

    if not MODEL:
        raise ValueError("GEMINI_MODEL belum dikonfigurasi.")

    client = genai.Client(api_key=API_KEY)

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        return response.text

    finally:
        client.close()
