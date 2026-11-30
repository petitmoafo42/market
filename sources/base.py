# Ce qu'une source doit exposer, et c'est tout :
#
#   NOM          nom court et stable, sert de préfixe dans le suivi
#   collecter(deja_vus) -> list[Document]
#
# Elle ne parle pas à l'agent, n'envoie pas de mail, n'écrit rien. Elle
# fabrique des Document. D'où le fait qu'on en ajoute une sans toucher
# à main.py.
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Document:
    source: str
    uid: str
    titre: str
    texte: str
    publie_le: datetime
    url: str = ""
    # Cours, variations, volumes quand la source en a. Calculés côté
    # source, jamais par le modèle.
    donnees: dict = field(default_factory=dict)

    @property
    def cle(self) -> str:
        return f"{self.source}:{self.uid}"
