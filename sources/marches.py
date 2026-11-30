# Cotations via yfinance. Vide tant que TICKERS n'est pas renseigné :
#
#   TICKERS=^FCHI,^GSPC,EURUSD=X,BTC-USD
#
# Les variations sont calculées ici, exprès. Un LLM à qui on demande de
# déduire "+3,2 %" d'une série de prix se plante, et un chiffre faux dans
# un mail de veille ne se rattrape pas. Il reçoit donc des chiffres déjà
# faits. `donnees` garde les valeurs exactes, ça servira (graphique,
# seuils d'alerte).
from datetime import datetime, timezone

from config import TICKERS
from sources.base import Document

NOM = "marches"


def _variation(serie) -> tuple[float, float] | None:
    """Dernier cours, et sa variation en % depuis la clôture d'avant."""
    if len(serie) < 2:
        return None
    precedent, dernier = float(serie.iloc[-2]), float(serie.iloc[-1])
    if precedent == 0:
        return None
    return dernier, (dernier - precedent) / precedent * 100


def collecter(deja_vus: set[str]) -> list[Document]:
    if not TICKERS:
        return []

    try:
        import yfinance as yf
    except ImportError:
        print(f"  [{NOM}] yfinance non installé, source ignorée")
        return []

    aujourdhui = datetime.now(timezone.utc)
    # Il n'y a pas de "document" à suivre ici, alors on date l'uid. Comme
    # ça une séance ne part qu'une fois et le suivi marche comme pour les
    # autres sources.
    uid = f"seance:{aujourdhui:%Y-%m-%d}"
    cle = f"{NOM}:{uid}"
    if cle in deja_vus:
        print(f"  [{NOM}] séance du jour déjà diffusée")
        return []

    print(f"  [{NOM}] relevé de {len(TICKERS)} instrument(s)")
    lignes, mesures = [], {}
    for ticker in TICKERS:
        try:
            historique = yf.Ticker(ticker).history(period="5d")
        except Exception as e:
            print(f"    {ticker} : erreur de récupération ({e})")
            continue
        if historique.empty:
            print(f"    {ticker} : aucune donnée")
            continue

        calcul = _variation(historique["Close"])
        if calcul is None:
            print(f"    {ticker} : historique trop court")
            continue

        cours, variation = calcul
        lignes.append(f"- {ticker} : {cours:,.2f} ({variation:+.2f} % sur la séance)")
        mesures[ticker] = {"cours": cours, "variation_pct": variation}

    if not lignes:
        return []

    return [Document(
        source=NOM,
        uid=uid,
        titre=f"Relevé de marché du {aujourdhui:%d/%m/%Y}",
        texte="Variations de clôture :\n" + "\n".join(lignes),
        publie_le=aujourdhui,
        donnees=mesures,
    )]
