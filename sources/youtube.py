# Flux RSS de la chaîne, puis yt-dlp sur chaque vidéo récente pour en
# sortir du texte.
import re
from datetime import datetime, timedelta, timezone

import feedparser
import yt_dlp

from config import FENETRE_JOURS, RSS_URL
from sources.base import Document

NOM = "youtube"


def _entrees_recentes(rss_url: str) -> list[dict]:
    feed = feedparser.parse(rss_url)
    limite = datetime.now(timezone.utc) - timedelta(days=FENETRE_JOURS)

    entrees = []
    for entry in feed.entries:
        publie = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        if publie >= limite:
            entrees.append({
                "uid": entry.yt_videoid,
                "titre": entry.title,
                "publie_le": publie,
            })
    return entrees


def _texte_video(video_id: str) -> str:
    """La description de la vidéo, débarrassée des balises de sous-titres."""
    # yt-dlp expose aussi les sous-titres auto dans
    # info['automatic_captions'], mais il faut les télécharger et les
    # parser. La description suffit pour l'instant. À revoir le jour où
    # les vidéos deviennent moins bavardes.
    url = f"https://www.youtube.com/watch?v={video_id}"
    opts = {"skip_download": True, "quiet": True, "no_warnings": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    description = info.get("description") or ""
    nettoye = re.sub(r"</?c[^>]*>", "", description)
    return nettoye.replace("\n", " ").strip()


def collecter(deja_vus: set[str]) -> list[Document]:
    entrees = _entrees_recentes(RSS_URL)
    print(f"  [{NOM}] {len(entrees)} entrée(s) dans la fenêtre de {FENETRE_JOURS} jour(s)")

    documents = []
    for entree in entrees:
        cle = f"{NOM}:{entree['uid']}"
        if cle in deja_vus:
            continue

        print(f"    extraction : {entree['titre']}")
        try:
            texte = _texte_video(entree["uid"])
        except Exception as e:
            print(f"      erreur d'extraction : {e}")
            continue
        if not texte:
            print("      (aucun texte, ignorée)")
            continue

        documents.append(Document(
            source=NOM,
            uid=entree["uid"],
            titre=entree["titre"],
            texte=texte,
            publie_le=entree["publie_le"],
            url=f"https://www.youtube.com/watch?v={entree['uid']}",
        ))
    return documents
