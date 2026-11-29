# Albo Palestrina

**Gli atti dell'Albo Pretorio del Comune di Palestrina, sempre in tasca.**

Ordinanze, avvisi, bandi, concorsi, delibere e determine: questo servizio legge l'Albo Pretorio del Comune più volte al giorno e ti avvisa quando esce qualcosa di nuovo.

| | Come | Link |
|---|---|---|
| 📱 | **App web**: cerca e filtra tutti gli atti, installabile sul telefono | [Apri l'app](https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/) |
| 🔔 | **Canale Telegram**: un messaggio per ogni nuova pubblicazione | [t.me/AlboPretorioPalestrina](https://t.me/AlboPretorioPalestrina) |
| 📰 | **Feed RSS**: per chi usa un lettore di feed (Feedly, Inoreader…) | [feed.xml](https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/feed.xml) |

> Servizio gratuito e **non ufficiale**, realizzato da un cittadino.
> Fa sempre fede l'[Albo Pretorio ufficiale del Comune di Palestrina](https://palestrina.trasparenza-valutazione-merito.it/web/trasparenza/papca-ap).

---

## Installare l'app sul telefono

Non serve nessuno store: l'app si installa direttamente dal browser.

**Android (Chrome)**
1. Apri [l'app](https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/).
2. Tocca **Installa l'app** in alto, oppure menu ⋮ → **Installa app** / **Aggiungi a schermata Home**.

**iPhone (Safari)**
1. Apri [l'app](https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/) con Safari.
2. Tocca **Condividi** (il quadrato con la freccia) → **Aggiungi alla schermata Home** → **Aggiungi**.

## Ricevere gli avvisi su Telegram

1. Installa [Telegram](https://telegram.org/) se non lo hai.
2. Apri [t.me/AlboPretorioPalestrina](https://t.me/AlboPretorioPalestrina) e tocca **Unisciti**.
3. Tocca la campanella 🔔 per attivare le notifiche.

## Usare il feed RSS

Aggiungi questo indirizzo al tuo lettore di feed preferito:

```
https://alessandromocci.github.io/Aggregatore-albo-pretorio-Palestrina/feed.xml
```

---

## Come funziona (per i curiosi)

- `alboPretorioFeed_v2.py` legge l'Albo Pretorio e produce `feed.xml` (RSS) e `atti.json` (dati per l'app).
- `notifica_telegram.py` pubblica sul canale gli atti non ancora inviati (stato in `telegram_inviati.json`).
- Un workflow di **GitHub Actions** (`.github/workflows/scrape.yml`) esegue tutto 5 volte al giorno, tra la mattina e il tardo pomeriggio.
- L'app (`index.html`) è una pagina statica pubblicata con **GitHub Pages**, installabile come PWA.

Gli atti restano visibili solo finché sono pubblicati sull'Albo del Comune: il servizio non conserva archivi storici.

## Contatti

Domande, segnalazioni o suggerimenti: alessandro.mocci.rm@gmail.com
