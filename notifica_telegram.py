"""
Pubblica sul canale Telegram gli atti nuovi presenti in atti.json.

Usa due variabili d'ambiente (secret di GitHub):
  TELEGRAM_BOT_TOKEN  -> token del bot creato con @BotFather
  TELEGRAM_CHAT_ID    -> username del canale, es. @AlboPretorioPalestrina

Tiene traccia degli atti già pubblicati in telegram_inviati.json.
Al primo avvio NON pubblica gli atti già presenti: li segna come "già visti",
così il canale non viene inondato di vecchi messaggi.
"""

import html
import json
import os
import re
import sys
import time
from datetime import date

import requests

FILE_ATTI = "atti.json"
FILE_INVIATI = "telegram_inviati.json"
MAX_PER_ESECUZIONE = 20   # limite di sicurezza per singolo giro
PAUSA = 3                 # secondi tra un messaggio e l'altro (limiti Telegram)
APP_URL = "https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/"

GRUPPI = [
    ("🚧", "Ordinanza",      r"ORDINANZ"),
    ("📢", "Avviso / Bando", r"AVVISO|BANDO|BANDI|CONCORS|GARA|SELEZION"),
    ("🏛️", "Delibera",       r"DELIBER"),
    ("📄", "Determina",      r"DETERMIN"),
    ("✅", "Autorizzazione", r"AUTORIZZ"),
    ("📌", "Atto",           r".*"),
]
NOMI_PROPRI = ["palestrina", "lazio", "roma", "italia", "carchitti", "valvarino"]
MESI = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]


def gruppo(categoria):
    for emoji, nome, regex in GRUPPI:
        if re.search(regex, (categoria or "").upper()):
            return emoji, nome
    return "📌", "Atto"


def leggibile(testo):
    """Testo TUTTO MAIUSCOLO -> frase leggibile (mantiene sigle tipo C.C.N.L.)."""
    t = (testo or "").strip()
    if t != t.upper():
        return t
    low = re.sub(r"\S+", lambda m: m.group(0).upper() if re.search(r"[a-z]\.[a-z]", m.group(0)) else m.group(0), t.lower())
    for n in NOMI_PROPRI:
        low = re.sub(rf"\b{n}\b", n.capitalize(), low)
    return re.sub(r"(^|[;!?]\s+)([a-zà-ù])", lambda m: m.group(1) + m.group(2).upper(), low)


def data_breve(iso):
    if not iso:
        return ""
    d = date.fromisoformat(iso)
    return f"{d.day} {MESI[d.month - 1]}"


def componi_messaggio(atto):
    emoji, nome = gruppo(atto["categoria"])
    righe = [
        f"{emoji} <b>{nome}</b> · n. {html.escape(atto['numero'])}",
        "",
        html.escape(leggibile(atto["oggetto"])),
        "",
    ]
    periodo = f"Pubblicato il {data_breve(atto['dal'])}" if atto.get("dal") else ""
    if atto.get("al"):
        periodo += f" · in albo fino al {data_breve(atto['al'])}"
    if periodo:
        righe.append(f"🗓 {periodo}")
    righe.append(f'🔗 <a href="{html.escape(atto["link"])}">Apri l\'atto sul sito del Comune</a>')
    return "\n".join(righe)


def invia(token, chat_id, testo):
    r = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data={
            "chat_id": chat_id,
            "text": testo,
            "parse_mode": "HTML",
            "disable_web_page_preview": "true",
        },
        timeout=30,
    )
    if r.status_code == 429:  # troppi messaggi: aspetta quanto richiesto e riprova una volta
        attesa = r.json().get("parameters", {}).get("retry_after", 30)
        time.sleep(attesa + 1)
        return invia(token, chat_id, testo)
    if not r.ok:
        raise RuntimeError(f"Telegram ha risposto {r.status_code}: {r.text}")


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Secret Telegram non configurati: nessuna notifica inviata.")
        return

    with open(FILE_ATTI, encoding="utf-8") as f:
        atti = json.load(f)["atti"]

    primo_avvio = not os.path.exists(FILE_INVIATI)
    inviati = []
    if not primo_avvio:
        with open(FILE_INVIATI, encoding="utf-8") as f:
            inviati = json.load(f)

    try:
        if primo_avvio:
            invia(token, chat_id,
                  "👋 <b>Canale attivo!</b>\n\n"
                  "Da ora qui trovi ogni nuova pubblicazione dell'Albo Pretorio del Comune di Palestrina: "
                  "ordinanze, avvisi, bandi, delibere e determine.\n\n"
                  "🔔 Attiva le notifiche del canale per non perderne nessuna.\n"
                  f'📱 Consulta e cerca tutti gli atti nell\'<a href="{APP_URL}">app web</a>.\n\n'
                  "<i>Servizio gratuito e non ufficiale: fa sempre fede l'Albo Pretorio del Comune.</i>")
            inviati = [a["numero"] for a in atti]
            print(f"Primo avvio: messaggio di benvenuto inviato, {len(inviati)} atti esistenti segnati come già pubblicati.")
        else:
            gia = set(inviati)
            # dal più vecchio al più nuovo, così nel canale l'ordine è naturale
            nuovi = [a for a in reversed(atti) if a["numero"] not in gia][:MAX_PER_ESECUZIONE]
            print(f"Atti nuovi da pubblicare: {len(nuovi)}")
            for atto in nuovi:
                invia(token, chat_id, componi_messaggio(atto))
                inviati.append(atto["numero"])
                print(f"  pubblicato {atto['numero']}")
                time.sleep(PAUSA)
    finally:
        # salva sempre lo stato, anche se un invio fallisce a metà (niente doppioni)
        if inviati:
            with open(FILE_INVIATI, "w", encoding="utf-8") as f:
                json.dump(inviati[-1000:], f, ensure_ascii=False, indent=0)
                f.write("\n")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"ERRORE notifica Telegram: {e}")
