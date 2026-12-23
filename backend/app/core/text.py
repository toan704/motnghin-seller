import re
import unicodedata


def fmt(n: int) -> str:
    return f"{int(n):,}".replace(",", ".") + "đ"


BRANDS = {
    "CHATGPT": "ChatGPT",
    "CAPCUT": "CapCut",
    "YOUTUBE": "YouTube",
    "NETFLIX": "Netflix",
    "CC": "CC",
    "AI": "AI",
    "PRO": "Pro",
    "TEAM": "Team",
    "PLUS": "Plus",
    "365": "365",
    "GPT": "GPT",
}
CAT_KW = [
    ("Thiết kế & Video", ["capcut", "canva", "adobe", "figma", "picsart"]),
    ("AI", ["chatgpt", "gpt", "gemini", "claude", "midjourney", "perplexity", "copilot"]),
    ("Giải trí", ["netflix", "spotify", "youtube", "disney", "fpt play", "vieon"]),
    ("Văn phòng", ["microsoft", "office", "o365", "grammarly", "zoom", "notion"]),
    ("Học tập", ["duolingo", "quizlet", "coursera", "elsa"]),
]


def strip_accents(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").replace("đ", "d").replace("Đ", "D")


def normalize(s: str) -> str:
    return re.sub("[^A-Z0-9]", "", strip_accents(s or "").upper())
