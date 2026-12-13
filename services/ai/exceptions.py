class AIError(Exception):
    """Base class for AI related failures shown to the user."""

    default_message = "Layanan AI sedang tidak tersedia. Coba lagi sebentar lagi."

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message


class AIConfigurationError(AIError):
    default_message = (
        "API key Google Gemini belum dikonfigurasi. Tambahkan GEMINI_API_KEY "
        "di file .env lalu jalankan ulang server."
    )


class AIRateLimitError(AIError):
    default_message = (
        "Batas penggunaan Google Gemini API tercapai untuk sementara. "
        "Silakan tunggu beberapa saat lalu coba lagi."
    )


class AIConnectionError(AIError):
    default_message = (
        "Koneksi ke Google Gemini API gagal atau layanan sedang sibuk. "
        "Periksa koneksi internet kamu lalu coba lagi."
    )


class AIProviderError(AIError):
    default_message = "Penyedia AI tidak merespons. Coba lagi beberapa saat lagi."


class AIValidationError(AIError):
    default_message = "Input belum valid."
