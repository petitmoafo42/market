# Les appels à Groq.
#
# write_digest() est celui qui tourne. analyze() et write_linkedin_post()
# viennent de l'ancien mode "une vidéo = un post" ; je les garde le temps
# de décider si LinkedIn revient dans la boucle.
import json
from collections import defaultdict

from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL
from sources.base import Document

client = Groq(api_key=GROQ_API_KEY)

# On tronque, sinon une séance à dix vidéos fait exploser la fenêtre
# de contexte.
MAX_CHARS_PAR_DOCUMENT = 3000

# Comment chaque source est présentée au modèle. On décrit le type
# d'info, pas d'où elle vient : le prompt lui interdit de citer ses
# sources, autant ne pas les lui donner.
INTITULES = {
    "youtube": "Analyses et commentaires de marché",
    "marches": "Données de marché",
}

# Consignes de style, partagées par les deux prompts. Sans ça le modèle
# sort une note qui sent le texte généré à dix mètres : des tirets
# cadratins partout, des phrases toutes de la même longueur, et trois
# idées par paragraphe parce que trois c'est joli.
STYLE_REDACTION = """Écriture :
- Des phrases de longueur inégale. Certaines courtes.
- Voix active, verbes concrets. Pas de nominalisations à la chaîne.
- Pas de tirets cadratins (—) : virgules, points, deux-points.
- Pas d'emojis, pas d'icônes, pas de gras décoratif.
- Interdites, les formules creuses : « il convient de noter », « force est de
  constater », « dans un contexte de », « s'inscrit dans », « à l'heure où »,
  « plus que jamais », « il est important de souligner », « en conclusion ».
- Pas de métaphores grandiloquentes (« nœud gordien », « épée de Damoclès »,
  « vents contraires »). Dire la chose directement.
- Pas de triplets systématiques. Deux idées suffisent quand il n'y en a que deux.
- Ne pas annoncer ce que tu vas dire, le dire.
- Si une information manque, l'écrire franchement plutôt que de l'enrober."""


def analyze(text: str) -> dict:
    """Extrait 3 thèmes financiers d'un texte, en JSON."""
    system = (
        "Tu es analyste financier. Réponds en JSON strict avec la forme : "
        '{"themes": [{"titre": str, "resume": str, "chiffres": [str]}]} '
        "et exactement 3 thèmes."
    )
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    return json.loads(response.choices[0].message.content)


def write_linkedin_post(analysis: dict) -> str:
    """Rédige un post LinkedIn à partir de la sortie d'analyze()."""
    prompt = f"""À partir de cette analyse JSON :
{json.dumps(analysis, ensure_ascii=False, indent=2)}

Rédige un post LinkedIn en français :
- Une accroche d'une ligne, qui dit quelque chose. Pas une question rhétorique.
- 3 sections courtes, une par thème, 5 lignes maximum chacune
- Les chiffres avec leur référence quand c'est possible
- Une fin nuancée, puis la mention « ceci n'est pas un conseil en investissement »
- 20 hashtags pertinents

{STYLE_REDACTION}

1300 caractères maximum."""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=900,
    )
    return response.choices[0].message.content


def _mise_en_contexte(documents: list[Document]) -> str:
    """Regroupe les documents par source sous leur libellé neutre."""
    par_source = defaultdict(list)
    for doc in documents:
        par_source[doc.source].append(doc)

    sections = []
    for source, docs in par_source.items():
        intitule = INTITULES.get(source, "Informations complémentaires")
        corps = "\n\n".join(
            f"[{i}] {doc.titre}\n{doc.texte[:MAX_CHARS_PAR_DOCUMENT]}"
            for i, doc in enumerate(docs, 1)
        )
        sections.append(f"## {intitule}\n\n{corps}")

    return "\n\n".join(sections)


def write_digest(documents: list[Document]) -> str:
    """Un seul appel pour toute la séance, quelles que soient les sources.

    Tant qu'une source produit des Document, elle passe ici sans que rien
    n'ait à changer.
    """
    bloc = _mise_en_contexte(documents)

    role = f"""Tu es analyste financier et stratégiste macroéconomique. Tu
écris la note de marché que liront des gens pressés : ils veulent savoir ce
qui bouge et ce que ça implique, pas lire un résumé de ce qu'on t'a donné.

Règles :
- Ne jamais mentionner les sources, ni leur nature, ni leur nombre. Jamais de
  « selon cette vidéo », « cet analyste estime », « d'après cette source ».
- Fondre les informations en une seule analyse, pas un empilement de résumés.
- Sortir les tendances, les risques, les opportunités, les implications.
- Reprendre les chiffres tels qu'ils sont donnés. Ne jamais en calculer de
  nouveaux, ne jamais déduire une variation.
- Dire où les informations se recoupent et où elles se contredisent.
- Analyser, pas résumer.

{STYLE_REDACTION}"""

    prompt = f"""Informations collectées pour la séance :

{bloc}

Rédige un condensé unique, en français :
- Un titre de séance, une ligne, qui dit ce qui s'est passé
- Les 3 thèmes qui ressortent vraiment de l'ensemble. Chacun commence par son
  intertitre sur une ligne seule, préfixée de « ## », suivi de 3 à 5 lignes
  avec les chiffres cités
- Les points de recoupement et les contradictions
- Une fin qui tranche sur ce qu'il faut surveiller, risques comme
  opportunités, puis la mention « ceci n'est pas un conseil en investissement »"""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": role},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=2000,
    )
    return response.choices[0].message.content
