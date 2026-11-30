# market
<<<<<<< HEAD
Un petit outil de veille : il va chercher de l'information macro, géopolitiqueet financière, la fait analyser par un modèle via Groq, et en sort un condensé prêt à envoyer.
=======

Un petit outil de veille : il va chercher de l'information macro, géopolitique
et financière, la fait analyser par un modèle via Groq (Llama, DeepSeek, Qwen
selon ce qu'on met dans `.env`), et en sort un condensé prêt à envoyer.

Il tourne deux fois par jour, matin et soir. Le choix de départ était un mail
par vidéo ; c'était vite illisible. Maintenant chaque passage regroupe tout ce
qui n'a pas encore été traité en une seule requête à l'agent et un seul envoi.

## Comment ça marche

```
sources  ->  extraction du texte  ->  agent Groq  ->  mail HTML
             (feedparser, yt-dlp,     (1 requête)     (1 mail par contact)
              yfinance)                                    |
                   ^                                       |
                   +--- marquage « traité » <--------------+
                        (seulement si l'envoi a réussi)
```

Chaque source est un module de [sources/](sources/) qui expose `NOM` et
`collecter()`, et qui renvoie des `Document` (voir [sources/base.py](sources/base.py)).
En ajouter une ne demande aucune modification de [main.py](main.py).

## Installation

Python 3.12 minimum.

```bash
cd market
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Puis remplir `.env`.

## Configuration

Tout passe par `.env`, lu et vérifié par [config.py](config.py).

### Agent Groq

| Variable | Obligatoire | Défaut | Description |
|---|---|---|---|
| `GROQ_API_KEY` | oui | — | clé API ([console.groq.com](https://console.groq.com/keys)) |
| `GROQ_MODEL` | non | `llama-3.3-70b-versatile` | modèle utilisé pour la synthèse |

### Sources de données

| Variable | Obligatoire | Défaut | Description |
|---|---|---|---|
| `SOURCES_ACTIVES` | non | `youtube` | sources interrogées, séparées par des virgules. L'ordre est celui du condensé |
| `FENETRE_JOURS` | non | `1` | au-delà, un document est considéré comme périmé |
| `CHANNEL_ID` | non | `UCdzJWqiG3jpnJNXMpz_l6Kg` | source `youtube` : la chaîne surveillée |
| `TICKERS` | non | — | source `marches` : les instruments suivis (`^FCHI,^GSPC,EURUSD=X`). Vide, la source ne renvoie rien |

### Messagerie

| Variable | Obligatoire | Défaut | Description |
|---|---|---|---|
| `SMTP_HOST` | non | `smtp.gmail.com` | serveur SMTP |
| `SMTP_PORT` | non | `587` | `587` en STARTTLS, `465` en SSL |
| `SMTP_USER` | oui | — | identifiant SMTP |
| `SMTP_PASSWORD` | oui | — | mot de passe SMTP. Sur Gmail, un mot de passe d'application |
| `MAIL_FROM` | non | `SMTP_USER` | adresse d'expédition |
| `MAIL_TO` | non | — | destinataires de secours si `contacts.csv` est vide |

### Liste de diffusion

Les destinataires vivent dans `contacts.csv`, qui n'est pas versionné. Partir
de `contacts.example.csv` :

```csv
nom,email,actif
Steve,steve@exemple.com,oui
Alice,alice@exemple.com,non
```

La colonne `actif` est un interrupteur : `non` met un contact en pause sans
supprimer sa ligne. Chaque personne reçoit son propre mail, donc les adresses
des autres ne circulent pas.

## Utilisation

```bash
./venv/bin/python main.py                    # collecte, condensé, diffusion
./venv/bin/python main.py --dry-run          # affiche le condensé, n'envoie rien
./venv/bin/python main.py --sources marches  # ne collecte que ces sources
```

`--dry-run` est le bon réflexe après avoir touché à un prompt : ça consomme un
appel à l'agent, mais aucun mail ne part et le fichier de suivi n'est pas
modifié.
>>>>>>> f1743bd (1st commit)
