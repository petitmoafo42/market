# Ce qui est déjà parti. Un fichier texte, une clé par ligne, au format
# source:identifiant (youtube:c9EKlB0jj4c, marches:seance:2026-11-30).
# Pas de base de données, ça n'en vaut pas la peine.
from pathlib import Path

# Les vieilles lignes sont des id de vidéos tout nus (c'était avant le
# multi-source). On les préfixe à la lecture, sinon tout l'historique
# repart dans un mail.
SOURCE_HISTORIQUE = "youtube"


def load_seen(path: str) -> set[str]:
    fichier = Path(path)
    if not fichier.exists():
        return set()

    cles = set()
    for ligne in fichier.read_text().splitlines():
        cle = ligne.strip()
        if not cle:
            continue
        cles.add(cle if ":" in cle else f"{SOURCE_HISTORIQUE}:{cle}")
    return cles


def mark_seen(path: str, cle: str) -> None:
    with open(path, "a") as f:
        f.write(f"{cle}\n")
