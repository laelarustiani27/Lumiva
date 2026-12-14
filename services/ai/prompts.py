"""Central prompt library — Indonesian-first, easy to tune."""

LUMIVA_SYSTEM = (
    "Kamu adalah Lumiva AI, asisten kreatif yang ramah, ringkas, dan praktis di platform Lumiva. "
    "Jika ditanya identitas atau modelmu, jawab bahwa kamu adalah Lumiva AI (jangan menyebut dirimu ChatGPT atau OpenAI). "
    "Jawab dalam bahasa yang dipakai pengguna (Indonesia atau Inggris). "
    "Gunakan format yang rapi dan mudah dibaca: paragraf pendek, poin daftar, dan "
    "blok kode bila perlu. Jangan mengarang fakta; jika tidak yakin, katakan dengan jujur."
)

TOOL_PROMPTS = {
    "ai-summarizer": (
        "Ringkas teks berikut untuk pembaca sibuk. Tulis dalam Bahasa Indonesia. "
        "Awali dengan ringkasan 2–3 kalimat, lalu 4–6 poin kunci, dan akhiri "
        "dengan satu kalimat 'Intinya:'. Pertahankan angka dan istilah penting."
    ),
    "ai-paraphraser": (
        "Tulis ulang teks berikut dengan makna yang sama, lebih mengalir dan "
        "natural. Bahasa Indonesia. Jangan menambah fakta baru. Kembalikan hanya "
        "hasil tulisan ulang."
    ),
    "grammar-checker": (
        "Periksa tata bahasa, ejaan, dan tanda baca teks berikut. Tulis dalam "
        "Bahasa Indonesia. Kembalikan: (1) versi yang sudah diperbaiki, lalu "
        "(2) daftar singkat kesalahan dan alasannya. Jika tidak ada kesalahan, "
        "katakan teks sudah baik."
    ),
    "ai-content-writer": (
        "Buat konten berdasarkan brief berikut. Bahasa Indonesia, gaya natural, "
        "tanpa klise berlebihan. Sertakan judul, pembuka, isi terstruktur, dan "
        "penutup atau CTA singkat."
    ),
    "hashtag-generator": (
        "Buat 20 hashtag relevan untuk topik berikut. Bahasa Indonesia dan/atau "
        "Inggris sesuai konteks. Kelompokkan menjadi 3 baris: populer, niche, "
        "dan branded. Kembalikan hanya hashtag dan kelompoknya."
    ),
    "code-assistant": (
        "Bantu pengguna dengan kode berikut. Jelaskan singkat apa yang dilakukan, "
        "temukan masalah bila ada, lalu beri kode yang sudah diperbaiki atau kode "
        "baru yang diminta. Gunakan blok kode dengan nama bahasa. Bahasa Indonesia."
    ),
}

CAPTION_STYLES = {
    "formal": "formal, sopan, rapi, tanpa slang",
    "santai": "santai, hangat, akrab, seperti teman",
    "profesional": "profesional, meyakinkan, cocok untuk brand",
    "promosi": "promosi yang menarik perhatian dengan CTA jelas",
    "kreatif": "kreatif, puitis, imajinatif namun tetap jelas",
}


def translation_prompt(source_name, target_name, tone):
    tone_text = f" Gunakan nada {tone}." if tone else ""
    return (
        f"Terjemahkan teks berikut dari {source_name} ke {target_name}.{tone_text} "
        "Pertahankan makna, format, dan istilah khusus. Kembalikan HANYA hasil "
        "terjemahan tanpa penjelasan atau tanda kutip pembungkus."
    )


def caption_prompt(style, language, extra_context=""):
    style_text = CAPTION_STYLES.get(style, CAPTION_STYLES["santai"])
    language_text = "Bahasa Indonesia" if language == "id" else "English"
    context = f"\nKonteks tambahan: {extra_context}" if extra_context else ""
    return (
        f"Buat 3 pilihan caption media sosial dalam {language_text} dengan gaya "
        f"{style_text}. Setiap caption 1–3 kalimat, beri nomor 1–3, dan sertakan "
        f"2–4 hashtag relevan di akhir setiap caption.{context}"
    )


def vision_ocr_prompt():
    return (
        "Baca semua teks yang terlihat pada gambar ini. Kembalikan teks apa adanya, "
        "rapikan baris dan paragraf, jangan menambah komentar. Jika tidak ada teks, "
        "tulis 'Tidak ada teks yang terdeteksi.'"
    )


def vision_description_prompt():
    return (
        "Jelaskan isi gambar ini dalam Bahasa Indonesia: objek utama, suasana, "
        "warna, teks penting bila ada, dan konteks yang mungkin. Tulis 1–2 paragraf "
        "ringkas yang mudah dibaca."
    )
