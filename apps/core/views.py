from django.shortcuts import render

from apps.accounts.decorators import demo_login_required
from apps.tools.catalog import TOOLS, TOOLS_BY_SLUG

CREATOR = {
    "name": "Laela Rustiani",
    "initials": "LR",
    "role": "Mahasiswi Teknik Informatika · Pengembang Lumiva",
    "location": "Indonesia",
    "email": "hello@lumiva.app",
    "intro": (
        "Halo, saya Laela Rustiani. Saya merancang dan membangun Lumiva sebagai "
        "aplikasi web untuk menyatukan berbagai fitur penulisan, terjemahan, dan "
        "pengolahan konten dalam satu tempat."
    ),
    "bio": (
        "Proyek ini berangkat dari kebutuhan praktis saat kuliah dan mengerjakan "
        "tugas harian — agar tidak perlu berpindah banyak tab hanya untuk "
        "meringkas bacaan, menerjemahkan teks, atau menyusun catatan. Hampir "
        "seluruh bagiannya, mulai dari tampilan antarmuka hingga backend Django "
        "dan integrasi API model AI, saya kerjakan bertahap dari awal."
    ),
    "stats": [
        {"value": "10", "label": "Fitur tersedia"},
        {"value": "24+", "label": "Bahasa"},
        {"value": "1", "label": "Aplikasi web"},
        {"value": "2026", "label": "Tahun dibuat"},
    ],
    "journey": [
        {
            "period": "2026",
            "title": "Lumiva",
            "place": "Ruang Kerja AI",
            "detail": (
                "Membangun aplikasi web berbasis Django, Tailwind CSS, dan Gemini AI "
                "yang menggabungkan sepuluh alat bantu produktivitas, fitur obrolan, "
                "serta riwayat aktivitas dalam satu antarmuka responsif."
            ),
            "icon": "layers",
        },
        {
            "period": "2025",
            "title": "Riset & Prototipe",
            "place": "Eksplorasi Produk",
            "detail": (
                "Mempelajari pengembangan web dan integrasi model AI selama kuliah di "
                "Teknik Informatika Universitas PGRI Semarang, menyusun alur pengguna, "
                "serta menguji prototipe tampilan sebelum implementasi penuh."
            ),
            "icon": "book-open",
        },
    ],
    "skills": [
        {
            "title": "Frontend",
            "icon": "code-2",
            "tone": "lavender",
            "items": ["HTML", "CSS", "Tailwind CSS", "JavaScript"],
        },
        {
            "title": "Backend & data",
            "icon": "database",
            "tone": "sky",
            "items": ["Python", "Django", "MySQL", "SQLite"],
        },
        {
            "title": "AI & produk",
            "icon": "cpu",
            "tone": "mint",
            "items": ["Gemini API", "Groq", "Integrasi prompt", "Uji pengguna"],
        },
        {
            "title": "Desain",
            "icon": "pen-tool",
            "tone": "peach",
            "items": ["Figma", "Layout responsif", "Wireframe", "Prototipe"],
        },
    ],
    "projects": [
        {
            "name": "Lumiva",
            "type": "Aplikasi Web · Ruang kerja",
            "description": (
                "Aplikasi web yang menyatukan sepuluh alat bantu berbasis AI, ruang "
                "obrolan, dan pencatatan riwayat aktivitas dalam satu tampilan yang "
                "mudah digunakan."
            ),
            "tags": ["Django", "Tailwind CSS", "Gemini AI"],
            "art": "lumiva",
            "year": "2026",
        },
    ],
    "socials": [],
}


def landing(request):
    featured_slugs = ["ai-chatbot", "text-to-image", "translator", "ai-summarizer", "audio-to-text"]
    context = {
        "page_title": "Berkarya lebih. Jelajahi lebih.",
        "active_public": "home",
        "featured_tools": [TOOLS_BY_SLUG[slug] for slug in featured_slugs],
        "all_tools": TOOLS,
        "creator": CREATOR,
    }
    return render(request, "core/landing.html", context)


@demo_login_required
def creator(request):
    context = {
        "page_title": "Tentang kreator",
        "active": "creator",
        "creator": CREATOR,
    }
    return render(request, "core/creator.html", context)
