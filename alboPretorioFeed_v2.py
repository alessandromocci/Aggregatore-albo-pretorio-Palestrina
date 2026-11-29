"""
Scraper dell'Albo Pretorio del Comune di Palestrina.

Produce due file:
  - feed.xml  -> feed RSS (per i lettori RSS, formato invariato)
  - atti.json -> dati per l'app web (GitHub Pages)

Se non viene estratto alcun atto lo script termina con errore,
così GitHub Actions segnala il problema (es. il sito del Comune è cambiato).
"""

import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

BASE_URL = (
    "https://palestrina.trasparenza-valutazione-merito.it/web/trasparenza/papca-ap"
    "?p_auth=6pinQXV5&p_p_id=jcitygovalbopubblicazioni_WAR_jcitygovalbiportlet"
    "&p_p_lifecycle=1&p_p_state=normal&p_p_mode=view&p_p_col_id=column-1&p_p_col_count=1"
    "&_jcitygovalbopubblicazioni_WAR_jcitygovalbiportlet_action=eseguiPaginazione"
)
SITO_FEED_URL = "https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/feed.xml"

HEADERS = {
    "User-Agent": (
        "AggregatoreAlboPretorioPalestrina/2.0 "
        "(+https://github.com/alessandromocci/Aggregatore-albo-pretorio-Palestrina)"
    )
}
TIMEOUT = 30          # secondi per singola richiesta
TENTATIVI = 3         # tentativi per pagina in caso di errore di rete
PAUSA_TRA_PAGINE = 1  # secondi, per non sovraccaricare il server del Comune

DATA_RE = re.compile(r"\d{2}/\d{2}/\d{4}")

session = requests.Session()
session.headers.update(HEADERS)


def get_page_content(url, data=None):
    """Scarica una pagina (POST) con timeout e qualche tentativo."""
    ultimo_errore = None
    for tentativo in range(1, TENTATIVI + 1):
        try:
            response = session.post(url, data=data, timeout=TIMEOUT)
            response.raise_for_status()
            return BeautifulSoup(response.content, "html.parser")
        except requests.RequestException as e:
            ultimo_errore = e
            print(f"  Tentativo {tentativo}/{TENTATIVI} fallito: {e}")
            time.sleep(5 * tentativo)
    raise RuntimeError(f"Impossibile scaricare la pagina: {ultimo_errore}")


def parse_data(testo):
    """'dd/mm/yyyy' -> date, oppure None."""
    try:
        return datetime.strptime(testo, "%d/%m/%Y").date()
    except (TypeError, ValueError):
        return None


def testo_cella(row, classe):
    cella = row.find("td", class_=classe)
    return cella.get_text(" ", strip=True) if cella else ""


def extract_atti(soup):
    """Estrae gli atti da una pagina dell'albo."""
    atti = []
    for row in soup.find_all("tr", class_="master-detail-list-line"):
        numero = testo_cella(row, "annonumeroregistrazione number")
        if not numero:
            continue

        periodo = testo_cella(row, "periodo-pubblicazione date")
        date_trovate = DATA_RE.findall(periodo)
        dal = parse_data(date_trovate[0]) if date_trovate else None
        al = parse_data(date_trovate[-1]) if len(date_trovate) > 1 else None

        link = ""
        anchor = row.find("a", class_="master-detail-list-link-a")
        if anchor and anchor.get("href"):
            p = urlparse(anchor["href"])
            link = urlunparse((p.scheme, p.netloc, p.path, p.params, "", ""))

        atti.append({
            "numero": numero,
            "categoria": testo_cella(row, "categoria text"),
            "oggetto": testo_cella(row, "oggetto text"),
            "dal": dal.isoformat() if dal else None,
            "al": al.isoformat() if al else None,
            "link": link,
        })
    return atti


def leggi_totale_pagine(soup):
    li_active = soup.select_one("div.pagination ul#master-detail-pagination-ul li.active span")
    if not li_active:
        return None
    testo = li_active.get_text(strip=True)          # es. "1 di 6 (57 elementi)"
    m = re.search(r"di\s*(\d+)", testo)
    return int(m.group(1)) if m else None


def scrivi_feed(atti, percorso="feed.xml"):
    rss = ET.Element("rss", version="2.0", attrib={"xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Feed degli atti amministrativi"
    ET.SubElement(channel, "link").text = SITO_FEED_URL
    ET.SubElement(channel, "description").text = "Feed RSS degli atti amministrativi del comune di Palestrina"
    ET.SubElement(channel, "atom:link", href=SITO_FEED_URL, rel="self", type="application/rss+xml")

    for a in atti:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = a["numero"]
        ET.SubElement(item, "category").text = a["categoria"]
        ET.SubElement(item, "description").text = a["oggetto"]
        if a["dal"]:
            d = datetime.fromisoformat(a["dal"])
            ET.SubElement(item, "pubDate").text = d.strftime("%a, %d %b %Y 00:00:00 +0000")
        ET.SubElement(item, "link").text = a["link"]
        # guid = numero di registrazione: così i lettori non vedono le vecchie voci come nuove
        ET.SubElement(item, "guid", isPermaLink="false").text = a["numero"]
        ET.SubElement(item, "atom:link", href=a["link"], rel="via", type="text/html", title="Fonte Originale")

    ET.ElementTree(rss).write(percorso, encoding="utf-8", xml_declaration=True)
    with open(percorso, "a", encoding="utf-8") as f:
        f.write("\n")


def scrivi_json(atti, percorso="atti.json"):
    # Se gli atti non sono cambiati non riscrive il file (evita commit inutili)
    try:
        with open(percorso, encoding="utf-8") as f:
            if json.load(f).get("atti") == atti:
                return
    except (OSError, ValueError):
        pass
    dati = {
        "aggiornato": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "fonte": "https://palestrina.trasparenza-valutazione-merito.it/web/trasparenza/papca-ap",
        "atti": atti,
    }
    with open(percorso, "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    soup = get_page_content(BASE_URL)
    totale_pagine = leggi_totale_pagine(soup)
    if not totale_pagine:
        sys.exit("ERRORE: paginazione non trovata, il sito del Comune potrebbe essere cambiato.")
    print(f"Totale pagine da scansionare: {totale_pagine}")

    atti, visti = [], set()
    for pagina in range(1, totale_pagine + 1):
        print(f"Scraping pagina {pagina}")
        soup = get_page_content(BASE_URL, {"hidden_page_size": "10", "hidden_page_to": pagina})
        for a in extract_atti(soup):
            if a["numero"] not in visti:
                visti.add(a["numero"])
                atti.append(a)
        time.sleep(PAUSA_TRA_PAGINE)

    if not atti:
        sys.exit("ERRORE: nessun atto estratto, il sito del Comune potrebbe essere cambiato.")

    scrivi_feed(atti)
    scrivi_json(atti)
    print(f"Completato: {len(atti)} atti in feed.xml e atti.json")


if __name__ == "__main__":
    main()
