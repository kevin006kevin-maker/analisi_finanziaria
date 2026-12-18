"""
auto_watch.py — motore autonomo delle occasioni.

Pensato per girare su GitHub Actions ogni ~15 minuti (anche a PC spento):
1. scansiona le occasioni di mercato (breve e lungo periodo);
2. registra l'evoluzione della convenienza di ciascuna (1 osservazione/giorno);
3. promuove al monitoraggio quelle in salita da 3 giorni consecutivi.

I dati precedenti vengono letti dal branch remoto (raw URL) e quelli aggiornati
salvati sia su file locale sia DIRETTAMENTE sul branch dei dati via API GitHub
(come fa l'app). L'app legge da lì, così funziona ovunque, anche da telefono.

Chiavi/config da variabili d'ambiente:
  FMP_API_KEY, FINNHUB_API_KEY  → dati di mercato
  DATA_REPO = "utente/repo"     → branch remoto da cui leggere/scrivere i dati
  DATA_BRANCH = "auto-data"     → branch dei dati (default auto-data)
  GITHUB_TOKEN                  → token (contents:write) per salvare i dati via API.
NB: la persistenza la fa lo SCRIPT via API (non più il git-push del workflow): così le
    promozioni vengono salvate subito e non si ripetono a ogni giro (niente notifiche doppie).
"""

import os
import sys
import html
import datetime

import finance_utils as fu
import telefono


def log(msg):
    ts = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}Z] {msg}", flush=True)


def _notifica(motivo, righe, tickers, cosa):
    """Mette a verbale la notifica per l'app del telefono: la prima riga è il titolo, le altre il
    testo. Prima andava a Telegram, spento il 28/10/2026 su richiesta dell'utente."""
    ok = (fu.registra_notifica(motivo, righe[0], righe[1:], tickers)
          and fu.NOTIFICHE_NAME not in fu._SALVATAGGI_FALLITI)
    log(f"Notifica {cosa} registrata per il telefono." if ok
        else f"Notifica {cosa} NON registrata sul ramo dati (vedi gli avvisi di salvataggio).")


def notify_promotions(tickers):
    """Notifica quando una o più occasioni vengono INSERITE nel Monitoraggio (promozione automatica)."""
    tr = fu.load_tracking()
    righe = ["🆕 <b>Nuove occasioni nel Monitoraggio</b>", ""]
    for tk in tickers:
        e = tr.get(tk, {})
        nm = html.escape(str(e.get("name") or tk))
        term = "breve termine" if e.get("kind") == "short" else "lungo termine"
        snaps = e.get("snapshots", [])
        price = snaps[-1].get("price") if snaps else None
        extra = f" · prezzo {price:,.2f}" if price else ""
        righe.append(f"📌 <b>{html.escape(str(tk))}</b> — {nm} ({term}){extra}")
    righe += ["", "Inserite in automatico dopo la fase di osservazione. Apri l'app → Monitoraggio.",
              "(Strumento informativo, non è un consiglio.)"]
    _notifica("promozione", righe, tickers, "inserimento")


def notify_monitoring(items):
    """Prima notifica per le occasioni che confermano l'andamento positivo nel monitoraggio
    (breve: dopo 3 giorni positivi · lungo: dopo 7 giorni positivi)."""
    righe = ["📈 <b>Occasioni confermate</b>",
             "(andamento positivo dopo la fase di monitoraggio)", ""]
    for it in items:
        tk = html.escape(str(it.get("ticker")))
        nm = html.escape(str(it.get("name") or tk))
        term = "breve termine" if it.get("kind") == "short" else "lungo termine"
        righe.append(f"🔔 <b>{tk}</b> — {nm}")
        righe.append(f"   {term} · +{it.get('ret', 0):.1f}% in {it.get('days', 0)} giorni di monitoraggio")
    righe += ["", "Possibile opportunità di investimento — apri l'app → Monitoraggio.",
              "(Strumento informativo, non è un consiglio.)"]
    _notifica("conferma", righe, [it.get("ticker") for it in items], "opportunità")


def notify_exit(items):
    """Notifica quando la TESI di un'occasione monitorata è esaurita (avviso di uscita, NON un ordine)."""
    righe = ["🚪 <b>Tesi esaurita — valuta l'uscita</b>", ""]
    for it in items:
        tk = html.escape(str(it.get("ticker")))
        nm = html.escape(str(it.get("name") or tk))
        righe.append(f"🔔 <b>{tk}</b> — {nm}")
        for motivo in it.get("reasons", []):
            righe.append("• " + html.escape(str(motivo)))
        righe.append("")
    righe.append("Apri l'app → Monitoraggio. (Strumento informativo, non è un consiglio di vendita.)")
    _notifica("uscita", righe, [it.get("ticker") for it in items], "uscita")


def notify_my_target(items):
    """Notifica quando un'occasione seguita raggiunge la SOGLIA PERSONALE impostata dall'utente
    (il prezzo che copre commissioni + guadagno netto desiderato)."""
    righe = ["🎯 <b>Soglia personale raggiunta</b>", ""]
    for it in items:
        tk = html.escape(str(it.get("ticker")))
        nm = html.escape(str(it.get("name") or tk))
        righe.append(f"🔔 <b>{tk}</b> — {nm}")
        righe.append(f"• prezzo <b>{it.get('price'):,.2f}</b> ≥ la tua soglia <b>{it.get('target'):,.2f}</b>")
        righe.append("• commissioni e guadagno netto desiderato coperti: valuta l'incasso")
        righe.append("")
    righe.append("Apri l'app → Monitoraggio. (Strumento informativo, non è un consiglio di vendita.)")
    _notifica("soglia", righe, [it.get("ticker") for it in items], "soglia personale")


def notify_profit(items):
    """Notifica quando un'occasione seguita ha già dato quello che doveva dare: bersaglio raggiunto,
    soglia personale raggiunta, oppure guadagno che si sta sgonfiando dal massimo. È l'unico avviso
    sul lato GUADAGNO: prima il sistema sapeva segnalare solo le perdite."""
    # Una notifica troppo lunga non si legge: al primo giro le segnalazioni sono molte
    # (l'arretrato di tutte le occasioni che hanno già raggiunto il bersaglio), quindi si elencano
    # le più rilevanti — quelle col guadagno più alto — e si dice quante restano.
    MAX_IN_MESSAGGIO = 12
    ordinati = sorted(items, key=lambda x: -(x.get("gain") or 0))
    righe = [f"💰 <b>Da valutare per l'incasso</b> ({len(items)})", ""]
    for it in ordinati[:MAX_IN_MESSAGGIO]:
        tk = html.escape(str(it.get("ticker")))
        nm = html.escape(str(it.get("name") or tk))
        righe.append(f"🔔 <b>{tk}</b> — {nm}")
        righe.append("• " + html.escape(str(it.get("motivo"))))
        if it.get("max") is not None and it.get("giu_dal_max") is not None:
            righe.append(f"• guadagno ora <b>{it.get('gain'):+.1f}%</b> · massimo toccato "
                         f"{it.get('max'):,.2f} ({it.get('giu_dal_max'):+.1f}% da lì)")
        righe.append("")
    if len(ordinati) > MAX_IN_MESSAGGIO:
        altri = ordinati[MAX_IN_MESSAGGIO:]
        righe.append(f"…e altre <b>{len(altri)}</b>: "
                     + ", ".join(html.escape(str(x.get('ticker'))) for x in altri))
        righe.append("")
    righe.append("Apri l'app → Monitoraggio → «Da incassare». "
                 "(Strumento informativo, non è un consiglio di vendita.)")
    _notifica("incasso", righe, [it.get("ticker") for it in ordinati], "incasso")


def notify_sales(fired):
    """Notifica quando conviene valutare la vendita di un titolo del portafoglio."""
    righe = ["💰 <b>Consiglio di vendita</b>", ""]
    for f in fired:
        p, adv = f["position"], f["advice"]
        tk = html.escape(str(p.get("ticker")))
        gp = f" — guadagno {adv['gain_pct']:+.1f}%" if adv.get("gain_pct") is not None else ""
        righe.append(f"🔔 <b>{tk}</b>{gp}")
        for motivo in adv.get("reasons", []):
            righe.append("• " + html.escape(motivo))
        righe.append("")
    righe.append("Apri l'app → 💰 Portafoglio per i dettagli. (Non è un consiglio di investimento.)")
    _notifica("vendita", righe, [f["position"].get("ticker") for f in fired], "di vendita")


def main():
    if not (fu._fmp_key() or fu._finnhub_key()):
        log("ATTENZIONE: nessuna chiave API (FMP/Finnhub) impostata. I dati potrebbero essere assenti.")

    # Persistenza: i dati si salvano sul branch via API GitHub. Senza repo+token NON si salva nulla
    # (le promozioni verrebbero notificate ma non memorizzate → notifiche duplicate). Lo segnaliamo.
    if not os.environ.get("TEST_NOTIFICA") == "true":
        repo_ok, token_ok = bool(fu._data_repo()), bool(fu._github_token())
        log(f"Persistenza cloud → repo: {'SI' if repo_ok else 'NO'} · token: {'SI' if token_ok else 'NO'}"
            + ("" if (repo_ok and token_ok) else "  ⚠️ DATI NON SALVATI: controlla DATA_REPO/GITHUB_TOKEN nel workflow."))

    # Percorso di prova: avvio manuale con "test_notifica" → scrive solo una notifica di prova nel
    # registro, che l'app del telefono mostra al controllo successivo
    if os.environ.get("TEST_NOTIFICA") == "true":
        _notifica("prova", ["✅ Notifica di prova dal sistema Occasioni",
                            "Se leggi questo messaggio sul telefono, le notifiche funzionano."],
                  [], "di prova")
        return 0

    # LE RICHIESTE DEL TELEFONO (segui, smetti, soglia, nota, analizza) si applicano PRIMA di tutto:
    # così il giro lavora già sul Monitoraggio aggiornato. Le applica di solito il lavoro piccolo
    # «Richieste dal telefono» appena arrivano; qui si raccolgono quelle che fosse rimasto indietro.
    try:
        fatte = telefono.applica_richieste(log)
        if fatte:
            log(f"Richieste dal telefono applicate: {len(fatte)}")
    except Exception as e:
        log(f"Errore richieste dal telefono: {e!r}")
    if os.environ.get("SOLO_RICHIESTE") == "1":
        try:
            log(f"Riepilogo per il telefono: {telefono.scrivi_riepilogo_base()}")
        except Exception as e:
            log(f"Errore riepilogo per il telefono: {e!r}")
        return 0

    total = 0
    scansioni = {}      # la scansione di ogni tipo, per la scheda Mercato del telefono
    for kind in ("short", "long"):
        try:
            # Universo COMPLETO della sezione Occasioni (standard + EU/ETF + extra/watchlist
            # dell'utente, dalla config salvata dall'app): osserva TUTTE le occasioni della sezione.
            universe = fu.opportunity_universe(kind)
            df = fu.scan_opportunities(universe, kind)
            scansioni[kind] = df
            # la stessa scansione la mostra l'app sul PC, invece di rifarla ad ogni apertura
            try:
                if not fu.salva_scansione(kind, df):
                    log(f"{kind}: scansione per l'app NON salvata sul ramo dati")
            except Exception as e:
                log(f"{kind}: errore salvataggio scansione per l'app: {e!r}")
            n = 0 if df is None or df.empty else len(df)
            total += n
            fu.record_observations(df, kind)
            # Sticky: per i titoli già in osservazione (finestra aperta) non più tra le occasioni di
            # oggi, registra comunque il prezzo → i giorni avanzano e la promozione resta possibile.
            try:
                fu.record_sticky_observations(kind, df)
            except Exception as e:
                log(f"{kind}: errore record_sticky: {e!r}")
            # Calibrazione: registra la P(salita) di ogni occasione (1/giorno) per il backtest
            if df is not None and not df.empty:
                horizon = 21 if kind == "short" else 252
                for tk_f, rr in df.iterrows():
                    try:
                        fu.log_forecast(tk_f, horizon, rr.get("Prob. salita"), rr.get("Prezzo"))
                    except Exception:
                        pass
            log(f"{kind}: {n} occasioni scansionate e registrate.")
        except Exception as e:
            log(f"{kind}: errore durante la scansione: {e!r}")

    # FASE 0 — PRE-SEGNALE, prima della promozione. L'ORDINE È IL PUNTO.
    # Prima questa registrazione stava dopo la promozione, e produceva una perdita definitiva: una
    # candidata che diventa "solida" nello stesso giro in cui viene promossa non veniva registrata
    # né allora né mai, perché subito dopo la promozione il titolo è nel monitoraggio e
    # solid_presignals scarta i ticker già seguiti. Non è un caso di scuola: per entrare fra i
    # pre-segnali serve convenienza ≥65, per promuovere basta ≥55, quindi il primo superamento di 65
    # può cadere proprio il giorno della promozione. Sono 9 occasioni già perse così (RPT, AAON, PSN,
    # VISN, TMUS, DIS, PUMP, AA, SOXL): il loro momento «All'ingresso in In anticipo» non esiste in
    # nessun registro e non è ricostruibile. Registrando PRIMA, la riga viene scritta mentre il
    # ticker non è ancora seguito, e _pre_row_for la trova già alla nascita della riga di scenario
    # (il filtro è "data ≤ oggi", quindi lo stesso giorno vale).
    try:
        nuovi_pre = fu.record_presignals()
        log(f"Pre-segnale: {len(nuovi_pre)} nuovi registrati"
            + (f" ({', '.join(nuovi_pre)})" if nuovi_pre else ""))
    except Exception as e:
        log(f"Errore registrazione pre-segnale: {e!r}")

    # FASE 1 — promozione: occasioni con osservazione positiva (breve 3g / lungo 7g) → notifica inserimento
    try:
        promoted = fu.auto_promote_opportunities()
        if promoted:
            log(f"PROMOSSE al Monitoraggio (osservazione positiva): {', '.join(promoted)}")
            notify_promotions(promoted)
        else:
            log("Nessuna nuova promozione in questo giro.")
    except Exception as e:
        log(f"Errore durante la promozione automatica: {e!r}")

    # PREZZI FRESCHI PRIMA DI DECIDERE. Questo passaggio stava DOPO le decisioni di uscita, quindi
    # ogni rimozione veniva decisa sul prezzo del giro precedente (mezz'ora prima) e il ritardo si
    # sommava ai giorni di conferma: è la ragione per cui un titolo è uscito il 10,6% sotto il
    # proprio stop invece che sul livello. Ora si aggiorna prima e si decide dopo.
    try:
        tracked = fu.auto_snapshot_tracked()
        log(f"Monitoraggio: snapshot aggiornati ({len(tracked)} titoli seguiti).")
    except Exception as e:
        log(f"Errore snapshot monitoraggio: {e!r}")

    # POI: congela/verifica i PREZZI D'INGRESSO delle occasioni seguite. Deve stare prima della FASE 2
    # perché avvisi, rimozioni e notifiche misurano il rendimento dall'ingresso: se quel prezzo viene
    # dedotto dagli scatti (che si conservano poche settimane) il sistema "vede" perdite che non
    # esistono e finisce per rimuovere posizioni sane.
    try:
        anc = fu.ancora_ingressi()
        if anc.get("ancorati") or anc.get("riancorati") or anc.get("ignoti"):
            log(f"Prezzi d'ingresso: {anc['ancorati']} congelati, {anc['riancorati']} riallineati "
                f"(frazionamenti), {anc['ignoti']} non ricavabili, {anc['saltati']} già a posto.")
        else:
            log(f"Prezzi d'ingresso: già tutti a posto ({anc.get('saltati', 0)} verificati).")
    except Exception as e:
        log(f"Errore ancoraggio prezzi d'ingresso: {e!r}")

    # FASE 2 — monitoraggio: rimozione autonoma PRUDENTE (solo se il deterioramento persiste alcuni
    # giorni di Borsa, non al primo calo) + crollo/delisting (>90%) subito. Prima notifica per le confermate.
    try:
        to_notify, removed = fu.manage_monitoring()
        if removed:
            log(f"Rimosse per crollo/delisting (>90%): {', '.join(removed)}")  # rimozione silenziosa (nessuna notifica)
        if to_notify:
            log(f"Notifica opportunità confermate: {', '.join(x['ticker'] for x in to_notify)}")
            notify_monitoring(to_notify)
        else:
            log("Nessuna nuova notifica di opportunità.")
    except Exception as e:
        log(f"Errore gestione monitoraggio: {e!r}")

    # FASE 2b — avvisi di USCITA: tesi esaurita (ipercomprato / bersaglio / fondamentali peggiorati)
    try:
        exits = fu.monitoring_exit_alerts()
        if exits:
            log(f"Avvisi di uscita: {', '.join(x['ticker'] for x in exits)}")
            notify_exit(exits)
        else:
            log("Nessun nuovo avviso di uscita.")
    except Exception as e:
        log(f"Errore avvisi di uscita: {e!r}")

    # FASE 2d — PRESA DI PROFITTO: le occasioni che hanno già dato quello che dovevano dare
    # (bersaglio raggiunto, o guadagno che si sta sgonfiando dal massimo). È l'unica porta d'uscita
    # sul lato GUADAGNO: prima esistevano solo quattro modi di dire "sta perdendo".
    try:
        incassi = fu.aggiorna_presa_profitto()
        if incassi:
            log(f"Da valutare per l'incasso: {', '.join(x['ticker'] for x in incassi)}")
            notify_profit(incassi)
        else:
            log("Nessuna occasione da incassare in questo giro.")
    except Exception as e:
        log(f"Errore presa di profitto: {e!r}")

    # FASE 2c — Soglie PERSONALI: avvisa quando il prezzo copre commissioni + netto desiderato.
    # DOPO gli snapshot, così valuta il prezzo di OGGI e non quello del giro precedente.
    try:
        hits = fu.my_target_alerts()
        if hits:
            log(f"Soglie personali raggiunte: {', '.join(h['ticker'] for h in hits)}")
            notify_my_target(hits)
        else:
            log("Nessuna soglia personale raggiunta.")
    except Exception as e:
        log(f"Errore soglie personali: {e!r}")

    # Aggiorna la "scheda voti": rendimento reale delle promozioni (ora / 7g / 30g)
    try:
        recs = fu.update_track_record()
        log(f"Scheda voti aggiornata: {len(recs)} promozioni registrate.")
    except Exception as e:
        log(f"Errore aggiornamento scheda voti: {e!r}")

    # Calibrazione: risolve le previsioni mature (prezzo a scadenza vs prezzo iniziale)
    try:
        nres = fu.resolve_forecasts()
        log(f"Calibrazione: {nres} previsioni risolte.")
    except Exception as e:
        log(f"Errore calibrazione previsioni: {e!r}")

    # Scenari acquisto/vendita: risolve le combinazioni mature (7g / 30g / bersaglio)
    try:
        nsc = fu.resolve_scenarios()
        log(f"Scenari acquisto/vendita: {nsc} celle risolte.")
    except Exception as e:
        log(f"Errore scenari acquisto/vendita: {e!r}")

    # SCARICO INTERMEDIO della coda: quello che e gia stato raccolto va su disco adesso, senza
    # aspettare la fine del giro. Se il giro muore piu avanti, questo e gia salvo.
    try:
        _int = fu.scarica_profili()
        if _int["scritte"] or _int["notizie_scritte"]:
            log(f"Archivio (scarico intermedio): {_int['scritte']} profili "
                f"+ {_int['notizie_scritte']} titoli con notizie")
    except Exception as e:
        log(f"Errore scarico intermedio dell'archivio: {e!r}")

    # DIARIO DEGLI EVENTI: mette a verbale gli eventi che scattano col tempo e che nessuno «vive»
    # (fine dell'osservazione, salita del 2%, fine della verifica), coi valori di QUEL momento.
    # Gira dopo la promozione e dopo gli scatti, così i valori sono quelli aggiornati del giro.
    try:
        nev = fu.aggiorna_eventi()
        # …e i rendimenti dei momenti d'acquisto già maturi (7 / 30 / 365 giorni dall'acquisto):
        # è quello che riempie i cinque scenari.
        nres = fu.risolvi_diario()
        r = fu.diario_riepilogo()
        log(f"Diario degli eventi: {nev} nuovi · {nres} rendimenti calcolati · in tutto "
            f"{r['righe']} righe su {r['episodi']} episodi"
            + (f" (dal {r['dal']})" if r.get("dal") else ""))
    except Exception as e:
        log(f"Errore diario degli eventi: {e!r}")

    # Passaggi: la fotografia dei valori veri a ogni cambio di sezione (osservazione → in anticipo →
    # monitoraggio → dopo la verifica). Le righe nuove nascono già complete; questa passata riempie
    # le vecchie con quello che è ricostruibile dai registri, e aggiunge la conferma man mano che i
    # periodi di verifica si chiudono.
    try:
        npass = fu.completa_passaggi()
        log(f"Passaggi delle occasioni: {npass} righe completate.")
    except Exception as e:
        log(f"Errore passaggi delle occasioni: {e!r}")

    # ARCHIVIO DELL'APPRENDIMENTO: qui si scrive su disco tutto quello che il giro ha messo in coda
    # — il profilo completo di ogni occasione comprata, il profilo di ogni occasione BOCCIATA col
    # motivo del rifiuto, e le notizie. Sta dopo il diario di proposito: i momenti d'acquisto
    # scattano lì, e i loro profili devono essere già in coda quando si scarica.
    # Un file per giorno, e i giorni passati non si riaprono mai: è quello che rende impossibile
    # perdere lo storico riscrivendolo, che è il modo in cui questo progetto lo ha già perso una
    # volta (16/08/2026, due registri azzerati da una lettura fallita).
    # RICONCILIAZIONE: i momenti d'acquisto che sono nel diario ma non hanno un profilo. Succede se
    # un giro precedente e morto fra la scrittura dell'evento e lo scarico della coda: l'evento
    # resta, il profilo no, e al giro dopo registra_evento non riprova perche l'evento c'e gia.
    # Senza questa passata quel momento d'acquisto resterebbe senza caratteristiche per sempre.
    try:
        ric = fu.riconcilia_profili()
        if ric["recuperati"]:
            log(f"Profili recuperati da giri interrotti: {ric['recuperati']} "
                + ", ".join(ric["quali"][:8]))
        if ric["non_riusciti"]:
            log(f"⚠️ {ric['non_riusciti']} momenti d'acquisto senza profilo e non piu "
                "ricostruibili: messi a verbale come buco dichiarato.")
    except Exception as e:
        log(f"Errore riconciliazione dei profili: {e!r}")

    try:
        arc = fu.scarica_profili()
        cop = fu.copertura_archivio()
        fu.salva_copertura(cop)          # «Cosa c'è dentro» dell'app sul PC la legge da qui
        _gg = cop["giorni_coperti"]
        log(f"Archivio dell'apprendimento: {arc['scritte']} profili "
            f"+ {arc['notizie_scritte']} titoli con notizie · in tutto {cop['righe_totali']} righe "
            f"su {_gg} " + ("giornata" if _gg == 1 else "giornate")
            + f" (negli ultimi due mesi: {cop['occasioni_comprate']} comprate, "
              f"{cop['bocciate']} bocciate)")
        if arc.get("in_coda"):
            log(f"⚠️ Archivio: {arc['in_coda']} righe NON salvate e rimaste in coda — "
                f"{arc.get('motivo')}")
    except Exception as e:
        log(f"Errore archivio dell'apprendimento: {e!r}")

    # RIPARAZIONE DELLE SOGLIE CONTAMINATE: le righe che avevano costruito i bersagli con barre
    # successive all'acquisto (57 su 82 al 21/08) vengono ricalcolate alla data giusta. Le vecchie
    # restano scritte accanto, cosi la correzione e verificabile e niente si perde.
    try:
        rs = fu.ripara_soglie_contaminate()
        if rs["corrette"]:
            log(f"Soglie ricalcolate alla data dell'acquisto: {rs['corrette']} righe"
                + (f" · {rs['in_attesa']} al prossimo giro" if rs.get("in_attesa") else ""))
        if rs.get("motivo"):
            log(f"⚠️ Soglie: {rs['motivo']}")
    except Exception as e:
        log(f"Errore riparazione delle soglie: {e!r}")

    # RIALLINEAMENTO DEI PREZZI: dove l'archivio aveva il prezzo del giorno del profilo invece di
    # quello dell'acquisto, vince il diario. Due verita per lo stesso acquisto non possono coesistere.
    try:
        rp = fu.ripara_prezzi_profili()
        if rp["riallineati"]:
            log(f"Prezzi d'acquisto riallineati al diario: {rp['riallineati']} profili su "
                f"{len(rp['file'])} giornate")
    except Exception as e:
        log(f"Errore riallineamento dei prezzi: {e!r}")

    # Riparazione del contesto settoriale: riattacca i numeri del settore alle righe che ne sono
    # rimaste prive perché il nome del settore non era ancora riconosciuto quando furono scritte.
    # Non inventa nulla: ricollega due dati già a verbale nello stesso giorno.
    try:
        rip = fu.ripara_settori()
        if rip["riparate"]:
            log(f"Contesto dei settori: {rip['riparate']} campi riattaccati su "
                f"{len(rip['file'])} giornate")
    except Exception as e:
        log(f"Errore riparazione dei settori: {e!r}")

    # Esiti dell'archivio: com'è andata, per le occasioni la cui scadenza è arrivata. Righe NUOVE
    # nel giorno in cui maturano, così nessun file passato viene riaperto in scrittura.
    try:
        es = fu.risolvi_esiti()
        log(f"Esiti dell'archivio: {es['nuovi']} nuovi su {es['titoli']} titoli"
            + (f" · {es['in_attesa']} non calcolabili per ora" if es.get("in_attesa") else ""))
        if es.get("motivo"):
            log(f"⚠️ Esiti dell'archivio: {es['motivo']}")
    except Exception as e:
        log(f"Errore esiti dell'archivio: {e!r}")

    # ESITI DELLA STRATEGIA VERA: compro nel momento X, vendo quando il sistema toglie l'occasione.
    # Era l'unica domanda senza risposta: 34 uscite avvenute e nessuna registrata.
    try:
        es_ = fu.esiti_di_sistema()
        if es_["nuovi"]:
            log(f"Esiti della strategia del sistema: {es_['nuovi']} nuovi "
                f"(su {es_['uscite_viste']} uscite a verbale)")
    except Exception as e:
        log(f"Errore esiti di sistema: {e!r}")

    # RIPASSO DEGLI ESITI: rifa' quelli scartati per una finestra creduta incompleta (erano meta'
    # del totale: 1.797 su 3.642) e annulla le rese impossibili da raggruppamento azionario.
    try:
        re_ = fu.ripara_esiti()
        if re_["rifatti"]:
            log(f"Esiti rifatti: {re_['rifatti']} su {re_['file']} giornate"
                + (f" · {re_['marcati_sospetti']} marcati come dati sospetti"
                   if re_.get("marcati_sospetti") else ""))
    except Exception as e:
        log(f"Errore ripasso degli esiti: {e!r}")

    # METODI DI SELEZIONE IN OMBRA: che cosa avrebbe scelto oggi ciascun metodo, messo a verbale
    # accanto al sistema vero senza comprare niente. Le regole sono ferme (METODI_OMBRA nel motore):
    # un metodo nuovo, al primo giro, ripassa tutta la storia e quei giorni restano marcati «prima».
    try:
        om = fu.registra_metodi()
        if om["scritte"]:
            log(f"Metodi di selezione: {om['scritte']} scelte messe a verbale su {om['giorni']} giornate")
        if om.get("avviati"):
            log("Metodi avviati, storia ripassata: " + ", ".join(om["avviati"]))
        if om.get("motivo"):
            log(f"⚠️ Metodi di selezione: {om['motivo']}")
    except Exception as e:
        log(f"Errore metodi di selezione: {e!r}")

    # Statistiche misurate: due volte al giorno, non a ogni giro (le mediane non cambiano perché
    # sono arrivati due esiti, e ricalcolarle vorrebbe dire rileggere tutto l'archivio 48 volte).
    try:
        fu.salva_sintesi()
    except Exception as e:
        log(f"Errore statistiche dell'archivio: {e!r}")

    # CONTI DEI METODI PER L'APP: un file per tipo e per mese. A ogni giro si rifanno gli ultimi due
    # mesi; due volte al giorno tutti quelli i cui esiti a un anno possono ancora maturare.
    try:
        cm = fu.aggiorna_conti_metodi()
        if cm["scritti"]:
            log(f"Conti dei metodi: {cm['scritti']} file aggiornati su {cm['mesi']} mesi"
                + (" (ricalcolo completo)" if cm.get("completo") else ""))
        if cm.get("motivo"):
            log(f"⚠️ Conti dei metodi: {cm['motivo']}")
    except Exception as e:
        log(f"Errore conti dei metodi: {e!r}")

    # SCATTI DEL MONITORAGGIO: i vecchi vanno in file giornalieri e il file vivo torna piccolo.
    # Non è un riordino: a 1,89 MB il file dei titoli seguiti aveva le protezioni SPENTE, perché
    # sopra 1 MB l'API di GitHub non restituisce più il contenuto e la guardia anti-cancellazione
    # non ha più niente da confrontare. Dentro c'erano i prezzi d'ingresso di 78 titoli. Da adesso
    # gli scatti si tengono per sempre in archivio, mentre prima venivano buttati dopo 22 giorni.
    try:
        sc = fu.archivia_scatti()
        if sc["spostati"]:
            log(f"Scatti del monitoraggio: {sc['spostati']} spostati in archivio su "
                f"{sc['giorni']} giornate · file vivo da {sc['peso_prima'] // 1024} KB a "
                f"{sc['peso_dopo'] // 1024} KB")
        if sc.get("motivo"):
            log(f"⚠️ Scatti del monitoraggio: {sc['motivo']}")
    except Exception as e:
        log(f"Errore archivio degli scatti: {e!r}")

    # La tabella dei settori imparati: si scrive solo se ha imparato qualcosa di nuovo.
    try:
        fu.salva_settori_titoli()
    except Exception as e:
        log(f"Errore tabella dei settori: {e!r}")

    # PUNTI DI OSSERVAZIONE: i vecchi in file giornalieri, il file vivo torna piccolo. Stessa cura
    # degli scatti, e per lo stesso motivo: a 763 KB con +17 KB al giorno quel file arrivava al muro
    # di 1 MB in due settimane, e li dentro c'e' la fotografia congelata del primo giorno di ogni
    # occasione — il dato da cui nascono tutti gli scenari.
    try:
        ao = fu.archivia_osservazioni()
        if ao["spostati"]:
            log(f"Punti di osservazione: {ao['spostati']} spostati in archivio su "
                f"{ao['giorni']} giornate · file vivo da {ao['peso_prima'] // 1024} KB a "
                f"{ao['peso_dopo'] // 1024} KB")
        if ao.get("motivo"):
            log(f"⚠️ Punti di osservazione: {ao['motivo']}")
    except Exception as e:
        log(f"Errore archivio delle osservazioni: {e!r}")

    # CONTEGGI DEI REGISTRI: quante righe dovrebbe avere ciascuno. È il numero che permette di
    # distinguere «il file non esiste» da «non riesco a leggerlo» — due cose che arrivano identiche
    # e che il 16/08/2026 sono costate due registri. Si salva una volta per giro, alla fine, quando
    # tutte le scritture del giro sono passate.
    try:
        if fu.salva_conteggi():
            _c = fu._conteggi_registri()
            log(f"Conteggi dei registri aggiornati: {len([k for k in _c if '/' not in k])} "
                f"registri sorvegliati.")
        else:
            log("⚠️ Conteggi dei registri NON salvati: la protezione contro le letture fallite "
                "resta ai valori del giro precedente.")
    except Exception as e:
        log(f"Errore conteggi dei registri: {e!r}")

    # SALVATAGGI FALLITI: se il salvataggio sul branch non è riuscito, sui server del lavoro
    # automatico il file locale muore col giro e il dato svanisce. Prima falliva in silenzio; ora
    # lascia un segno qui, dove si legge.
    try:
        falliti = sorted(getattr(fu, "_SALVATAGGI_FALLITI", set()))
        if falliti:
            log("⚠️ SALVATAGGIO NON RIUSCITO per: " + ", ".join(falliti)
                + " — i dati di questo giro potrebbero non essere stati conservati. "
                  "Controllare il token del repository dei dati.")
            # …e soprattutto lascialo scritto dove l'utente lo vede: questo registro sta sui server
            # e nessuno lo legge. Da qui l'app mostra l'avviso in cima a ogni pagina.
            log("   L'avviso è stato scritto anche in " + fu.AVVISI_NAME
                + ", quindi comparirà in cima all'app.")
        # GLI ERRORI INGHIOTTITI dagli except muti: un difetto che svuotava il giudizio su 42 righe
        # su 42 e' rimasto invisibile per giorni perche nessuno li stampava.
        _ing = getattr(fu, "_ERRORI_INGHIOTTITI", [])
        if _ing:
            log("Errori non fatali di questo giro (%d): %s" % (len(_ing), " | ".join(_ing[-5:])))
        aperti = fu.avvisi_salvataggio()
        if aperti:
            log(f"Avvisi di salvataggio ancora aperti: {len(aperti)} "
                + ", ".join(str(a.get("file")) for a in aperti[:5]))
    except Exception:
        pass

    # Pre-segnale, seconda metà: verifica gli esiti maturi (la registrazione è nella FASE 0, prima
    # della promozione: vedi il commento lì, l'ordine non è indifferente).
    try:
        npre = fu.resolve_presignals()
        log(f"Pre-segnale: {npre} esiti verificati.")
    except Exception as e:
        log(f"Errore esiti pre-segnale: {e!r}")

    # Loop di feedback: risolve la resa forward del log convenienza e ri-stima i pesi (se ci sono dati)
    try:
        nrc = fu.resolve_convenience_log()
        learned = fu.update_conv_weights()
        log(f"Pesi convenienza: {nrc} rese risolte · appresi per: "
            + (", ".join(sorted(learned.keys())) if learned else "nessuno (dati ancora insufficienti)"))
    except Exception as e:
        log(f"Errore loop di feedback pesi: {e!r}")

    # Diagnostica: quante occasioni sono 'in osservazione' con convenienza in salita
    try:
        status = [s for s in fu.observation_status() if s.get("run", 0) >= 2]
        if status:
            log("In osservazione (giorni di convenienza in salita): "
                + ", ".join(f"{s['ticker']}={s.get('run', 0)}g(dconv{s.get('dconv', 0):+.0f})" for s in status[:15]))
    except Exception as e:
        log(f"Errore diagnostica osservazione: {e!r}")

    # Consulente di vendita: avvisa quando conviene incassare un titolo del portafoglio
    try:
        fired = fu.evaluate_portfolio_sales()
        if fired:
            log(f"Avvisi di vendita: {', '.join(f['position'].get('ticker', '?') for f in fired)}")
            notify_sales(fired)
        else:
            log("Nessun nuovo avviso di vendita.")
    except Exception as e:
        log(f"Errore consulente di vendita: {e!r}")

    # NIENTE ri-salvataggi "di sicurezza" alla fine del giro.
    # Servivano al vecchio sistema di pubblicazione con `git push` (che richiedeva i file presenti
    # in locale). Da quando la persistenza avviene via API GitHub dentro write_data_json, ogni
    # funzione salva già da sé quando i dati cambiano davvero: quelle righe erano inutili e
    # PERICOLOSE. Il 16/08/2026 hanno azzerato scenario_log (26 KB → 2 byte) ed exit_history
    # (4,7 KB → 2 byte): erano nella forma `write(load())` e, quando la lettura dal branch
    # falliva, `load()` restituiva [] (valore di ripiego) e la scrittura lo salvava sopra lo
    # storico. Si sono svuotati esattamente i due registri che quel giro non aveva scritto in
    # locale (presignal_log, scritto durante il giro, si è salvato). Ora write_data_json ha
    # comunque una protezione anti-cancellazione come seconda rete di sicurezza.

    # Il riepilogo per l'app del telefono («In osservazione» e «Monitoraggio» già calcolati), alla
    # fine del giro così riporta lo stato dopo promozioni, scatti e avvisi.
    try:
        log(f"Riepilogo per il telefono: {telefono.scrivi_riepilogo_base()}")
    except Exception as e:
        log(f"Errore riepilogo per il telefono: {e!r}")
    try:
        log(f"Altri riepiloghi per il telefono: {telefono.scrivi_riepiloghi_completi(scansioni)}")
    except Exception as e:
        log(f"Errore riepiloghi per il telefono: {e!r}")

    log(f"Fatto. Totale occasioni viste: {total}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
