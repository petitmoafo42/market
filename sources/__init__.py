# Registre des sources. Import paresseux : une source absente de
# SOURCES_ACTIVES n'est jamais importée, donc yfinance & co restent
# optionnels.
from importlib import import_module

from config import SOURCES_ACTIVES
from sources.base import Document

# nom dans .env -> module
MODULES = {
    "youtube": "sources.youtube",
    "marches": "sources.marches",
}


def collecter_tout(deja_vus: set[str], sources: list[str] | None = None) -> list[Document]:
    documents: list[Document] = []

    for nom in sources or SOURCES_ACTIVES:
        chemin = MODULES.get(nom)
        if chemin is None:
            print(f"  [{nom}] source inconnue, ignorée")
            continue
        # Une source qui plante ne doit pas emporter les autres. Mieux
        # vaut un condensé partiel que pas de condensé.
        try:
            module = import_module(chemin)
            documents.extend(module.collecter(deja_vus))
        except Exception as e:
            print(f"  [{nom}] source en échec : {e}")

    return documents
