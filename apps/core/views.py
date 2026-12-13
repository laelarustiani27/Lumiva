from django.shortcuts import render

from apps.accounts.decorators import demo_login_required
from apps.tools.catalog import TOOLS, TOOLS_BY_SLUG

CREATOR = {
    "name": "Alya Prameswari",
    "role": "Design-minded developer & Informatics student",
    "location": "Jakarta, Indonesia",
    "email": "hello@lumiva.app",
    "intro": (
        "I build calm, useful digital experiences at the intersection of design, "
        "code and a little bit of AI. Lumiva is my love letter to simpler creative work."
    ),
    "bio": (
        "I'm an Informatics student and front-end developer who cares a lot about how "
        "software feels. My favourite projects sit somewhere between a moodboard and a "
        "working prototype — warm interfaces, thoughtful details, and just enough magic "
        "to make everyday tasks feel lighter. When I'm not studying or shipping side "
        "projects, you'll find me collecting typefaces, making playlists, or explaining "
        "why whitespace matters."
    ),
    "stats": [
        {"value": "3+", "label": "Years designing"},
        {"value": "20+", "label": "Projects shipped"},
        {"value": "10", "label": "AI tools built"},
        {"value": "4.9", "label": "Average rating"},
    ],
    "education": [
        {
            "period": "2023 — Present",
            "title": "B.Sc. Informatics",
            "place": "Universitas Cakrawala Digital",
            "detail": (
                "Focus on human-computer interaction, web engineering and applied AI. "
                "Coursework in interaction design, database systems, and software project "
                "management. GPA 3.82 / 4.00."
            ),
            "icon": "graduation-cap",
        },
        {
            "period": "2025",
            "title": "Product Design Sprint",
            "place": "Cakrawala Creative Lab",
            "detail": (
                "A six-week studio program covering discovery, prototyping and usability "
                "testing. Led a four-person team through the design of a student wellbeing app."
            ),
            "icon": "rocket",
        },
    ],
    "skills": [
        {
            "title": "Frontend",
            "icon": "code-2",
            "tone": "lavender",
            "items": ["HTML", "CSS", "Tailwind CSS", "JavaScript", "Alpine.js"],
        },
        {
            "title": "Backend & data",
            "icon": "database",
            "tone": "sky",
            "items": ["Python", "Django", "MySQL", "REST APIs"],
        },
        {
            "title": "AI & product",
            "icon": "sparkles",
            "tone": "mint",
            "items": ["Gemini API", "Prompt design", "Prototyping", "User research"],
        },
        {
            "title": "Design",
            "icon": "pen-tool",
            "tone": "peach",
            "items": ["Figma", "Design systems", "Wireframing", "Illustration"],
        },
    ],
    "projects": [
        {
            "name": "Lumiva",
            "type": "SaaS · AI workspace",
            "description": (
                "An all-in-one creative workspace that brings ten AI tools into one bright, "
                "calm interface. Designed and built end-to-end."
            ),
            "tags": ["Django", "Tailwind", "Gemini"],
            "art": "lumiva",
            "year": "2026",
        },
        {
            "name": "Nusa Notes",
            "type": "Product · Study app",
            "description": (
                "A gentle study companion that turns messy lecture notes into revision "
                "cards, summaries and weekly focus plans."
            ),
            "tags": ["Product design", "Django", "MySQL"],
            "art": "notes",
            "year": "2025",
        },
        {
            "name": "Aurora UI",
            "type": "Design system",
            "description": (
                "A pastel-first component library for student startups — accessible, "
                "responsive and built to be understood in an afternoon."
            ),
            "tags": ["Figma", "Design system", "Docs"],
            "art": "aurora",
            "year": "2025",
        },
    ],
    "socials": [
        {"label": "GitHub", "icon": "github", "url": "https://github.com/"},
        {"label": "LinkedIn", "icon": "linkedin", "url": "https://linkedin.com/"},
        {"label": "Instagram", "icon": "instagram", "url": "https://instagram.com/"},
        {"label": "Dribbble", "icon": "dribbble", "url": "https://dribbble.com/"},
    ],
}


def landing(request):
    featured_slugs = ["ai-chatbot", "text-to-image", "translator", "ai-summarizer", "audio-to-text"]
    context = {
        "page_title": "Create More. Explore More.",
        "active_public": "home",
        "featured_tools": [TOOLS_BY_SLUG[slug] for slug in featured_slugs],
        "all_tools": TOOLS,
        "creator": CREATOR,
    }
    return render(request, "core/landing.html", context)


@demo_login_required
def creator(request):
    context = {
        "page_title": "About the creator",
        "active": "creator",
        "creator": CREATOR,
    }
    return render(request, "core/creator.html", context)
