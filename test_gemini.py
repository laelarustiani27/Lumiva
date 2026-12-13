import os
from dotenv import load_dotenv
from google import genai

# Membaca konfigurasi dari file .env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not api_key:
    print("API Key tidak ditemukan. Periksa file .env")

else:
    client = genai.Client(api_key=api_key)

    try:
        print("Menghubungkan ke Gemini...")

        response = client.models.generate_content(
            model=model,
            contents="Halo Gemini! Perkenalkan dirimu dan jelaskan kemampuanmu dalam bahasa Indonesia."
        )

        print("\n=== KONEKSI GEMINI BERHASIL ===")
        print(response.text)

    except Exception as error:
        print("\n=== KONEKSI GEMINI GAGAL ===")
        print("Detail error:", error)

    finally:
        client.close()
