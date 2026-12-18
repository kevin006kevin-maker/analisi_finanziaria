# 🤖 Sistema autonomo — occasioni aggiornate ogni 15 min (anche a PC spento)

Obiettivo: le occasioni si aggiornano **da sole ogni ~15 minuti sui server di GitHub**
(anche con il tuo PC spento), e le migliori — quelle in salita per **3 giorni di fila** —
finiscono **automaticamente** nel «📌 Monitoraggio». Tu le vedi dal telefono, ovunque.

## Come funziona (in breve)
- Un **GitHub Action** (`.github/workflows/auto_watch.yml`) parte ogni 15 min, esegue
  `auto_watch.py` (scansiona le occasioni, registra l'evoluzione, promuove le migliori)
  e **salva i dati sul branch `auto-data`** del repo.
- L'**app** (anche da telefono) **legge** quei dati dal branch: vede sempre l'ultimo
  aggiornamento, indipendentemente dal tuo PC.

---

## Configurazione (una volta sola)

### 1) Carica il nuovo codice su GitHub
Con GitHub Desktop: **Commit** di tutte le modifiche + **Push** sul branch `main`.
(Vengono caricati i nuovi file: `auto_watch.py`, `.github/workflows/auto_watch.yml`, ecc.)

### 2) Imposta le chiavi API come "Secret" del repo
Servono al job per scaricare i dati di mercato (le stesse che usi sull'app).

Su GitHub, nel repo → **Settings → Secrets and variables → Actions → New repository secret**.
Aggiungi (se le usi):
- `FMP_API_KEY` = la tua chiave Financial Modeling Prep
- `FINNHUB_API_KEY` = la tua chiave Finnhub

> Senza chiavi il job funziona lo stesso, ma con dati più limitati (yfinance/SEC).

### 3) Avvia il job la prima volta
GitHub → scheda **Actions** → workflow **«Aggiornamento autonomo occasioni»** →
**Run workflow**. Dopo 1-2 minuti comparirà il branch `auto-data` con i dati.
Da lì in poi riparte da solo ogni ~15 minuti.

> ⏱️ Il cron di GitHub è "best-effort": a volte ritarda o salta qualche giro sotto carico.
> Per seguire l'evoluzione su più giorni è comunque più che sufficiente.

### 4) Di' all'app dove leggere i dati (Secret su Streamlit Cloud)
Su https://share.streamlit.io → la tua app → **Settings → Secrets**, aggiungi:
```
data_repo = "kevin006kevin-maker/analisi_finanziaria"
```
(opzionale, solo se cambi il nome del branch: `data_branch = "auto-data"`)

Salva: l'app si riavvia e mostrerà «🤖 Sistema autonomo attivo sul server».

### 5) (Opzionale) Salvare i preferiti dal telefono in modo permanente
Se vuoi che anche i «📌 Segui» / «🗑️ Smetti» fatti **a mano dal telefono** restino salvati
(non solo le aggiunte automatiche), serve un token che permetta all'app di scrivere sul repo:

1. GitHub → **Settings (profilo) → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
   - Repository access: **Only select repositories** → `analisi_finanziaria`
   - Permissions → **Contents: Read and write**
2. Copia il token e su Streamlit Cloud → **Secrets** aggiungi:
   ```
   github_token = "il-token-che-hai-copiato"
   ```

Senza questo token: le aggiunte **automatiche** funzionano comunque (le scrive il job);
solo le scelte manuali fatte sul telefono potrebbero azzerarsi al riavvio dell'app.

---

## Cose da sapere
- I **3 giorni consecutivi** si contano sui giorni reali: servono almeno 3 giorni di run
  del job perché scattino le prime promozioni automatiche.
- **Frequenza:** per cambiarla, modifica la riga `cron:` in `.github/workflows/auto_watch.yml`
  (es. `"*/30 * * * *"` per ogni 30 min). Repo pubblico = minuti Actions gratis e illimitati.
- **Dati gratuiti:** le API gratuite hanno limiti giornalieri; quando si esauriscono il job
  usa le fonti di riserva (Finnhub/SEC/yfinance), come già fa l'app.
- In **locale** (senza `data_repo` configurato) l'app continua a funzionare come prima:
  il motore gira mentre la pagina Occasioni è aperta.

---

## 🔔 Notifiche sul telefono (app «Occasioni»)

Dal 28/10/2026 le notifiche non passano più da Telegram. Il lavoro automatico scrive ogni avviso
in `notifiche.json` sul ramo `auto-data`, e un riepilogo di «In osservazione» e «Monitoraggio» in
`telefono.json`. L'app Android **Occasioni** li legge da sola ogni 15 minuti circa e mostra come
notifica gli avvisi dei motivi lasciati accesi nelle sue Impostazioni.

- L'app, i suoi sorgenti e la guida d'installazione stanno nella cartella `occasioni-app`, accanto a
  questa (`Documents\programmainanza\occasioni-app`), fuori dal repository: contiene la chiave di firma.
- I motivi sono sei: entrata nel Monitoraggio, conferma, uscita, incasso, soglia personale, vendita
  nel Portafoglio. Le chiavi stanno in `MOTIVI_NOTIFICA` in `finance_utils.py` e nell'app.
- Per provare: GitHub → **Actions** → **Run workflow** → spunta «Scrive solo una notifica di prova»
  → la notifica arriva sul telefono al controllo successivo (o subito con «Controlla adesso»).
- I Secret `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID` non servono più e si possono cancellare.

### Dal 28/10/2026: tutte le sezioni sul telefono e modifiche dal telefono
- `telefono.py` prepara anche `telefono_mercato.json` (la scansione del giro), `telefono_risultati.json`
  (Metodi, Scenari, Archivio, Diario in riepilogo), `telefono_attualita.json` (ogni 3 ore) e, a richiesta,
  `analisi/<TITOLO>.json`. Sono file di stato: si riscrivono a ogni giro.
- Il telefono non scrive mai nei dati: lascia una richiesta in `richieste/` e fa partire il lavoro
  «Richieste dal telefono» (`.github/workflows/richieste_telefono.yml`), che la applica con il motore
  (stesse protezioni) in un minuto o due. Ogni esito va in `archivio/richieste/<giorno>.json` e in
  `richieste_esiti.json`; solo dopo si toglie il file della richiesta. Se il lavoro piccolo non parte,
  le applica il lavoro automatico all'inizio del giro successivo. I due lavori stanno nello stesso
  gruppo, quindi non girano mai insieme.
- Sul telefono serve un token fine-grained con solo `analisi_finanziaria` e «Contents: Read and write».

### Dal 03/12/2026: il turno lungo
GitHub faceva partire solo 2-3 giri al giorno sui 48 programmati. Ora ogni giro che parte è un
**turno** (`turno.py`): resta acceso fino a 5 ore e mezza e fa una passata ogni 2 ore, solo dalle 8
alle 23 ora italiana (al massimo 8 al giorno, come i giorni migliori di ottobre). I giri programmati
che arrivano nel frattempo restano in coda e partono a fine turno. Ogni passata riparte da una copia
pulita della cartella, quindi rilegge i dati da GitHub come un giro nuovo. Nelle pause il turno applica
le richieste del telefono. Il lavoro «Richieste dal telefono» ha un gruppo suo: se trova un turno acceso
si ferma, e il turno aspetta che abbia finito prima di scrivere. `turno.py` si rifiuta di partire fuori
da GitHub Actions, perché cancella le copie locali dei dati.

### Dal 03/12/2026: metodi ritirati e metodi nuovi
Ritirati (non scelgono più, le loro scelte restano in `archivio/ombra`, regole ferme in
`METODI_RITIRATI`): Sistema di prima, Sistema corretto, Regole nuove, Forza relativa, Trend template,
Qualità dei conti, Rimbalzo sui grandi. Nuovi, nati da quello che il sistema ha imparato: Lezioni
dell'archivio (breve), Lezioni dell'archivio (lungo), Convenienza appresa. Prova: `strumenti_verifica/test_metodi_nuovi.py`.

### Dal 18/12/2026: l'app sul PC usa quello che il sistema ha già calcolato
Aprendo l'app quattro sezioni rifacevano lavori che il lavoro automatico fa a ogni passata (misurato a
cache fredda: scansione delle occasioni 48 s + 131 s, scatti del Monitoraggio 76 s, «Cosa c'è dentro»
dell'archivio 50 s, notizie di mercato tradotte 11 s). Ora:
- **Occasioni**: il lavoro salva `scansione_short.json` e `scansione_long.json` (la scansione intera,
  tutte le colonne) e l'app la mostra se ha meno di 24 ore e se è stata fatta con le stesse scelte
  (ticker extra, watchlist, Europa, ETF). Il pulsante «🔄 Scansiona adesso» la rifà dal vivo.
- **Monitoraggio**: in modalità cloud l'app non rifà gli scatti all'apertura (li fa il sistema ogni 2
  ore); «🔄 Aggiorna ora» li rifà subito.
- **Archivio → Cosa c'è dentro**: il lavoro salva `copertura_archivio.json`; «🔄 Ricalcola adesso» la rifà.
- **Attualità**: una scheda alla volta (prima si preparavano tutte), e le notizie di mercato vengono da
  `telefono_attualita.json` se hanno meno di 6 ore.
Nessun calcolo è cambiato e l'archivio non perde niente: sono file di stato che si riscrivono.
