"""Language catalogue shared by voice translator, translator, captions and TTS."""

LANGUAGES = [
    ("id", "Indonesia"),
    ("en", "Inggris"),
    ("ja", "Jepang"),
    ("ko", "Korea"),
    ("zh-CN", "Mandarin"),
    ("ms", "Melayu"),
    ("ar", "Arab"),
    ("hi", "Hindi"),
    ("es", "Spanyol"),
    ("fr", "Prancis"),
    ("de", "Jerman"),
    ("pt", "Portugis"),
    ("ru", "Rusia"),
    ("it", "Italia"),
    ("nl", "Belanda"),
    ("th", "Thailand"),
    ("vi", "Vietnam"),
    ("tr", "Turki"),
]

LANGUAGE_NAMES = dict(LANGUAGES)

TTS_VOICES = [
    ("id-ID-GadisNeural", "Gadis — Indonesia (perempuan)"),
    ("id-ID-ArdiNeural", "Ardi — Indonesia (laki-laki)"),
    ("en-US-JennyNeural", "Jenny — Inggris AS (perempuan)"),
    ("en-US-GuyNeural", "Guy — Inggris AS (laki-laki)"),
    ("en-GB-SoniaNeural", "Sonia — Inggris UK (perempuan)"),
    ("ja-JP-NanamiNeural", "Nanami — Jepang (perempuan)"),
    ("ko-KR-SunHiNeural", "SunHi — Korea (perempuan)"),
    ("zh-CN-XiaoxiaoNeural", "Xiaoxiao — Mandarin (perempuan)"),
    ("ar-SA-ZariyahNeural", "Zariyah — Arab (perempuan)"),
]

LANGUAGE_TTS_VOICES = {
    "id": "id-ID-GadisNeural",
    "en": "en-US-JennyNeural",
    "ms": "ms-MY-YasminNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "zh-CN": "zh-CN-XiaoxiaoNeural",
    "ar": "ar-SA-ZariyahNeural",
    "hi": "hi-IN-SwaraNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
    "pt": "pt-BR-FranciscaNeural",
    "ru": "ru-RU-SvetlanaNeural",
    "it": "it-IT-ElsaNeural",
    "nl": "nl-NL-ColetteNeural",
    "th": "th-TH-PremwadeeNeural",
    "vi": "vi-VN-HoaiMyNeural",
    "tr": "tr-TR-EmelNeural",
}

GTTS_LANG_CODES = {
    "id": "id",
    "en": "en",
    "ms": "ms",
    "ja": "ja",
    "ko": "ko",
    "zh-CN": "zh-CN",
    "ar": "ar",
    "hi": "hi",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "pt": "pt",
    "ru": "ru",
    "it": "it",
    "nl": "nl",
    "th": "th",
    "vi": "vi",
    "tr": "tr",
}


def language_name(code, fallback="Indonesia"):
    if code == "auto":
        return "Deteksi otomatis"
    return LANGUAGE_NAMES.get(code, fallback)


def tts_voice_for_language(code, fallback="id-ID-GadisNeural"):
    return LANGUAGE_TTS_VOICES.get(code, fallback)
