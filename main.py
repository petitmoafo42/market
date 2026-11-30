# Point d'entrée. Une exécution = une collecte, un appel à l'agent, un envoi.
#
#   python main.py                      tout ce qui n'est pas encore traité
#   python main.py --dry-run            affiche le condensé, n'envoie rien
#   python main.py --sources marches    se limite à ces sources
import sys
from datetime import datetime

from config import SEEN_FILE, SOURCES_ACTIVES
from storage import load_seen, mark_seen
from sources import collecter_tout
from sources.base import Document
from agents import write_digest
from messagerie import diffuser, to_html

PIED_MAIL = (
    "Vous recevez ce condensé deux fois par jour, le matin et le soir. "
    "Le but est de vous faire gagner le temps de lecture, pas de vous dire "
    "quoi faire. Steve"
)


def _seance() -> str:
    return "Matin" if datetime.now().hour < 14 else "Soir"


def _option(args: list[str], nom: str) -> str | None:
    """Ce qui suit `--nom` sur la ligne de commande, sinon None."""
    if nom in args:
        position = args.index(nom) + 1
        if position < len(args):
            return args[position]
    return None


def collecter(sources: list[str] | None = None) -> list[Document]:
    deja_vus = load_seen(SEEN_FILE)
    actives = sources or SOURCES_ACTIVES
    print(f"Sources : {', '.join(actives)} ({len(deja_vus)} document(s) déjà traité(s))")
    return collecter_tout(deja_vus, sources)


def run_digest(dry_run: bool = False, sources: list[str] | None = None) -> None:
    documents = collecter(sources)
    if not documents:
        print("Rien de nouveau à condenser.")
        return

    seance = _seance()
    print(f"\n[1/2] Synthèse de {len(documents)} document(s) en une requête...")
    condense = write_digest(documents)

    corps = f"Bonjour {{nom}},\n\n{condense}\n"

    print("\n=== CONDENSÉ ===\n")
    print(condense)
    print("\n================\n")

    if dry_run:
        print("[2/2] --dry-run : aucun mail envoyé, aucun document marqué.")
        return

    print("[2/2] Diffusion...")
    date = f"{datetime.now():%d/%m/%Y}"
    envoyes, _ = diffuser(
        f"Market Condensé {seance} {date}",
        corps,
        corps_html=to_html(corps, titre=f"Condensé {seance} {date}", pied=PIED_MAIL),
    )

    # Marquage après l'envoi, jamais avant. Si le SMTP tombe, le prochain
    # passage reprend les mêmes documents au lieu de les perdre.
    if envoyes:
        for doc in documents:
            mark_seen(SEEN_FILE, doc.cle)
        print(f"{len(documents)} document(s) marqué(s) comme traité(s).")
    else:
        print("Aucun mail envoyé, les documents restent en attente.")


if __name__ == "__main__":
    args = sys.argv[1:]
    restriction = _option(args, "--sources")
    run_digest(
        dry_run="--dry-run" in args,
        sources=[s.strip() for s in restriction.split(",")] if restriction else None,
    )
