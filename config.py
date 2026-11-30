# Tout vient de .env. Les seules valeurs en dur ici sont les defaults.
import os

from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# SMTP
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
MAIL_FROM = os.getenv("MAIL_FROM", SMTP_USER or "")
MAIL_TO = [a.strip() for a in os.getenv("MAIL_TO", "").split(",") if a.strip()]

# L'ordre compte, c'est celui du condensé.
# Noms dispo : le dict MODULES dans sources/__init__.py
SOURCES_ACTIVES = [
    s.strip() for s in os.getenv("SOURCES_ACTIVES", "youtube").split(",") if s.strip()
]

# Plus vieux que ça, on laisse tomber.
FENETRE_JOURS = int(os.getenv("FENETRE_JOURS", "1"))

CHANNEL_ID = os.getenv("CHANNEL_ID", "UCdzJWqiG3jpnJNXMpz_l6Kg")
RSS_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"

# Pas de TICKERS, pas de source marches.
TICKERS = [t.strip() for t in os.getenv("TICKERS", "").split(",") if t.strip()]

SEEN_FILE = "videos_traitees.txt"
CONTACTS_FILE = os.getenv("CONTACTS_FILE", "contacts.csv")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY manquant dans .env")
