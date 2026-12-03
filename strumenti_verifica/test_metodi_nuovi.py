"""Prove su dati costruiti a mano dei metodi del 03/12/2026: i tre nuovi (Lezioni breve e lungo,
Convenienza appresa) e i sette ritirati, che non devono scegliere più. Tutto in una cartella
temporanea, senza deposito remoto. Uso: PYTHONIOENCODING=utf-8 python strumenti_verifica/test_metodi_nuovi.py"""
import datetime, logging, os, shutil, sys, tempfile, warnings
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
os.chdir(r"C:\Users\kevin.munaretti\Documents\programma\finanza\analisi_finanziaria")
sys.path.insert(0, os.getcwd())
import finance_utils as fu

TMP = tempfile.mkdtemp(prefix="prova_metodi_nuovi_")
fu.APPDIR = TMP
fu._data_repo = lambda: None
oggi = datetime.date.today()
d = lambda n: (oggi - datetime.timedelta(days=n)).isoformat()


def prof(g, tk, kind="short", conv=60.0, **t):
    base = dict(price=30.0, avg_dollar_vol=150e6, atr_pct=3.0, ulcer=10.0, hist_z=0.3, perf_1y=5.0,
                perf_1m=0.0, dd_high=-20.0, rsi=50.0, above_sma200=True, rebound_pot=1.0)
    base.update(t)
    return {"id": f"{g}:{kind}:{tk}:punteggio_basso", "giorno": g, "ora": g + " 08:00", "ticker": tk,
            "nome": tk, "kind": kind, "momento": None, "scartata": True, "motivo": "punteggio_basso",
            "prezzo": base["price"], "convenienza": conv, "trappola": None, "titolo": base}


try:
    M = {m["chiave"]: m for m in fu.METODI_OMBRA}
    R = {m["chiave"] for m in fu.METODI_RITIRATI}
    assert list(M) == ["sistema_vero", "ombra_trend", "vicino_massimi", "bassa_volatilita", "qualita_forza",
                       "lezioni_breve", "lezioni_lungo", "convenienza_appresa"], list(M)
    assert R == {"sistema_di_prima", "sistema_corretto", "ombra_regole_nuove", "forza_relativa",
                 "trend_template", "qualita", "rimbalzo_grandi"}
    assert not (set(M) & R)
    assert all(m["ritirato_il"] == "2026-12-03" and m["motivo_ritiro"] for m in fu.METODI_RITIRATI)
    assert fu.metodo_info("qualita")["nome"] == "Qualità dei conti", "i ritirati restano leggibili"
    assert [m["chiave"] for m in fu.metodi_info()] == list(M), "le tabelle mostrano solo gli attivi"
    print("   ok: 8 metodi attivi, 7 ritirati con data e motivo, i ritirati restano leggibili")

    lb, ll, ca = M["lezioni_breve"], M["lezioni_lungo"], M["convenienza_appresa"]
    p = prof(d(3), "AA")
    assert fu.passa_ombra(p, lb) and not fu.passa_ombra(dict(p, kind="long"), lb), "solo breve"
    for campo, v in (("price", 15.0), ("avg_dollar_vol", 50e6), ("atr_pct", 5.5), ("ulcer", 25.0)):
        assert not fu.passa_ombra(prof(d(3), "AB", **{campo: v}), lb), campo
    assert not fu.passa_ombra(prof(d(3), "AC", ulcer=None), lb), "senza il dato non sceglie"
    q = prof(d(3), "LL", kind="long", hist_z=0.5, avg_dollar_vol=6e6, price=12.0)
    assert fu.passa_ombra(q, ll) and not fu.passa_ombra(dict(q, kind="short"), ll), "solo lungo"
    assert not fu.passa_ombra(prof(d(3), "LM", kind="long", hist_z=0.9), ll)
    assert not fu.passa_ombra(prof(d(3), "LN", kind="long", hist_z=0.3, price=8.0), ll), "liquidità"
    tecnico = dict(prof(d(3), "TT"), motivo="prezzo_basso")
    assert not any(fu.passa_ombra(tecnico, m) for m in (lb, ll, ca)), "gli scarti tecnici non si ripescano"
    print("   ok: regole di Lezioni breve e lungo, solo il proprio tipo, niente scarti tecnici")

    # convenienza appresa: il 30% più conveniente del giorno, solo a giornata chiusa
    P = [prof(d(2), "C%02d" % i, conv=float(40 + i)) for i in range(20)]
    aperta = fu._metodi_scegli(P, d(2), {}, [ca], giornata_chiusa=False)
    assert aperta == [], "a giornata aperta la classifica non si fa"
    chiusa = fu._metodi_scegli(P, d(2), {}, [ca], giornata_chiusa=True)
    scelti = sorted(r["ticker"] for r in chiusa)
    assert scelti == ["C%02d" % i for i in range(14, 20)], scelti
    assert fu._metodi_scegli(P[:8], d(2), {}, [ca], giornata_chiusa=True) == [], "sotto 10 titoli niente"
    print("   ok: Convenienza appresa sceglie il 30% più conveniente a giornata chiusa:", scelti)

    # registra_metodi: i vecchi avviati, i ritirati non scelgono più, i nuovi ripassano la storia
    tutti = [prof(d(9), "C%02d" % i, conv=float(40 + i)) for i in range(20)] + \
            [prof(d(9), "LL", kind="long", hist_z=0.4)] + \
            [prof(d(2), "D%02d" % i, conv=float(40 + i), price=8.0 + i) for i in range(12)]
    for g in (d(9), d(2)):
        fu._arc_aggiungi(fu.ARC_PROFILI, [p for p in tutti if p["giorno"] == g], chiave=lambda r: r["id"], giorno=g)
    vecchi = [k for k in M if k not in ("lezioni_breve", "lezioni_lungo", "convenienza_appresa")] + sorted(R)
    fu._arc_aggiungi(fu.ARC_METODI_AVVII, [{"id": k, "metodo": k, "giorno": d(20)} for k in vecchi],
                     chiave=lambda r: r["id"], giorno=d(20))
    r1 = fu.registra_metodi()
    print("   giro:", {k: r1[k] for k in ("scritte", "avviati", "salvate")})
    assert r1["salvate"] and sorted(r1["avviati"]) == ["convenienza_appresa", "lezioni_breve", "lezioni_lungo"]
    sc = fu._arc_leggi_giorni(fu.ARC_OMBRA)
    assert not [x for x in sc if x["metodo"] in R], "i ritirati non scelgono più"
    per = {}
    for x in sc:
        per.setdefault(x["metodo"], []).append((x["giorno"], x["ticker"], x["retroattiva"]))
    assert all(r for k in ("lezioni_breve", "convenienza_appresa") for (_g, _t, r) in per.get(k, [])), "giorni passati marcati «prima»"
    assert ("lezioni_lungo" in per) and all(t == "LL" for _g, t, _r in per["lezioni_lungo"])
    assert len(per.get("convenienza_appresa", [])) >= 6
    r2 = fu.registra_metodi()
    assert r2["scritte"] == 0 and r2["avviati"] == [], r2
    print("   ok: i tre nuovi si avviano da soli ripassando la storia, i ritirati non scrivono niente, "
          "il secondo giro non scrive niente")

    rp = fu.riepilogo_metodi({"kind": "short", "metodi": {}, "universo": {}}, 30, 1, "prova")
    assert [r["chiave"] for r in rp] == list(M)
    print("   ok: il riepilogo dei metodi ha le 8 righe degli attivi")
    print("\nTUTTO OK")
finally:
    shutil.rmtree(TMP, ignore_errors=True)
