# Envoi SMTP et diffusion à la liste.
#
# Les réglages SMTP sont dans .env (voir config.py), les destinataires dans
# contacts.csv : nom, email, actif.
import csv
import html as _html
import re
import smtplib
import ssl
from contextlib import contextmanager
from email.message import EmailMessage
from pathlib import Path

from config import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USER,
    SMTP_PASSWORD,
    MAIL_FROM,
    MAIL_TO,
    CONTACTS_FILE,
)


def mail_configure() -> bool:
    return bool(SMTP_HOST and SMTP_USER and SMTP_PASSWORD)


def charger_contacts(fichier: str = CONTACTS_FILE) -> list[dict]:
    """Les contacts actifs du CSV, sous la forme [{'nom':..., 'email':...}]."""
    chemin = Path(fichier)
    if not chemin.exists():
        print(f"  ({fichier} introuvable, diffusion ignorée)")
        return []

    contacts = []
    with chemin.open(encoding="utf-8", newline="") as f:
        for ligne in csv.DictReader(f):
            email = (ligne.get("email") or "").strip()
            actif = (ligne.get("actif") or "oui").strip().lower()
            if not email or actif in ("non", "no", "0", "false"):
                continue
            contacts.append({"nom": (ligne.get("nom") or "").strip(), "email": email})
    return contacts


def ajouter_contact(nom: str, email: str, fichier: str = CONTACTS_FILE) -> None:
    chemin = Path(fichier)
    nouveau = not chemin.exists()
    with chemin.open("a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if nouveau:
            writer.writerow(["nom", "email", "actif"])
        writer.writerow([nom, email, "oui"])
    print(f"  Contact ajouté : {nom} <{email}>")


# Tous les styles sont en ligne. Les clients mail ignorent les feuilles
# de style, et Gmail dégage les balises <style>. Pas élégant, mais c'est
# la seule chose qui s'affiche partout.
STYLE_CORPS = (
    "margin:0;padding:24px 12px;background:#f4f5f7;"
    "font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;"
)
STYLE_CARTE = (
    "max-width:640px;margin:0 auto;background:#ffffff;border-radius:8px;"
    "border:1px solid #e3e5e8;overflow:hidden;"
)
STYLE_ENTETE = (
    "padding:20px 28px;background:#1f2933;color:#ffffff;"
    "font-size:17px;font-weight:600;letter-spacing:.2px;"
)
STYLE_CONTENU = "padding:24px 28px;color:#1f2933;font-size:15px;line-height:1.65;"
STYLE_PIED = (
    "padding:16px 28px;background:#fafbfc;border-top:1px solid #e3e5e8;"
    "color:#6b7280;font-size:12px;line-height:1.5;"
)
STYLE_H = "margin:26px 0 8px;font-size:16px;font-weight:600;color:#111827;"
STYLE_P = "margin:0 0 14px;"
STYLE_LI = "margin:0 0 7px;"
STYLE_HR = "border:0;border-top:1px solid #e3e5e8;margin:22px 0;"


def _inline(texte: str) -> str:
    """Échappe le HTML d'abord, puis rend **gras**, *italique* et les URL."""
    t = _html.escape(texte)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", t)
    t = re.sub(r"(https?://[^\s<]+)", r'<a href="\1" style="color:#1d4ed8;">\1</a>', t)
    return t


def to_html(corps: str, titre: str = "", pied: str = "") -> str:
    """Met en page un corps de mail écrit en texte brut.

    Comprend un sous-ensemble de markdown : ligne vide pour changer de
    paragraphe, `#` ou une ligne entièrement en **gras** pour un intertitre,
    `-` `*` `•` pour les puces, `---` pour un séparateur, plus **gras**,
    *italique* et les URL.
    """
    blocs: list[str] = []
    puces: list[str] = []

    def vider_puces() -> None:
        if puces:
            items = "".join(f'<li style="{STYLE_LI}">{p}</li>' for p in puces)
            blocs.append(f'<ul style="margin:0 0 14px;padding-left:22px;">{items}</ul>')
            puces.clear()

    for ligne in corps.splitlines():
        nue = ligne.strip()

        if not nue:
            vider_puces()
            continue

        if set(nue) <= {"-", "=", "_"} and len(nue) >= 3:
            vider_puces()
            blocs.append(f'<hr style="{STYLE_HR}">')
            continue

        if nue.startswith("#"):
            vider_puces()
            blocs.append(f'<h3 style="{STYLE_H}">{_inline(nue.lstrip("#").strip())}</h3>')
            continue

        # Le modèle met encore ses intertitres en gras au lieu de #
        if nue.startswith("**") and nue.endswith("**") and nue.count("**") == 2:
            vider_puces()
            blocs.append(f'<h3 style="{STYLE_H}">{_inline(nue[2:-2].strip())}</h3>')
            continue

        if nue[0] in "-*•" and nue[1:2] in (" ", "\t"):
            puces.append(_inline(nue[1:].strip()))
            continue

        vider_puces()
        blocs.append(f'<p style="{STYLE_P}">{_inline(nue)}</p>')

    vider_puces()

    entete = f'<div style="{STYLE_ENTETE}">{_html.escape(titre)}</div>' if titre else ""
    bas = f'<div style="{STYLE_PIED}">{_inline(pied)}</div>' if pied else ""

    return (
        '<!doctype html><html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"</head><body style=\"{STYLE_CORPS}\">"
        f'<div style="{STYLE_CARTE}">{entete}'
        f'<div style="{STYLE_CONTENU}">{"".join(blocs)}</div>{bas}</div>'
        "</body></html>"
    )


@contextmanager
def _connexion():
    """Une connexion authentifiée, réutilisée pour toute la diffusion."""
    contexte = ssl.create_default_context()
    if SMTP_PORT == 465:
        serveur = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=contexte, timeout=30)
    else:
        serveur = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30)
        serveur.starttls(context=contexte)
    try:
        serveur.login(SMTP_USER, SMTP_PASSWORD)
        yield serveur
    finally:
        # Si le quit() échoue on s'en fiche, la socket est fermée.
        try:
            serveur.quit()
        except Exception:
            pass


def build_message(
    sujet: str,
    corps: str,
    destinataires: list[str],
    corps_html: str | None = None,
) -> EmailMessage:
    """Avec corps_html le mail part en multipart, le texte brut servant
    de repli pour les clients qui n'affichent pas le HTML."""
    msg = EmailMessage()
    msg["Subject"] = sujet
    msg["From"] = MAIL_FROM or SMTP_USER
    msg["To"] = ", ".join(destinataires)
    msg.set_content(corps)
    if corps_html:
        msg.add_alternative(corps_html, subtype="html")
    return msg


def envoyer_mail(
    sujet: str,
    corps: str,
    destinataires: list[str] | None = None,
    corps_html: str | None = None,
) -> bool:
    destinataires = destinataires or MAIL_TO
    if not mail_configure() or not destinataires:
        print("  (SMTP non configuré ou aucun destinataire, mail ignoré)")
        return False

    try:
        with _connexion() as serveur:
            serveur.send_message(build_message(sujet, corps, destinataires, corps_html))
    except Exception as e:
        print(f"  Erreur envoi mail : {e}")
        return False

    print(f"  Mail envoyé à {', '.join(destinataires)}")
    return True


def diffuser(
    sujet: str,
    corps: str,
    contacts: list[dict] | None = None,
    corps_html: str | None = None,
) -> tuple[int, int]:
    """Un mail par personne, pour que personne ne voie les autres adresses.

    {nom} dans le sujet ou le corps est remplacé par le nom du contact.
    Renvoie (envoyés, échecs).
    """
    contacts = contacts if contacts is not None else charger_contacts()
    if not mail_configure() or not contacts:
        print("  (SMTP non configuré ou aucun contact actif, diffusion ignorée)")
        return 0, 0

    envoyes, echecs = 0, 0
    try:
        with _connexion() as serveur:
            for contact in contacts:
                nom = contact["nom"] or contact["email"].split("@")[0]
                try:
                    msg = build_message(
                        sujet.format(nom=nom),
                        corps.format(nom=nom),
                        [contact["email"]],
                        corps_html.format(nom=nom) if corps_html else None,
                    )
                    serveur.send_message(msg)
                    envoyes += 1
                    print(f"  -> {contact['email']} ok")
                except Exception as e:
                    echecs += 1
                    print(f"  -> {contact['email']} échec : {e}")
    except Exception as e:
        # Connexion perdue en route. Tout ce qui n'est pas parti compte
        # comme échec.
        print(f"  Erreur de connexion SMTP : {e}")
        return envoyes, len(contacts) - envoyes

    print(f"  Diffusion terminée : {envoyes} envoyé(s), {echecs} échec(s)")
    return envoyes, echecs


def envoyer_post(titre_video: str, post: str) -> tuple[int, int]:
    corps = f"Bonjour {{nom}},\n\nNouveau post généré depuis : {titre_video}\n\n{post}\n"
    return diffuser(f"[Market] Post LinkedIn : {titre_video}", corps)
