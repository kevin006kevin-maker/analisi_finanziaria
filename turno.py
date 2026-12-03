"""Il TURNO LUNGO del lavoro automatico (dal 03/12/2026).

GitHub fa partire solo una parte dei giri programmati (a fine novembre 2-3 al giorno su 48), e non
c'è modo di obbligarlo. Allora ogni giro che parte resta acceso fino a circa 5 ore e mezza e fa una
PASSATA ogni 2 ore, solo dalle 8 alle 23 (ora italiana: di notte i prezzi sono fermi). I giri che
arrivano nel frattempo restano in coda e partono appena il turno finisce: così il sistema lavora
quasi tutto il giorno anche quando GitHub ne fa partire pochi. Al massimo 8 passate al giorno, come
nei giorni migliori di ottobre: i file vivi restano del peso di allora, e comunque hanno un tetto.

Ogni passata è IDENTICA a un giro di prima: prima di cominciare la cartella torna com'era dopo lo
scaricamento del codice (niente copie locali dei dati), quindi i dati si rileggono da GitHub e le
modifiche fatte nel frattempo dal PC o dal telefono non si perdono. Fra la fine di una passata e la
lettura successiva passano almeno 10 minuti, perché GitHub serve la copia aggiornata.

Le richieste del telefono, durante le pause, le applica il turno stesso (ogni 2 minuti guarda se ce
ne sono). Il lavoro piccolo «Richieste dal telefono» sta in un gruppo suo: se trova un turno acceso
si ferma subito; il turno, prima di ogni passata, aspetta che non ci siano richieste in corso. Così
i due non scrivono mai insieme.

Gira SOLO su GitHub Actions: prima di ogni passata cancella le copie locali dei dati, cosa che sul
PC dell'utente cancellerebbe i suoi file. Fuori da GitHub si rifiuta di partire.

Uso:  python turno.py              il turno lungo (lavoro «Aggiornamento autonomo occasioni»)
      python turno.py --richieste  solo le richieste del telefono (lavoro «Richieste dal telefono»)
"""
import datetime
import os
import subprocess
import sys
import time

DURATA_PASSATE_MIN = 300        # dopo 5 ore non si comincia un'altra passata
DURATA_TURNO_MIN = 330          # dopo 5 ore e mezza il turno finisce (il lavoro ne concede 350)
OGNI_MIN = 120                  # una passata ogni 2 ore
ORE_ATTIVE = (8, 23)            # dalle 8 alle 23, ora italiana
ATTESA_DOPO_SCRITTURA_MIN = 10  # perché GitHub serva la copia appena scritta
CONTROLLO_SEC = 120             # ogni quanto si guarda se ci sono richieste del telefono
PASSATA_MAX_MIN = 30            # una passata che non finisce entro mezz'ora si ferma
FLUSSO_TURNO = "auto_watch.yml"
FLUSSO_RICHIESTE = "richieste_telefono.yml"


def log(msg):
    print(f"[turno {datetime.datetime.utcnow():%Y-%m-%d %H:%M:%S}Z] {msg}", flush=True)


def ora_italiana():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Rome"))
    except Exception:
        return datetime.datetime.utcnow() + datetime.timedelta(hours=1)


def _api(percorso):
    """Una lettura dell'API di GitHub con il token del lavoro. None se non riesce."""
    import requests
    repo, token = os.environ.get("GITHUB_REPOSITORY") or os.environ.get("DATA_REPO"), os.environ.get("GITHUB_TOKEN")
    if not (repo and token):
        return None
    try:
        r = requests.get(f"https://api.github.com/repos/{repo}/{percorso}", timeout=15,
                         headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
        return r if r.status_code in (200, 404) else None
    except Exception:
        return None


def ci_sono_richieste() -> bool:
    branch = os.environ.get("DATA_BRANCH", "auto-data")
    r = _api(f"contents/richieste?ref={branch}")
    if r is None or r.status_code == 404:
        return False
    try:
        return any(str(f.get("name", "")).endswith(".json") for f in r.json() or [])
    except Exception:
        return False


def in_corso(flusso: str) -> bool:
    """True se un lavoro di quel flusso è in corso o in partenza (escluso questo)."""
    mio = os.environ.get("GITHUB_RUN_ID")
    for stato in ("in_progress", "queued"):
        r = _api(f"actions/workflows/{flusso}/runs?status={stato}&per_page=20")
        if r is None or r.status_code != 200:
            continue
        try:
            if any(str(x.get("id")) != str(mio) for x in r.json().get("workflow_runs", [])):
                return True
        except Exception:
            pass
    return False


def copia_pulita():
    """La cartella torna com'era dopo lo scaricamento del codice: nessuna copia locale dei dati."""
    subprocess.run(["git", "checkout", "--", "."], check=False)
    subprocess.run(["git", "clean", "-fdxq"], check=False)


def esegui(solo_richieste=False) -> int:
    copia_pulita()
    env = dict(os.environ)
    env.pop("SOLO_RICHIESTE", None)
    if solo_richieste:
        env["SOLO_RICHIESTE"] = "1"
    try:
        return subprocess.run([sys.executable, "auto_watch.py"], env=env, timeout=PASSATA_MAX_MIN * 60).returncode
    except subprocess.TimeoutExpired:
        log(f"passata fermata dopo {PASSATA_MAX_MIN} minuti")
        return 124


def aspetta_richieste_finite(massimo_min=12):
    """Prima di scrivere si aspetta che il lavoro piccolo delle richieste, se c'è, abbia finito."""
    fine = time.monotonic() + massimo_min * 60
    while in_corso(FLUSSO_RICHIESTE) and time.monotonic() < fine:
        log("un lavoro «Richieste dal telefono» è in corso: aspetto che finisca")
        time.sleep(30)


def turno():
    inizio = time.monotonic()
    minuti = lambda t: (time.monotonic() - t) / 60
    ultima_passata = None       # quando è cominciata l'ultima passata
    ultima_scrittura = None     # quando è finita l'ultima passata (o applicazione di richieste)
    passate = 0
    while minuti(inizio) < DURATA_TURNO_MIN:
        ora = ora_italiana()
        attiva = ORE_ATTIVE[0] <= ora.hour < ORE_ATTIVE[1]
        tocca = ultima_passata is None or minuti(ultima_passata) >= OGNI_MIN
        fresca = ultima_scrittura is None or minuti(ultima_scrittura) >= ATTESA_DOPO_SCRITTURA_MIN
        if attiva and tocca and minuti(inizio) < DURATA_PASSATE_MIN:
            if not fresca:
                time.sleep(30)
                continue
            aspetta_richieste_finite()
            ultima_passata = time.monotonic()
            passate += 1
            log(f"passata {passate} (ora italiana {ora:%H:%M})")
            esito = esegui()
            ultima_scrittura = time.monotonic()
            log(f"passata {passate} finita in {minuti(ultima_passata):.0f} minuti (codice {esito})")
            continue
        # nella pausa: le richieste del telefono, appena GitHub serve i dati aggiornati
        if fresca and ci_sono_richieste():
            aspetta_richieste_finite()
            log("richieste del telefono in attesa: le applico")
            esegui(solo_richieste=True)
            ultima_scrittura = time.monotonic()
            continue
        time.sleep(CONTROLLO_SEC)
    log(f"turno finito dopo {minuti(inizio):.0f} minuti, {passate} passate")


def solo_richieste():
    """Il lavoro «Richieste dal telefono»: se un turno è acceso le applica lui, qui non si fa niente."""
    if in_corso(FLUSSO_TURNO):
        log("un turno del lavoro automatico è acceso: applicherà lui le richieste entro pochi minuti")
        return
    sys.exit(esegui(solo_richieste=True))


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        sys.exit("turno.py gira solo su GitHub Actions: sul PC cancellerebbe le copie locali dei dati.")
    if os.environ.get("TEST_NOTIFICA") == "true":
        sys.exit(subprocess.run([sys.executable, "auto_watch.py"]).returncode)
    if "--richieste" in sys.argv:
        solo_richieste()
    else:
        turno()
