"""
Analisi Finanziaria — app Streamlit
Analisi fondamentale, tecnica e confronto/screener di azioni, ETF e indici.

Avvio:  streamlit run app.py --server.port 8507

NOTA: strumento di analisi e supporto decisionale, NON consulenza finanziaria.
I dati (yfinance) sono gratuiti e possono avere ritardo (~15 min) o essere incompleti.
"""

import os
import hmac
import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from streamlit_autorefresh import st_autorefresh

import finance_utils as fu

st.set_page_config(page_title="Analisi Finanziaria", page_icon="📈", layout="wide",
                   initial_sidebar_state="expanded")

# --- Stile: aspetto sobrio e professionale (tipografia Inter, palette scura raffinata) ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp, button, input, textarea, select {
    font-family: 'Inter', -apple-system, "Segoe UI", system-ui, sans-serif;
}
.stApp { background: #13151a; color: #e8eaed; }

/* Nasconde solo gli elementi superflui SENZA toccare la barra in alto di Streamlit,
   così resta SEMPRE il pulsante nativo per aprire/chiudere il menu laterale (anche da telefono). */
[data-testid="stDecoration"] { display: none; }
footer { visibility: hidden; }
.block-container { padding-top: 2.2rem; max-width: 1250px; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #101216;
    border-right: 1px solid rgba(255,255,255,0.06);
}
section[data-testid="stSidebar"] .stRadio [role="radiogroup"] { gap: 2px; }

/* Tipografia titoli: sobria, non gridata */
h1 { font-weight: 700; font-size: 1.85rem; letter-spacing: -0.022em; }
h2 { font-weight: 600; letter-spacing: -0.012em; margin-top: 0.4rem; }
h3 { font-weight: 600; letter-spacing: -0.01em; color: #f2f4f7; }
h4, h5, h6 { font-weight: 600; color: #cdd3db; }

/* Metriche come schede eleganti */
[data-testid="stMetric"] {
    background: linear-gradient(180deg, #1b1e25, #16181d);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 14px;
    padding: 14px 18px;
}
[data-testid="stMetricLabel"] { opacity: 0.72; font-weight: 500; }
[data-testid="stMetricValue"] { font-weight: 700; letter-spacing: -0.01em; }

/* Contenitori, expander, tabelle */
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; }
[data-testid="stExpander"] {
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,0.07);
    background: #15171c;
}
[data-testid="stExpander"] summary { font-weight: 500; }
[data-testid="stExpander"] summary:hover { color: #6ea8fe; }
[data-testid="stDataFrame"] {
    border-radius: 12px; overflow: hidden;
    border: 1px solid rgba(255,255,255,0.06);
}

/* Bottoni raffinati */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: 9px;
    border: 1px solid rgba(255,255,255,0.12);
    background: #1b1e24;
    font-weight: 500;
    transition: all .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #6ea8fe; color: #cfe0ff; background: #1f2530;
}
.stButton > button[kind="primary"], .stFormSubmitButton > button {
    background: #2f6fed; border-color: #2f6fed; color: #fff;
}
.stButton > button[kind="primary"]:hover { background: #2a63d4; border-color: #2a63d4; color: #fff; }

/* Tab e link */
.stTabs [data-baseweb="tab-list"] { gap: 2px; border-bottom: 1px solid rgba(255,255,255,0.07); }
.stTabs [data-baseweb="tab"] { font-weight: 500; }
a, a:visited { color: #6ea8fe; text-decoration: none; }
a:hover { text-decoration: underline; }

/* Didascalie un filo più tenui */
[data-testid="stCaptionContainer"] { opacity: 0.82; }

/* Intestazione di pagina (banner) */
.page-header {
    padding: 20px 24px; margin: 0 0 20px 0; border-radius: 16px;
    background: linear-gradient(135deg, #1d2330 0%, #15181e 70%);
    border: 1px solid rgba(255,255,255,0.07);
    box-shadow: 0 6px 22px rgba(0,0,0,0.25);
}
.page-header .ph-title { font-size: 1.7rem; font-weight: 700; letter-spacing: -0.02em; color: #f3f5f8; }
.page-header .ph-sub { margin-top: 6px; color: #9aa4b2; font-size: 0.95rem; line-height: 1.4; }
.page-header .ph-accent { display:inline-block; width:34px; height:3px; border-radius:3px;
    background: linear-gradient(90deg,#3b82f6,#22d3ee); margin-bottom:12px; }

/* Testata di marca nella sidebar */
.app-brand { padding: 6px 2px 14px; }
.app-brand .ab-name { font-size: 1.15rem; font-weight: 700; letter-spacing: -0.01em; color: #f3f5f8; }
.app-brand .ab-name span { color: #3b82f6; }
.app-brand .ab-tag { font-size: 0.78rem; color: #8b94a3; margin-top: 2px; }

/* Schermata iniziale (hero) */
.hero {
    padding: 30px 28px; border-radius: 18px; margin-bottom: 22px;
    background: radial-gradient(1200px 240px at 0% 0%, rgba(59,130,246,0.16), transparent 60%), #16191f;
    border: 1px solid rgba(255,255,255,0.07);
}
.hero h2 { margin: 0; font-size: 1.7rem; font-weight: 750; color: #f3f5f8; }
.hero p { margin: 10px 0 0; color: #aab3c0; max-width: 680px; line-height: 1.5; }

/* ---- Adattamento per telefono (schermi stretti) ---- */
@media (max-width: 640px) {
    .block-container { padding-top: 1.3rem; padding-left: 0.8rem; padding-right: 0.8rem; }
    /* Le colonne si impilano in verticale invece di restare strette affiancate */
    [data-testid="stHorizontalBlock"] { flex-direction: column !important; gap: 0.5rem !important; }
    [data-testid="stHorizontalBlock"] > div,
    [data-testid="stColumn"], [data-testid="column"] {
        width: 100% !important; flex: 1 1 100% !important; min-width: 0 !important;
    }
    /* Intestazioni e titoli più contenuti */
    .page-header { padding: 15px 16px; }
    .page-header .ph-title { font-size: 1.35rem; }
    .hero { padding: 22px 18px; }
    .hero h2 { font-size: 1.4rem; }
    .hero p { font-size: 0.92rem; }
    h1 { font-size: 1.45rem; }
    h2 { font-size: 1.25rem; }
    [data-testid="stMetric"] { padding: 10px 13px; }
    [data-testid="stMetricValue"] { font-size: 1.4rem; }
}
</style>
""", unsafe_allow_html=True)


def page_header(title: str, subtitle: str = ""):
    """Intestazione di pagina con banner (sostituisce il semplice st.title)."""
    safe = str(title).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    sub = f"<div class='ph-sub'>{subtitle}</div>" if subtitle else ""
    st.markdown(
        f"<div class='page-header'><div class='ph-accent'></div>"
        f"<div class='ph-title'>{safe}</div>{sub}</div>",
        unsafe_allow_html=True,
    )


def show_chart(fig, use_container_width=True, config=None, key=None, **kw):
    """Grafico ottimizzato per il telefono: niente zoom fastidioso al tocco; toccando un punto
    della linea compare il valore con una linea-guida verticale. Dove il browser mobile lo
    consente, il valore segue anche il trascinamento del dito.
    Assegna una chiave univoca a ogni grafico per evitare collisioni di ID (es. stesso titolo
    nelle occasioni di breve e di lungo)."""
    try:
        fig.update_layout(autosize=True, dragmode=False, hovermode="x unified",
                          hoverdistance=120, spikedistance=1000)
        fig.update_xaxes(fixedrange=True, showspikes=True, spikemode="across",
                         spikethickness=1, spikedash="dot", spikecolor="rgba(255,255,255,0.5)")
        fig.update_yaxes(fixedrange=True)
        # Su telefono (schermo stretto) una legenda ORIZZONTALE va a capo su 2-3 righe e, coi
        # margini stretti, finisce sopra il grafico schiacciandolo. Le riservo spazio in alto e
        # aggancio la legenda appena sopra l'area, così non si sovrappone.
        leg = getattr(fig.layout, "legend", None)
        if getattr(leg, "orientation", None) == "h":
            cur_t = fig.layout.margin.t if (fig.layout.margin and fig.layout.margin.t is not None) else 0
            fig.update_layout(margin_t=max(cur_t, 64),
                              legend=dict(orientation="h", yanchor="bottom", y=1.02,
                                          xanchor="left", x=0))
    except Exception:
        pass
    cfg = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False}
    if config:
        cfg.update(config)
    if key is None:
        _n = st.session_state.get("_chart_seq", 0) + 1
        st.session_state["_chart_seq"] = _n
        key = f"_chart_{_n}"
    st.plotly_chart(fig, use_container_width=use_container_width, config=cfg, key=key, **kw)


def filtri_qualita(prefix: str, nota: str = ""):
    """Riquadro RIUSABILE dei filtri di qualità («mostrami solo…»), identico in tutte le sezioni.
    Ritorna (affidabilità minima — sempre 0, prob. salita minima %, rischio massimo %, conv. minima).

    L'AFFIDABILITÀ NON È PIÙ FILTRABILE (ago 2026). Non era un voto all'occasione ma al dato
    (volatilità del titolo + lunghezza dello storico), quindi come filtro d'acquisto scartava i
    titoli che si muovono invece di quelli che perdono; era già contenuta nella convenienza in
    forma continua, e messa alla prova sugli esiti veri non separava niente (differenza fra fascia
    Alta e Bassa +0,97 punti, che il caso produce 81 volte su 100 — vedi `indicatori_report`).
    Resta come COLONNA nelle tabelle, perché sapere quanto è solida una stima è utile; non come
    requisito. Il primo posto della tupla resta per non toccare i chiamanti e il motore, che la
    supporta ancora."""
    kg, kl, kc = f"{prefix}_pg", f"{prefix}_pl", f"{prefix}_cv"
    # valori di partenza messi PRIMA di creare i widget: così i pulsanti-scorciatoia possono
    # scriverli senza che Streamlit segnali il conflitto "default + valore da sessione".
    for _k, _v in ((kg, 0), (kl, 100), (kc, 0)):
        st.session_state.setdefault(_k, _v)

    def _best():
        # PRESET SCELTO CON L'UTENTE (ago 2026): probabilità di salita ≥60% per sua decisione
        # esplicita, gli altri due tarati sui dati veri perché quella soglia non resti sterile.
        #  · RISCHIO DI PERDITA ≤25% e non ≤10%: chi ha una probabilità di salita alta è per forza
        #    un titolo che si muove, e fra le occasioni in osservazione con salita ≥60% il rischio
        #    di perdita parte da 11 — quindi «salita ≥60 + perdita ≤10» dà ZERO occasioni sempre,
        #    per costruzione. Con ≤25 restano 12 su 17 e si esclude solo la coda peggiore.
        #  · CONVENIENZA ≥65 e non ≥70: 65 è appena sopra il valore tipico delle occasioni
        #    promosse (mediana 61-64), quindi seleziona la parte alta senza svuotare; e nel
        #    registro degli scenari tiene TUTTE le occasioni con salita ≥60 (la loro convenienza
        #    va da 69 a 77), mentre ≥70 ne butterebbe via alcune e lascerebbe 2 occasioni vive
        #    su 78 — un filtro che mostra due righe non è una selezione, è un sorteggio.
        # ONESTÀ SUL RISULTATO: sui pochi esiti maturi questo preset misura +0,64% di resa tipica
        # contro +2,28% senza filtri (3 casi contro 49). Tre casi non dimostrano niente, ma la
        # direzione è la stessa già vista: chiedere una salita alta finora non ha migliorato le rese.
        st.session_state[kg] = 60
        st.session_state[kl], st.session_state[kc] = 25, 65

    def _tutte():
        st.session_state[kg] = 0
        st.session_state[kl], st.session_state[kc] = 100, 0

    attivi = bool(st.session_state.get(kg, 0)
                  or st.session_state.get(kl, 100) != 100 or st.session_state.get(kc, 0))
    # SEMPRE VISIBILI, non dentro un pannello da aprire: sono la scelta che cambia tutti i numeri
    # della pagina, e nascosta dietro un clic si dimenticava di averla attiva.
    with st.container(border=True):
        st.markdown("**🎚️ Filtri di qualità**" + ("  ⚠️ ATTIVI" if attivi else ""))
        b1, b2, _sp = st.columns([1, 1, 2])
        b1.button("⭐ Solo le migliori", key=f"{prefix}_best", on_click=_best, use_container_width=True,
                  help="Probabilità di salita ≥60%, rischio di perdita ≤25%, convenienza ≥65. "
                       "Il rischio è a 25 e non a 10 perché un titolo con salita ≥60% è per forza "
                       "un titolo che si muove: fra le occasioni in osservazione il suo rischio "
                       "parte da 11, quindi «salita ≥60 + perdita ≤10» non lascerebbe passare "
                       "MAI nulla. La convenienza è a 65 perché è appena sopra il valore tipico "
                       "delle occasioni promosse. "
                       "DA SAPERE: sui pochi esiti maturi questo preset misura una resa tipica "
                       "PIÙ BASSA che senza filtri (+0,6% contro +2,3%, su 3 casi contro 49). Tre "
                       "casi non dimostrano niente, ma finora chiedere una salita alta non ha "
                       "migliorato le rese: la misura è in «Scenari → 🎯 Quali indicatori "
                       "funzionano». È una scelta di prudenza, non una regola dimostrata.")
        b2.button("↺ Tutte", key=f"{prefix}_all", on_click=_tutte, use_container_width=True)
        q1, q2, q3 = st.columns(3)
        mg = q1.slider("Probabilità di salita ≥", 0, 80, key=kg, step=5, format="%d%%",
                       help="Probabilità stimata che il prezzo sia più alto alla scadenza. "
                            "Attenzione: le occasioni con questo numero alto sono quelle che si "
                            "muovono di più, quindi hanno anche un rischio di perdita alto — "
                            "chiedere insieme «salita alta» e «rischio molto basso» può non "
                            "lasciare passare nulla.")
        ml = q2.slider("Rischio di perdita ≤", 0, 100, key=kl, step=5, format="%d%%",
                       help="Probabilità stimata di una perdita oltre il 15%.")
        mc = q3.slider("Convenienza minima", 0, 90, key=kc, step=5,
                       help="Il punteggio 0-100 del sistema. Nelle occasioni promosse il valore "
                            "tipico è 61-64: chiedere più di 75 lascia passare pochissimo.")
    # il primo posto era l'affidabilità minima: resta a 0 (filtro rimosso), il motore la supporta ancora
    return (0, mg, ml, mc)


def passa_qualita(reliab, prob_gain, prob_loss, conv, filtri) -> bool:
    """True se supera i filtri. Un dato MANCANTE non esclude (si popola coi prossimi controlli):
    le sezioni dicono quante righe hanno dati incompleti, così il filtro non «nasconde» in silenzio."""
    mr, mg, ml, mc = filtri
    if reliab is not None and fu._rel_rank(reliab) < mr:
        return False
    if prob_gain is not None and prob_gain < mg:
        return False
    if prob_loss is not None and prob_loss > ml:
        return False
    if conv is not None and conv < mc:
        return False
    return True


def euro_cella(punti, importo, fee):
    """Il risultato in EURO di una casella degli scenari: media e somma dei netti calcolati
    CASO PER CASO, più quante operazioni avrebbero chiuso in utile.

    Perché non si calcola sul rendimento medio: la commissione è fissa e la tassa del 26% si paga
    solo sui guadagni, quindi «il netto della media» e «la media dei netti» sono due numeri
    diversi. Non è una sottigliezza: sulla casella «In anticipo → dopo 1 settimana» erano +1,17 €
    e +0,79 €, e l'app mostrava il primo sul pulsante e il secondo nel dettaglio — due risposte
    diverse alla stessa domanda, nella stessa schermata. Quella giusta è la media dei netti: è
    l'unica che corrisponde a quello che ti resterebbe in tasca operazione per operazione."""
    nets = [fu.net_eur(p["ret"], importo, fee) for p in punti]
    nets = [n for n in nets if n is not None]
    if not nets:
        return None
    return {"medio": round(sum(nets) / len(nets), 2), "totale": round(sum(nets), 2),
            "in_utile": sum(1 for n in nets if n > 0), "n": len(nets)}


_MESI_IT = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
            "agosto", "settembre", "ottobre", "novembre", "dicembre")


def data_it(iso, con_anno=None) -> str:
    """Data in italiano leggibile: «27 agosto», e con l'anno se cade in un anno diverso da questo
    (serve alle colonne lunghe, che maturano nel 2027: prima l'anno era scritto a mano nel testo e
    andava aggiornato ogni gennaio)."""
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except Exception:
        return "—"
    anno = con_anno if con_anno is not None else (d.year != _now_rome().year)
    return f"{d.day} {_MESI_IT[d.month - 1]}" + (f" {d.year}" if anno else "")


PERIODI_GRAFICO = {"tutto": "📚 Tutto lo storico", "mese": "🗓️ Mese corrente",
                   "settimana": "📆 Settimana corrente"}


def filtra_periodo(punti, scelta: str, campo: str = "date"):
    """Tiene solo i punti entrati nel periodo scelto. Serve ai grafici: su tutto lo storico si vede
    la tendenza di fondo, su un mese o una settimana si vede il momento — e sono due domande diverse.
    Il valore per difetto è «tutto», perché all'apertura un grafico deve avere dei punti dentro."""
    if scelta == "tutto" or not punti:
        return punti
    oggi = _now_rome().date()
    dal = (oggi - datetime.timedelta(days=oggi.weekday()) if scelta == "settimana"
           else oggi.replace(day=1))
    fuori = []
    for p in punti:
        try:
            if datetime.date.fromisoformat(str(p.get(campo))[:10]) >= dal:
                fuori.append(p)
        except Exception:
            continue
    return fuori


def solidita_campione(n: int, giornate: int):
    """Quanto fidarsi di una casella, con UNA regola sola per tutta la sezione: (etichetta, perché).

    Prima ce n'erano due, opposte, a due schede di distanza: la matrice chiamava «🟢 Alta» un
    campione di 20 casi senza guardare in quante giornate diverse fossero, e la scheda degli
    indicatori — sugli stessi dati — pretendeva 30 casi in 20 giornate prima di dire qualcosa.
    Vince la più prudente, perché il rischio vero non è il numero di casi ma la loro
    CONCENTRAZIONE: 30 promozioni fatte tutte nella stessa settimana di rialzo misurano il mercato
    di quella settimana, non il sistema."""
    if n >= 30 and giornate >= 20:
        return "🟢 Solida", "abbastanza casi, e distribuiti su abbastanza giornate diverse"
    if n >= 8:
        return "🟡 Indicativa", (f"{n} casi in {giornate} giornate: leggila come un indizio, "
                                f"non come una misura (servono 30 casi in 20 giornate)")
    return "🔴 Aneddoto", f"con {n} casi un solo titolo sposta tutto"


def qualita_incompleta(reliab, prob_gain, prob_loss, conv, filtri) -> bool:
    """True se un filtro ATTIVO non è applicabile perché quel dato non è ancora stato registrato."""
    mr, mg, ml, mc = filtri
    return bool((mr > 0 and reliab is None) or (mg > 0 and prob_gain is None)
                or (ml < 100 and prob_loss is None) or (mc > 0 and conv is None))


def chart_history(ticker, period):
    """Storico per i grafici (intraday sui periodi brevi). Robusto alla finestra push→reboot di
    Streamlit Cloud: se il modulo in cache è ancora vecchio (senza get_chart_history) ripiega su
    get_history (giornaliero) invece di far crashare l'app."""
    fn = getattr(fu, "get_chart_history", None)
    if fn is not None:
        return fn(ticker, period)
    df = fu.get_history(ticker, period)
    try:
        df.attrs["intraday"] = False
    except Exception:
        pass
    return df


def _now_rome():
    """Ora locale italiana (il server cloud gira in UTC)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Rome"))
    except Exception:
        return datetime.datetime.utcnow() + datetime.timedelta(hours=2)


# ---------------------------------------------------------------------------
# PROTEZIONE CON PASSWORD
# La password si imposta in .streamlit/secrets.toml (locale) o nei "Secrets" di
# Streamlit Cloud, come:  app_password = "la-tua-password"
# Se nessuna password è configurata, l'accesso è libero (utile in sviluppo).
# ---------------------------------------------------------------------------
def check_password():
    try:
        pwd = st.secrets["app_password"]
    except Exception:
        pwd = os.environ.get("APP_PASSWORD", "")
    if not pwd:
        return  # nessuna password impostata → accesso libero
    if st.session_state.get("auth_ok"):
        return

    def _verify():
        # .strip() su entrambi i lati: evita il classico "password giusta rifiutata" per uno
        # spazio o un a-capo in coda (nel secret o in un incolla dal telefono).
        typed = str(st.session_state.get("pwd_in", "")).strip()
        if hmac.compare_digest(typed, str(pwd).strip()):
            st.session_state["auth_ok"] = True
            st.session_state.pop("pwd_in", None)
        else:
            st.session_state["auth_ok"] = False

    st.markdown("## 🔒 Analisi Finanziaria")
    st.caption("Inserisci la password per accedere.")
    st.text_input("Password", type="password", key="pwd_in", on_change=_verify)
    if st.session_state.get("auth_ok") is False:
        st.error("Password errata, riprova.")
    st.stop()


check_password()

# Azzera a ogni esecuzione il contatore delle chiavi dei grafici (vedi show_chart):
# garantisce ID univoci e stabili per ogni grafico nella stessa pagina.
st.session_state["_chart_seq"] = 0

# ---------------------------------------------------------------------------
# STILE GIUDIZI
# ---------------------------------------------------------------------------
COLORS = {"positivo": "#1a7f37", "negativo": "#cf222e", "neutro": "#9a6700", None: "#8b949e"}
ICONS = {"positivo": "🟢", "negativo": "🔴", "neutro": "🟡", None: "⚪"}


def badge(label, value, judgement, help_text="", reason=""):
    color = COLORS.get(judgement, "#8b949e")
    icon = ICONS.get(judgement, "⚪")
    info_icon = ""
    if help_text:
        safe = help_text.replace('"', "&quot;")
        info_icon = (
            f" <span title=\"{safe}\" "
            f"style='cursor:help;color:#0969da;font-size:0.85em'>&#9432;</span>"
        )
    reason_html = ""
    if reason:
        reason_html = (
            f"<div style='font-size:0.82em;color:#a9b1ba;margin-left:1.5em;margin-top:1px'>"
            f"↳ {reason}</div>"
        )
    st.markdown(
        f"<div style='padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.12);'>"
        f"{icon} <b>{label}</b>{info_icon}: "
        f"<span style='color:{color};font-weight:600'>{value}</span>"
        f"{reason_html}</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------
st.sidebar.markdown(
    "<div class='app-brand'><div class='ab-name'>Analisi<span>·</span>Finanziaria</div>"
    "<div class='ab-tag'>Analisi titoli · occasioni · portafoglio</div></div>",
    unsafe_allow_html=True,
)

# Cambio sezione programmatico (es. bottone "📊 Analizza" dal Monitoraggio):
# va impostato PRIMA che il widget radio venga creato, altrimenti Streamlit
# vieta di modificare la chiave del widget già istanziato.
if "_goto_section" in st.session_state:
    st.session_state["section_radio"] = st.session_state.pop("_goto_section")

# --- Sezione principale ---
section = st.sidebar.radio(
    "Sezione", ["Analisi di un titolo", "Occasioni di mercato",
                "In osservazione", "In anticipo", "Monitoraggio", "Portafoglio",
                "Scenari", "Metodi di selezione", "Diario dei dati", "Archivio", "Attualità"],
    key="section_radio",
    help="«Analisi di un titolo» studia una singola azienda/ETF. «Occasioni» scansiona il mercato per cali interessanti. "
         "«In osservazione» mostra le occasioni che il sistema sta seguendo verso un'eventuale promozione. "
         "«In anticipo» mostra le più solide tra quelle in osservazione, per entrare PRIMA della conferma (più rischio). "
         "«Monitoraggio» segue nel tempo le occasioni che hai scelto. «Portafoglio» registra i tuoi acquisti veri e mostra il guadagno/perdita. "
         "«Scenari» misura quanto avresti guadagnato e quale momento di acquisto/vendita rende di più. "
         "«Metodi di selezione» confronta con il sistema altri modi di scegliere le occasioni, presi dagli studi: girano in ombra, senza comprare niente. «Diario dei dati» mostra cosa il sistema mette a verbale, evento per evento, su ogni occasione. "
         "«Archivio» è l'esperienza del sistema: giorno per giorno, tutte le occasioni viste — comprate e bocciate — con le loro caratteristiche, le notizie, com'era il mondo e com'è andata. "
         "«Attualità» raccoglie le classifiche di mercato (rialzi/ribassi/più scambiati) e le notizie recenti divise per azienda/ETF.",
)
st.sidebar.markdown("---")

# --- AVVISO DI SALVATAGGIO NON RIUSCITO ------------------------------------------------------
# Sta QUI, prima di ogni sezione, perché è l'unico guasto che altrimenti non si vedrebbe da
# nessuna parte: il lavoro automatico gira sui server, e se un salvataggio non arriva al deposito
# la cosa finiva in una riga di registro che nessuno legge. Un dato che sparisce in silenzio è
# peggio di un dato che sparisce con un avviso, quindi l'avviso si mette dove non si può mancarlo.
try:
    _avv = fu.avvisi_salvataggio()
except Exception:
    _avv = []
if _avv:
    st.error("### ⚠️ Attenzione: un salvataggio non è arrivato al deposito dei dati")
    for _a in _avv[:6]:
        st.markdown("- " + fu.spiega_avviso(_a))
    st.caption("Cosa vuol dire: le righe scritte in quel momento potrebbero non essere state "
               "conservate. Il sistema riprova da solo a ogni giro, e quando ci riesce l'avviso "
               "sparisce da qui. Se invece resta per più di qualche ora c'è qualcosa da "
               "sistemare — di solito il permesso di scrittura sul deposito, oppure un file "
               "diventato troppo grosso.")
    st.markdown("---")

# Impostazioni FISSE (prima erano interruttori nella barra laterale, tolti perché inutili):
# - sempre modalità completa: tutti gli indicatori e i blocchi avanzati, senza scelte da fare;
# - traduzione in italiano SEMPRE attiva (notizie e descrizioni);
# - periodo storico fisso a 1 anno: i grafici che contano hanno già il loro selettore di periodo.
expert = True
translate_news = True
period_label, period = "1 anno", "1y"

# --- Ricerca: nome O sigla, anche parziale (sostituisce la vecchia casella "Ticker da analizzare") ---
st.sidebar.caption("Scrivi il **nome** dell'azienda o la sua **sigla**, anche parziale.")
query = st.sidebar.text_input("🔎 Cerca un titolo", key="ricerca_titolo",
                              placeholder="es. Apple, AAPL, Eni, micro, S&P 500",
                              help="Cerca per nome o per sigla, anche scrivendone solo una parte. "
                                   "Poi scegli dall'elenco dei risultati.")
_q = (query or "").strip()
_scelte = []                                    # [(sigla, etichetta da mostrare)]
if len(_q) >= 2:
    try:
        for _s, _n, _t, _b in fu.search_symbols(_q):
            _et = f"{_s} — {_n}  ·  {_b or _t}" if _n else str(_s)
            _scelte.append((_s, _et))
    except Exception:
        pass
    # La sigla scritta a mano resta sempre utilizzabile, anche se la ricerca non la trova
    # (utile per ETF e titoli esteri: VWCE.DE, ISP.MI, ^GSPC…).
    _grezzo = _q.upper()
    if all(c.isalnum() or c in ".-^=" for c in _grezzo) \
            and _grezzo not in [s for s, _ in _scelte]:
        _scelte.append((_grezzo, f"{_grezzo} — usa questa sigla esatta"))

if _scelte:
    # La chiave contiene la ricerca: a ogni nuova ricerca la scelta riparte dal PRIMO risultato
    # (il più pertinente) invece di restare sulla posizione selezionata nella ricerca precedente.
    _i = st.sidebar.selectbox("Risultati", range(len(_scelte)), key=f"ris_{_q.upper()}",
                              format_func=lambda i: _scelte[i][1])
    _scelto = _scelte[min(_i, len(_scelte) - 1)][0]
    # Applica la scelta SOLO quando cambia davvero: così il ticker impostato da altre sezioni
    # (bottone «📊 Analizza») non viene sovrascritto dalla ricerca rimasta scritta nella casella.
    if st.session_state.get("_ultima_ricerca") != (_q.upper(), _scelto):
        st.session_state["_ultima_ricerca"] = (_q.upper(), _scelto)
        st.session_state["ticker"] = _scelto
elif len(_q) >= 2:
    st.sidebar.caption("Nessun risultato — prova con meno lettere o con la sigla.")

ticker = (st.session_state.get("ticker") or "").strip().upper()
if ticker:
    st.sidebar.caption(f"📌 In analisi: **{ticker}**")

# --- Watchlist (preferiti) ---
st.sidebar.markdown("---")
st.sidebar.markdown("### ⭐ La mia watchlist")
watchlist = fu.load_watchlist()

wc1, wc2 = st.sidebar.columns(2)
if wc1.button("➕ Aggiungi", use_container_width=True, help=f"Aggiungi {ticker} ai preferiti"):
    if ticker and ticker not in watchlist:
        watchlist.append(ticker)
        fu.save_watchlist(watchlist)
        st.rerun()
if wc2.button("➖ Rimuovi", use_container_width=True, help=f"Togli {ticker} dai preferiti"):
    if ticker in watchlist:
        watchlist.remove(ticker)
        fu.save_watchlist(watchlist)
        st.rerun()

if watchlist:
    for w in watchlist:
        q = fu.quick_quote(w)
        chg = q.get("change_pct")
        price = q.get("price")
        arrow = "▲" if (chg or 0) >= 0 else "▼"
        col = "#1a7f37" if (chg or 0) >= 0 else "#cf222e"
        price_txt = f"{price:,.2f}" if price is not None else "n/d"
        chg_txt = f"{arrow} {chg:+.2f}%" if chg is not None else ""
        bcol, icol = st.sidebar.columns([3, 2])
        if bcol.button(w, key=f"wl_{w}", use_container_width=True):
            st.session_state["ticker"] = w
            st.rerun()
        icol.markdown(
            f"<div style='text-align:right;padding-top:6px'>{price_txt}<br>"
            f"<span style='color:{col};font-size:0.85em'>{chg_txt}</span></div>",
            unsafe_allow_html=True,
        )
else:
    st.sidebar.caption("Vuota. Premi ➕ per salvare il titolo che stai analizzando.")

# --- Monitoraggio occasioni (conteggio) ---
tracked = fu.load_tracking()
if tracked:
    st.sidebar.caption(f"📌 Stai monitorando **{len(tracked)}** occasion{'e' if len(tracked)==1 else 'i'} "
                       "(vedi la sezione «Monitoraggio»).")

st.sidebar.markdown("---")
st.sidebar.caption(
    "⚠️ Strumento di analisi a scopo informativo. **Non è consulenza finanziaria.** "
    "I dati gratuiti possono avere ritardo o essere incompleti."
)

# ---------------------------------------------------------------------------
# NAVIGAZIONE "INDIETRO" INTERNA
# Il tasto indietro del telefono uscirebbe dall'app; questo pulsante riporta in
# modo affidabile alla schermata precedente (sezione + titolo) dentro l'app.
# ---------------------------------------------------------------------------
_cur_view = (section, ticker)
if st.session_state.pop("_nav_back", False):
    st.session_state["_nav_current"] = _cur_view            # arrivo da "Indietro": non impilare
else:
    _prev = st.session_state.get("_nav_current")
    if _prev is not None and _prev != _cur_view:
        _stack = st.session_state.setdefault("_nav_stack", [])
        if not _stack or _stack[-1] != _prev:
            _stack.append(_prev)
        del _stack[:-30]                                     # conserva solo le ultime 30 schermate
    st.session_state["_nav_current"] = _cur_view

if st.session_state.get("_nav_stack"):
    _bcol, _ = st.columns([1, 4])
    if _bcol.button("← Indietro", use_container_width=True, key="nav_back_btn",
                    help="Torna alla schermata precedente. Usa questo invece del tasto «indietro» del telefono."):
        _dest_section, _dest_ticker = st.session_state["_nav_stack"].pop()
        st.session_state["_goto_section"] = _dest_section
        st.session_state["ticker"] = _dest_ticker
        st.session_state["_nav_back"] = True
        st.rerun()

# ===========================================================================
# SEZIONE: OCCASIONI DI MERCATO (pagina a sé, indipendente dal titolo)
# ===========================================================================
if section.startswith("Occasioni"):
    page_header("Occasioni di mercato",
                "Titoli ed ETF in calo con segnali tipici da rimbalzo o sconto — spunti da approfondire, non consigli.")
    st.caption("Parto dalle classifiche di mercato (USA). Puoi aggiungere ticker tuoi (anche .MI / ETF europei) "
               "e includere la watchlist, così copre qualsiasi titolo.")

    extra_raw = st.text_area("Ticker extra da includere (separati da virgola, opzionale)",
                             value="", height=68, key="opp_extra")
    extra = [t.strip().upper() for t in extra_raw.replace(";", ",").split(",") if t.strip()]
    ic1, ic2, ic3 = st.columns(3)
    inc_wl = ic1.checkbox("Includi la mia watchlist", value=bool(watchlist), key="opp_wl")
    inc_eu = ic2.checkbox("Includi Borsa Italiana / Europa", value=True, key="opp_eu",
                          help="Aggiunge alla ricerca i principali titoli di Milano e d'Europa (le classifiche "
                               "automatiche gratuite coprono solo gli USA).")
    inc_etf = ic3.checkbox("Includi ETF", value=True, key="opp_etf",
                           help="Aggiunge alla ricerca i principali ETF (USA e UCITS europei): "
                                "anche un ETF può essere un'occasione quando scende parecchio.")

    # Salva la config (ticker extra + watchlist + preferenze EU/ETF) sul data-layer: così il
    # SISTEMA AUTONOMO osserva lo STESSO universo che vedi qui, non solo quello standard.
    fu.save_opp_config(extra + (watchlist if inc_wl else []), inc_eu, inc_etf)

    refresh_choice = st.selectbox(
        "🔄 Aggiornamento automatico", ["Disattivato", "Ogni 15 minuti", "Ogni 30 minuti"],
        index=1, key="opp_refresh_int",
        help="Le occasioni vengono cercate da sole. Con l'aggiornamento attivo si riscansionano in autonomia "
             "(i dati si rinnovano davvero ~ogni 15 minuti: indicatori giornalieri + limiti delle API).")

    # Le occasioni vengono cercate in automatico all'apertura della sezione (nessun pulsante)
    if True:
        if refresh_choice != "Disattivato":
            st_autorefresh(interval=(900000 if "15" in refresh_choice else 1800000), key="opp_auto")
            st.caption(f"🔄 Ricarico questa pagina automaticamente ({refresh_choice.lower()}) · "
                       f"pagina ricaricata alle {_now_rome().strftime('%H:%M')}")

        cloud = fu.cloud_mode()
        if cloud:
            # FRESCHEZZA VERA dei dati del server, non l'orologio del computer. Prima qui c'era scritto
            # «ultimo aggiornamento: <ora locale>», cioè sempre «adesso»: con i dati del server fermi
            # l'app affermava il contrario del vero, ed era impossibile accorgersene da dentro l'app.
            _fr = fu.freschezza_dati()
            (st.warning if _fr["allarme"] else st.caption)(
                ("⚠️ " if _fr["allarme"] else "🤖 ") + _fr["testo"]
                + (". Il sistema autonomo scrive solo quando qualcosa cambia, quindi a mercati chiusi "
                   "qualche ora di silenzio è normale; molte ore a mercati aperti no."
                   if not _fr["allarme"] else
                   ". Se i mercati sono aperti, qualcosa non sta funzionando: controlla la scheda "
                   "«Actions» del repository."))
            st.caption("🤖 **Sistema autonomo attivo sul server**: le occasioni vengono ricontrollate "
                       "**ogni 2 ore, dalle 8 alle 23**, anche a PC spento, e quelle che superano i controlli "
                       "finiscono da sole nel «Monitoraggio».")
            auto_promote_on = True
        else:
            auto_promote_on = st.checkbox(
                "🤖 Salva da solo le occasioni che migliorano per 3 giorni di fila", value=True,
                key="auto_promote",
                help="A ogni aggiornamento il sistema registra l'evoluzione di tutte le occasioni. Quando la convenienza "
                     "di un titolo sale per 3 giorni consecutivi, lo aggiunge da solo al «Monitoraggio». "
                     "Nota (modalità locale): il controllo avviene mentre questa pagina è aperta; i 3 giorni si contano "
                     "sui giorni in cui apri l'app. Per renderlo automatico anche a PC spento vedi README_AUTONOMIA.md.")

        with st.expander("🎛️ Filtri", expanded=False):
            fco1, fco2, fco3 = st.columns(3)
            f_min_conv = fco1.slider("Convenienza minima", 0, 100, 0, key="f_conv")
            # Al posto del filtro sull'affidabilità (tolto: misurava la solidità del dato, non la
            # bontà dell'occasione, e sugli esiti veri non separava niente) c'è la probabilità di
            # salita, che è il requisito usato negli altri filtri dell'app.
            f_min_gain = fco2.slider("Probabilità di salita ≥ (%)", 0, 80, 0, key="f_gain",
                                     step=5,
                                     help="Le occasioni con questo numero alto sono quelle che si "
                                          "muovono di più, quindi hanno anche un rischio di perdita "
                                          "alto: chiedere insieme salita alta e rischio molto basso "
                                          "può non lasciare passare nulla.")
            f_max_loss = fco3.slider("Rischio di perdita massimo (%)", 0, 100, 100, key="f_loss")
            st.caption("L'affidabilità non è più un filtro (resta come colonna): misurava quanto è "
                       "solida la stima — volatilità e lunghezza dello storico — non quanto "
                       "l'occasione può rendere. Vedi «Scenari → 🎯 Quali indicatori funzionano».")

        with st.expander("📐 Dimensionamento posizione (rischio fisso)", expanded=False):
            st.caption("Per ogni occasione di breve calcola **quante azioni** comprare rischiando una quota fissa "
                       "del capitale, dato lo **stop = prezzo − 2×ATR**. Regola d'oro: non rischiare più dell'1-2% "
                       "del capitale per singola operazione.")
            psc1, psc2 = st.columns(2)
            pos_capital = psc1.number_input("Capitale da impiegare (€)", min_value=0.0, value=10000.0,
                                            step=500.0, key="pos_capital")
            pos_risk = psc2.slider("Rischio per operazione (%)", 0.25, 5.0, 1.0, 0.25, key="pos_risk")

        # Regime di volatilità: moltiplicatore globale del breve (il rimbalzo si rompe nei crash)
        regime = fu.volatility_regime()
        rg_factor, rg_label, rg_vix = regime["factor"], regime["label"], regime["vix"]
        rgvix = f" · VIX ~{rg_vix:.0f}" if rg_vix is not None else ""
        if rg_factor >= 1.0:
            st.success(f"🌡️ **Regime di volatilità: {rg_label}**{rgvix} — condizioni normali per i rimbalzi da ipervenduto.")
        elif rg_factor >= 0.75:
            st.info(f"🌡️ **Regime di volatilità: {rg_label}**{rgvix} — i punteggi di breve sono **ridotti** "
                    f"(×{rg_factor:.2f}): nei mercati nervosi il rimbalzo è meno affidabile.")
        else:
            st.error(f"🌡️ **Regime di volatilità: {rg_label}**{rgvix} — punteggi di breve **fortemente ridotti** "
                     f"(×{rg_factor:.2f}): in un crash il mean-reversion (rimbalzo) tende a rompersi. Prudenza.")

        mkt_1m = fu.market_perf_1m()

        # --- Scansione unica (poi riusata da shortlist, sistema autonomo e tabelle) ---
        def _scan(kind):
            base = fu.opportunity_candidates(kind, include_eu=inc_eu, include_etf=inc_etf)
            # + sticky watch: ri-scansiona i titoli già in osservazione con finestra aperta,
            # così non spariscono dopo un giorno e possono maturare verso il Monitoraggio.
            universe = list(dict.fromkeys(base + extra + (watchlist if inc_wl else [])
                                          + fu.sticky_watch_tickers(kind)))
            return fu.scan_opportunities(universe, kind)

        # LA SCANSIONE DEL SISTEMA (18/12/2026): rifarla dal vivo a ogni apertura costava circa tre
        # minuti (misurato: 48 s il breve, 131 s il lungo), ed è la stessa che il lavoro automatico
        # fa a ogni passata. Se l'ultima passata ha usato le stesse scelte qui sopra e ha meno di 24
        # ore si mostra quella; il pulsante rifà la scansione dal vivo, come prima.
        _dal_vivo = st.session_state.get("opp_dal_vivo", False)
        _scelte = extra + (watchlist if inc_wl else [])
        _salvate, _perche = {}, {}
        if cloud and not _dal_vivo:
            for _k in ("short", "long"):
                _salvate[_k], _perche[_k] = fu.scansione_salvata(_k, _scelte, inc_eu, inc_etf)
        with st.spinner("Analizzo il mercato…"):
            full_short = _salvate["short"] if _salvate.get("short") is not None else _scan("short")
            full_long = _salvate["long"] if _salvate.get("long") is not None else _scan("long")
        if cloud:
            _sc1, _sc2 = st.columns([3, 1])
            if _dal_vivo:
                _sc1.caption(f"🔎 Scansione **dal vivo** fatta adesso ({_now_rome().strftime('%H:%M')}).")
                if _sc2.button("Torna alla scansione del sistema", use_container_width=True, key="opp_torna_sistema"):
                    st.session_state["opp_dal_vivo"] = False
                    st.rerun()
            else:
                if _salvate.get("short") is not None and _salvate.get("long") is not None:
                    _ore = fu.ore_trascorse(_perche["short"])
                    _sc1.caption(f"🤖 Occasioni dalla scansione del sistema delle **{str(_perche['short'])[11:16]}**"
                                 f" del {str(_perche['short'])[8:10]}/{str(_perche['short'])[5:7]}"
                                 + (f" (circa {_ore:.0f} ore fa: di notte il sistema non scansiona)" if _ore >= 3 else "")
                                 + ". Per i prezzi di questo momento usa il pulsante.")
                else:
                    _motivi = {m for k, m in _perche.items() if _salvate.get(k) is None and m}
                    _sc1.caption("🔎 Scansione dal vivo: " + "; ".join(sorted(_motivi)) + ".")
                if _sc2.button("🔄 Scansiona adesso", use_container_width=True, key="opp_scansiona_ora",
                               help="Rifà la scansione di tutto il mercato con i prezzi di questo momento: "
                                    "ci vogliono alcuni minuti."):
                    st.session_state["opp_dal_vivo"] = True
                    st.rerun()

        # --- 🤖 Sistema autonomo: registra l'evoluzione e promuove chi migliora da 3 giorni ---
        # In modalità cloud è il job su GitHub Actions a registrare/promuovere (anche a PC spento);
        # l'app si limita a LEGGERE i risultati. In locale puro, lo fa l'app a ogni refresh.
        promoted = []
        if auto_promote_on and not cloud:
            fu.record_observations(full_short, "short")
            fu.record_observations(full_long, "long")
            # Sticky: per i titoli già in osservazione (finestra aperta) NON tra le occasioni di oggi,
            # registra comunque il prezzo → i giorni avanzano e la promozione resta possibile.
            fu.record_sticky_observations("short", full_short)
            fu.record_sticky_observations("long", full_long)
            # Calibrazione (locale): registra la P(salita) di ogni occasione per il backtest
            for _df, _h in ((full_short, 21), (full_long, 252)):
                if _df is not None and not _df.empty:
                    for _tk, _rr in _df.iterrows():
                        fu.log_forecast(_tk, _h, _rr.get("Prob. salita"), _rr.get("Prezzo"))
            promoted = fu.auto_promote_opportunities()
            fu.manage_monitoring()      # rimozioni delle perdenti + (eventuali) prime notifiche
        if promoted:
            st.success("🤖 **Aggiunte da sole al Monitoraggio** (prezzo in ripresa dopo la fase di osservazione): "
                       + ", ".join(f"**{t}**" for t in promoted) + ". Le trovi nella sezione «Monitoraggio».")

        # (Le occasioni «in osservazione» hanno ora una sezione dedicata nel menu: «In osservazione».)

        # --- 🏆 Le migliori da seguire (shortlist automatica) ---
        def _best_picks(df, n=3):
            if df is None or df.empty:
                return df
            d = df[df["Affidabilità"].isin(["🟢 Alta", "🟡 Media"])]   # scarta le stime poco affidabili
            return d.sort_values("Convenienza", ascending=False).head(n)

        with st.container(border=True):
            st.markdown("### Le migliori da seguire")
            st.caption("Selezione automatica delle occasioni con la **convenienza più alta** e affidabilità almeno 🟡 media, "
                       "di breve e di lungo periodo. È il punto di partenza più sensato: seguile qualche giorno nel "
                       "**📌 Monitoraggio** e compra quelle il cui segnale si **rafforza** (non quelle che continuano a scendere).")
            best_s, best_l = _best_picks(full_short), _best_picks(full_long)
            picks, rows_view = [], []
            for kind_b, label_b, dfb_src in [("short", "⚡ Breve", best_s), ("long", "🏛️ Lungo", best_l)]:
                if dfb_src is None or dfb_src.empty:
                    continue
                for tk, r in dfb_src.iterrows():
                    picks.append((tk, kind_b))
                    rows_view.append({"Tipo": label_b, "Ticker": tk, "Azienda": r["Nome"],
                                      "Conv.": int(r["Convenienza"]), "Prob. salita": r.get("Prob. salita"),
                                      "Rischio": r.get("Rischio perdita"), "Affid.": r["Affidabilità"]})
            if not rows_view:
                st.info("Al momento nessuna occasione con affidabilità almeno media. Guarda comunque le tabelle qui sotto.")
            else:
                dfb = pd.DataFrame(rows_view).set_index("Ticker")
                st.dataframe(dfb, use_container_width=True, column_config={
                    "Conv.": st.column_config.ProgressColumn("🏅 Convenienza", min_value=0, max_value=100, format="%d",
                        help="Più alto = prospettive migliori (fonde prob. salita, guadagno atteso, rischio e affidabilità)."),
                    "Prob. salita": st.column_config.NumberColumn("📈 Prob. salita", format="%.0f%%"),
                    "Rischio": st.column_config.NumberColumn("📉 Rischio perdita", format="%.0f%%"),
                    "Affid.": st.column_config.TextColumn("📊 Affidabilità"),
                })
                already = fu.load_tracking()
                new_picks = [(tk, k) for tk, k in picks if tk not in already]
                bcol1, bcol2 = st.columns([1, 2])
                if new_picks:
                    if bcol1.button(f"📌 Segui tutte ({len(new_picks)})", use_container_width=True, type="primary",
                                    key="follow_best"):
                        fu.track_many(new_picks)   # un'unica scrittura: le salva tutte (anche sul cloud)
                        st.success(f"📌 Aggiunte {len(new_picks)} occasioni al Monitoraggio.")
                        st.rerun()
                    bcol2.caption("Le aggiunge tutte alla sezione «Monitoraggio» con lo scatto di oggi. "
                                  "Potrai sempre toglierne qualcuna lì.")
                else:
                    bcol1.caption("✅ Le stai già seguendo tutte (vedi «Monitoraggio»).")
        st.markdown("---")

        def render_opps(df_full, kind, header, help_txt, cols_cfg):
            st.markdown(f"### {header}")
            st.caption(help_txt)
            with st.expander("ℹ️ Come leggere queste occasioni (e i rischi)"):
                if kind == "short":
                    st.markdown(
                        "**Cosa cerchiamo:** titoli **scesi molto** e tecnicamente **«ipervenduti»**. "
                        "Storicamente, dopo cali eccessivi e improvvisi, il prezzo tende a **rimbalzare** nel breve (settimane).\n\n"
                        "- **RSI** (0-100): misura la «foga» di vendita. Sotto 30 = ipervenduto, possibile rimbalzo.\n"
                        "- **% dal max**: quanto è sceso dal massimo dell'ultimo anno.\n"
                        "- **Banda di Bollinger**: se il prezzo la sfora verso il basso, è a un estremo.\n"
                        "- **🔄 Conferma d'inversione**: non segnaliamo un rimbalzo finché il titolo **non ha girato** "
                        "(chiusura verde, RSI in risalita o rientro dentro le bande). È il rimedio diretto al «coltello che cade».\n"
                        "- **🔊 RVOL** (volume relativo): un giorno verde con volume sopra la media segnala "
                        "**capitolazione + ripartenza** credibile.\n"
                        "- **⚖️ R:R** (rischio/rendimento): bersaglio (media 50gg) vs **stop = prezzo − 2×ATR**. "
                        "Mostriamo solo setup con R:R **≥ 1,5** (scartiamo le scommesse asimmetriche).\n"
                        "- **🌡️ Regime di volatilità**: nei mercati turbolenti (VIX alto) i punteggi del breve sono ridotti, "
                        "perché il rimbalzo da ipervenduto si rompe nei crash.\n"
                        "- **Trend di fondo**: se il prezzo è sopra la media a 200 giorni il rimbalzo è più probabile.\n"
                        "- **💎 Segnale**: forza del setup (ipervenduto + trend sano + inversione confermata + volume).\n\n"
                        "⚠️ **Rischio:** un titolo che rimbalza dopo un calo è una *scommessa di breve*. "
                        "Cali fortissimi possono continuare (il «coltello che cade»). Spunto da approfondire, non un segnale di acquisto."
                    )
                else:
                    st.markdown(
                        "**Cosa cerchiamo:** aziende con **buoni fondamentali** (o ETF diversificati) **scese parecchio dai massimi**: "
                        "l'idea è comprare qualità «in saldo» e tenere per **anni**.\n\n"
                        "- **🧭 Qualità (trend) — anti-trappola di valore**: incrociamo il calo di prezzo col **trend dei conti**. "
                        "Prezzo giù + ricavi/utili/margini stabili = vera occasione; prezzo giù + conti in calo = **trappola**. È la protezione n°1.\n"
                        "- **💎 Valore**: qualità del business a **pilastri pesati** (Qualità 35% / Solidità 25% / Valutazione 25% / Crescita 15%) "
                        "— non più un conteggio di pallini dove il P/S pesava quanto la redditività — combinata con lo sconto dai massimi.\n"
                        "- **Radar qualità** (nel dettaglio): Valore / Qualità / Salute / Crescita / Dividendo, 0-100.\n"
                        "- **Metriche serie** (nel dettaglio): **ROIC** vs costo del capitale, **EV/EBITDA**, **FCF yield**, "
                        "**copertura del dividendo col flusso di cassa**, indice di salute (Piotroski semplificato), **Altman Z** (industriali USA).\n"
                        "- **Settore**: limitiamo le occasioni a poche per settore (niente liste tutte-banche).\n\n"
                        "⚠️ **Rischio:** uno sconto **non garantisce** la risalita. Chiediti sempre *perché* il titolo è sceso: "
                        "difficoltà temporanea (possibile occasione) o problema strutturale (trappola di valore)?"
                    )
            if df_full is None or df_full.empty:
                st.info("Nessuna occasione che soddisfi i criteri in questo momento.")
                return
            df = df_full.copy()
            # Filtri scelti dall'utente
            df = df[df["Convenienza"] >= f_min_conv]
            if f_min_gain > 0 and "Prob. salita" in df.columns:
                df = df[df["Prob. salita"].isna() | (df["Prob. salita"] >= f_min_gain)]
            df = df[df["Rischio perdita"].isna() | (df["Rischio perdita"] <= f_max_loss)]
            if df.empty:
                st.info("Nessuna occasione con i filtri scelti. Allarga i criteri nei 🎛️ Filtri.")
                return
            orizz = "~1 anno" if kind == "long" else "~1 mese"

            def _block(df_sub, subtitle=None):
                if subtitle:
                    st.markdown(f"**{subtitle}**")
                if df_sub.empty:
                    st.caption("Nessun titolo in questa fascia con i filtri scelti.")
                    return
                st.dataframe(df_sub, use_container_width=True,
                             height=min(60 + 38 * len(df_sub), 460), column_config=cols_cfg)
                st.caption(f"📈 **Prob. salita** e 📉 **Rischio perdita** sono **stime statistiche** dai rendimenti "
                           f"storici (orizzonte {orizz}), **non previsioni**.")
                st.markdown("###### Approfondimenti — notizie recenti e perché")
                for tk, row in df_sub.head(5).iterrows():
                    pg, pl = row.get("Prob. salita"), row.get("Rischio perdita")
                    with st.expander(f"{tk} — {row['Nome']}   ·   💎 {int(row['Occasione'])}"):
                        st.markdown(f"**Perché è un'occasione:** {row['Perché']}")
                        bits = []
                        if pg is not None and not pd.isna(pg):
                            bits.append(f"📈 probabilità di salita **~{pg:.0f}%**")
                        eg = row.get("Guadagno atteso")
                        if eg is not None and not pd.isna(eg):
                            bits.append(f"🎯 guadagno atteso **{eg:+.1f}%**")
                        if pl is not None and not pd.isna(pl):
                            bits.append(f"📉 rischio di perdita oltre il 15% **~{pl:.0f}%**")
                        rel = row.get("Affidabilità")
                        if bits:
                            line = f"**Stima statistica ({orizz}):** " + " · ".join(bits)
                            if rel and not pd.isna(rel):
                                line += f"  \nAffidabilità della stima: **{rel}**"
                            line += "  \n_Stima dai dati storici, non una previsione._"
                            st.markdown(line)
                        det = fu.opportunity_row(tk, with_fundamentals=(kind == "long"))
                        if det:
                            price = det.get("price")
                            tgt, stp = det.get("target_price"), det.get("stop_price")
                            cper = {"1 giorno": "1d", "1 settimana": "5d", "1 mese": "1mo",
                                    "1 anno": "1y", "Tutto": "max"}
                            csel = st.radio("Periodo del grafico", list(cper.keys()), index=3,
                                            horizontal=True, key=f"oppchart_{kind}_{tk}")
                            # giorno → intraday ~15 min · settimana → intraday ~1 ora · altri → 1/giorno
                            hc = chart_history(tk, cper[csel])
                            if not hc.empty:
                                sfig = go.Figure()
                                sfig.add_trace(go.Scatter(x=hc.index, y=hc["Close"], mode="lines",
                                                          line=dict(color="#0969da", width=2), name="Prezzo"))
                                if tgt:
                                    sfig.add_hline(y=tgt, line=dict(color="#1a7f37", dash="dash", width=1),
                                                   annotation_text="🎯 bersaglio (media 50gg)", annotation_position="top left")
                                if stp:
                                    sfig.add_hline(y=stp, line=dict(color="#cf222e", dash="dash", width=1),
                                                   annotation_text="🛑 stop", annotation_position="bottom left")
                                sfig.update_layout(height=230, margin=dict(t=10, b=10, l=10, r=10),
                                                   showlegend=False, yaxis_title=None, xaxis_title=None)
                                show_chart(sfig, use_container_width=True)
                                _id = bool(hc.attrs.get("intraday"))
                                _gran = "~15 min" if cper[csel] == "1d" else "~1 ora"
                                st.caption(f"📅 Ultimo dato: {hc.index[-1].strftime('%d/%m/%Y %H:%M' if _id else '%d/%m/%Y')}"
                                           + (f" · prezzo intraday {_gran}" if _id else " · chiusura giornaliera"))
                            lvl = []
                            if tgt and price:
                                lvl.append(f"🎯 Bersaglio: **{tgt:,.2f}** ({(tgt/price-1)*100:+.0f}%)")
                            if stp and price:
                                lvl.append(f"🛑 Stop: **{stp:,.2f}** ({(stp/price-1)*100:+.0f}%)")
                            rr_v = det.get("rr")
                            if rr_v is not None:
                                lvl.append(f"⚖️ R:R **{rr_v:.1f}**")
                            atrp = det.get("atr_pct")
                            if atrp is not None:
                                lvl.append(f"📐 ATR **{atrp:.1f}%**")
                            rvol_v = det.get("rvol")
                            if rvol_v is not None:
                                lvl.append(f"🔊 RVOL **{rvol_v:.1f}×**")
                            if lvl:
                                st.markdown(" · ".join(lvl))
                            st.caption("👀 **Come leggere:** la linea blu è il prezzo degli ultimi ~3 mesi. "
                                       "La linea **verde** è la media a 50 giorni (il *bersaglio* di un rimbalzo): "
                                       "se il prezzo le sta **sotto**, c'è spazio per risalire. La **rossa** è lo stop "
                                       "(**prezzo − 2×ATR**, tarato sulla volatilità del titolo): sotto di esso l'idea di "
                                       "rimbalzo salta. Livelli indicativi, non consigli.")
                            # --- Dimensionamento a rischio fisso (solo breve, con stop ATR) ---
                            if kind == "short" and stp and price:
                                ps = fu.position_size(pos_capital, pos_risk, price, stp)
                                if ps:
                                    st.markdown(
                                        f"📐 **Quanto comprare** (rischio {pos_risk:.2f}% di € {pos_capital:,.0f}): "
                                        f"**{ps['qty']:.2f}** azioni ≈ **€ {ps['value']:,.0f}** investiti · "
                                        f"perdita massima allo stop ≈ **€ {ps['risk_eur']:,.0f}** "
                                        f"({ps['stop_pct']:+.1f}% dal prezzo).")
                                    st.caption("Calcolo a rischio fisso: qty = capitale × rischio% / (prezzo − stop). "
                                               "Così ogni operazione mette a rischio la **stessa** cifra, qualunque sia la volatilità.")
                                # First-passage: P(il prezzo tocca lo stop lungo il percorso, ~1 mese)
                                # stp > 0: uno stop negativo (titoli da centesimi, due ATR sopra
                                # il prezzo) non e' uno stop e faceva morire tutta la pagina
                                if stp and price and stp > 0 and price > stp:
                                    hp = fu.get_history(tk, period="1y")
                                    fp = fu.forecast_paths(hp, 21, stop_pct=(stp / price - 1))
                                    if fp and fp.get("p_touch_stop") is not None:
                                        _net = fu.net_return_pct(fp.get("expectancy"))
                                        st.caption(f"🎲 **Probabilità di toccare lo stop entro ~1 mese: ~{fp['p_touch_stop']}%** "
                                                   f"· P(salita) ~{fp['p_up']}% (intervallo {fp['p_up_lo']}–{fp['p_up_hi']}%) "
                                                   f"· rendimento atteso ~{fp['expectancy']:+.1f}% (netto ~{_net:+.1f}%) "
                                                   f"· ventaglio a 1 mese: da {fp['ret_p10']:+.0f}% (sfortuna) "
                                                   f"a {fp['ret_p90']:+.0f}% (fortuna), mediana {fp['ret_p50']:+.0f}%. "
                                                   "Stima da block bootstrap dei rendimenti reali (code grasse), non una previsione.")
                            s1m = det.get("perf_1m")
                            if mkt_1m is not None and s1m is not None:
                                if abs(s1m - mkt_1m) <= 1:
                                    conf = "in linea col mercato"
                                elif s1m < mkt_1m:
                                    conf = "**peggio del mercato** (calo più specifico del titolo)"
                                else:
                                    conf = "**meglio del mercato**"
                                st.caption(f"📊 Ultimo mese: {tk} {s1m:+.0f}% · mercato S&P 500 {mkt_1m:+.0f}% → {conf}.")
                            # --- Qualità in saldo: anti-trappola, radar, metriche serie (solo lungo) ---
                            if kind == "long":
                                trap = det.get("trap")
                                if trap:
                                    msg = f"**Anti-trappola di valore:** {trap['label']}"
                                    if trap.get("reasons"):
                                        msg += " — " + ", ".join(trap["reasons"])
                                    v = trap.get("verdict")
                                    (st.success if v == "occasione" else
                                     st.error if v == "trappola" else st.warning)(msg)
                                    st.caption("Incrocia il **calo di prezzo** col **trend dei fondamentali**: prezzo giù + "
                                               "conti stabili = occasione; prezzo giù + conti in calo = trappola. "
                                               "È la protezione più importante: uno sconto da solo non basta.")
                                radar = det.get("radar") or {}
                                rvals = [(k, radar.get(k)) for k in
                                         ["Valore", "Qualità", "Salute", "Crescita", "Dividendo"]
                                         if radar.get(k) is not None]
                                if len(rvals) >= 3:
                                    cats = [k for k, _ in rvals] + [rvals[0][0]]
                                    vals = [val for _, val in rvals] + [rvals[0][1]]
                                    rfig = go.Figure()
                                    rfig.add_trace(go.Scatterpolar(r=vals, theta=cats, fill="toself",
                                                                   line=dict(color="#3b82f6"), name="Qualità"))
                                    rfig.update_layout(height=300, margin=dict(t=30, b=30, l=40, r=40),
                                                       polar=dict(radialaxis=dict(range=[0, 100])),
                                                       showlegend=False)
                                    show_chart(rfig, use_container_width=True)
                                    st.caption("👀 **Radar qualità** (0-100, più ampio = meglio): "
                                               "Valore = a buon prezzo · Qualità = redditività/ROIC · "
                                               "Salute = solidità finanziaria · Crescita = ricavi/utili · "
                                               "Dividendo = rendimento sostenibile.")
                                # Metriche serie dai bilanci ufficiali SEC (USA, on-demand; stessa
                                # companyfacts in cache → una sola chiamata di rete per Altman/EV-EBIT/Piotroski)
                                is_fin = fu._is_financial_sector(det.get("sector"))
                                ev_ebit_real = fu.ev_ebit_from_sec(tk) if not is_fin else None
                                piotroski = fu.piotroski_from_sec(tk) if not is_fin else None
                                mbits = []
                                if det.get("roic") is not None:
                                    mbits.append(f"**ROIC** {det['roic'] * 100:.0f}% (vs costo capitale ~9%)")
                                if ev_ebit_real is not None:
                                    mbits.append(f"**EV/EBIT** {ev_ebit_real:.1f} (SEC)")
                                elif det.get("ev_ebit") is not None:
                                    mbits.append(f"**EV/EBITDA** {det['ev_ebit']:.1f}")
                                if det.get("fcf_yield") is not None:
                                    mbits.append(f"**FCF yield** {det['fcf_yield']:.1f}%")
                                if det.get("gross_m") is not None:
                                    mbits.append(f"**Margine lordo** {det['gross_m'] * 100:.0f}%")
                                if det.get("interest_cov") is not None:
                                    mbits.append(f"**Copertura interessi** {det['interest_cov']:.1f}×")
                                if piotroski is not None:
                                    mbits.append(f"**Piotroski F-Score** {piotroski['score']}/{piotroski['max']} (SEC)")
                                elif det.get("fscore_health") is not None:
                                    mbits.append(f"**Salute (Piotroski sempl.)** {det['fscore_health']:.0f}/9")
                                if det.get("div_cov") is not None:
                                    mbits.append(f"**Dividendo coperto dal FCF** {det['div_cov']:.1f}×")
                                if det.get("rev_cagr3") is not None:
                                    mbits.append(f"**Ricavi 3 anni** {det['rev_cagr3'] * 100:+.0f}%/anno")
                                if det.get("eps_cagr3") is not None:
                                    mbits.append(f"**Utili 3 anni** {det['eps_cagr3'] * 100:+.0f}%/anno")
                                if mbits:
                                    st.markdown("**Metriche di qualità**  \n" + " · ".join(mbits))
                                if piotroski is not None:
                                    with st.expander(f"📋 Piotroski F-Score {piotroski['score']}/{piotroski['max']} — "
                                                     "i 9 test (dai bilanci SEC)"):
                                        for label, ok in piotroski["details"]:
                                            st.markdown(f"- {'✅' if ok else '❌'} {label}")
                                        st.caption("F-Score validato da Piotroski (2000): ≥7 = bilancio solido · "
                                                   "≤3 = debole. Calcolato dai bilanci ufficiali anno-su-anno.")
                                if not is_fin:
                                    az = fu.altman_z_from_sec(tk)
                                    if az:
                                        st.markdown(f"**Altman Z-Score:** {az['z']} → {az['zone']} ({az['note']}) "
                                                    "  \n_Rischio di dissesto; modello per le industriali, dai bilanci SEC (USA)._")
                                # DCF inversa + rendimento atteso dai fondamentali (no fair value a numero singolo)
                                _fi = {"trailingPE": det.get("pe"), "epsGrowth3Y": det.get("eps_cagr3"),
                                       "revenueGrowth": det.get("rev_cagr3")}
                                rdcf = fu.reverse_dcf_growth(_fi)
                                fdr = fu.fundamental_drift(_fi)
                                fvbits = []
                                if rdcf is not None:
                                    fvbits.append(f"📐 **DCF inversa:** al prezzo attuale il mercato sconta una crescita "
                                                  f"perpetua implicita di **~{rdcf:+.1f}%/anno** (Gordon, r=9%). "
                                                  f"Confrontala con la crescita che ritieni realistica.")
                                if fdr is not None:
                                    fvbits.append(f"🧮 **Rendimento atteso dai fondamentali** (earnings yield + crescita): "
                                                  f"~**{fdr * 100:.0f}%/anno** — un'ancora ragionata, non una previsione.")
                                if fvbits:
                                    st.markdown("  \n".join(fvbits))
                                st.caption("ℹ️ Niente «valore equo» a numero singolo (falsa precisione): qui contano i multipli "
                                           "rispetto a settore e storia, la qualità a pilastri, la copertura del dividendo col "
                                           "flusso di cassa e la **crescita implicita** (DCF inversa).")
                        # --- Segui questa occasione nel tempo ---
                        is_tracked = tk in tracked
                        tlabel = ("✅ Già in monitoraggio — registra lo scatto di oggi"
                                  if is_tracked else "📌 Segui nel tempo")
                        if st.button(tlabel, key=f"track_{kind}_{tk}", use_container_width=True,
                                     help="Salva questa occasione per osservarne l'evoluzione nei prossimi giorni "
                                          "(sezione «Monitoraggio»)."):
                            snap = {
                                "name": row["Nome"], "price": row["Prezzo"], "rsi": row.get("RSI"),
                                "dd_high": row["% dal max"], "occasione": int(row["Occasione"]),
                                "convenienza": int(row["Convenienza"]),
                                "prob_gain": row.get("Prob. salita"), "prob_loss": row.get("Rischio perdita"),
                                "exp_ret": row.get("Guadagno atteso"), "gain": row.get("Guadagno atteso"),
                                "reliab": row.get("Affidabilità"),
                                "target": (det or {}).get("target_price"),
                                "stop": (det or {}).get("stop_price"),
                            }
                            fu.track_opportunity(tk, kind, snapshot=snap)
                            st.success(f"📌 {tk} aggiunto al monitoraggio. Lo trovi nella sezione «Monitoraggio».")
                            st.rerun()
                        news = fu.get_news(tk, 4)
                        if news:
                            # Flag DIFENSIVO (non un bonus): frode/causa/indagine fresca su un
                            # titolo già ipervenduto è un problema reale, non un saldo.
                            flags = fu.news_red_flags(news)
                            if flags:
                                st.error("⚠️ **Allarme difensivo:** nelle notizie compaiono termini di tipo "
                                         f"legale/contabile ({', '.join(flags)}). Su un titolo già ipervenduto questo è "
                                         "spesso il **motivo del calo**, non un'occasione: il prezzo può continuare a "
                                         "scendere. Approfondisci la causa prima di considerarlo.")
                            sent_label, _ = fu.news_sentiment(news)
                            st.markdown(f"**Notizie recenti** · tono indicativo: {sent_label} "
                                        "_(spunto di contesto, non un segnale di acquisto)_")
                            for n in news[:3]:
                                title = fu.translate_text(n["title"]) if translate_news else n["title"]
                                link = f"[{title}]({n['url']})" if n["url"] else title
                                meta = f"  ·  _{n['date']}_" if n["date"] else ""
                                st.markdown(f"- {link}{meta}")
                        else:
                            st.caption("Nessuna notizia recente trovata per questo titolo.")

            if kind == "short":
                soglia = 10
                _block(df[df["Prezzo"] < soglia],
                       f"💰 Titoli economici (sotto i {soglia}$) — più speculativi")
                st.markdown("---")
                _block(df[df["Prezzo"] >= soglia],
                       f"🏢 Titoli a prezzo più alto (da {soglia}$ in su)")
            else:
                _block(df)
            return

        short_cfg = {
            "Nome": st.column_config.TextColumn("Azienda", width="medium"),
            "Convenienza": st.column_config.ProgressColumn("🏅 Convenienza", min_value=0, max_value=100, format="%d",
                help="Punteggio RELATIVO alle occasioni di QUESTO scan (z-score): confronta il titolo con gli altri trovati ORA, non è un voto assoluto. Combina sconto/qualità, rischio, momentum e probabilità. La tabella è ordinata da qui (più alto = più conveniente dei pari)."),
            "Prezzo": st.column_config.NumberColumn("Prezzo", format="%.2f"),
            "RSI": st.column_config.NumberColumn("RSI", format="%.0f",
                help="Sotto 30-35 = ipervenduto (possibile rimbalzo)."),
            "% dal max": st.column_config.NumberColumn("% dal max", format="%.0f%%",
                help="Quanto è sceso dal massimo di 52 settimane."),
            "Perf 1 mese": st.column_config.NumberColumn("1 mese", format="%.0f%%"),
            "Occasione": st.column_config.ProgressColumn("💎 Segnale", min_value=0, max_value=100, format="%.0f",
                help="Forza del setup da rimbalzo: più alto = più ipervenduto, con trend sano, inversione confermata e volume. Ridotto dal regime di volatilità."),
            "Conferma": st.column_config.TextColumn("🔄 Conferma",
                help="Stato dell'inversione: ✅ confermata (giorno verde + RSI in risalita o rientro in Bollinger) · 🟢 1° verde · ⏳ ancora in calo · ⚠️ in caduta verticale. Non si segnala un rimbalzo finché non ha girato."),
            "RVOL": st.column_config.NumberColumn("🔊 RVOL", format="%.1f×",
                help="Volume di oggi rispetto alla media di 20 sedute. Sopra 1,2-1,5× su un giorno verde = capitolazione + ripartenza credibile."),
            "R:R": st.column_config.NumberColumn("⚖️ R:R", format="%.1f",
                help="Rapporto Rischio/Rendimento: (bersaglio − prezzo) / (prezzo − stop ATR). Mostrati solo i setup con R:R ≥ 1,5."),
            "Prob. salita": st.column_config.NumberColumn("📈 Prob. salita", format="%.0f%%",
                help="Stima statistica (dai rendimenti storici, ~1 mese) della probabilità che il prezzo salga. NON è una previsione."),
            "Guadagno atteso": st.column_config.NumberColumn("🎯 Potenziale rimbalzo", format="%+.1f%%",
                help="Quanto salirebbe il titolo se tornasse alla sua media a 50 giorni (bersaglio tipico di un rimbalzo). Indicativo."),
            "Guadagno netto": st.column_config.NumberColumn("💶 Netto", format="%+.1f%%",
                help="Guadagno atteso al NETTO della tassa italiana 26% sulle plusvalenze (le perdite non sono tassate). Le commissioni sono importi fissi e contano nel Portafoglio."),
            "Rischio perdita": st.column_config.NumberColumn("📉 Rischio perdita", format="%.0f%%",
                help="Stima statistica della probabilità di perdere oltre il 15% (~1 mese). NON è una previsione."),
            "Affidabilità": st.column_config.TextColumn("📊 Affidabilità",
                help="Quanto è solida la stima: dipende da volatilità e lunghezza dello storico. 🟢 Alta · 🟡 Media · 🔴 Bassa (molto volatile)."),
            "Perché": st.column_config.TextColumn("Perché", width="large"),
        }
        long_cfg = {
            "Nome": st.column_config.TextColumn("Azienda", width="medium"),
            "Settore": st.column_config.TextColumn("Settore", width="small",
                help="Settore di appartenenza. Le occasioni sono limitate a poche per settore, così la lista non è tutta-banche o tutta-stesso-settore."),
            "Qualità trend": st.column_config.TextColumn("🧭 Qualità (trend)",
                help="Anti-trappola di valore: ✅ conti che tengono (ricavi/utili/margini stabili o in crescita) · ⚠️ trend incerto · 🛑 fondamentali in peggioramento (possibile trappola di valore). È la protezione più importante: uno sconto NON basta."),
            "Convenienza": st.column_config.ProgressColumn("🏅 Convenienza", min_value=0, max_value=100, format="%d",
                help="Punteggio RELATIVO alle occasioni di QUESTO scan (z-score): confronta il titolo con gli altri trovati ORA, non è un voto assoluto. Combina sconto/qualità, rischio, momentum e probabilità. La tabella è ordinata da qui (più alto = più conveniente dei pari)."),
            "Prezzo": st.column_config.NumberColumn("Prezzo", format="%.2f"),
            "% dal max": st.column_config.NumberColumn("% dal max", format="%.0f%%",
                help="Sconto rispetto al massimo di 52 settimane."),
            "Perf 1 anno": st.column_config.NumberColumn("1 anno", format="%.0f%%"),
            "Occasione": st.column_config.ProgressColumn("💎 Valore", min_value=0, max_value=100, format="%.0f",
                help="Qualità del business (pilastri pesati: Qualità 35% / Solidità 25% / Valutazione 25% / Crescita 15%) combinata con lo sconto dai massimi, e declassata se i fondamentali peggiorano."),
            "Prob. salita": st.column_config.NumberColumn("📈 Prob. salita", format="%.0f%%",
                help="Stima statistica (dai rendimenti storici, ~1 anno) della probabilità che il prezzo salga. NON è una previsione."),
            "Guadagno atteso": st.column_config.NumberColumn("🎯 Guadagno atteso", format="%+.1f%%",
                help="Stima del rendimento atteso (mediano) sull'orizzonte ~1 anno. Indicativo, non una previsione."),
            "Guadagno netto": st.column_config.NumberColumn("💶 Netto", format="%+.1f%%",
                help="Guadagno atteso al NETTO della tassa italiana 26% sulle plusvalenze. Indicativo."),
            "Rischio perdita": st.column_config.NumberColumn("📉 Rischio perdita", format="%.0f%%",
                help="Stima statistica della probabilità di perdere oltre il 15% (~1 anno). NON è una previsione."),
            "Affidabilità": st.column_config.TextColumn("📊 Affidabilità",
                help="Quanto è solida la stima: dipende da volatilità e lunghezza dello storico. 🟢 Alta · 🟡 Media · 🔴 Bassa (molto volatile)."),
            "Perché": st.column_config.TextColumn("Perché", width="large"),
        }

        render_opps(full_short, "short", "⚡ Breve periodo — rimbalzo tecnico",
                    "Titoli **ipervenduti** (RSI basso, spesso sotto la banda di Bollinger) ma con trend di fondo "
                    "ancora sano: storicamente più inclini a un rimbalzo. Orizzonte: settimane.", short_cfg)
        st.markdown("---")
        render_opps(full_long, "long", "🏛️ Lungo periodo — qualità in saldo",
                    "Aziende con **buoni fondamentali** (o ETF diversificati) scese parecchio **dai massimi**: "
                    "possibile occasione di valore. Orizzonte: anni.", long_cfg)
        st.caption("👀 **Come leggere:** la barra 🏅 è la convenienza complessiva (la tabella è ordinata da lì). "
                   "Per i dettagli (grafico, livelli, notizie) apri l'approfondimento di un titolo.")
    st.stop()

# ===========================================================================
# SEZIONE: IN OSSERVAZIONE — occasioni che il sistema segue verso la promozione
# ===========================================================================
if section.startswith("In osservazione"):
    page_header("In osservazione",
                "Le occasioni che il sistema sta seguendo verso un'eventuale promozione nel Monitoraggio.")
    st.caption("Qui vedi le occasioni **prima** che entrino nel Monitoraggio: è il posto per coglierle in "
               "anticipo. Tutte quelle trovate in «Occasioni di mercato» vengono osservate per una finestra "
               "(**breve: 3 giorni di Borsa**, **lungo: 7**). Al termine passano nel «Monitoraggio» **solo se "
               "la tesi regge**: prezzo risalito ≥2%, convenienza ancora alta (≥55) e non in calo e — sul lungo "
               "— fondamentali non peggiorati. Guarda **Rendimento** (quanto è già salita), **Tendenza** (se il "
               "segnale si rafforza) e **Mancano** (giorni alla valutazione): se una sta già salendo bene puoi "
               "seguirla a mano dalle «Occasioni» senza aspettare la promozione. Ordinate per giorni mancanti.")
    if fu.cloud_mode():
        st.caption("🤖 Aggiornate dal sistema autonomo sul server (ogni 2 ore dalle 8 alle 23, anche a PC spento).")

    _status = fu.observation_status()
    _tracked_now = fu.load_tracking()
    _obs_tutte = [s for s in _status if s.get("ticker") not in _tracked_now]
    _fqo = filtri_qualita("oss", "Si applicano agli ultimi valori registrati durante l'osservazione.")
    obs_all = [s for s in _obs_tutte
               if passa_qualita(s.get("reliab"), s.get("prob_gain"), s.get("prob_loss"),
                                s.get("last_conv"), _fqo)]
    _obs_escl = len(_obs_tutte) - len(obs_all)
    _obs_inc = sum(1 for s in obs_all
                   if qualita_incompleta(s.get("reliab"), s.get("prob_gain"), s.get("prob_loss"),
                                         s.get("last_conv"), _fqo))
    if _obs_escl or _obs_inc:
        st.caption((f"🎚️ **{_obs_escl}** nascoste dai filtri di qualità. " if _obs_escl else "")
                   + (f"⚠️ {_obs_inc} mostrate senza tutti i dati dei filtri (non ancora registrati)."
                      if _obs_inc else ""))
    _obs_key = lambda s: (s.get("remaining", 0), -(s.get("ret") or 0.0))
    obs_short = sorted([s for s in obs_all if s.get("kind") == "short"], key=_obs_key)
    obs_long = sorted([s for s in obs_all if s.get("kind") != "short"], key=_obs_key)
    _obs_cols = {
        "Azienda": st.column_config.TextColumn("Azienda", width="medium"),
        "Giorni osservata": st.column_config.NumberColumn("📅 Giorni", format="%d",
            help="Giorni da cui il sistema osserva questa occasione."),
        "Rendimento": st.column_config.NumberColumn("📈 Rendimento", format="%+.1f%%",
            help="Variazione del PREZZO dal primo giorno di osservazione. Negativo = sta ancora scendendo "
                 "(non verrà promossa finché non torna positivo)."),
        "Convenienza": st.column_config.ProgressColumn("🏅 Convenienza (saldo)", min_value=0, max_value=100, format="%d",
            help="Convenienza relativa alle occasioni dello scan (più alta = più a sconto/interessante dei pari). Ultima nota durante l'osservazione."),
        "Tendenza": st.column_config.TextColumn("🧭 Tendenza",
            help="Andamento della convenienza sui giorni osservati (mediana giornaliera, così un calo di mezza "
                 "giornata non conta): Δ punti dal 1° giorno e giorni consecutivi di salita tollerante."),
        "Mancano": st.column_config.NumberColumn("⏳ Mancano (gg)", format="%d",
            help="Giorni al termine della finestra (breve 3 / lungo 7); a 0 viene valutata per la promozione."),
    }

    def _trend_label(s):
        d = s.get("dconv", 0) or 0
        run = s.get("run", 0) or 0
        icon = "📈" if d >= 6 else "📉" if d <= -6 else "➡️"
        return f"{icon} {d:+.0f} ({run}g)"

    def _obs_table(items):
        if not items:
            st.caption("Nessuna occasione in osservazione in questa categoria.")
            return
        df_obs = pd.DataFrame([{
            "Ticker": s.get("ticker"), "Azienda": s.get("name", ""),
            "Giorni osservata": s.get("days", 0), "Rendimento": s.get("ret", 0.0),
            "Convenienza": s.get("last_conv"), "Tendenza": _trend_label(s),
            "Mancano": s.get("remaining", 0),
        } for s in items]).set_index("Ticker")
        st.dataframe(df_obs, use_container_width=True,
                     height=min(60 + 36 * len(items), 600), column_config=_obs_cols)

    if not obs_all:
        st.info("Nessuna occasione in osservazione al momento. Apri «Occasioni di mercato» per popolarla, "
                "oppure attendi il prossimo aggiornamento del sistema autonomo.")
    else:
        st.markdown(f"### ⚡ Breve termine — {len(obs_short)} in osservazione")
        _obs_table(obs_short)
        st.markdown(f"### 🏛️ Lungo termine — {len(obs_long)} in osservazione")
        _obs_table(obs_long)
    st.stop()

# ===========================================================================
# SEZIONE: IN ANTICIPO (PRE-SEGNALE) — entrare PRIMA della conferma
# ===========================================================================
if section.startswith("In anticipo"):
    page_header("In anticipo (pre-segnale)",
                "Le più solide tra le occasioni in osservazione: le vedi prima della promozione e decidi tu.")
    st.caption("Il sistema promuove un'occasione solo DOPO la conferma (finestra conclusa + rimbalzo ≥2%): "
               "prudente, ma spesso significa comprare quando parte del rimbalzo è già avvenuta. Qui vedi le "
               "candidate **prima**: segnale **anticipato e più rischioso** — il rimbalzo non è confermato e "
               "il prezzo può ancora scendere. Con «📌 Segui ora» la porti subito nel Monitoraggio al prezzo "
               "di adesso (scelta tua: non verrà mai rimossa in automatico).")
    if not fu.cloud_mode():
        try:
            fu.record_presignals()      # in locale registra/verifica il pre-segnale (sul cloud lo fa il job)
            fu.resolve_presignals()
        except Exception:
            pass

    # 📏 Affidabilità del pre-segnale: l'esito REALE dei segnali "solidi" registrati finora
    _pst = fu.presignal_stats()
    _aff = []
    for _k, _kl in (("short", "⚡ Breve"), ("long", "🏛️ Lungo")):
        _d = _pst.get(_k) or {}
        _pezzi = []
        for _lab, _titolo in (("d7", "dopo 7 giorni"), ("d30", "dopo 30 giorni")):
            _x = _d.get(_lab)
            if _x:
                _pezzi.append(f"{_titolo} **{_x['avg']:+.1f}%** ({_x['hit']}% positivi, {_x['n']} casi)")
        if _pezzi:
            _aff.append(f"**{_kl}**: " + " · ".join(_pezzi))
    if _aff:
        st.info("📏 **Quanto è affidabile il pre-segnale?** Esito reale dei segnali «solidi» registrati "
                "nei giorni scorsi:\n\n" + "\n\n".join(_aff))
    else:
        st.caption(f"📏 L'**affidabilità del pre-segnale** si sta misurando da sola: ogni giorno il sistema "
                   f"registra le candidate più solide ({_pst.get('n_rows', 0)} registrate finora) e dopo 7 e "
                   "30 giorni ne verifica l'esito reale. I primi numeri compariranno qui tra circa una settimana.")

    _tracked_pre = fu.load_tracking()
    try:
        _pre_cool = fu._load_exit_cooldown()
        pre_all = [s for s in fu.observation_status()
                   if s.get("ticker") and s["ticker"] not in _tracked_pre
                   and not fu._in_exit_cooldown(s["ticker"], _pre_cool)]
    except Exception:
        pre_all = []
    solide = fu.solid_presignals()      # stessi criteri del registro di affidabilità (coerenza)
    _watch_pre = fu.load_opp_watch()

    def _pre_card(s):
        """Scheda COMPLETA, identica a quelle del Monitoraggio: verdetto di tendenza, metriche con
        variazione da inizio osservazione, grafico con selettore del periodo. Al posto degli scatti
        del monitoraggio usa le OSSERVAZIONI registrate dal sistema (prezzo + convenienza)."""
        tk = s["ticker"]
        knd = s.get("kind", "short")
        wobs = [o for o in (_watch_pre.get(f"{knd}:{tk}") or {}).get("obs", []) if o.get("price")]
        first = wobs[0] if wobs else {}
        last = wobs[-1] if wobs else {}
        # pseudo-scatti nel formato del Monitoraggio → stesso verdetto di tendenza delle card normali
        psnaps = [{"date": o.get("date"), "price": o.get("price"), "convenienza": o.get("conv")}
                  for o in wobs]
        trend = fu.tracking_trend(psnaps)

        with st.container(border=True):
            tc1, tc2 = st.columns([4, 1])
            nm = s.get("name") or tk
            tc1.markdown(f"### {nm}  ·  `{tk}` 🔭")
            tc1.caption(f"{'⚡ Breve' if knd == 'short' else '🏛️ Lungo'} · pre-segnale (rimbalzo NON confermato) · "
                        f"osservata da **{s.get('days', 0)}** giorn{'o' if s.get('days') == 1 else 'i'} di Borsa "
                        f"su {s.get('window', '?')} (**mancano ~{s.get('remaining', '?')}** alla valutazione) · "
                        f"{len(wobs)} osservazion{'e' if len(wobs) == 1 else 'i'}")
            if tc2.button("📌 Segui ora", key=f"pre_track_{knd}_{tk}", use_container_width=True,
                          help="Ingresso ANTICIPATO: entra nel Monitoraggio al prezzo di adesso, "
                               "prima della conferma del rimbalzo (più rischio, prezzo più basso)."):
                fu.track_opportunity(tk, knd,
                                     note=f"📍 Ingresso anticipato (pre-segnale) il {datetime.date.today().isoformat()}: "
                                          f"scelto PRIMA della conferma del rimbalzo.")
                st.rerun()
            if tc2.button("📊 Analizza", key=f"pre_goto_{knd}_{tk}", use_container_width=True):
                st.session_state["ticker"] = tk
                st.session_state["_goto_section"] = "Analisi di un titolo"
                st.rerun()

            # Verdetto di tendenza (stesso riquadro del Monitoraggio)
            if trend:
                arrow_p = (f" · prezzo {trend['dprice']:+.1f}%" if trend["dprice"] is not None else "")
                st.markdown(
                    f"<div style='padding:8px 12px;border-radius:8px;background:{trend['color']}14;"
                    f"border-left:5px solid {trend['color']};margin-bottom:8px'>"
                    f"<b style='color:{trend['color']}'>{trend['emoji']} {trend['label']}</b> — "
                    f"convenienza {trend['dconv']:+.0f} punti{arrow_p} da inizio osservazione.</div>",
                    unsafe_allow_html=True)
            else:
                st.caption("📅 Servono almeno **2 giorni** di osservazioni per valutare la tendenza.")

            # Metriche attuali con variazione dalla prima osservazione (come nel Monitoraggio)
            m1, m2, m3, m4 = st.columns(4)
            price = last.get("price")
            dprice = (price / first["price"] - 1) * 100 if (price and first.get("price")) else None
            m1.metric("Prezzo", f"{price:,.2f}" if price else "n/d",
                      f"{dprice:+.1f}%" if dprice is not None else None)
            conv = s.get("last_conv")
            m2.metric("🏅 Convenienza", f"{conv:.0f}/100" if conv is not None else "n/d",
                      f"{s['dconv']:+.0f}" if s.get("dconv") is not None else None)
            occ = last.get("occ")
            docc = (occ - first["occ"]) if (occ is not None and first.get("occ") is not None) else None
            m3.metric("Occasione", f"{occ:.0f}/100" if occ is not None else "n/d",
                      f"{docc:+.0f}" if docc is not None else None)
            pg = last.get("prob_gain")
            m4.metric("📈 Prob. salita", f"{pg:.0f}%" if pg is not None else "n/d")

            # Grafico con selettore del periodo (identico al Monitoraggio)
            TPRE = {"Giorni": "track", "1 settimana": "5d", "1 mese": "1mo",
                    "6 mesi": "6mo", "1 anno": "1y", "Max": "max"}
            tsel = st.radio("Periodo del grafico", list(TPRE.keys()), index=0,
                            horizontal=True, key=f"preper_{knd}_{tk}",
                            help="«Giorni» mostra solo il periodo di osservazione; gli altri allargano lo storico del prezzo.")
            sel = TPRE[tsel]
            fig = go.Figure()
            x_min = None
            last_dt = None
            price_note = ""
            if sel == "track":
                # «Giorni» = il periodo di osservazione: prezzo E convenienza dalle osservazioni
                pp = [(pd.to_datetime(o["date"]), o["price"]) for o in wobs]
                if pp:
                    fig.add_trace(go.Scatter(x=[d for d, _ in pp], y=[v for _, v in pp], name="Prezzo",
                                             mode="lines+markers", line=dict(color="#0969da", width=2)))
                    x_min, last_dt = pp[0][0], pp[-1][0]
                    price_note = " (osservazioni del sistema, ~1/ora)"
                has_price = bool(pp)
            else:
                # periodi più ampi: storico di mercato (settimana → intraday ~1 ora; altri → daily)
                hc = chart_history(tk, sel)
                if not hc.empty and getattr(hc.index, "tz", None) is not None:
                    hc = hc.copy()
                    hc.index = hc.index.tz_localize(None)
                if not hc.empty:
                    fig.add_trace(go.Scatter(x=hc.index, y=hc["Close"], name="Prezzo",
                                             line=dict(color="#0969da", width=2)))
                    x_min, last_dt = hc.index.min(), hc.index[-1]
                    price_note = " (intraday ~1 ora)" if hc.attrs.get("intraday") else " (chiusura giornaliera)"
                has_price = not hc.empty
            # punti di convenienza: solo quelli dentro la finestra mostrata
            cs = [(pd.to_datetime(o["date"]), o["conv"]) for o in wobs
                  if o.get("conv") is not None
                  and (x_min is None or pd.to_datetime(o["date"]) >= x_min)]
            if cs:
                fig.add_trace(go.Scatter(
                    x=[d for d, _ in cs], y=[v for _, v in cs],
                    name="Convenienza", yaxis="y2", mode="lines+markers",
                    line=dict(color="#8250df", width=2), marker=dict(size=8)))
            fig.update_layout(
                height=300, margin=dict(t=10, b=10, l=10, r=10),
                legend=dict(orientation="h"), hovermode="x unified",
                yaxis=dict(title="Prezzo"),
                yaxis2=dict(title="Convenienza", overlaying="y", side="right",
                            range=[0, 100], showgrid=False))
            if not has_price and not cs:
                st.caption("Ancora nessun dato per il periodo scelto: le osservazioni si accumulano "
                           "man mano (un punto circa ogni ora mentre la borsa è aperta).")
            else:
                show_chart(fig, use_container_width=True)
                if last_dt is not None:
                    st.caption(f"📅 Ultimo prezzo: {last_dt.strftime('%d/%m/%Y %H:%M')}{price_note}")
            st.caption("👀 **Linea blu** = prezzo del titolo nel periodo scelto qui sopra. **Linea viola** = la "
                       "convenienza registrata mentre il sistema osserva il titolo (sale = il segnale migliora).")

    # --- Filtri: tipo, «solo le più solide», e i filtri di qualità condivisi ---
    _fpre = st.segmented_control(
        "Tipo di occasione", ["short", "long"], default="short",
        format_func=lambda k: "⚡ Breve periodo" if k == "short" else "🏛️ Lungo periodo",
        required=True, key="pre_kind_filter") or "short"
    _solo_solide = st.checkbox("Solo le più solide", value=True, key="pre_solo_solide",
                               help="Criteri del pre-segnale: convenienza ≥65 (l'ingresso in "
                                    "osservazione parte da 60), tendenza della convenienza non in calo, "
                                    "almeno 2 giorni di osservazione. Togli la spunta per vedere tutte "
                                    "le osservate.")
    _fq = filtri_qualita("pre", "I dati non ancora registrati non escludono nulla: qui sotto "
                                "trovi il conteggio delle righe con dati incompleti.")

    # Le candidate che hanno GIÀ FATTO il movimento vengono TOLTE dall'elenco, non spostate in una
    # sezione a parte: sono le stesse occasioni che si vedono già in «In osservazione», e mostrarle
    # in due posti contemporaneamente non aggiunge niente. Il fatto che siano già corse non è una
    # categoria da sfogliare, è un MOTIVO PER NON PROPORLE — e come tale si dichiara in una riga.
    _corse = {s["kind"] + ":" + s["ticker"]: _c for s in pre_all
              for _c in [fu.gia_corsa(_watch_pre.get(f"{s['kind']}:{s['ticker']}") or {}, s)] if _c}

    _base = [s for s in (solide if _solo_solide else pre_all) if s.get("kind") == _fpre]
    _escluse_corse = [s for s in _base if f"{s['kind']}:{s['ticker']}" in _corse]
    _base = [s for s in _base if f"{s['kind']}:{s['ticker']}" not in _corse]
    _items_pre = [s for s in _base
                  if passa_qualita(s.get("reliab"), s.get("prob_gain"), s.get("prob_loss"),
                                   s.get("last_conv"), _fq)]
    _incompl = sum(1 for s in _items_pre
                   if qualita_incompleta(s.get("reliab"), s.get("prob_gain"), s.get("prob_loss"),
                                         s.get("last_conv"), _fq))
    _items_pre.sort(key=lambda s: -(s.get("last_conv") or 0))

    st.markdown(f"## 🔭 {'Le più solide' if _solo_solide else 'Tutte le osservate'} — "
                f"{len(_items_pre)} su {len([s for s in pre_all if s.get('kind') == _fpre])}")
    st.caption("Ordinate dalla **più conveniente** alla meno. Clicca una riga per la scheda completa."
               + (f"  ⚠️ {_incompl} righe non hanno ancora tutti i dati dei filtri (si popolano coi "
                  "prossimi controlli) e restano visibili." if _incompl else ""))
    if _escluse_corse:
        _nomi = ", ".join(f"**{s['ticker']}**" for s in _escluse_corse[:8])
        st.caption(f"🏃 **{len(_escluse_corse)} non sono in elenco** perché hanno già fatto il "
                   f"movimento (risalite oltre l'8% da quando sono osservate, o già ritracciate dal "
                   f"loro massimo): {_nomi}"
                   + (f" e altre {len(_escluse_corse) - 8}" if len(_escluse_corse) > 8 else "")
                   + ". Entrare adesso vorrebbe dire comprarne la coda. Le trovi comunque in "
                     "«👀 In osservazione», dove il sistema continua a seguirle.")

    if not _items_pre:
        st.info("Nessuna candidata con questi filtri. Prova a togliere la spunta «Solo le più solide» "
                "o ad allentare i filtri di qualità.")
    else:
        _rows_pre = []
        for s in _items_pre:
            _t = fu.tracking_trend([{"date": o.get("date"), "price": o.get("price"),
                                     "convenienza": o.get("conv")}
                                    for o in (_watch_pre.get(f"{s['kind']}:{s['ticker']}") or {}).get("obs", [])
                                    if o.get("price")])
            if _t:
                _verso = ("📈 più conveniente" if _t["dconv"] >= 6 else
                          "📉 meno conveniente" if _t["dconv"] <= -6 else "➡️ stabile")
                _tend = f"{_verso} ({_t['dconv']:+.0f} punti)"
            else:
                _tend = "in attesa (servono 2 giorni)"
            _nm = s.get("name") or s["ticker"]
            _rows_pre.append({
                "Titolo": f"{_nm} · {s['ticker']}" if str(_nm).upper() != str(s["ticker"]).upper() else s["ticker"],
                "🏅 Convenienza": s.get("last_conv"),
                "Affidabilità": s.get("reliab") or "—",
                "📈 Salita": s.get("prob_gain"),
                "📉 Perdita": s.get("prob_loss"),
                "Prezzo": s.get("ret"),
                "Convenienza: come va": _tend,
                "Mancano": s.get("remaining"),
            })
        _tk_pre = [s["ticker"] for s in _items_pre]
        # Il contatore nella chiave serve a CHIUDERE la scheda: azzerare la nostra memoria non
        # bastava, perché la tabella continuava a riportare la stessa riga selezionata e la scheda si
        # riapriva subito. Cambiando la chiave la tabella nasce di nuovo, senza selezione — e la
        # stessa riga può essere ricliccata per riaprirla.
        _npre = st.session_state.get(f"pre_nonce_{_fpre}", 0)
        _evp = st.dataframe(
            pd.DataFrame(_rows_pre), use_container_width=True, hide_index=True,
            on_select="rerun", selection_mode="single-row",
            key=f"pretab_{_fpre}_{_npre}_{'|'.join(_tk_pre)}",
            column_config={
                "Titolo": st.column_config.TextColumn("Titolo", width="medium",
                    help="Clicca la riga per aprire la scheda completa."),
                "🏅 Convenienza": st.column_config.ProgressColumn("🏅 Convenienza", format="%d",
                    min_value=0, max_value=100, width="small",
                    help="Punteggio attuale di convenienza (l'ingresso in osservazione parte da 60)."),
                "Affidabilità": st.column_config.TextColumn("Affidabilità", width="small",
                    help="🟢 Alta / 🟡 Media / 🔴 Bassa: quanto è solida la stima. «—» = non ancora registrata."),
                "📈 Salita": st.column_config.NumberColumn("📈 Salita", format="%d%%", width="small",
                    help="Probabilità stimata che il prezzo salga. Stima statistica, non una previsione."),
                "📉 Perdita": st.column_config.NumberColumn("📉 Perdita", format="%d%%", width="small",
                    help="Probabilità stimata di una perdita rilevante (oltre il 15%)."),
                "Prezzo": st.column_config.NumberColumn("Prezzo", format="%+.1f%%", width="small",
                    help="Variazione del prezzo da inizio osservazione. Non è un tuo guadagno: non hai comprato."),
                "Convenienza: come va": st.column_config.TextColumn("Convenienza: come va", width="medium",
                    help="Come sta cambiando il PUNTEGGIO da inizio osservazione. NON è il prezzo: un titolo "
                         "può diventare più conveniente proprio perché il prezzo scende."),
                "Mancano": st.column_config.NumberColumn("Mancano", format="%d gg", width="small",
                    help="Giorni di Borsa che mancano alla valutazione per l'eventuale promozione."),
            })
        _sel_pre = []
        try:
            _ss = _evp["selection"] if isinstance(_evp, dict) else getattr(_evp, "selection", {})
            _sel_pre = list((_ss or {}).get("rows", []) or [])
        except Exception:
            _sel_pre = []
        _selkey_pre = f"pre_sel_{_fpre}"
        if _sel_pre and _sel_pre[0] < len(_tk_pre):
            st.session_state[_selkey_pre] = _tk_pre[_sel_pre[0]]
        _tks = st.session_state.get(_selkey_pre)
        _scelto = next((s for s in _items_pre if s["ticker"] == _tks), None)
        if _scelto:
            st.markdown("---")
            # `on_click` invece di controllare il valore del bottone: la funzione gira PRIMA che la
            # pagina venga ridisegnata, quindi la scheda si chiude al primo clic. Controllando il
            # valore del bottone servirebbe un giro in più, perché la decisione se disegnare la
            # scheda è già stata presa più in alto.
            def _chiudi_pre(_k=_selkey_pre, _n=_npre, _f=_fpre):
                st.session_state.pop(_k, None)
                st.session_state[f"pre_nonce_{_f}"] = _n + 1   # tabella nuova = niente selezione
            st.button("✖️ Chiudi la scheda", key=f"pre_close_{_fpre}", on_click=_chiudi_pre)
            _pre_card(_scelto)
        else:
            st.session_state.pop(_selkey_pre, None)
            st.caption("👆 **Clicca una riga** per aprire la scheda completa (grafico, andamento della "
                       "convenienza e il pulsante «📌 Segui ora»).")
    st.stop()

# ===========================================================================
# SEZIONE: MONITORAGGIO — segui le occasioni nel tempo
# ===========================================================================
if section.startswith("Monitoraggio"):
    page_header("Monitoraggio delle occasioni",
                "Segui nel tempo le occasioni scelte e decidi con calma quando comprare.")
    st.caption("Qui osservi nel tempo le occasioni che hai scelto di seguire (dalla sezione «Occasioni di mercato»). "
               "Ogni giorno che apri l'app viene registrato uno «scatto» dei valori: così vedi se il segnale si "
               "rafforza o si indebolisce **prima** di decidere se comprare.")
    st.caption("Strumento per seguire un'idea per più giorni con calma; non è un consiglio di acquisto. "
               "La storia si costruisce in avanti: un punto per ogni giorno in cui apri l'app.")

    # (La «Scheda voti» e la «Calibrazione delle probabilità» sono nella sezione «Scenari»,
    #  insieme agli altri strumenti di misura del sistema.)

    # --- 🧪 Validazione del sistema (backtest tecnico + verifica ML) — su richiesta, pesanti ---
    with st.expander("🧪 Validazione del sistema (backtest + verifica ML)", expanded=False):
        st.caption("Mette alla prova il sistema sui DATI STORICI (non sui soldi veri). Il **backtest** "
                   "ricostruisce le regole delle occasioni giorno per giorno usando solo i dati "
                   "disponibili fino a quel momento (walk-forward, niente 'senno di poi') e simula gli "
                   "acquisti, mostrando: quanti finiscono in positivo (**hit-rate**), il **guadagno medio "
                   "NETTO** (tassa 26%), il confronto col semplice **compra-e-tieni l'indice**, e la resa "
                   "per **fascia di convenienza** (verifica se la convenienza alta rende davvero di più). "
                   "La **verifica ML** controlla se un modello di machine learning batte i metodi semplici "
                   "(di norma no: i mercati sono ~imprevedibili). Sono pesanti → si avviano col pulsante. "
                   "Limite onesto: valida solo il ramo TECNICO/prezzo del breve (i fondamentali storici "
                   "non sono ricostruibili da fonti gratuite).")
        bcol1, bcol2 = st.columns(2)
        if bcol1.button("▶️ Backtest occasioni (breve)", key="run_backtest", use_container_width=True):
            with st.spinner("Backtest walk-forward in corso… (~1-2 min)"):
                try:
                    import backtest as _bt
                    st.session_state["_bt_res"] = _bt.run_backtest(horizon=21, max_tickers=25)
                except Exception as e:
                    st.session_state["_bt_res"] = {"errore": str(e)}
        if bcol2.button("▶️ Verifica ML vs metodi semplici", key="run_mlverify", use_container_width=True):
            with st.spinner("Verifica ML in corso… (~1-2 min, richiede scikit-learn)"):
                try:
                    import ml_verify as _mlv
                    st.session_state["_ml_res"] = _mlv.run_ml_verify()
                except Exception as e:
                    st.session_state["_ml_res"] = {"errore": str(e)}
        _btr = st.session_state.get("_bt_res")
        if _btr:
            if _btr.get("errore"):
                st.error("Backtest non riuscito: " + _btr["errore"])
            elif not _btr.get("n_trades"):
                st.info("Nessun trade simulato (dati insufficienti).")
            else:
                vb1, vb2, vb3 = st.columns(3)
                vb1.metric("Trade simulati", _btr["n_trades"])
                vb2.metric("In positivo", f"{_btr['hit_rate']}%")
                vb3.metric("Resa netta media", f"{_btr['avg_net']:+.2f}%")
                _bench = _btr.get("bench_avg")
                st.caption(f"Orizzonte {_btr['horizon']} gg di Borsa · mediana netta {_btr['median_net']:+.2f}%"
                           + (f" · compra-e-tieni indice {_bench:+.2f}%" if _bench is not None else ""))
                if _btr.get("by_band"):
                    st.dataframe(pd.DataFrame(_btr["by_band"]).set_index("banda"), use_container_width=True,
                                 column_config={
                                     "n": st.column_config.NumberColumn("Trade", format="%d"),
                                     "avg_net": st.column_config.NumberColumn("Resa netta media", format="%+.2f%%"),
                                     "hit": st.column_config.NumberColumn("In positivo", format="%d%%")})
                st.caption("Walk-forward: ogni ingresso usa solo i dati fino a quel giorno. Stima storica, non una promessa.")
        _mlr = st.session_state.get("_ml_res")
        if _mlr:
            if _mlr.get("errore"):
                st.error("Verifica ML non riuscita (scikit-learn installato?): " + _mlr["errore"])
            elif not _mlr.get("count"):
                st.info("Dati insufficienti per la verifica ML.")
            else:
                st.caption(f"Errore medio (MAE, più basso = meglio): ML {_mlr['ml_mae']}% · drift {_mlr['drift_mae']}% · "
                           f"naive {_mlr['naive_mae']}% — ML batte il naive in {_mlr['ml_beats_naive']}/{_mlr['count']} titoli.")
                (st.success if _mlr["verdict"].startswith("✅") else st.info)(_mlr["verdict"])
    st.markdown("---")

    tracked = fu.load_tracking()
    if not tracked:
        st.info("Non stai ancora monitorando nessuna occasione.\n\n"
                "Vai su **💎 Occasioni di mercato**, apri l'approfondimento di un titolo interessante e premi "
                "**📌 Segui nel tempo**. Tornerà qui, e da domani vedrai come si evolve.")
        st.stop()

    # Con il sistema sul server gli scatti li fa lui, ogni 2 ore dalle 8 alle 23 (turno.py). Rifarli a
    # ogni apertura costava più di un minuto (misurato: 76 s per 53 titoli) e faceva scrivere al PC
    # gli stessi dati che sta scrivendo il sistema. Il pulsante qui sotto li rifà subito, come prima.
    _ultimo_scatto = None
    if fu.cloud_mode():
        _ultimo_scatto = max((str((e.get("snapshots") or [{}])[-1].get("date") or "")
                              for e in tracked.values()), default="") or None
    else:
        with st.spinner("Aggiorno gli scatti di oggi…"):
            tracked = fu.auto_snapshot_tracked()

    cc1, cc2 = st.columns([1, 3])
    if cc1.button("🔄 Aggiorna ora", use_container_width=True,
                  help="Forza un nuovo scatto dei valori di oggi per tutti i titoli seguiti."):
        fu.get_history.clear()          # dati freschi
        fu.opportunity_row.clear()
        for tk in list(tracked):
            snap = fu.opportunity_snapshot(tk, tracked[tk].get("kind", "short"))
            if snap:
                fu.track_opportunity(tk, tracked[tk].get("kind", "short"), snapshot=snap)
        st.rerun()
    if _ultimo_scatto:
        cc2.caption(f"🤖 Ultimo scatto del sistema: **{_ultimo_scatto[8:10]}/{_ultimo_scatto[5:7]} "
                    f"{_ultimo_scatto[11:16]}** · il sistema li rifà ogni 2 ore, dalle 8 alle 23. "
                    "«Aggiorna ora» li rifà subito.")
    else:
        cc2.caption(f"Ultimo accesso: **{_now_rome().strftime('%d/%m %H:%M')}** · "
                    f"i dati gratuiti si rinnovano ~ogni 15 minuti.")

    def render_tracked(tk, entry):
        snaps = entry.get("snapshots", [])
        last = snaps[-1] if snaps else {}
        # Valori del giorno d'INGRESSO (congelati): il "primo scatto ancora in memoria" non è
        # l'ingresso, perché degli scatti si conservano solo le ultime settimane.
        ing = fu._ingresso(entry)
        nm = entry.get("name") or last.get("name") or tk
        kind = entry.get("kind", "short")
        kind_badge = "⚡ Breve" if kind == "short" else "🏛️ Lungo"
        try:
            d0 = datetime.date.fromisoformat(entry.get("added", ""))
            giorni = fu._trading_days_between(entry.get("added", ""), fu._today_iso(), tk)
        except Exception:
            giorni = len(snaps) - 1
        trend = fu.tracking_trend(snaps, ing.get("conv"), ing.get("price"))

        with st.container(border=True):
            tc1, tc2 = st.columns([4, 1])
            auto_tag = " 🤖" if entry.get("auto") else ""
            tc1.markdown(f"### {nm}  ·  `{tk}`{auto_tag}")
            origine = "aggiunta automatica" if entry.get("auto") else "aggiunta manuale"
            tc1.caption(f"{kind_badge} · {origine} · seguito da **{max(giorni,0)}** giorn{'o' if giorni==1 else 'i'} di Borsa "
                        f"(dal {entry.get('added','?')}) · {len(snaps)} scatt{'o' if len(snaps)==1 else 'i'}")
            if tc2.button("🗑️ Smetti", key=f"untrack_{tk}", use_container_width=True):
                fu.untrack_opportunity(tk)
                st.rerun()

            # Verdetto di tendenza
            if trend:
                arrow_p = (f" · prezzo {trend['dprice']:+.1f}%" if trend["dprice"] is not None else "")
                st.markdown(
                    f"<div style='padding:8px 12px;border-radius:8px;background:{trend['color']}14;"
                    f"border-left:5px solid {trend['color']};margin-bottom:8px'>"
                    f"<b style='color:{trend['color']}'>{trend['emoji']} {trend['label']}</b> — "
                    f"convenienza {trend['dconv']:+.0f} punti{arrow_p} da quando lo segui.</div>",
                    unsafe_allow_html=True)
            else:
                st.caption("📅 Servono almeno **2 giorni** di scatti per valutare la tendenza. Riapri l'app domani.")

            # Avviso sul lato PERDITA (per le auto-promosse è il preavviso di una rimozione)
            if entry.get("warn"):
                st.markdown(
                    f"<div style='padding:6px 10px;border-radius:8px;background:#cf222e14;"
                    f"border-left:5px solid #cf222e;margin-bottom:8px'>⚠️ <b>Attenzione:</b> "
                    f"{entry['warn']}.</div>", unsafe_allow_html=True)
            # Avviso sul lato GUADAGNO: ha già dato quello che doveva dare
            _inc = entry.get("incasso") or {}
            if _inc:
                _extra = ""
                if _inc.get("max") is not None and _inc.get("giu_dal_max") is not None:
                    _extra = (f" · massimo toccato <b>{_inc['max']:,.2f}</b>"
                              + (f" il {str(_inc.get('max_date'))[:10]}" if _inc.get("max_date") else "")
                              + f", da lì {_inc['giu_dal_max']:+.1f}%")
                st.markdown(
                    f"<div style='padding:6px 10px;border-radius:8px;background:#1a7f3714;"
                    f"border-left:5px solid #1a7f37;margin-bottom:8px'>💰 <b>Da valutare per "
                    f"l'incasso:</b> {_inc.get('motivo')}{_extra}.<br>"
                    f"<span style='font-size:0.85em'>Il sistema non vende e non toglie l'occasione: "
                    f"non sa quanto hai comprato, quindi la scelta resta tua.</span></div>",
                    unsafe_allow_html=True)

            # Metriche attuali con variazione dal GIORNO D'INGRESSO
            def _delta(curr, prev):
                if curr is None or prev is None:
                    return None
                return curr - prev
            m1, m2, m3, m4 = st.columns(4)
            price = last.get("price")
            dprice = None
            if price and ing.get("price"):
                dprice = (price / ing["price"] - 1) * 100
            m1.metric("Prezzo", f"{price:,.2f}" if price else "n/d",
                      f"{dprice:+.1f}%" if dprice is not None else None,
                      help="Variazione dal giorno in cui l'occasione è entrata nel Monitoraggio."
                           + ("" if ing.get("sicuro") else
                              " ⚠️ Il prezzo d'ingresso di questa occasione non è ancora stato "
                              "verificato: la variazione parte dal controllo più vecchio in memoria."))
            conv = last.get("convenienza")
            dc = _delta(conv, ing.get("conv"))
            m2.metric("🏅 Convenienza", f"{conv:.0f}/100" if conv is not None else "n/d",
                      f"{dc:+.0f}" if dc is not None else None)
            pg = last.get("prob_gain")
            m3.metric("📈 Prob. salita", f"{pg:.0f}%" if pg is not None else "n/d")
            pl = last.get("prob_loss")
            m4.metric("📉 Rischio perdita", f"{pl:.0f}%" if pl is not None else "n/d")

            rsi = last.get("rsi")
            dd = last.get("dd_high")
            rel = last.get("reliab")
            extra = []
            if rsi is not None:
                extra.append(f"RSI **{rsi:.0f}**")
            if dd is not None:
                extra.append(f"**{dd:.0f}%** dal massimo")
            if rel:
                extra.append(f"affidabilità {rel}")
            if extra:
                st.caption(" · ".join(extra))

            # --- 💶 LA MIA SOGLIA: pareggio e prezzo di vendita calcolati dai TUOI numeri ---
            # (Le simulazioni hanno mostrato che con importi piccoli la commissione fissa domina:
            # €1 su €30 = +3,3% solo per pareggiare. Qui lo vedi subito, e imposti una soglia TUA.)
            if price:
                ci1, ci2, ci3, ci4 = st.columns([1.2, 1, 0.7, 1])
                amt = ci1.number_input("💶 Importo da investire (€)", min_value=0.0, value=30.0, step=10.0,
                                       key=f"amt_{tk}",
                                       help="Quanto investiresti su questo titolo. Con importi piccoli le "
                                            "commissioni fisse pesano molto: il pareggio qui sotto lo mostra.")
                fee = ci2.number_input("Commissione per operazione (€)", min_value=0.0, value=1.0, step=0.5,
                                       key=f"fee_{tk}",
                                       help="Quanto ti costa UN ordine. Un'operazione completa ne paga due "
                                            "(comprare e vendere), e il calcolo qui sotto le conta entrambe. "
                                            "Es. 1 € per ordine = 2 € per andata e ritorno.")
                gmode = ci3.radio("Obiettivo", ["€", "%"], horizontal=True, key=f"goalmode_{tk}",
                                  help="Il guadagno netto desiderato: in euro o in % dell'importo.")
                if gmode == "€":
                    goal = ci4.number_input("Netto desiderato (€)", min_value=0.0, value=2.0, step=0.5,
                                            key=f"goal_{tk}")
                    desired_net = goal
                else:
                    goalp = ci4.number_input("Netto desiderato (%)", min_value=0.0, value=5.0, step=1.0,
                                             key=f"goalp_{tk}")
                    desired_net = amt * goalp / 100.0
                lv = fu.personal_levels(price, amt, fee, desired_net)
                if lv:
                    st.markdown(f"⚖️ Pareggio: **{lv['break_even']:,.2f}** (+{lv['be_pct']:.1f}% solo per "
                                f"coprire le commissioni)"
                                + (f" · 🎯 per **€{desired_net:,.2f} netti** serve **{lv['target']:,.2f}** "
                                   f"(+{lv['target_pct']:.1f}%)" if lv.get("target") else ""))
                    st.caption("Tassa 26% solo sui guadagni; oscillazione del cambio ignorata "
                               "(trascurabile rispetto alle commissioni su importi piccoli).")
                    sb1, sb2 = st.columns([1, 3])
                    if lv.get("target") and sb1.button("🔔 Avvisami a questa soglia", key=f"savetgt_{tk}",
                                                       use_container_width=True,
                                                       help="Salva la soglia: il sistema ti manda una notifica sul "
                                                            "telefono quando il prezzo la raggiunge."):
                        fu.set_my_target(tk, lv["target"])
                        st.rerun()
                    if entry.get("my_target_price"):
                        sb2.caption(f"🔔 Soglia salvata: **{entry['my_target_price']:,.2f}** "
                                    f"(dal {entry.get('my_target_set', '?')}) — una notifica sul telefono ti avvisa al raggiungimento.")
                        if sb2.button("Rimuovi soglia", key=f"deltgt_{tk}"):
                            fu.set_my_target(tk, None)
                            st.rerun()
            # L'SMA50 resta solo come INFO di potenziale: nei test venderci ha PEGGIORATO i risultati.
            tgt_now = last.get("target")
            if tgt_now and price:
                pot = (tgt_now / price - 1) * 100
                st.caption(f"ℹ️ Media 50 giorni ≈ {tgt_now:,.2f} ({pot:+.1f}% da qui): livello **indicativo** "
                           f"del potenziale di rimbalzo. **Non usarla come livello di vendita**: nei test, "
                           f"vendere lì ha peggiorato i risultati (taglia i guadagni migliori).")

            # Grafico: prezzo reale + convenienza accumulata (asse destro) + livelli.
            # Periodo selezionabile: dai giorni di monitoraggio fino al massimo storico.
            TPER = {"Giorni": "track", "1 settimana": "5d", "1 mese": "1mo",
                    "6 mesi": "6mo", "1 anno": "1y", "Max": "max"}
            tsel = st.radio("Periodo del grafico", list(TPER.keys()), index=0,
                            horizontal=True, key=f"trackper_{tk}",
                            help="«Giorni» mostra solo da quando hai iniziato a seguire il titolo; gli altri allargano lo storico del prezzo.")
            sel = TPER[tsel]
            fig = go.Figure()
            x_min = None
            last_dt = None
            price_note = ""
            if sel == "track":
                # «Giorni» = da quando segui il titolo: prezzo E convenienza dai NOSTRI snapshot
                # (registrati ~ogni ora con il prezzo live), così condividono la stessa griglia
                # temporale e la linea del prezzo non è un punto isolato del daily.
                try:
                    start = pd.to_datetime(entry.get("added")) if entry.get("added") else None
                except Exception:
                    start = None
                pp = [(pd.to_datetime(s["date"]), s["price"]) for s in snaps
                      if s.get("price") is not None
                      and (start is None or pd.to_datetime(s["date"]) >= start)]
                if pp:
                    fig.add_trace(go.Scatter(x=[d for d, _ in pp], y=[v for _, v in pp], name="Prezzo",
                                             mode="lines+markers", line=dict(color="#0969da", width=2)))
                    x_min, last_dt = pp[0][0], pp[-1][0]
                    price_note = " (snapshot del monitoraggio, ~1/ora)"
                has_price = bool(pp)
            else:
                # periodi più ampi: storico di mercato (settimana → intraday ~1 ora; altri → daily)
                hc = chart_history(tk, sel)
                if not hc.empty and getattr(hc.index, "tz", None) is not None:
                    hc = hc.copy()
                    hc.index = hc.index.tz_localize(None)
                if not hc.empty:
                    fig.add_trace(go.Scatter(x=hc.index, y=hc["Close"], name="Prezzo",
                                             line=dict(color="#0969da", width=2)))
                    x_min, last_dt = hc.index.min(), hc.index[-1]
                    price_note = " (intraday ~1 ora)" if hc.attrs.get("intraday") else " (chiusura giornaliera)"
                has_price = not hc.empty
            # punti di convenienza: solo quelli dentro la finestra mostrata
            cs = [(pd.to_datetime(s["date"]), s["convenienza"]) for s in snaps
                  if s.get("convenienza") is not None
                  and (x_min is None or pd.to_datetime(s["date"]) >= x_min)]
            if cs:
                fig.add_trace(go.Scatter(
                    x=[d for d, _ in cs], y=[v for _, v in cs],
                    name="Convenienza", yaxis="y2", mode="lines+markers",
                    line=dict(color="#8250df", width=2), marker=dict(size=8)))
            tgt, stp = last.get("target"), last.get("stop")
            if tgt:
                fig.add_hline(y=tgt, line=dict(color="#1a7f37", dash="dash", width=1),
                              annotation_text="🎯 bersaglio", annotation_position="top left")
            if stp:
                fig.add_hline(y=stp, line=dict(color="#cf222e", dash="dash", width=1),
                              annotation_text="🛑 stop", annotation_position="bottom left")
            if entry.get("my_target_price"):
                fig.add_hline(y=entry["my_target_price"], line=dict(color="#8250df", dash="dot", width=1.4),
                              annotation_text="🔔 mia soglia", annotation_position="top right")
            fig.update_layout(
                height=300, margin=dict(t=10, b=10, l=10, r=10),
                legend=dict(orientation="h"), hovermode="x unified",
                yaxis=dict(title="Prezzo"),
                yaxis2=dict(title="Convenienza", overlaying="y", side="right",
                            range=[0, 100], showgrid=False))
            if not has_price and not cs:
                st.caption("Ancora nessun dato per il periodo scelto: la storia si costruisce man mano "
                           "(un punto circa ogni ora mentre la borsa è aperta).")
            else:
                show_chart(fig, use_container_width=True)
                if last_dt is not None:
                    st.caption(f"📅 Ultimo prezzo: {last_dt.strftime('%d/%m/%Y %H:%M')}{price_note}")
            st.caption("👀 **Linea blu** = prezzo del titolo nel periodo scelto qui sopra. **Linea viola** = la convenienza "
                       "registrata mentre il sistema osserva il titolo (sale = il segnale migliora). "
                       "Verde = bersaglio, rossa = stop.")

            # Nota personale + scorciatoia all'analisi
            nc1, nc2 = st.columns([4, 1])
            note = nc1.text_input("📝 Nota personale", value=entry.get("note", ""),
                                  key=f"note_{tk}", placeholder="es. aspetto RSI sotto 30 / attendo trimestrale")
            if note != entry.get("note", ""):
                fu.set_tracking_note(tk, note)
            if nc2.button("📊 Analizza", key=f"goto_{tk}", use_container_width=True):
                st.session_state["ticker"] = tk
                st.session_state["_goto_section"] = "Analisi di un titolo"
                st.rerun()

    # Ordine (richiesta utente): prima le PIÙ CONVENIENTI (ultima convenienza nota, decrescente),
    # a parità di convenienza per affidabilità (🟢 prima di 🟡 prima di 🔴), poi per anzianità.
    def _mon_sort_key(item):
        tk, e = item
        snaps = e.get("snapshots") or []
        conv = next((s.get("convenienza") for s in reversed(snaps)
                     if s.get("convenienza") is not None), None)
        rel = (snaps[-1].get("reliab") if snaps else "") or ""
        rel_rank = 0 if "Alta" in rel else (1 if "Media" in rel else 2)
        return (-(conv if conv is not None else -1), rel_rank,
                str(e.get("added") or "9999-99-99"), tk)

    # Gli avvisi si ricalcolano dal vivo (senza chiamate di rete) per mostrarli aggiornati. ATTENZIONE:
    # il job RIMUOVE davvero le occasioni auto-promosse quando l'avviso persiste (subito, se il motivo
    # è lo stop), quindi questa vista non è solo informativa: è il preavviso di una rimozione.
    for _tk, _e in tracked.items():
        _w = fu.monitoring_warn(_e, _tk)      # col ticker: usa il calendario di Borsa GIUSTO (es. Milano)
        if _w:
            _e["warn"] = _w
        else:
            _e.pop("warn", None)
        _p = fu.presa_profitto(_e, _tk)       # lato GUADAGNO: ha già dato quello che doveva dare?
        if _p:
            _e["incasso"] = _p
        else:
            _e.pop("incasso", None)
    exit_items = sorted([(tk, e) for tk, e in tracked.items() if e.get("warn")], key=_mon_sort_key)
    profit_items = sorted([(tk, e) for tk, e in tracked.items()
                           if e.get("incasso") and not e.get("warn")], key=_mon_sort_key)
    _in_salute = [(tk, e) for tk, e in tracked.items() if not e.get("warn")]
    short_items = sorted([(tk, e) for tk, e in _in_salute if e.get("kind") == "short"], key=_mon_sort_key)
    long_items = sorted([(tk, e) for tk, e in _in_salute if e.get("kind") != "short"], key=_mon_sort_key)

    # l'avviso in forma corta sta nel motore: lo stesso testo esce anche nell'app del telefono
    _warn_breve = fu.avviso_breve

    def _riga_tabella(tk, entry):
        """Una riga della tabella riassuntiva del Monitoraggio. Usa gli stessi valori della scheda
        (ultimo controllo + valori d'ingresso congelati) così tabella e scheda non mostrano mai
        numeri diversi."""
        snaps = entry.get("snapshots", []) or []
        last = snaps[-1] if snaps else {}
        ing = fu._ingresso(entry)
        price, base = last.get("price"), ing.get("price")
        conv = next((s.get("convenienza") for s in reversed(snaps)
                     if s.get("convenienza") is not None), None)
        trend = fu.tracking_trend(snaps, ing.get("conv"), ing.get("price"))
        if trend:
            verso = ("📈 più conveniente" if trend["dconv"] >= 6 else
                     "📉 meno conveniente" if trend["dconv"] <= -6 else "➡️ stabile")
            tend = f"{verso} ({trend['dconv']:+.0f} punti)"
        else:
            tend = "in attesa (servono 2 giorni)"
        nome = entry.get("name") or last.get("name") or tk
        etichetta = f"{nome} · {tk}" if str(nome).upper() != str(tk).upper() else str(tk)
        return {
            "Titolo": etichetta + (" 🤖" if entry.get("auto") else ""),
            "🏅 Convenienza": conv,
            "Affidabilità": last.get("reliab") or "—",
            "📈 Salita": last.get("prob_gain"),
            "📉 Perdita": last.get("prob_loss"),
            "Prezzo": ((price / base - 1) * 100) if (price and base) else None,
            "Convenienza: come va": tend,
            "Avvisi": _warn_breve(entry.get("warn"), entry, price),
        }

    # I VALORI delle opzioni sono chiavi stabili ("short"/"long"/"exit"/"profit") e i contatori stanno
    # solo nell'etichetta: se un conteggio cambia, la vista scelta NON si resetta. Di partenza si apre
    # la prima vista che ha qualcosa dentro (chi segue solo titoli di lungo non trova una pagina vuota).
    _VISTE = ["short", "long", "exit", "profit"]
    _ITEMS = {"short": short_items, "long": long_items, "exit": exit_items, "profit": profit_items}
    _LBL = {"short": f"⚡ Breve periodo ({len(short_items)})",
            "long": f"🏛️ Lungo periodo ({len(long_items)})",
            "exit": f"🚪 Candidate all'uscita ({len(exit_items)})",
            "profit": f"💰 Da incassare ({len(profit_items)})"}
    _def_view = next((k for k in _VISTE if _ITEMS[k]), "short")
    _vkey = st.segmented_control(
        "Quali occasioni vedere", _VISTE, default=_def_view,
        format_func=lambda k: _LBL[k], required=True, key="mon_view",
        help="Quattro viste sulle stesse occasioni seguite: rimbalzo di breve periodo, qualità in "
             "saldo di lungo periodo, quelle che stanno dando segnali di indebolimento, e quelle che "
             "hanno già dato quello che dovevano dare (da valutare per l'incasso).") or _def_view
    _fqm = filtri_qualita("mon", "Si applicano ai valori dell'ultimo controllo registrato.")

    def _qual_di(entry):
        """Ultimi valori di qualità di un'occasione seguita (dall'ultimo scatto)."""
        _sn = entry.get("snapshots") or []
        _lt = _sn[-1] if _sn else {}
        _cv = next((s.get("convenienza") for s in reversed(_sn)
                    if s.get("convenienza") is not None), None)
        return _lt.get("reliab"), _lt.get("prob_gain"), _lt.get("prob_loss"), _cv

    _items_tutti = _ITEMS[_vkey]

    # Nelle viste «uscita» e «incasso» il tipo NON è dato dalla vista: serve un sotto-filtro dedicato.
    if _vkey in ("exit", "profit") and _items_tutti:
        _ne_s = sum(1 for _, e in _items_tutti if e.get("kind") == "short")
        _ne_l = len(_items_tutti) - _ne_s
        _ef_lbl = {"tutte": f"Tutte ({len(_items_tutti)})",
                   "short": f"⚡ Breve ({_ne_s})", "long": f"🏛️ Lungo ({_ne_l})"}
        _ef = st.segmented_control("Di che tipo", ["tutte", "short", "long"], default="tutte",
                                   format_func=lambda k: _ef_lbl[k], required=True, key="exit_kind",
                                   help="Le candidate all'uscita arrivano da entrambi i comparti: "
                                        "qui scegli se vederle tutte insieme o divise per tipo.") or "tutte"
        if _ef != "tutte":
            _items_tutti = [(tk, e) for tk, e in _items_tutti
                            if (e.get("kind") == "short") == (_ef == "short")]

    _items = [(tk, e) for tk, e in _items_tutti if passa_qualita(*_qual_di(e), _fqm)]
    _esclusi = len(_items_tutti) - len(_items)
    _incompleti = sum(1 for _, e in _items if qualita_incompleta(*_qual_di(e), _fqm))

    if _vkey == "exit":
        st.caption("Occasioni che stanno **smettendo di esserlo** (sotto lo stop, in perdita da troppo, "
                   "o dati fermi/possibile delisting). **Compaiono solo qui**: sono state tolte dalle "
                   "tabelle Breve e Lungo, così là restano soltanto quelle in salute. Il sistema le rimuove "
                   "da solo **soltanto** se aggiunte automaticamente (🤖): per la perdita prolungata e i "
                   "dati fermi serve che il segnale persista alcuni giorni (~4 breve / ~10 lungo), mentre "
                   "**sotto lo stop e sopra il 90% di perdita la rimozione è immediata** — un livello di "
                   "prezzo è già la sua conferma, e aspettare farebbe uscire molto più in basso. Quelle "
                   "scelte da te restano finché non premi 🗑️ Smetti nella scheda.")
    elif _vkey == "profit":
        st.caption("Occasioni che **hanno già dato quello che dovevano dare**: bersaglio raggiunto, la "
                   "tua soglia personale raggiunta, oppure un guadagno che si sta sgonfiando dal massimo "
                   "toccato (oltre 8% giù per il breve, 15% per il lungo). **Il sistema non vende e non "
                   "le rimuove**: non sa quanto hai comprato davvero, quindi la decisione resta tua. "
                   "Serviva perché prima esistevano quattro modi di segnalare una perdita e nessuno di "
                   "segnalare che era il momento di incassare: sui titoli seguiti il guadagno massimo "
                   "toccato è stato in media 3,6 punti più alto di quello attuale.")
    else:
        st.caption("Ordinate dalla **più conveniente** alla meno. Qui ci sono **solo le occasioni in "
                   "salute**: quelle con un avviso sono raccolte in «🚪 Candidate all'uscita»."
                   + (f" (ora sono **{len(exit_items)}**)" if exit_items else "")
                   + " Ricorda: «più conveniente» riguarda il **punteggio**, non il prezzo — un titolo può "
                     "diventare più conveniente proprio perché il prezzo scende.")
    if _esclusi or _incompleti:
        st.caption((f"🎚️ **{_esclusi}** nascoste dai filtri di qualità. " if _esclusi else "")
                   + (f"⚠️ {_incompleti} mostrate senza tutti i dati dei filtri (non ancora registrati)."
                      if _incompleti else ""))

    if not _items:
        if _vkey == "exit":
            if exit_items:
                st.info("Nessuna candidata all'uscita di questo tipo (o con questi filtri di qualità). "
                        "Prova «Tutte» qui sopra.")
            else:
                st.success("✅ Nessuna al momento: tutte le occasioni che segui sono in salute.")
        else:
            st.info("Nessuna occasione di questo tipo. Ne trovi di nuove in «💎 Occasioni di mercato».")
    else:
        _df_mon = pd.DataFrame([_riga_tabella(tk, e) for tk, e in _items])
        _tickers = [tk for tk, _ in _items]
        # La chiave contiene i titoli NELL'ORDINE mostrato: se l'ordine cambia la selezione decade,
        # così la riga selezionata non punta mai al titolo sbagliato. La scheda aperta resta comunque
        # visibile perché ricordiamo il TICKER scelto (sotto), non il numero di riga.
        # Il contatore serve a chiudere la scheda: vedi la nota nella sezione «In anticipo».
        _nmon = st.session_state.get(f"mon_nonce_{_vkey}", 0)
        _ev = st.dataframe(
            _df_mon, use_container_width=True, hide_index=True,
            on_select="rerun", selection_mode="single-row",
            key=f"montab_{_vkey}_{_nmon}_{'|'.join(_tickers)}",
            column_config={
                "Titolo": st.column_config.TextColumn(
                    "Titolo", width="medium",
                    help="Clicca la riga per aprire la scheda completa. 🤖 = aggiunta dal sistema."),
                "🏅 Convenienza": st.column_config.ProgressColumn(
                    "🏅 Convenienza", format="%d", min_value=0, max_value=100, width="small",
                    help="Punteggio 0-100 di quanto il titolo è a sconto rispetto alla PROPRIA storia "
                         "(sconto, ipervenduto, qualità). Non è confrontabile con la colonna Convenienza "
                         "della pagina «Occasioni», che confronta i titoli fra loro."),
                "Affidabilità": st.column_config.TextColumn(
                    "Affidabilità", width="small",
                    help="Quanto è solida la stima: 🟢 Alta / 🟡 Media / 🔴 Bassa "
                         "(dipende da volatilità e lunghezza dello storico disponibile)."),
                "📈 Salita": st.column_config.NumberColumn(
                    "📈 Salita", format="%d%%", width="small",
                    help="Probabilità stimata che il prezzo sia più alto tra circa un mese (occasioni di "
                         "breve) o tra circa un anno (occasioni di lungo). Stima statistica, non una previsione."),
                "📉 Perdita": st.column_config.NumberColumn(
                    "📉 Perdita", format="%d%%", width="small",
                    help="Probabilità stimata di una perdita rilevante (oltre il 15%) sullo stesso periodo."),
                "Prezzo": st.column_config.NumberColumn(
                    "Prezzo", format="%+.1f%%", width="small",
                    help="Variazione del PREZZO dal giorno in cui l'occasione è entrata nel "
                         "Monitoraggio a oggi. Il prezzo d'ingresso viene conservato a parte, quindi "
                         "resta corretto anche per le occasioni seguite da mesi. Non è un tuo "
                         "guadagno: non hai comprato."),
                "Convenienza: come va": st.column_config.TextColumn(
                    "Convenienza: come va", width="medium",
                    help="Come sta cambiando il PUNTEGGIO di convenienza da quando la segui (tra parentesi "
                         "i punti guadagnati o persi). NON è il prezzo: un titolo può diventare più "
                         "conveniente proprio perché il prezzo scende."),
                "Avvisi": st.column_config.TextColumn(
                    "Avvisi", width="medium",
                    help="«🎯 soglia raggiunta» = il prezzo ha toccato la tua soglia personale. I segnali "
                         "di indebolimento (⚠️) si vedono nella vista «🚪 Candidate all'uscita»."),
            })
        _righe_sel = []
        try:
            _sel_state = _ev["selection"] if isinstance(_ev, dict) else getattr(_ev, "selection", {})
            _righe_sel = list((_sel_state or {}).get("rows", []) or [])
        except Exception:
            _righe_sel = []
        # Memorizziamo il TICKER: la scelta sopravvive a un riordino (la chiave dipende dall'ordine,
        # quindi quando l'indice è leggibile è per forza riferito all'ordine corrente = sempre corretto).
        _selkey = f"mon_sel_{_vkey}"
        if _righe_sel and _righe_sel[0] < len(_tickers):
            st.session_state[_selkey] = _tickers[_righe_sel[0]]
        _tk_sel = st.session_state.get(_selkey)
        if _tk_sel and _tk_sel in tracked and _tk_sel in _tickers:
            st.markdown("---")
            # `on_click`: vedi la nota nella sezione «In anticipo» — chiude al primo clic.
            def _chiudi_mon(_k=_selkey, _n=_nmon, _v=_vkey):
                st.session_state.pop(_k, None)
                st.session_state[f"mon_nonce_{_v}"] = _n + 1   # tabella nuova = niente selezione
            st.button("✖️ Chiudi la scheda", key=f"closecard_{_vkey}", on_click=_chiudi_mon)
            render_tracked(_tk_sel, tracked[_tk_sel])
        else:
            st.session_state.pop(_selkey, None)
            st.caption("👆 **Clicca una riga** della tabella per aprire la scheda completa del titolo "
                       "(grafico, soglia personale, nota e comandi).")
    st.stop()

# ===========================================================================
# SEZIONE: PORTAFOGLIO — acquisti reali con guadagno/perdita
# ===========================================================================
if section.startswith("Portafoglio"):
    page_header("Il mio portafoglio",
                "I tuoi acquisti reali: guadagno/perdita in tempo reale e consigli su quando vendere.")
    st.caption("Registra gli acquisti che hai fatto davvero (titolo, quantità, prezzo) e vedi in tempo reale "
               "il guadagno/perdita. Puoi impostare un **bersaglio** e uno **stop**: l'app ti avvisa quando vengono toccati.")
    st.caption("Strumento di monitoraggio personale, non collegato a nessun conto o broker: "
               "i dati li inserisci tu a mano.")

    with st.expander("➕ Aggiungi un acquisto", expanded=not fu.load_portfolio()):
        st.caption("Inserisci **quanti soldi** hai investito: il sistema ricava da solo prezzo attuale e quantità, "
                   "e registra **data e ora**. 👉 Inseriscilo **subito dopo l'acquisto**, così il prezzo coincide col tuo.")
        with st.form("add_pos", clear_on_submit=True):
            pf1, pf2, pf3 = st.columns([2, 2, 2])
            p_tk = pf1.text_input("Titolo / marchio (ticker)", placeholder="es. AAPL, ENI.MI").strip().upper()
            p_amt = pf2.number_input("Soldi investiti (€)", min_value=0.0, step=50.0, value=0.0, format="%.2f",
                                     help="Quanti EURO hai messo su questo titolo. Per i titoli in dollari/altra "
                                          "valuta la quantità di azioni viene calcolata convertendo l'importo al cambio.")
            p_hor = pf3.radio("Orizzonte", ["⚡ Breve termine", "🏛️ Lungo termine"], index=1,
                              help="«Breve» = scommessa di rimbalzo (incassare presto). «Lungo» = investimento da tenere; "
                                   "il consulente di vendita è più paziente.")
            pf4, pf5, pf6 = st.columns(3)
            p_tgt = pf4.number_input("Vendi a +% (opzionale)", min_value=0.0, step=1.0, value=0.0, format="%.0f",
                                     help="Bersaglio di guadagno: es. 20 = avvisami a +20%.")
            p_stp = pf5.number_input("Stop a −% (opzionale)", min_value=0.0, step=1.0, value=0.0, format="%.0f",
                                     help="Limite di perdita: es. 10 = avvisami a −10%.")
            p_note = pf6.text_input("Nota (opzionale)", placeholder="es. rimbalzo, dividendo")
            submitted = st.form_submit_button("➕ Aggiungi al portafoglio", use_container_width=True)
            if submitted:
                if p_tk and p_amt > 0:
                    pos = fu.add_position_by_amount(
                        p_tk, p_amt, target_pct=(p_tgt or None), stop_pct=(p_stp or None),
                        note=p_note, horizon=("breve" if p_hor.endswith("Breve termine") else "lungo"))
                    if pos:
                        st.success(f"Aggiunto: **{p_amt:,.2f}** di **{p_tk}** a {pos['buy_price']:.2f} "
                                   f"(≈ {pos['qty']:.4f} quote) il {pos['datetime']}.")
                        st.rerun()
                    else:
                        st.error(f"Non riesco a recuperare il prezzo attuale di **{p_tk}**. "
                                 "Controlla il ticker (Milano: aggiungi `.MI`) e riprova tra poco.")
                else:
                    st.error("Inserisci almeno **titolo** e **soldi investiti** (maggiore di zero).")

    pf_fee = st.number_input("Commissioni per operazione (€)", min_value=0.0, value=1.0, step=0.5, key="pf_fee",
                             help="Costo di compravendita sottratto dal guadagno netto, oltre alla tassa del 26% "
                                  "sulla plusvalenza. Imposta quello del tuo broker.")
    with st.spinner("Calcolo il valore attuale…"):
        rows, totals = fu.portfolio_view(fee=pf_fee)

    if not rows:
        st.info("Portafoglio vuoto. Aggiungi il tuo primo acquisto qui sopra.")
        st.stop()

    # --- Totali (convertiti in EUR, valuta base) — lordo e NETTO (tassa 26% + commissioni) ---
    mt1, mt2, mt3, mt4 = st.columns(4)
    mt1.metric("Investito (€)", f"{totals['cost']:,.2f}")
    mt2.metric("Valore attuale (€)", f"{totals['value']:,.2f}")
    d_gross = f"{totals['pnl_pct']:+.1f}%" if totals.get("pnl_pct") is not None else None
    mt3.metric("G/P lordo (€)", f"{totals['pnl']:+,.2f}", d_gross)
    d_net = f"{totals['net_pnl_pct']:+.1f}%" if totals.get("net_pnl_pct") is not None else None
    mt4.metric("G/P netto (€)", f"{totals['net_pnl']:+,.2f}", d_net,
               help="Quanto ti resterebbe vendendo ora: dopo la tassa del 26% sulla plusvalenza e le commissioni.")
    st.caption(f"💰 **Netto** = lordo − **€ {totals['tax']:,.2f}** di tassa (26% sulla plusvalenza, solo se in utile) "
               f"− **€ {totals['fee_total']:,.2f}** di commissioni → vendendo ora incasseresti **€ {totals['net_value']:,.2f}**. "
               "Stima: la tassa è calcolata per singola posizione (non compensa le minusvalenze).")
    ccys = totals.get("currencies", [])
    if len(ccys) > 1:
        st.caption("💱 Totali convertiti in **EUR** (valuta base) — posizioni in: "
                   + ", ".join(ccys) + ". Cambi aggiornati ~1 volta l'ora. "
                   "I valori per riga restano nella valuta del titolo (vedi colonna «Valuta»).")
    else:
        st.caption(f"Totali in **EUR**. Tutte le posizioni sono in {ccys[0] if ccys else 'EUR'}.")
    if not totals.get("complete", True):
        st.caption("ℹ️ Alcune posizioni sono escluse dal totale: manca il prezzo aggiornato o il "
                   "tasso di cambio (per Londra `.L` i prezzi sono spesso in pence — verifica a mano).")

    # --- Avvisi target/stop ---
    alerts = [r for r in rows if r["status"]]
    for r in alerts:
        if "target" in r["status"]:
            st.success(f"🎯 **{r['ticker']}** ha raggiunto il bersaglio ({r['target']:.2f}) — prezzo {r['price']:.2f}. Valuta se vendere.")
        else:
            st.error(f"🛑 **{r['ticker']}** ha toccato lo stop ({r['stop']:.2f}) — prezzo {r['price']:.2f}. Valuta se uscire.")

    # --- Tabella posizioni ---
    dfp = pd.DataFrame([{
        "Ticker": r["ticker"], "Orizz.": "⚡" if r["horizon"] == "breve" else "🏛️",
        "Valuta": r.get("ccy", ""),
        "Investito": r["amount"], "Quando": r["datetime"], "Prezzo acq.": r["buy_price"],
        "Q.tà": r["qty"], "Prezzo ora": r["price"], "Valore": r["value"],
        "G/P": r["pnl"], "G/P %": r["pnl_pct"],
        "Tassa 26%": r.get("tax_eur"), "G/P netto": r.get("net_eur"), "Netto %": r.get("net_pct"),
        "Stato": r["status"] or "—",
    } for r in rows]).set_index("Ticker")
    st.dataframe(dfp, use_container_width=True, column_config={
        "Orizz.": st.column_config.TextColumn("Orizz.", help="⚡ breve termine · 🏛️ lungo termine"),
        "Valuta": st.column_config.TextColumn("Valuta", help="Valuta di quotazione del titolo. Tassa e netto sono in EUR."),
        "Investito": st.column_config.NumberColumn("Investito (nativo)", format="%.2f"),
        "Quando": st.column_config.TextColumn("Acquisto (data e ora)"),
        "Prezzo acq.": st.column_config.NumberColumn("Prezzo acq.", format="%.2f"),
        "Q.tà": st.column_config.NumberColumn("Q.tà", format="%.4f"),
        "Prezzo ora": st.column_config.NumberColumn("Prezzo ora", format="%.2f"),
        "Valore": st.column_config.NumberColumn("Valore", format="%.2f"),
        "G/P": st.column_config.NumberColumn("G/P lordo", format="%+.2f"),
        "G/P %": st.column_config.NumberColumn("G/P % lordo", format="%+.1f%%"),
        "Tassa 26%": st.column_config.NumberColumn("Tassa 26% (€)", format="%.2f",
            help="26% sulla plusvalenza (solo se in utile), in EUR."),
        "G/P netto": st.column_config.NumberColumn("G/P netto (€)", format="%+.2f",
            help="Guadagno dopo tassa del 26% e commissioni — quanto incassi vendendo ora."),
        "Netto %": st.column_config.NumberColumn("Netto %", format="%+.1f%%"),
    })

    # --- 🔔 Consigli di vendita ---
    st.markdown("### Consigli di vendita")
    st.caption("Per ogni titolo il sistema valuta **se conviene incassare ora**, in base a bersaglio, stop, "
               "trailing stop (calo dal massimo toccato), ipercomprato e trend. **Non prevede il futuro** e non "
               "garantisce il massimo guadagno: è un aiuto a non farsi scappare un buon momento e a tagliare le perdite.")
    if fu.cloud_mode():
        st.caption("📲 Quando un titolo passa a «🔔 Valuta la vendita», ricevi anche una **notifica sul telefono** (il sistema "
                   "controlla alcune volte al giorno, anche a PC spento).")
    with st.spinner("Valuto i titoli…"):
        positions = fu.load_portfolio()
        advices = [(p, fu.sell_advice(p)) for p in positions]
    order = {"sell": 0, "watch": 1, "hold": 2}
    for p, adv in sorted(advices, key=lambda x: order.get(x[1]["verdict"], 3)):
        colore = {"sell": "#cf222e", "watch": "#9a6700", "hold": "#1a7f37"}[adv["verdict"]]
        gp = f"{adv['gain_pct']:+.1f}%" if adv["gain_pct"] is not None else "n/d"
        hor = "⚡ breve" if str(p.get("horizon", "lungo")).startswith("breve") else "🏛️ lungo"
        st.markdown(
            f"<div style='padding:8px 12px;border-radius:8px;background:{colore}14;"
            f"border-left:5px solid {colore};margin-bottom:6px'>"
            f"<b style='color:{colore}'>{adv['emoji']} {p.get('ticker')} — {adv['label']}</b> "
            f"<span style='color:#a9b1ba'>· {hor} · guadagno attuale {gp}</span></div>",
            unsafe_allow_html=True)
        for motivo in adv["reasons"]:
            st.markdown(f"<div style='margin-left:14px;color:#c9d1d9;font-size:0.9em'>↳ {motivo}</div>",
                        unsafe_allow_html=True)
    st.caption("⚠️ Spunti automatici, non consigli di investimento. La decisione finale è sempre tua.")

    # --- Rimozione posizioni ---
    st.markdown("###### Gestisci le posizioni")
    for r in rows:
        rc1, rc2 = st.columns([5, 1])
        gp = f"{r['pnl']:+,.2f} ({r['pnl_pct']:+.1f}%)" if r["pnl_pct"] is not None else "n/d"
        rc1.markdown(f"**{r['ticker']}** · {r['amount']:,.2f} investiti il {r['datetime']} "
                     f"(≈ {r['qty']:.4f} quote a {r['buy_price']:.2f}) · G/P: {gp}")
        if rc2.button("🗑️ Togli", key=f"rmpos_{r['index']}", use_container_width=True):
            fu.remove_position(r["index"])
            st.rerun()
    st.stop()

# ===========================================================================
# SEZIONE: SCENARI — quanto avrei guadagnato e quale timing rende di più
# ===========================================================================
if section.startswith("Scenari"):
    page_header("Scenari",
                "Quanto avresti guadagnato con le occasioni reali, e quale momento di acquisto/vendita rende di più.")
    st.caption("Tutti gli strumenti di **misura** del sistema in un posto solo. In alto le due scelte "
               "che valgono per tutte le schede (tipo di occasione e filtri), poi la scheda da aprire.")
    if not fu.cloud_mode():
        try:
            fu.update_track_record()    # in locale aggiorna i rendimenti reali (sul cloud lo fa il job)
            fu.resolve_forecasts()      # previsioni mature (per la calibrazione)
            fu.resolve_scenarios()      # celle mature degli scenari
            fu.completa_passaggi()      # i valori veri di ogni cambio di sezione
        except Exception:
            pass

    # =======================================================================
    # sezione per ciascun momento d'acquisto (le regole di vendita a confronto a parità d'acquisto),
    # poi il calendario e gli strumenti di misura. Le due scelte in cima alla pagina (tipo di
    # occasione e filtri) valgono per tutte, e sono UNA sola impostazione: così passando da una
    # sezione all'altra si confrontano sempre gli stessi insiemi di occasioni.
    _TABS = {"riepilogo": "📋 Riepilogo",
             "s1_osservazione": "1️⃣ Entra in osservazione",
             "s2_anticipo": "2️⃣ Entra in «In anticipo»",
             "s3_fine_osservazione": "3️⃣ Fine osservazione (senza il 2%)",
             "s4_monitoraggio": "4️⃣ Entra in monitoraggio (col 2%)",
             "s5_fine_verifica": "5️⃣ Dopo la verifica",
             "calendario": "📅 Calendario",
             "confronti": "⚖️ Effetto dei filtri",
             "voti": "📊 Scheda voti", "lettera": "🎬 Seguendo il sistema"}
    # la scheda «Metodo in ombra» si e' spostata nella sezione «Metodi di selezione»
    if "scen_tab" in st.session_state and st.session_state["scen_tab"] not in _TABS:
        del st.session_state["scen_tab"]
    if "_goto_tab" in st.session_state:
        st.session_state["scen_tab"] = st.session_state.pop("_goto_tab")
    _stab = st.segmented_control("Che cosa vuoi guardare", list(_TABS.keys()), default="riepilogo",
                                 format_func=lambda k: _TABS[k], required=True,
                                 key="scen_tab") or "riepilogo"

    # SCELTE COMUNI A TUTTE LE SCHEDE — prima il tipo di occasione, subito sotto i filtri.
    # Stanno qui fuori di proposito: cambiare scheda non deve far ripartire da capo la selezione,
    # e due schede che mostrano gli stessi dati con filtri diversi sarebbero un modo perfetto per
    # farsi ingannare da soli.
    # =======================================================================
    _skind = st.segmented_control(
        "Tipo di occasione", ["short", "long"], default="short",
        format_func=lambda k: "⚡ Breve periodo" if k == "short" else "🏛️ Lungo periodo",
        required=True, key="scen_kind",
        help="Cambia anche gli orizzonti di vendita: il breve si valuta a 1 settimana e 1 mese, "
             "il lungo a 1 mese e 1 anno.") or "short"
    # LE VARIANTI («senza il +2%», «senza nessuna attesa») NON stanno più qui. Ognuna riguarda un
    # solo momento d'acquisto, e messa in cima alla pagina sembrava valere per tutte le schede:
    # ora ciascuna sta dentro la sotto-sezione su cui agisce, e «come fa adesso» non è un bottone
    # perché è semplicemente il comportamento normale quando la variante è spenta.
    _svar = "reale"

    _minrel, _minpg, _maxpl, _mincv = filtri_qualita(
        "scen", "Applicati alla qualità del segnale **al momento dell'acquisto**: risponde a "
                "«e se avessi comprato solo le occasioni migliori?». Valgono per tutte le schede "
                "qui sotto — tranne «🎯 Quali indicatori funzionano», che per misurarli deve "
                "guardarle tutte.")

    # --- 💶 I miei importi: il guadagno in euro di ogni scenario si aggiorna DA SOLO ---
    with st.container(border=True):
        mi1, mi2 = st.columns(2)
        sim_amt = mi1.number_input("💶 Investo per occasione (€)", min_value=1.0, value=30.0, step=10.0,
                                   key="sim_amt",
                                   help="Quanto metteresti su OGNI occasione: il guadagno in euro di "
                                        "ogni casella si ricalcola subito, senza premere niente.")
        sim_fee = mi2.number_input("Commissione per ordine (€)", min_value=0.0, value=1.0, step=0.5,
                                   key="sim_fee",
                                   help="Quanto costa UN ordine. Comprare e vendere sono due ordini, "
                                        "e il conto li considera entrambi.")
        _pareggio = fu.pareggio_pct(sim_amt, sim_fee)

    # =======================================================================
    # LE SCHEDE, una di fianco all'altra
    # =======================================================================
    # LE SCHEDE, nell'ordine in cui si guardano: prima il riepilogo di tutti gli scenari, poi una
    st.markdown("---")

    _sells = fu.SCENARIO_SELLS_PER_TIPO[_skind]
    _et = fu.SCENARIO_ETICHETTE
    _COL_BUY = {"osservazione": "#8b5cd6", "anticipo": "#3987e5",
                "promozione": "#d95926", "conferma": "#199e70"}
    _COL_SELL = {"bersaglio": "#c2185b", "soglia": "#c2185b", "7g": "#0277bd",
                 "30g": "#ef6c00", "365g": "#5e35b1"}
    _COL_SCEN = {"s1_osservazione": "#8b5cd6", "s2_anticipo": "#3987e5",
                 "s3_fine_osservazione": "#0f9b8e", "s4_monitoraggio": "#d95926",
                 "s5_fine_verifica": "#199e70"}

    # =======================================================================
    # UNA SOTTO-SEZIONE PER MOMENTO D'ACQUISTO
    # Perché una funzione sola e quattro schede: le quattro sezioni devono rispondere alla stessa
    # domanda («comprando in QUESTO momento, quale regola di vendita rende di più?») con gli stessi
    # numeri calcolati allo stesso modo. Scritte quattro volte a mano diventerebbero quattro
    # versioni leggermente diverse, ed è il modo più semplice di ritrovarsi con due schede che si
    # contraddicono.
    # I FILTRI sono quelli condivisi in cima alla pagina, ma applicati AI NUMERI DI QUESTO MOMENTO
    # (vedi valori_momento nel motore): filtrare «compro a inizio osservazione» con la probabilità
    # di salita misurata alla promozione userebbe un'informazione che quel giorno non c'era.
    # =======================================================================
    # UNA SOTTO-SEZIONE PER SCENARIO D'ACQUISTO — cinque, e ognuno aggiunge UNA condizione al
    # precedente. È questo che rende leggibile il confronto: passando dal terzo al quarto cambia
    # solo il rimbalzo del 2%, dal quarto al quinto solo l'attesa della verifica.
    # ACCANTO A OGNI RENDIMENTO C'È SEMPRE QUANTE OCCASIONI AVREBBI COMPRATO, perché è metà della
    # risposta: un rendimento più alto su un decimo delle occasioni può valere meno in totale, e
    # senza quel numero la percentuale più alta sembra sempre la scelta migliore.
    # =======================================================================
    def _rendi_scenario(_ch):
        _sd = fu.scenari_diario(_skind, _minpg, _maxpl, _mincv, sim_amt, sim_fee)
        _sc = next((x for x in _sd["scenari"] if x["chiave"] == _ch), None)
        if _sc is None:
            st.info("Scenario non disponibile.")
            return
        st.markdown(f"## {_sc['nome']}")
        st.caption(f"Rispetto allo scenario precedente **{_sc['aggiunge']}**.")
        if _ch == "s2_anticipo":
            st.info("ℹ️ **«In anticipo» non è una tappa del percorso, è una vetrina.** È l'elenco "
                    "delle occasioni già in osservazione che in quel momento hanno convenienza "
                    "almeno 65. Quindi questo scenario non compra *prima* degli altri: compra "
                    "**solo le più convenienti**, appena lo diventano. È una selezione travestita "
                    "da momento, e sui dati tiene circa una occasione su cinque.")

        _tot, _n = _sc["n_totali"], _sc["n_passano"]
        if not _tot:
            st.info("⏳ **Nessuna occasione ancora a verbale per questo momento.** Il diario degli "
                    "eventi è appena entrato in funzione: si riempie da solo a ogni giro del "
                    "sorvegliante, e i risultati compaiono man mano che maturano (una settimana per "
                    "la prima colonna, un mese per la seconda).")
            return
        st.caption(f"**{_n}** occasioni comprate su {_tot} a verbale."
                   + (f"  ℹ️ Escluse **{_sc['n_senza_dato']}** che non hanno i numeri di qualità "
                      f"**di questo momento**: senza il dato non si può dire che fossero fra le "
                      f"migliori." if _sc["n_senza_dato"] else ""))

        _cols = st.columns(len(_sd["vendite"]))
        for _i, _sk in enumerate(_sd["vendite"]):
            _c = _sc["celle"].get(_sk)
            with _cols[_i]:
                with st.container(border=True):
                    st.markdown(f"**{_et.get(_sk, _sk)}**")
                    if not _c:
                        st.caption("⏳ Nessun risultato ancora maturo a questo orizzonte.")
                        continue
                    _sol, _ = solidita_campione(_c["n"], _c["giornate"])
                    st.metric("Caso tipico", f"{_c['med']:+.2f}%")
                    _col = "#1a7f37" if (_c["netto_medio"] or 0) > 0 else "#cf222e"
                    st.markdown(f"<div style='color:{_col};font-weight:600;font-size:1.05rem'>"
                                f"{_c['netto_medio']:+.2f} € in tasca</div>", unsafe_allow_html=True)
                    st.caption(f"su **{_c['n']} occasioni comprate** · in tutto "
                               f"**{_c['netto_tot']:+.2f} €**  \n{_c['hit']}% sono salite · in utile "
                               f"**{_c['in_utile']} su {_c['n']}**  \n{_sol}")

        _serie = [(sk, _sc["casi"].get(sk) or []) for sk in _sd["vendite"]]
        _serie = [(sk, p) for sk, p in _serie if p]
        if _serie:
            st.markdown("##### 📈 Il guadagno accumulato, regola di vendita per regola di vendita")
            _perg = st.segmented_control(
                "Periodo del grafico", list(PERIODI_GRAFICO.keys()), default="tutto",
                format_func=lambda k: PERIODI_GRAFICO[k], required=True, key="graf_periodo",
                help="Vale solo per il grafico: i numeri nei riquadri restano su tutte le "
                     "occasioni comprate.") or "tutto"
            _fig = go.Figure()
            for _sk, _pts in _serie:
                _pts = filtra_periodo(_pts, _perg, campo="data")
                if not _pts:
                    continue
                _cum, _xs, _ys, _tx = 0.0, [], [], []
                for p in sorted(_pts, key=lambda x: x["data"]):
                    _nn = fu.net_eur(p["ret"], sim_amt, sim_fee)
                    if _nn is None:
                        continue
                    _cum += _nn
                    _xs.append(p["data"])
                    _ys.append(round(_cum, 2))
                    _tx.append(f"{p['ticker']}: {p['ret']:+.2f}% → {_nn:+.2f} €")
                _fig.add_trace(go.Scatter(x=_xs, y=_ys, mode="lines+markers",
                                          name=_et.get(_sk, _sk), text=_tx,
                                          hovertemplate="%{text}<br>in tasca: %{y:+.2f} €<extra></extra>",
                                          line=dict(color=_COL_SELL.get(_sk), width=2.5)))
            if _fig.data:
                _fig.add_hline(y=0, line=dict(color="gray", width=1, dash="dash"))
                _fig.update_layout(height=340, margin=dict(t=10, b=10, l=10, r=10),
                                   legend=dict(orientation="h"), hovermode="x unified",
                                   yaxis_title="Quanto ti resta in tasca (€)")
                show_chart(_fig, use_container_width=True)
            else:
                st.info(f"⏳ Nessuna operazione nel periodo scelto ({PERIODI_GRAFICO[_perg].lower()}).")

            _sk_sel = st.selectbox("Quale vendita vuoi vedere nel dettaglio",
                                   [sk for sk, _ in _serie], key=f"det_{_ch}",
                                   format_func=lambda k: _et.get(k, k))
            _casi = _sc["casi"].get(_sk_sel) or []
            st.dataframe(pd.DataFrame([{
                "Titolo": p["ticker"], "Comprata il": p["data"], "Prezzo": p.get("prezzo"),
                "Conv.": p.get("conv"), "Salita": p.get("prob_gain"), "Perdita": p.get("prob_loss"),
                "Rendimento": p["ret"],
                f"Su €{sim_amt:,.0f}": fu.net_eur(p["ret"], sim_amt, sim_fee),
            } for p in sorted(_casi, key=lambda p: -p["ret"])])
                .astype({c: "float64" for c in ("Conv.", "Salita", "Perdita")}, errors="ignore")
                .set_index("Titolo"), use_container_width=True, column_config={
                    "Comprata il": st.column_config.TextColumn("Comprata il",
                        help="Il giorno di QUESTO momento d'acquisto: è la data a cui si "
                             "riferiscono convenienza, salita e perdita di questa riga."),
                    "Prezzo": st.column_config.NumberColumn("Prezzo per azione", format="%.2f"),
                    "Conv.": st.column_config.NumberColumn(format="%d"),
                    "Salita": st.column_config.NumberColumn("📈 Salita", format="%d%%"),
                    "Perdita": st.column_config.NumberColumn("📉 Perdita", format="%d%%"),
                    "Rendimento": st.column_config.NumberColumn(format="%+.2f%%"),
                    f"Su €{sim_amt:,.0f}": st.column_config.NumberColumn(
                        f"Su €{sim_amt:,.0f} (netti)", format="%+.2f €")})

    if _stab == "riepilogo":
        st.markdown("## 📋 Tutti gli scenari a confronto")
        st.caption("Cinque momenti in cui comprare, e ognuno aggiunge **una condizione sola** al "
                   "precedente: così il confronto fra due righe vicine dice esattamente quanto vale "
                   "quella condizione. Accanto a ogni rendimento c'è **quante occasioni avresti "
                   "comprato**, perché è metà della risposta.")

        _imb = fu.imbuto_occasioni(_skind)
        st.markdown("### L'imbuto: quante occasioni arrivano a ciascuna tappa")
        if not _imb["episodi"]:
            st.info("⏳ **Il diario degli eventi è appena entrato in funzione, quindi l'imbuto è "
                    "vuoto.** Si riempie da solo a ogni giro del sorvegliante: ogni occasione che "
                    "entra in osservazione lascia una traccia, e da lì in avanti ogni passaggio "
                    "viene messo a verbale con i valori di quel momento.")
        else:
            st.dataframe(pd.DataFrame([{
                "Tappa": t["nome"], "Quante occasioni": t["quante"],
                "Passa": (f"{t['passa_pct']}%" if t["passa_pct"] is not None else "—"),
            } for t in _imb["tappe"]]), use_container_width=True, hide_index=True)
            st.caption("La colonna «Passa» è la percentuale che arriva a quella tappa partendo "
                       "dall'ingresso in osservazione: dice quale condizione blocca di più.")

        st.markdown("### I cinque scenari, uno sotto l'altro")
        _sd = fu.scenari_diario(_skind, _minpg, _maxpl, _mincv, sim_amt, sim_fee)
        _righe = []
        for _sc in _sd["scenari"]:
            _r = {"Scenario": _sc["nome"], "Comprate": _sc["n_passano"]}
            for _sk in _sd["vendite"]:
                _c = _sc["celle"].get(_sk)
                _r[_et.get(_sk, _sk)] = (
                    f"{_c['med']:+.2f}%  ·  {_c['netto_medio']:+.2f} €  ({_c['n']})" if _c
                    else "⏳ in attesa")
            _righe.append(_r)
        st.dataframe(pd.DataFrame(_righe), use_container_width=True, hide_index=True)
        st.caption(f"In ogni casella: **caso tipico** · **quanto resta in tasca** per operazione "
                   f"con €{sim_amt:,.0f} e €{sim_fee:,.2f} di commissione · **(quante occasioni)**. "
                   f"La colonna «Comprate» è quante ne compreresti in tutto con i filtri attivi: "
                   f"guarda sempre quella insieme al rendimento, perché un rendimento più alto su "
                   f"poche occasioni può valere meno in totale.")
        if _sd["filtri_attivi"]:
            st.info("🎚️ **I filtri sono attivi, e agiscono nel momento giusto.** Per ogni scenario, "
                    "«solo le migliori» guarda la convenienza e le probabilità **registrate quando "
                    "quell'acquisto sarebbe avvenuto** — non quelle di oggi e non quelle di un altro "
                    "passaggio. È l'unico modo di rispondere davvero a «e se avessi comprato solo le "
                    "migliori»: giudicare con quello che si sapeva quel giorno.")
        st.caption("👆 Apri una sotto-sezione qui sopra per il dettaglio di un singolo scenario: le "
                   "regole di vendita a confronto, il grafico del guadagno e le singole operazioni.")

        # --- TUTTI GLI SCENARI NELLO STESSO GRAFICO ---------------------------------------------
        # Una linea per scenario, per confrontarli a parità di regola di vendita. Serve perché la
        # tabella dice quanto rende ognuno ma non fa vedere COME ci arriva: una linea che sale piano
        # e sempre è un'altra cosa da una che sale per due colpi di fortuna.
        st.markdown("### Tutti gli scenari nello stesso grafico")
        _gc1, _gc2 = st.columns([1.2, 1])
        with _gc1:
            _vend_g = st.segmented_control(
                "Vendendo", list(_sd["vendite"]), default=_sd["vendite"][0],
                format_func=lambda k: _et.get(k, k), required=True, key="graf_vendita",
                help="Cambia la regola di vendita per tutte e cinque le linee insieme.") \
                or _sd["vendite"][0]
        with _gc2:
            # DUE SCALE, perché sono due domande diverse e con una sola si sbaglia. Col totale, uno
            # scenario che compra 500 occasioni domina tutti gli altri anche se rende meno per
            # operazione — ed è la risposta giusta a «quanto mi resta in tasca». Con la media si
            # confronta la qualità dei momenti a parità di numero di operazioni.
            _scala = st.segmented_control(
                "Cosa mostra la linea", ["totale", "media"], default="totale",
                format_func=lambda k: ("Totale in tasca" if k == "totale"
                                       else "Media per operazione"),
                required=True, key="graf_scala") or "totale"

        _fig_t = go.Figure()
        for _sc in _sd["scenari"]:
            _pts = sorted(_sc["casi"].get(_vend_g) or [], key=lambda p: p["data"])
            if not _pts:
                continue
            _cum, _xs, _ys, _tx = 0.0, [], [], []
            for _i, _p in enumerate(_pts, 1):
                _nn = fu.net_eur(_p["ret"], sim_amt, sim_fee)
                if _nn is None:
                    continue
                _cum += _nn
                _xs.append(_p["data"])
                _ys.append(round(_cum / _i if _scala == "media" else _cum, 2))
                _tx.append(f"{_p['ticker']}: {_p['ret']:+.2f}% → {_nn:+.2f} €")
            _fig_t.add_trace(go.Scatter(x=_xs, y=_ys, mode="lines+markers",
                                        name=f"{_sc['nome']} ({len(_pts)})", text=_tx,
                                        hovertemplate="%{text}<br>%{y:+.2f} €<extra></extra>",
                                        line=dict(color=_COL_SCEN.get(_sc["chiave"]), width=2.4)))
        if _fig_t.data:
            _fig_t.add_hline(y=0, line=dict(color="gray", width=1, dash="dash"))
            _fig_t.update_layout(height=380, margin=dict(t=10, b=10, l=10, r=10),
                                 legend=dict(orientation="h"), hovermode="x unified",
                                 yaxis_title=("Media per operazione (€)" if _scala == "media"
                                              else "Totale in tasca (€)"))
            show_chart(_fig_t, use_container_width=True)
            if _scala == "totale":
                st.caption("Fra parentesi, nella legenda, quante occasioni compone ogni linea. Con "
                           "questa scala **il numero domina**, ed è giusto: uno scenario che compra "
                           "dieci volte più occasioni arriva molto più in basso o più in alto anche "
                           "a parità di rendimento per operazione. È la risposta a «quanto mi resta "
                           "in tasca alla fine». Passa a «media per operazione» per confrontare "
                           "invece la qualità dei cinque momenti.")
            else:
                st.caption("Con questa scala il numero di occasioni non conta più: si vede quale "
                           "momento d'acquisto rende meglio per **ogni singola operazione**. "
                           "Attenzione però: un momento che rende meglio per operazione può "
                           "lasciarti meno in tasca in totale, se compra dieci volte meno "
                           "occasioni. Sono due domande diverse, ed è per questo che ci sono due "
                           "scale.")
        else:
            st.info("⏳ Il grafico d'insieme compare quando almeno uno scenario ha risultati maturi "
                    "con questa regola di vendita. La vendita «alla soglia» matura a 30 giorni "
                    "dall'acquisto (un anno per il lungo periodo), quindi è l'ultima ad apparire.")

    elif _stab.startswith("s") and _stab[1:2].isdigit():
        _rendi_scenario(_stab)
        if _stab == "s2_anticipo":
            st.markdown("---")
            # LA VERSIONE ESEGUIBILE di questo scenario: parte dal registro delle candidate e conta
            # anche quelle mai promosse, quindi non ha selezione fatta col senno del poi.
            st.markdown("## 🔭 La versione eseguibile: comprando TUTTE le candidate")
            st.caption("Ogni volta che un'occasione entra nella sezione «In anticipo», il sistema mette "
                       "a verbale il **prezzo di quel giorno**. Qui si guarda come sono andate **tutte** "
                       "quelle candidate nei giorni successivi — comprese quelle che poi non sono mai "
                       "state promosse. È la strategia che avresti potuto eseguire davvero: compro "
                       "tutto quello che compare lì, senza sapere quali verranno promosse.")
            _an = fu.scenari_anticipo(_skind, _minpg, _maxpl, _mincv, sim_amt, sim_fee)
            if not _an["n"]:
                if _an["filtri_attivi"] and _an["n_registrate"]:
                    st.warning(f"🎚️ Con questi filtri non passa nessuna candidata. "
                               f"Registrate in tutto: **{_an['n_registrate']}**.")
                    _cp = _an["copertura"]
                    st.caption(f"Nota: la probabilità di salita è registrata su {_cp['prob_gain']} "
                               f"candidate su {_an['n_registrate']}, il rischio di perdita su "
                               f"{_cp['prob_loss']}, la convenienza su {_cp['conv']}. Quei due numeri "
                               f"vengono messi a verbale solo dalle candidate nuove, quindi filtrare su "
                               f"di essi lascia fuori tutte quelle registrate prima.")
                else:
                    st.info("⏳ Nessuna candidata registrata per questo tipo: la sezione si popola da "
                            "sola man mano che le occasioni entrano in «In anticipo».")
            else:
                st.caption(f"**{_an['n']}** candidate registrate dal {_an['dal']} al {_an['al']}."
                           + (f"  ⚠️ {_an['n_senza_dato']} escluse dai filtri perché non hanno ancora "
                              f"quei numeri a verbale." if _an["n_senza_dato"] else ""))
                _ORIZZ = {"7g": "Dopo 1 settimana", "30g": "Dopo 1 mese"}
                _GRUPPI = (("tutte", "🎯 TUTTE — la strategia eseguibile",
                            "Compro ogni candidata che compare in «In anticipo». È l'unica riga "
                            "onesta: il giorno dell'acquisto non sai quali verranno promosse."),
                           ("poi_promosse", "✅ Solo quelle poi promosse",
                            "Le stesse che vedi nella matrice. Non è eseguibile: per scegliere solo "
                            "queste dovresti sapere in anticipo quali il sistema promuoverà."),
                           ("mai_promosse", "❌ Solo quelle mai promosse",
                            "Le candidate che il sistema ha scartato. È la parte che la matrice non "
                            "può mostrare, ed è quella che ti sarebbe costata."))
                _oriz = st.segmented_control(
                    "Quando vendo", list(_ORIZZ.keys()), default="7g",
                    format_func=lambda k: f"📅 {_ORIZZ[k]}", required=True, key="ant_oriz") or "7g"
                _cel = _an["celle"][_oriz]
                if not _cel["tutte"].get("n"):
                    st.info(f"⏳ Nessuna candidata ha ancora un risultato a questo orizzonte: il primo "
                            f"quadro «{_ORIZZ[_oriz].lower()}» compare quando le candidate registrate "
                            f"avranno quei giorni di vita.")
                else:
                    for _g, _tit, _spieg in _GRUPPI:
                        _c = _cel.get(_g) or {}
                        with st.container(border=True):
                            st.markdown(f"**{_tit}**")
                            st.caption(_spieg)
                            if not _c.get("n"):
                                st.caption("Nessun caso maturo in questo gruppo.")
                                continue
                            _a1, _a2, _a3, _a4 = st.columns(4)
                            _a1.metric("Il caso tipico", f"{_c['med']:+.2f}%",
                                       help="Mediana: metà ha fatto meglio, metà peggio.")
                            _a2.metric("In euro, per operazione", f"{_c['netto_medio']:+.2f} €",
                                       help="Media dei risultati veri uno per uno, dopo due "
                                            "commissioni e la tassa sui guadagni.")
                            _a3.metric("Quante sono salite", f"{_c['hit']}%")
                            _a4.metric("Quante ti avrebbero dato un utile",
                                       f"{_c['in_utile']} su {_c['n']}")
                            st.caption(f"{_c['n']} candidate · media {_c['avg']:+.2f}% · migliore "
                                       f"{_c['best']:+.1f}% / peggiore {_c['worst']:+.1f}% · "
                                       f"comprandole tutte: **{_c['netto_totale']:+.2f} €** "
                                       f"(€{_c['n'] * sim_amt:,.0f} impiegati)")
                    _t, _p, _m = _cel["tutte"], _cel["poi_promosse"], _cel["mai_promosse"]
                    if _p.get("n") and _m.get("n"):
                        st.warning(f"⚖️ **Ecco quanto vale il senno del poi.** Le candidate poi "
                                   f"promosse hanno fatto **{_p['med']:+.2f}%** (caso tipico), quelle "
                                   f"mai promosse **{_m['med']:+.2f}%**. La matrice, nella riga "
                                   f"«All'ingresso in In anticipo», mostra **solo le prime**: per "
                                   f"questo lì il numero è più bello. Comprando tutto quello che "
                                   f"compare — l'unica cosa che potevi fare davvero — il caso tipico è "
                                   f"**{_t['med']:+.2f}%**, che in euro fa "
                                   f"**{_t['netto_medio']:+.2f} €** per operazione.")
                    if _t.get("netto_medio") is not None and _t["netto_medio"] <= 0 < _t.get("med", 0):
                        st.caption(f"Il caso tipico è positivo in percentuale ma non in euro: con "
                                   f"€{sim_amt:,.0f} e €{sim_fee:,.2f} per ordine il pareggio è a "
                                   f"**+{_an['pareggio_pct']:.1f}%**.")
                    st.caption("La vendita «alla soglia» non c'è in questa scheda: bersaglio e stop "
                               "vengono calcolati al momento della promozione, quindi per le candidate "
                               "mai promosse non esistono. Restano i due orizzonti a giorni fissi, che "
                               "sono anche quelli che si confrontano meglio fra loro.")
                    with st.expander(f"📄 Le candidate dietro questi numeri ({_cel['tutte']['n']})",
                                     expanded=False):
                        _campo = "ret_7d" if _oriz == "7g" else "ret_30d"
                        _rows_an = [{
                            "Titolo": x.get("ticker"), "Comparsa il": x.get("date"),
                            "Poi promossa": ("✅ " + str(x.get("data_promozione"))
                                             if x.get("promossa") else "❌ no"),
                            "Convenienza": x.get("conv"),
                            "Salita": x.get("prob_gain"), "Perdita": x.get("prob_loss"),
                            "Rendimento": x.get(_campo),
                            f"Netto su €{sim_amt:,.0f}": fu.net_eur(x.get(_campo), sim_amt, sim_fee),
                        } for x in _an["casi"]["tutte"] if x.get(_campo) is not None]
                        st.dataframe(
                            pd.DataFrame(sorted(_rows_an, key=lambda r: -(r["Rendimento"] or 0)))
                            .set_index("Titolo"), use_container_width=True, column_config={
                                "Comparsa il": st.column_config.TextColumn("Comparsa il",
                                    help="Giorno in cui è entrata in «In anticipo»: è il giorno "
                                         "dell'acquisto, e quello a cui si riferiscono i numeri di "
                                         "qualità qui accanto."),
                                "Poi promossa": st.column_config.TextColumn("Poi promossa",
                                    help="Se il sistema l'ha poi fatta entrare in Monitoraggio. "
                                         "Il giorno dell'acquisto questo non si sapeva."),
                                "Convenienza": st.column_config.NumberColumn(format="%d"),
                                "Salita": st.column_config.NumberColumn("📈 Salita", format="%d%%",
                                    help="Registrata solo per le candidate nuove: «—» per quelle "
                                         "messe a verbale prima."),
                                "Perdita": st.column_config.NumberColumn("📉 Perdita", format="%d%%"),
                                "Rendimento": st.column_config.NumberColumn(format="%+.2f%%"),
                                f"Netto su €{sim_amt:,.0f}": st.column_config.NumberColumn(
                                    format="%+.2f €"),
                            })


    # =======================================================================
    # SCHEDA — ⚖️ EFFETTO DEI FILTRI: le stesse strategie su tre insiemi di occasioni
    # =======================================================================
    # Perché una scheda a parte e non due interruttori: i filtri di qualità e la variante del +2%
    # erano scelte GLOBALI in cima alla pagina, quindi per confrontare «tutte» con «solo le migliori»
    # bisognava cambiare l'interruttore, ricordarsi i numeri di prima e rifare il confronto a memoria
    # — che è il modo più sicuro di ingannarsi. Qui i tre insiemi stanno uno accanto all'altro.
    elif _stab == "confronti":
        st.markdown("## ⚖️ E se avessi comprato solo le migliori?")
        st.caption("Gli stessi cinque scenari della prima scheda, misurati due volte: su **tutte** "
                   "le occasioni e solo sulle **migliori**. Questa scheda ignora di proposito i "
                   "filtri in cima alla pagina — li applica lei, una colonna per volta, altrimenti "
                   "confronterebbe una cosa con se stessa.")
        # I filtri si applicano ai valori REGISTRATI NEL MOMENTO IN CUI SI COMPRA, che è diverso per
        # ognuno dei cinque scenari. È il motivo per cui questa scheda ha senso: chiedere «erano fra
        # le migliori?» usando i numeri di oggi, invece di quelli del giorno dell'acquisto, sarebbe
        # una domanda diversa — e con una risposta che sembra vera.
        _MIGL_PG, _MIGL_PL, _MIGL_CV = 60, 25, 65
        _sd_t = fu.scenari_diario(_skind, 0, 100, 0, sim_amt, sim_fee)
        _sd_m = fu.scenari_diario(_skind, _MIGL_PG, _MIGL_PL, _MIGL_CV, sim_amt, sim_fee)

        _tot_t = sum(_s["n_passano"] for _s in _sd_t["scenari"])
        _tot_m = sum(_s["n_passano"] for _s in _sd_m["scenari"])
        _tot_nd = sum(_s.get("n_senza_dato") or 0 for _s in _sd_m["scenari"])

        _q1, _q2 = st.columns(2)
        with _q1:
            with st.container(border=True):
                st.markdown("**🎯 Tutte le occasioni**")
                st.markdown(f"### {_tot_t}")
                st.caption("Tutto quello che il sistema ha comprato nei cinque momenti. "
                           "È il termine di paragone.")
        with _q2:
            with st.container(border=True):
                st.markdown("**⭐ Solo le migliori**")
                st.markdown(f"### {_tot_m}")
                st.caption(f"Passano solo con probabilità di salita almeno {_MIGL_PG}, rischio di "
                           f"perdita non oltre {_MIGL_PL} e convenienza almeno {_MIGL_CV}."
                           + (f" Escluse anche **{_tot_nd}** occasioni che non hanno quei numeri a "
                              f"verbale nel momento dell'acquisto: senza il dato non si può dire "
                              f"che fossero fra le migliori." if _tot_nd else ""))

        if not _tot_t:
            st.info("⏳ **Non c'è ancora niente da confrontare.** Il diario registra i momenti "
                    "d'acquisto da poco, e il primo risultato matura 7 giorni dopo l'acquisto. "
                    "Questa scheda si riempie da sola: prima la colonna «dopo una settimana», poi "
                    "le altre.")
        else:
            _righe_cmp = []
            for _sc_t in _sd_t["scenari"]:
                _sc_m = next((x for x in _sd_m["scenari"]
                              if x["chiave"] == _sc_t["chiave"]), {"celle": {}, "n_passano": 0})
                for _sk in _sd_t["vendite"]:
                    _ct = (_sc_t["celle"] or {}).get(_sk) or {}
                    _cm = (_sc_m["celle"] or {}).get(_sk) or {}
                    if not _ct.get("n") and not _cm.get("n"):
                        continue
                    _righe_cmp.append({
                        "Scenario": _sc_t["nome"],
                        "Quando vendo": _et.get(_sk, _sk),
                        "Tutte: quante": _ct.get("n") or 0,
                        "Tutte: risultato": _ct.get("med"),
                        "Tutte: in utile": _ct.get("in_utile"),
                        "Migliori: quante": _cm.get("n") or 0,
                        "Migliori: risultato": _cm.get("med"),
                        "Migliori: in utile": _cm.get("in_utile"),
                        "Differenza": ((_cm.get("med") - _ct.get("med"))
                                       if (_cm.get("med") is not None
                                           and _ct.get("med") is not None) else None),
                    })
            if not _righe_cmp:
                st.info("⏳ **Le occasioni sono registrate ma nessun risultato è ancora maturo.** "
                        "Il primo arriva 7 giorni dopo l'acquisto, poi a 30 giorni e a un anno. "
                        "Finché la tabella è vuota è perché sta aspettando, non perché è rotta.")
            else:
                st.dataframe(pd.DataFrame(_righe_cmp), use_container_width=True, hide_index=True,
                             column_config={
                                 "Tutte: risultato": st.column_config.NumberColumn(
                                     format="%+.2f%%",
                                     help="Il risultato tipico (la mediana, non la media: un solo "
                                          "caso fortunato sposta la media di decine di punti)."),
                                 "Migliori: risultato": st.column_config.NumberColumn(
                                     format="%+.2f%%"),
                                 # e' un CONTEGGIO di operazioni, non una percentuale: col vecchio
                                 # formato «8» diventava «8%», cioe' un numero che non esiste
                                 "Tutte: in utile": st.column_config.NumberColumn(
                                     format="%d", help="Quante operazioni chiudono in utile DOPO i "
                                                       "costi (due commissioni e la tassa)."),
                                 "Migliori: in utile": st.column_config.NumberColumn(format="%d"),
                                 "Differenza": st.column_config.NumberColumn(
                                     format="%+.2f%%",
                                     help="Quanto il filtro delle migliori aggiunge o toglie. "
                                          "Positivo = il filtro aiuta. Ma va letto insieme alla "
                                          "colonna «quante»: guadagnare di più su un decimo delle "
                                          "occasioni può lasciarti meno in tasca."),
                             })
                _pc = (100 * _tot_m / _tot_t) if _tot_t else 0
                if _tot_m and _pc < 15:
                    st.warning(f"⚠️ Il filtro delle migliori tiene solo **{_tot_m} occasioni su "
                               f"{_tot_t}** ({_pc:.0f}%): con così pochi casi la differenza fra le "
                               f"colonne **non dice se il filtro funziona**, dice solo che ha tolto "
                               f"quasi tutto. Serve almeno un paio di mesi prima che questo "
                               f"confronto valga qualcosa. La misura fatta come si deve, "
                               f"caratteristica per caratteristica, è nella sezione «Archivio → "
                               f"Cosa se ne impara», che la calcola su tutte le occasioni viste — "
                               f"comprese quelle bocciate.")
                else:
                    st.caption(f"Il filtro delle migliori tiene {_tot_m} occasioni su {_tot_t} "
                               f"({_pc:.0f}%).")

        # LA REGOLA DEL 2% NON È PIÙ UNA COLONNA DI QUESTA SCHEDA, ed è giusto così: da quando gli
        # scenari sono cinque, «con il 2%» e «senza il 2%» sono due scenari veri e distinti, misurati
        # sulle stesse occasioni. Rifarne una colonna qui vorrebbe dire avere due posti che
        # rispondono alla stessa domanda con numeri diversi.
        st.markdown("---")
        st.markdown("##### E la regola del rimbalzo del 2%?")
        st.caption("Quel confronto adesso non sta più qui, perché è diventato migliore: gli "
                   "scenari **3 e 4** sono esattamente «finisce l'osservazione senza il 2%» e "
                   "«entra in monitoraggio col 2%», misurati sulle stesse occasioni. Guarda quelle "
                   "due schede una accanto all'altra: la differenza fra loro **è** il valore di "
                   "quella regola. Prima era una stima su candidate messe da parte, ora è un "
                   "confronto diretto.")

    # =======================================================================
    # SCHEDA 3 — 🔭 COMPRANDO APPENA ENTRA IN «IN ANTICIPO» (la versione eseguibile)
    # =======================================================================
    # Perché è una scheda a parte e non una riga della matrice: la matrice nasce dalle PROMOZIONI,
    # quindi la sua riga «All'ingresso in In anticipo» contiene solo le candidate poi promosse —
    # una selezione fatta col senno del poi. Qui si parte dal registro delle candidate: il prezzo
    # del giorno in cui sono comparse è a verbale per TUTTE, promosse o no.
    # =======================================================================
    # SCHEDA 3 — 📅 CALENDARIO: gli stessi risultati, divisi per periodo
    # =======================================================================
    # La matrice mette tutto insieme e dice «quale momento d'acquisto rende di più». Non dice «sta
    # migliorando o peggiorando?»: una media buona può essere costruita in una sola settimana
    # fortunata. Qui ogni riga è un periodo, così l'andamento nel tempo si vede.
    elif _stab == "calendario":
        st.markdown("## 📅 Calendario dei risultati")
        st.caption("Gli stessi scenari, ma **divisi per periodo**: così vedi se il sistema sta migliorando "
                   "o peggiorando, invece di un solo numero che mescola tutto. I periodi sono quelli in cui "
                   "l'occasione è stata **comprata** in quello scenario — la data che il diario "
                   "conserva con certezza: la sua resa matura nei giorni successivi.")
        _cg1, _cg2 = st.columns([1, 2])
        _gran = _cg1.segmented_control(
            "Raggruppa per", ["settimana", "mese"], default="settimana",
            format_func=lambda k: "📆 Settimana" if k == "settimana" else "🗓️ Mese",
            required=True, key="scen_gran") or "settimana"
        # DAL DIARIO, non dal vecchio registro degli scenari: gli scenari sono cinque e stanno
        # lì. Due viste sugli stessi dati con strutture diverse sono il modo più sicuro di
        # trovarsi con due numeri che non tornano.
        _cal = fu.scenari_calendario_diario(_skind, _gran, _minpg, _maxpl, _mincv,
                                           sim_amt, sim_fee)
        _nomi_sc = _cal.get("nomi_scenari") or {}
        if _cal.get("n_senza_dato"):
            st.caption(f"ℹ️ **{_cal['n_senza_dato']}** occasioni non hanno il numero che stai "
                       f"chiedendo nei filtri (righe registrate prima che quel campo esistesse) e "
                       f"restano fuori dal conto.")
        _combo = sorted({k for p in _cal["periodi"] for k in p["celle"]})
        if not _combo:
            st.info("⏳ Nessun risultato maturo con questi filtri: il calendario si riempie insieme "
                    "alla scheda «🧭 Momento d'acquisto».")
        else:
            _scelta = _cg2.selectbox(
                "Quale scenario seguire nel tempo", _combo, key="scen_cal_combo",
                format_func=lambda k: (f"{_nomi_sc.get(k.split('|')[0], k.split('|')[0])}"
                                       f" → {_et.get(k.split('|')[1], k.split('|')[1])}"),
                help="La tabella qui sotto mostra questo scenario periodo per periodo.")
            _righe_cal = []
            for p in _cal["periodi"]:
                c = p["celle"].get(_scelta)
                _righe_cal.append({
                    "Periodo": p["etichetta"],
                    "Occasioni entrate": p["n_occasioni"],
                    "Casi maturi": (c["n"] if c else 0),
                    "Resa tipica": (c["med"] if c else None),
                    "Media": (c["avg"] if c else None),
                    "In positivo": (c["hit"] if c else None),
                    f"Netto su €{sim_amt:,.0f}": (c["netto_medio"] if c else None),
                    "In tasca in tutto": (c.get("netto_totale") if c else None),
                    "In utile dopo i costi": (f"{c['in_utile']}/{c['n']}" if c else "—"),
                })
            # RIGA DI TOTALE: senza questa il calendario dice come è andata ogni settimana ma non
            # come è andato l'insieme, che è la domanda finale («in tutto, ci ho guadagnato?»).
            _tot_n = sum(r["Casi maturi"] for r in _righe_cal)
            _tot_eu = sum((r["In tasca in tutto"] or 0) for r in _righe_cal)
            _righe_cal.append({
                "Periodo": "▸ TUTTI I PERIODI",
                "Occasioni entrate": sum(r["Occasioni entrate"] for r in _righe_cal),
                "Casi maturi": _tot_n,
                "Resa tipica": None, "Media": None, "In positivo": None,
                f"Netto su €{sim_amt:,.0f}": (round(_tot_eu / _tot_n, 2) if _tot_n else None),
                "In tasca in tutto": round(_tot_eu, 2),
                "In utile dopo i costi": "—",
            })
            # Tabella SELEZIONABILE: si clicca la riga del periodo e sotto compaiono il dettaglio e il
            # grafico di quel periodo. Il contatore nella chiave serve a chiudere la selezione.
            _ncal = st.session_state.get("cal_nonce", 0)
            _evcal = st.dataframe(
                pd.DataFrame(_righe_cal), use_container_width=True, hide_index=True,
                on_select="rerun", selection_mode="single-row",
                key=f"caltab_{_gran}_{_skind}_{_scelta}_{_ncal}",
                column_config={
                    "Periodo": st.column_config.TextColumn("Periodo", width="medium",
                        help="Clicca la riga per vedere le occasioni di quel periodo e il grafico."),
                    "Occasioni entrate": st.column_config.NumberColumn(format="%d",
                        help="Quante occasioni distinte sono state comprate in quel periodo, "
                             "contando una volta sola quelle presenti in più scenari."),
                    "Casi maturi": st.column_config.NumberColumn(format="%d",
                        help="Di quelle, quante hanno già un risultato per questo scenario. "
                             "Le altre stanno ancora maturando."),
                    "Resa tipica": st.column_config.NumberColumn(format="%+.2f%%",
                        help="La MEDIANA: metà è andata meglio, metà peggio. È il numero da "
                             "guardare, perché su pochi casi la media la sposta un solo caso estremo."),
                    "Media": st.column_config.NumberColumn(format="%+.2f%%"),
                    "In positivo": st.column_config.NumberColumn(format="%d%%"),
                    f"Netto su €{sim_amt:,.0f}": st.column_config.NumberColumn(format="%+.2f €",
                        help="Quanto ti sarebbe rimasto in tasca, in media, per ogni operazione di "
                             "quel periodo: dopo due commissioni e la tassa del 26% sui guadagni. "
                             f"Il pareggio è a +{_cal['pareggio_pct']:.1f}%."),
                    "In tasca in tutto": st.column_config.NumberColumn(format="%+.2f €",
                        help="Somma dei risultati netti di tutte le operazioni di quel periodo: "
                             "quello che ti resterebbe in tasca alla fine, non la media."),
                })
            st.caption(f"⚖️ Con €{sim_amt:,.0f} e €{sim_fee:,.2f} per ordine il **pareggio** è a "
                       f"**+{_cal['pareggio_pct']:.1f}%**: le righe sotto quella soglia sono in perdita "
                       "anche quando la resa è positiva. Un periodo con pochi casi maturi non è un "
                       "giudizio sul sistema: è solo un periodo giovane.")

            _pers = [p for p in _cal["periodi"] if p["celle"].get(_scelta)]
            _selc = []
            try:
                _ssc = _evcal["selection"] if isinstance(_evcal, dict) else getattr(_evcal, "selection", {})
                _selc = list((_ssc or {}).get("rows", []) or [])
            except Exception:
                _selc = []
            if _selc and _selc[0] < len(_cal["periodi"]):
                st.session_state["scen_cal_per"] = _cal["periodi"][_selc[0]]["chiave"]
            _pk = st.session_state.get("scen_cal_per")
            _p = next((p for p in _pers if p["chiave"] == _pk), None)
            if _p is None and _pers:
                _p = _pers[0]                     # per difetto il periodo più recente con dati
            if _p is None:
                st.info("Nessun periodo ha ancora risultati maturi per questo scenario: "
                        "scegline un altro nell'elenco qui sopra.")
            else:
                st.markdown("---")
                st.markdown(f"### {_p['etichetta']} — dal {_p['dal']} al {_p['al']}")

                def _chiudi_cal(_n=_ncal):
                    st.session_state.pop("scen_cal_per", None)
                    st.session_state["cal_nonce"] = _n + 1     # tabella nuova = niente selezione

                if _pk:
                    st.button("✖️ Torna a tutti i periodi", key="cal_close", on_click=_chiudi_cal)
                else:
                    st.caption("👆 **Clicca una riga** della tabella per aprire un altro periodo.")
                _cc = _p["celle"][_scelta]
                _q1, _q2, _q3 = st.columns(3)
                _q1.metric("Il caso tipico del periodo", f"{_cc['med']:+.2f}%",
                           help="Mediana: metà meglio, metà peggio.")
                _q1.caption(f"in euro, per operazione: **{_cc['netto_medio']:+.2f} €** · in utile "
                            f"**{_cc['in_utile']} su {_cc['n']}**")
                _q2.metric("Occasioni con un risultato", f"{_cc['n']} su {_p['n_occasioni']}")
                _q2.caption("Le altre stanno ancora maturando.")
                _q3.metric("Se le avessi comprate tutte", f"{_cc['netto_totale']:+.2f} €")
                _q3.caption(f"€{_cc['n'] * sim_amt:,.0f} impiegati in totale, netti in tasca alla fine")

                # --- GRAFICO: i momenti d'acquisto a confronto DENTRO il periodo scelto ---------
                # Stessa lettura del grafico della matrice, ma su una settimana/mese sola: qui si
                # vede se in quel periodo conveniva entrare prima o aspettare la conferma.
                _sk_cal = _scelta.split("|")[1]
                st.markdown(f"##### 📈 I momenti d'acquisto in questo periodo — vendendo "
                            f"{_et.get(_sk_cal, _sk_cal).lower()}")
                figcal = go.Figure()
                for _ch2, _ev2, _nm2, _ag2 in fu.SCENARI_ACQUISTO:
                    _pts = sorted(_p["casi"].get(f"{_ch2}|{_sk_cal}") or [],
                                  key=lambda x: str(x.get("data") or ""))
                    if not _pts:
                        continue
                    _cum, _xs, _ys, _txt = 0.0, [], [], []
                    for x in _pts:
                        _cum += x["ret"]
                        _xs.append(x.get("data"))
                        _ys.append(round(_cum, 2))
                        _txt.append(f"{x['ticker']}: {x['ret']:+.2f}%")
                    figcal.add_trace(go.Scatter(
                        x=_xs, y=_ys, mode="lines+markers", name=_nm2, text=_txt,
                        hovertemplate="%{text}<br>somma: %{y:+.2f}%<extra></extra>",
                        line=dict(color=_COL_SCEN.get(_ch2), width=2.5)))
                if figcal.data:
                    figcal.add_hline(y=0, line=dict(color="gray", width=1, dash="dash"))
                    figcal.update_layout(height=340, margin=dict(t=10, b=10, l=10, r=10),
                                         legend=dict(orientation="h"), hovermode="x unified",
                                         yaxis_title="Somma dei rendimenti (%)")
                    show_chart(figcal, use_container_width=True)
                    st.caption("Ogni linea somma i rendimenti delle occasioni **di questo periodo**, "
                               "una dopo l'altra: la linea più in alto è il momento d'acquisto che in "
                               "questo periodo avrebbe reso di più. Con pochi punti è un aneddoto, "
                               "non una misura.")
                else:
                    st.caption("In questo periodo c'è un solo momento d'acquisto con risultati: "
                               "per il confronto a linee servono almeno due punti.")

                st.dataframe(pd.DataFrame([{
                    "Titolo": x["ticker"], "Entrata il": str(x.get("data") or "")[:10],
                    "Affidabilità": x.get("reliab") or "—",
                    "Salita": x.get("prob_gain"), "Perdita": x.get("prob_loss"),
                    "Rendimento": x["ret"],
                    f"Netto su €{sim_amt:,.0f}": fu.net_eur(x["ret"], sim_amt, sim_fee),
                } for x in sorted(_p["casi"][_scelta], key=lambda x: -x["ret"])]).set_index("Titolo"),
                    use_container_width=True, column_config={
                        "Entrata il": st.column_config.TextColumn("Comprata il",
                            help="Giorno dell'acquisto in questo scenario: è anche il giorno a cui "
                                 "si riferiscono i numeri di qualità qui accanto."),
                        "Salita": st.column_config.NumberColumn(format="%d%%",
                            help="Probabilità di salita stimata QUEL GIORNO."),
                        "Perdita": st.column_config.NumberColumn(format="%d%%",
                            help="Rischio di perdita oltre il 15% stimato QUEL GIORNO."),
                        "Rendimento": st.column_config.NumberColumn(format="%+.2f%%"),
                        f"Netto su €{sim_amt:,.0f}": st.column_config.NumberColumn(format="%+.2f €"),
                    })

    # =======================================================================
    # SCHEDA 4 — 🎯 QUALI INDICATORI FUNZIONANO DAVVERO
    # =======================================================================
    # =======================================================================
    # SCHEDA 5 — 📊 SCHEDA VOTI (track record delle promozioni automatiche)
    # =======================================================================
    elif _stab == "voti":
        rstats = fu.track_record_stats(_skind)
        st.markdown(f"## 📊 Scheda voti del sistema — {rstats['total']} promozioni automatiche finora")
        if not rstats["total"]:
            st.info("⏳ **Questa scheda è in attesa, non è rotta.** Il 21 agosto 2026 lo storico "
                    "vecchio è stato messo da parte perché non era stato raccolto in modo "
                    "affidabile, quindi il conto delle promozioni riparte da zero. Il registro "
                    "però viene riempito a ogni promozione, quindi si popola da sola: la prima "
                    "riga compare alla prossima occasione promossa, e i primi voti veri quando "
                    "quelle promozioni arrivano a 7 e 30 giorni.")
            st.caption("Se vuoi vedere subito cosa il sistema sta imparando, guarda «Archivio → "
                       "Cosa se ne impara»: quello parte dalle occasioni registrate da oggi e "
                       "misura anche quelle bocciate.")
        else:
            st.caption("Quanto hanno **reso davvero** le occasioni promosse dal sistema: una misura onesta dell'efficacia. "
                       "Non è una garanzia sul futuro, ma ti dice quanto fidarti dei segnali.")
            rc1, rc2, rc3 = st.columns(3)
            for col, key, label in [(rc1, "now", "Ad oggi"), (rc2, "d7", "Dopo 7 giorni"),
                                    (rc3, "d30", "Dopo 30 giorni")]:
                s = rstats[key]
                with col:
                    if s:
                        # Si mostra la MEDIANA come numero principale: la media basta che un solo
                        # titolo decuplichi per raccontare una storia che non è mai capitata.
                        st.metric(f"{label} — caso tipico", f"{s.get('med', s['avg']):+.1f}%",
                                  help="È la mediana: metà delle promozioni ha fatto meglio, metà "
                                       "peggio. La media è qui sotto — se le due sono molto diverse, "
                                       "vuol dire che il risultato dipende da pochi casi estremi.")
                        st.caption(f"🎯 In positivo **{s['hit']}%** ({s['n']} casi) · "
                                   f"media {s['avg']:+.1f}% · "
                                   f"migliore {s['best']:+.1f}% · peggiore {s['worst']:+.1f}%")
                    else:
                        st.metric(f"{label} — caso tipico", "—")
                        st.caption("Servono più giorni di dati.")

            recs = fu.load_track_record()
            if recs:
                dfr = pd.DataFrame([{
                    "Ticker": r.get("ticker"), "Tipo": "⚡ Breve" if r.get("kind") == "short" else "🏛️ Lungo",
                    "Promossa il": r.get("date"), "Conv. iniziale": r.get("conv"),
                    "Oggi": r.get("ret_now"), "Dopo 7g": r.get("ret_7d"), "Dopo 30g": r.get("ret_30d"),
                } for r in reversed(recs)]).set_index("Ticker")
                st.dataframe(dfr, use_container_width=True, column_config={
                    "Conv. iniziale": st.column_config.NumberColumn("Conv. iniziale", format="%d"),
                    "Oggi": st.column_config.NumberColumn("Oggi", format="%+.1f%%",
                        help="Rendimento dal prezzo di promozione a oggi."),
                    "Dopo 7g": st.column_config.NumberColumn("Dopo 7g", format="%+.1f%%"),
                    "Dopo 30g": st.column_config.NumberColumn("Dopo 30g", format="%+.1f%%"),
                })
            st.caption("Le occasioni promosse vengono registrate col prezzo di partenza; il rendimento a 7 e 30 giorni "
                       "si fissa al raggiungimento di quei traguardi. Stima sui dati reali, non una promessa.")
            # Confronto fra i due momenti d'ingresso — CON L'AVVERTENZA CHE SERVE.
            _cmp = fu.track_record_entry_comparison()
            if _cmp.get("n", 0) >= 3:
                st.caption(f"🔭 **Entrare prima conviene?** Sulle ultime {_cmp['n']} promozioni: comprando a "
                           f"**inizio osservazione** saresti a **{_cmp['avg_obs']:+.1f}%** in media, comprando "
                           f"**alla promozione** a **{_cmp['avg_promo']:+.1f}%**. Il rimbalzo medio già avvenuto "
                           f"aspettando la conferma è **{_cmp['avg_head_start']:+.1f}%**.")
                st.warning("⚠️ **Questo confronto non è eseguibile, e va letto sapendolo.** Il prezzo di "
                           "inizio osservazione viene registrato **solo per i titoli poi promossi**, e la "
                           "promozione richiede che il prezzo sia già risalito del 2%: quindi in questo "
                           "elenco non può esistere un caso partito male. Il giorno in cui l'osservazione "
                           "comincia non sai quali saranno promossi, quindi quel guadagno più alto "
                           "**nessuno avrebbe potuto ottenerlo**. È in gran parte la regola d'ammissione, "
                           "non un momento d'acquisto migliore. Il confronto onesto sulla soglia è nella "
                           "scheda «🧭 Momento d'acquisto», con l'interruttore «come se il +2% non esistesse».")
            else:
                st.caption("🔭 Il confronto «ingresso a inizio osservazione vs alla promozione» si popolerà "
                           "da solo con le prossime promozioni.")

    # =======================================================================
    # SCHEDA 6 — 🎬 SEGUENDO IL SISTEMA ALLA LETTERA (l'unica strategia eseguibile)
    # =======================================================================
    elif _stab == "lettera":
        _rr = fu.resa_regole_sistema(sim_amt, sim_fee, _skind)
        st.markdown("## 🎬 E se avessi seguito il sistema alla lettera?")
        st.caption("Compro alla promozione, vendo quando il sistema toglie l'occasione. "
                   "È l'unica strategia che avresti potuto **davvero** eseguire, e nessun'altra "
                   "scheda la misura: la scheda voti continua a seguire anche i titoli che il "
                   "sistema ha già tolto (e così le perdite sembrano più piccole), mentre la matrice "
                   "vende a giorni fissi o al bersaglio — regole che il sistema non applica. "
                   f"Qui invece si vende quando è stato tolto davvero. Con €{sim_amt:,.0f} per "
                   f"operazione e €{sim_fee:,.2f} di commissione per ordine, il **pareggio** è a "
                   f"+{_rr['pareggio_pct']:.1f}%.")
        _ch, _ap = _rr["chiuse"], _rr["aperte"]
        if not _ch.get("n") and not _ap.get("n"):
            st.info("⏳ **Questa scheda è in attesa, non è rotta.** Misura le operazioni che il "
                    "sistema ha aperto e chiuso da solo, e il 21 agosto 2026 lo storico vecchio è "
                    "stato messo da parte perché non era affidabile. Il registro delle uscite si "
                    "riempie a ogni uscita vera, quindi la prima riga compare quando il sistema "
                    "toglierà la prima occasione — di solito qualche settimana dopo una "
                    "promozione, perché prima deve succedere qualcosa che giustifichi l'uscita.")
        _c1, _c2 = st.columns(2)
        if _ch.get("n"):
            _c1.metric(f"Operazioni CHIUSE dal sistema ({_ch['n']})", f"{_ch['med']:+.1f}%",
                       help="Mediana: metà è andata meglio, metà peggio. È il risultato vero, "
                            "perché queste posizioni sono state chiuse per davvero.")
            _c1.caption(f"in positivo **{_ch['hit']}%** · media {_ch['avg']:+.1f}% · "
                        f"in utile dopo i costi **{_ch['in_utile']}/{_ch['n']}** · "
                        f"netto medio **{_ch['netto_medio']:+.2f} €** "
                        f"(totale {_ch['netto_totale']:+.2f} €)")
        else:
            _c1.metric("Operazioni chiuse dal sistema", "—")
            _c1.caption("Nessuna uscita registrata con i prezzi necessari.")
        if _ap.get("n"):
            _c2.metric(f"Posizioni ANCORA APERTE ({_ap['n']})", f"{_ap['med']:+.1f}%",
                       help="Non è un risultato: è una scommessa in corso, valutata al prezzo di "
                            "oggi. Tenute separate di proposito, perché mescolarle con le chiuse "
                            "è il modo più comune di farsi sembrare bravi.")
            _c2.caption(f"in positivo **{_ap['hit']}%** · media {_ap['avg']:+.1f}% · "
                        f"netto medio se vendessi ora **{_ap['netto_medio']:+.2f} €**")
        if _rr.get("per_motivo"):
            st.markdown("###### Perché il sistema ha chiuso, e con quale risultato")
            st.dataframe(pd.DataFrame([{
                "Motivo": k, "Casi": v["n"], "Resa tipica": v["med"],
                "In positivo": v["hit"], "Netto medio (€)": v["netto_medio"],
            } for k, v in _rr["per_motivo"].items()]).set_index("Motivo"),
                use_container_width=True, column_config={
                    "Casi": st.column_config.NumberColumn("Casi", format="%d"),
                    "Resa tipica": st.column_config.NumberColumn("Resa tipica", format="%+.1f%%"),
                    "In positivo": st.column_config.NumberColumn("In positivo", format="%d%%"),
                    "Netto medio (€)": st.column_config.NumberColumn("Netto medio", format="%+.2f €"),
                })
            st.caption("Se una riga ha pochi casi, la sua «resa tipica» è un aneddoto, non una "
                       "misura. Le uscite di questo elenco sono per costruzione **tutte** motivi "
                       "di perdita: fino a oggi il sistema non aveva nessuna regola per chiudere "
                       "in guadagno, ed è la ragione per cui è nata la vista «💰 Da incassare».")
        elif not _ch.get("n"):
            st.info("⏳ Il sistema non ha ancora chiuso nessuna posizione con i prezzi necessari: "
                    "questa scheda si popola alla prima uscita.")
    st.stop()

# ===========================================================================
# SEZIONE: METODI DI SELEZIONE — altri modi di scegliere le occasioni, misurati in ombra
# ===========================================================================
# Costruita come gli Scenari: le stesse scelte in cima, un riepilogo, una scheda per metodo, il
# calendario e il confronto. I numeri vengono dai conti mensili che il lavoro automatico tiene
# aggiornati: aprire la pagina non riscarica l'archivio.
if section.startswith("Metodi"):
    page_header("Metodi di selezione",
                "Altri modi di scegliere le occasioni, presi dagli studi sulla borsa: girano accanto "
                "al sistema senza comprare niente, e qui si vede come sarebbero andati.")
    st.caption("Ogni giorno il lavoro automatico guarda gli stessi titoli del sistema e mette a "
               "verbale che cosa avrebbe scelto ciascun metodo. L'archivio misura quelle scelte con "
               "gli stessi esiti delle occasioni vere. **Nessun metodo compra niente**: servono a "
               "capire, con i numeri, se cambiare il modo in cui il sistema sceglie.")
    _MTABS = {"riepilogo": "📋 Riepilogo", "metodo": "🔎 Metodo per metodo",
              "calendario": "📅 Calendario", "confronto": "⚖️ Contro il sistema vero"}
    if "met_tab" in st.session_state and st.session_state["met_tab"] not in _MTABS:
        del st.session_state["met_tab"]
    _mtab = st.segmented_control("Che cosa vuoi guardare", list(_MTABS), default="riepilogo",
                                 format_func=lambda k: _MTABS[k], required=True,
                                 key="met_tab") or "riepilogo"
    _mkind = st.segmented_control(
        "Tipo di occasione", ["short", "long"], default="short",
        format_func=lambda k: "⚡ Breve periodo" if k == "short" else "🏛️ Lungo periodo",
        required=True, key="met_kind",
        help="Il breve si vende al bersaglio, dopo una settimana o dopo un mese. Il lungo al "
             "bersaglio, dopo un mese o dopo un anno.") or "short"
    with st.container(border=True):
        _mc1, _mc2 = st.columns(2)
        _amt = _mc1.number_input("💶 Investo per occasione (€)", min_value=1.0, value=30.0,
                                 step=10.0, key="met_amt",
                                 help="Quanto metteresti su ogni scelta: il guadagno in euro si "
                                      "ricalcola subito.")
        _fee = _mc2.number_input("Commissione per ordine (€)", min_value=0.0, value=1.0, step=0.5,
                                 key="met_fee",
                                 help="Quanto costa un ordine. Comprare e vendere sono due ordini, e "
                                      "il conto li considera entrambi.")
        _mper = st.segmented_control(
            "Quali giorni", ["tutto", "prova", "prima"], default="tutto",
            format_func=lambda k: {"tutto": "📚 Tutti i giorni", "prova": "🧪 Solo la prova vera",
                                   "prima": "🔙 Solo i giorni prima delle regole"}[k],
            required=True, key="met_periodo",
            help="La prova vera parte dal giorno in cui le regole sono state fissate: il 5 ottobre "
                 "2026 per le due ombre di partenza, il 6 ottobre per gli altri metodi. I giorni "
                 "prima sono quelli guardati per scegliere le regole: lì le regole non possono che "
                 "sembrare buone, quindi non provano niente.") or "tutto"
    with st.spinner("Leggo le scelte dei metodi… la prima volta può volerci un minuto."):
        _cm = fu.conti_metodi(_mkind)
    if _cm.get("anteprima"):
        st.info("👀 **Anteprima** calcolata adesso dall'archivio, con le stesse regole: il lavoro "
                "automatico non ha ancora messo a verbale le scelte dei metodi. Dal suo prossimo "
                "giro le scelte restano scritte e questa pagina legge quelle.")
    _vend = fu.METODI_VENDITE[_mkind]
    _ETV = {"soglia": "🎯 Al bersaglio", "7g": "📅 Dopo 1 settimana", "30g": "📅 Dopo 1 mese",
            "365g": "📅 Dopo 1 anno"}
    _ETV_BREVE = {"soglia": "al bersaglio", "7g": "dopo 1 settimana", "30g": "dopo 1 mese",
                  "365g": "dopo 1 anno"}
    _SCALE = {"totale": "Totale in tasca", "media": "Media per operazione"}
    # Blu per il metodo, arancione per il sistema vero, in tutta la sezione: una coppia verificata
    # sullo sfondo scuro dell'app per contrasto e per chi distingue male i colori.
    _COL_MET, _COL_VIVO = "#3987e5", "#d95926"
    _CFG = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False}
    _infos = fu.metodi_info()
    _info = {m["chiave"]: m for m in _infos}
    _metodi_veri = [m["chiave"] for m in _infos if not m.get("riferimento")]
    _uni = _cm.get("universo") or {}
    _NOMI_MOM = {ev: nome for _k, ev, nome, _a in fu.SCENARI_ACQUISTO}
    _ritirati = fu.metodi_ritirati_info()
    if _ritirati:
        with st.expander(f"🗄️ Metodi ritirati ({len(_ritirati)})"):
            st.caption("Non scelgono più niente: a 30 giorni, nella prova vera, non hanno battuto il "
                       "sistema vero. Le loro scelte restano nell'archivio e le loro regole non sono "
                       "state cambiate.")
            for _m in _ritirati:
                _g = datetime.date.fromisoformat(_m["ritirato_il"])
                st.markdown(f"**{_m['nome']}**: ritirato il {_g.day} {fu._MESI_IT[_g.month - 1]} "
                            f"{_g.year}, {_m['motivo_ritiro']}.")

    def _nome_m(k):
        return ("⭐ " if _info[k].get("riferimento") else "") + _info[k]["nome"]

    def _origine_viva(o):
        o = str(o or "")
        if o.startswith("comprata:"):
            return "comprata: " + _NOMI_MOM.get(o[9:], o[9:]).lower()
        if o.startswith("scartata:"):
            return "scartata: " + str(fu.MOTIVI_SCARTO.get(o[9:], o[9:])).split(":")[0]
        return o

    def _data_it(iso):
        try:
            _g = datetime.date.fromisoformat(str(iso)[:10])
            return f"{_g.day} {fu._MESI_IT[_g.month - 1]} {_g.year}"
        except Exception:
            return str(iso)

    def _serie_cumulata(casi, vend, scala):
        """Il guadagno in euro accumulato scelta dopo scelta, in ordine di data d'acquisto."""
        xs, ys, tx, cum, i = [], [], [], 0.0, 0
        for c in sorted(casi, key=lambda c: (c["giorno"], c["ticker"])):
            if c.get(vend) is None:
                continue
            nn = fu.net_eur(c[vend], _amt, _fee)
            if nn is None:
                continue
            i += 1
            cum += nn
            xs.append(c["giorno"])
            ys.append(round(cum / i if scala == "media" else cum, 2))
            tx.append(f"{c['ticker']}: {c[vend]:+.2f}% → {nn:+.2f} €")
        return xs, ys, tx

    # -----------------------------------------------------------------------
    # RIEPILOGO: tutti i metodi a confronto, con il sistema vero come metro
    # -----------------------------------------------------------------------
    if _mtab == "riepilogo":
        st.markdown("## 📋 Tutti i metodi a confronto")
        st.caption("Una riga per metodo, più ⭐ **il sistema vero** come metro di paragone. Per tutti, "
                   "ogni titolo conta una volta ogni 30 giorni. «Meglio del guardato» è la resa meno "
                   "quella tipica di **tutto** quello che il sistema ha guardato lo stesso giorno: "
                   "toglie l'effetto del mercato, e sopra zero vuol dire che il metodo ha scelto "
                   "meglio del caso.")
        _rc1, _rc2 = st.columns([3, 2])
        _sv = _rc1.segmented_control("Vendendo", list(_vend), default=_vend[1],
                                     format_func=lambda k: _ETV[k], required=True,
                                     key="met_vend") or _vend[1]
        _scala = _rc2.segmented_control("Cosa mostra il grafico", list(_SCALE), default="totale",
                                        format_func=lambda k: _SCALE[k], required=True,
                                        key="met_scala") or "totale"
        _rp = fu.riepilogo_metodi(_cm, _amt, _fee, _mper)
        _netto_col = f"Netto medio su €{_amt:,.0f}"
        st.dataframe(pd.DataFrame([{
            "Metodo": _nome_m(r["chiave"]),
            "Scelte": r["scelte"], "Al giorno": r["al_giorno"],
            "Casi maturi": (r["vendite"].get(_sv) or {}).get("n") or 0,
            "Resa tipica": (r["vendite"].get(_sv) or {}).get("med"),
            "Media": (r["vendite"].get(_sv) or {}).get("avg"),
            "In guadagno": (r["vendite"].get(_sv) or {}).get("hit"),
            "Meglio del guardato": (r["vendite"].get(_sv) or {}).get("eccesso"),
            _netto_col: (r["vendite"].get(_sv) or {}).get("netto_medio"),
            "In tasca in tutto": (r["vendite"].get(_sv) or {}).get("netto_totale"),
        } for r in _rp]), hide_index=True, use_container_width=True, column_config={
            "Al giorno": st.column_config.NumberColumn("Al giorno", format="%.1f"),
            "Resa tipica": st.column_config.NumberColumn("Resa tipica", format="%+.2f%%"),
            "Media": st.column_config.NumberColumn("Media", format="%+.2f%%"),
            "In guadagno": st.column_config.NumberColumn("In guadagno", format="%d%%"),
            "Meglio del guardato": st.column_config.NumberColumn("Meglio del guardato",
                                                                 format="%+.2f"),
            _netto_col: st.column_config.NumberColumn(_netto_col, format="%+.2f €"),
            "In tasca in tutto": st.column_config.NumberColumn("In tasca in tutto",
                                                               format="%+.2f €"),
        })
        if _sv == "soglia":
            st.caption("🎯 **Al bersaglio** si vende appena una chiusura arriva a quattro volte il "
                       "movimento tipico giornaliero del titolo, per esempio +12% per un titolo che si "
                       "muove del 3% al giorno, entro un mese per il breve e un anno per il lungo. "
                       "Se non ci arriva, si vende a fine periodo. Il bersaglio è uguale per tutti i "
                       "metodi, così il confronto è alla pari. «Meglio del guardato» qui resta vuoto: "
                       "per i titoli scartati il bersaglio non è registrato.")
        else:
            st.caption("«Resa tipica» è la mediana: metà dei casi ha fatto meglio, metà peggio. Pochi "
                       "casi maturi vogliono dire un aneddoto, non una misura.")

        _campo = "eccesso" if _sv != "soglia" else "med"
        _barre = [(_nome_m(r["chiave"]), (r["vendite"].get(_sv) or {}), r["riferimento"]) for r in _rp]
        _barre = [(n, s.get(_campo), s.get("n") or 0, rif) for n, s, rif in _barre
                  if s.get(_campo) is not None]
        if _barre:
            _barre.sort(key=lambda b: b[1])
            st.markdown("##### " + ("📊 Chi sceglie meglio di tutto quello che il sistema guarda"
                                    if _campo == "eccesso" else "📊 La resa tipica, metodo per metodo"))
            _fb = go.Figure(go.Bar(
                x=[b[1] for b in _barre], y=[b[0] for b in _barre], orientation="h",
                marker=dict(color=[_COL_VIVO if b[3] else _COL_MET for b in _barre]),
                text=[f"{b[1]:+.2f}" for b in _barre], textposition="outside", cliponaxis=False,
                customdata=[b[2] for b in _barre],
                hovertemplate="%{y}: %{x:+.2f} · %{customdata} casi<extra></extra>"))
            _fb.add_vline(x=0, line=dict(color="gray", width=1))
            _fb.update_layout(height=90 + 34 * len(_barre), margin=dict(t=10, b=10, l=10, r=60),
                              showlegend=False, bargap=0.3,
                              xaxis_title=("Punti sopra o sotto il guardato dello stesso giorno"
                                           if _campo == "eccesso" else "Resa tipica (%)"))
            _fb.update_xaxes(fixedrange=True)
            _fb.update_yaxes(fixedrange=True)
            st.plotly_chart(_fb, use_container_width=True, key="met_barre", config=_CFG)
            st.caption("In blu i metodi, in arancione il sistema vero."
                       + (" Sotto zero vuol dire che, nello stesso giorno, prendere a caso fra i "
                          "titoli guardati sarebbe andato meglio." if _campo == "eccesso" else ""))

        st.markdown(f"##### 📈 Il guadagno accumulato nel tempo, vendendo {_ETV_BREVE[_sv]}")
        _vx, _vy, _vt = _serie_cumulata(fu.casi_metodo(_cm, "sistema_vero", _mper), _sv, _scala)
        _righe_g = max(1, (len(_metodi_veri) + 2) // 3)     # tre riquadri per riga
        _fig = make_subplots(rows=_righe_g, cols=3, shared_xaxes=True, shared_yaxes=True,
                             subplot_titles=[_info[k]["nome"] for k in _metodi_veri],
                             vertical_spacing=min(0.1, 0.35 / _righe_g), horizontal_spacing=0.04)
        _leg_m = _leg_v = _qualcosa = False
        for _i, _k in enumerate(_metodi_veri):
            _r, _c = _i // 3 + 1, _i % 3 + 1
            if _vx:
                _fig.add_trace(go.Scatter(
                    x=_vx, y=_vy, mode="lines", name="⭐ Il sistema vero", legendgroup="vivo",
                    showlegend=not _leg_v, text=_vt, line=dict(color=_COL_VIVO, width=1.6),
                    hovertemplate="Il sistema vero · %{text}<br>%{y:+.2f} €<extra></extra>"),
                    row=_r, col=_c)
                _leg_v = _qualcosa = True
            _xs, _ys, _tx = _serie_cumulata(fu.casi_metodo(_cm, _k, _mper), _sv, _scala)
            if _xs:
                _fig.add_trace(go.Scatter(
                    x=_xs, y=_ys, mode="lines", name="Il metodo del riquadro", legendgroup="metodo",
                    showlegend=not _leg_m, text=_tx, line=dict(color=_COL_MET, width=2.2),
                    hovertemplate=_info[_k]["nome"] + " · %{text}<br>%{y:+.2f} €<extra></extra>"),
                    row=_r, col=_c)
                _leg_m = _qualcosa = True
        if _qualcosa:
            _fig.add_hline(y=0, line=dict(color="gray", width=1), row="all", col="all")
            _fig.update_layout(height=60 + 240 * _righe_g, margin=dict(t=70, b=10, l=10, r=10),
                               hovermode="closest",
                               legend=dict(orientation="h", yanchor="bottom", y=1.05, x=0))
            _fig.update_annotations(font_size=12)
            _fig.update_xaxes(fixedrange=True, tickformat="%d/%m", showticklabels=True)
            _fig.update_yaxes(fixedrange=True)
            st.plotly_chart(_fig, use_container_width=True, key="met_pannelli", config=_CFG)
            st.caption("Un riquadro per metodo, sempre contro il sistema vero, con la stessa scala "
                       "per tutti. Con «Totale in tasca» conta anche quante scelte fa un metodo: chi "
                       "sceglie di più va più in alto o più in basso anche a parità di resa. Con "
                       "«Media per operazione» si confronta la qualità di ogni singola scelta.")
        else:
            st.info("⏳ Il grafico compare quando ci sono risultati maturi con questa regola di "
                    "vendita. La vendita dopo una settimana matura per prima, quella dopo un anno "
                    "per ultima.")

    # -----------------------------------------------------------------------
    # METODO PER METODO: come funziona, come è andato, che cosa ha scelto
    # -----------------------------------------------------------------------
    elif _mtab == "metodo":
        _sel = st.selectbox("Quale metodo", _metodi_veri + ["sistema_vero"],
                            format_func=lambda k: _nome_m(k) + " — " + _info[k]["breve"],
                            key="met_sel")
        _m = _info[_sel]
        _rif = bool(_m.get("riferimento"))
        st.markdown(f"## {_nome_m(_sel)}")
        st.caption(_m["spiegazione"])
        if _m.get("perche"):
            st.caption("**Perché può funzionare.** " + _m["perche"])
        st.caption("**Da dove viene.** " + _m["fonte"][:1].upper() + _m["fonte"][1:] + ".")
        if not _rif:
            st.caption("**Regole, fissate il %s:** %s." % (_data_it(_m["definito_il"]),
                                                             " · ".join(_m["regole_testo"])))
        _cs = fu.casi_metodo(_cm, _sel, _mper)
        _vivo_cs = fu.casi_metodo(_cm, "sistema_vero", _mper)
        _gg = len({c["giorno"] for c in _cs})
        _k1, _k2, _k3 = st.columns(3)
        _k1.metric("Scelte", len(_cs))
        _k2.metric("Giornate con scelte", _gg)
        _k3.metric("Scelte al giorno", f"{len(_cs) / _gg:.1f}" if _gg else "—")
        for _col, _v in zip(st.columns(len(_vend)), _vend):
            _s = fu.statistica_vendita(_cs, _v, _amt, _fee, _uni)
            _col.metric(_ETV[_v], (f"{_s['med']:+.2f}%" if _s.get("n") else "—"),
                        (f"in guadagno {_s['hit']}% · {_s['n']} casi" if _s.get("n")
                         else "nessun caso maturo"), delta_color="off",
                        help="La resa tipica, cioè la mediana, vendendo con questa regola.")

        _scala_m = st.segmented_control("Cosa mostra il grafico", list(_SCALE), default="totale",
                                        format_func=lambda k: _SCALE[k], required=True,
                                        key="met_scala_m") or "totale"
        st.markdown("##### 📈 Il guadagno accumulato, regola di vendita per regola di vendita")
        _fig = make_subplots(rows=1, cols=len(_vend), shared_yaxes=True,
                             subplot_titles=[_ETV[v] for v in _vend], horizontal_spacing=0.05)
        _leg_m = _leg_v = _qualcosa = False
        for _j, _v in enumerate(_vend, 1):
            if not _rif:
                _vx, _vy, _vt = _serie_cumulata(_vivo_cs, _v, _scala_m)
                if _vx:
                    _fig.add_trace(go.Scatter(
                        x=_vx, y=_vy, mode="lines", name="⭐ Il sistema vero", legendgroup="vivo",
                        showlegend=not _leg_v, text=_vt, line=dict(color=_COL_VIVO, width=1.6),
                        hovertemplate="Il sistema vero · %{text}<br>%{y:+.2f} €<extra></extra>"),
                        row=1, col=_j)
                    _leg_v = _qualcosa = True
            _xs, _ys, _tx = _serie_cumulata(_cs, _v, _scala_m)
            if _xs:
                _fig.add_trace(go.Scatter(
                    x=_xs, y=_ys, mode="lines", name=_nome_m(_sel), legendgroup="metodo",
                    showlegend=not _leg_m, text=_tx,
                    line=dict(color=(_COL_VIVO if _rif else _COL_MET), width=2.2),
                    hovertemplate=_m["nome"] + " · %{text}<br>%{y:+.2f} €<extra></extra>"),
                    row=1, col=_j)
                _leg_m = _qualcosa = True
        if _qualcosa:
            _fig.add_hline(y=0, line=dict(color="gray", width=1), row="all", col="all")
            _fig.update_layout(height=360, margin=dict(t=70, b=10, l=10, r=10), hovermode="closest",
                               legend=dict(orientation="h", yanchor="bottom", y=1.1, x=0))
            _fig.update_annotations(font_size=12)
            _fig.update_xaxes(fixedrange=True, tickformat="%d/%m")
            _fig.update_yaxes(fixedrange=True)
            st.plotly_chart(_fig, use_container_width=True, key="met_metodo_cum", config=_CFG)
        else:
            st.info("⏳ Il grafico compare quando questo metodo ha i primi risultati maturi.")

        _vd = st.segmented_control("Come si distribuiscono i risultati, vendendo", list(_vend),
                                   default=_vend[1], format_func=lambda k: _ETV[k], required=True,
                                   key="met_vend_d") or _vend[1]
        _xm = [float(c[_vd]) for c in _cs if c.get(_vd) is not None]
        _xv = ([float(c[_vd]) for c in _vivo_cs if c.get(_vd) is not None] if not _rif else [])
        if _xm:
            _fh = go.Figure()
            _fh.add_trace(go.Histogram(
                x=_xm, name=_nome_m(_sel), histnorm="percent", xbins=dict(size=2), opacity=0.85,
                marker=dict(color=(_COL_VIVO if _rif else _COL_MET), line=dict(color="#13151a", width=1)),
                hovertemplate="%{x}: %{y:.0f}% dei casi<extra></extra>"))
            if _xv:
                _fh.add_trace(go.Histogram(
                    x=_xv, name="⭐ Il sistema vero", histnorm="percent", xbins=dict(size=2),
                    opacity=0.55, marker=dict(color=_COL_VIVO, line=dict(color="#13151a", width=1)),
                    hovertemplate="%{x}: %{y:.0f}% dei casi<extra></extra>"))
            _fh.add_vline(x=0, line=dict(color="gray", width=1))
            _fh.update_layout(barmode="overlay", height=300, margin=dict(t=50, b=10, l=10, r=10),
                              xaxis_title="Resa (%)", yaxis_title="Quota dei casi (%)",
                              legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
            _fh.update_xaxes(fixedrange=True)
            _fh.update_yaxes(fixedrange=True)
            st.plotly_chart(_fh, use_container_width=True, key="met_istogramma", config=_CFG)
            st.caption("Quanta parte dei casi è finita in ogni fascia di resa, a passi di 2 punti. Si "
                       "confrontano le forme, non le altezze: i due insiemi hanno un numero di casi "
                       "diverso, per questo l'altezza è una percentuale.")

        _ultimo = max((c["giorno"] for c in _cs), default=None)
        if _ultimo:
            st.markdown(f"##### 🗓️ Che cosa ha scelto il {_data_it(_ultimo)}")
            st.dataframe(pd.DataFrame([
                {"Titolo": c["ticker"], "Nome": c["nome"], "Prezzo": c["prezzo"],
                 "Che cosa ne ha fatto il sistema": _origine_viva(c["origine"])}
                for c in _cs if c["giorno"] == _ultimo]), hide_index=True, use_container_width=True,
                column_config={"Prezzo": st.column_config.NumberColumn("Prezzo", format="%.2f")})
            with st.expander(f"Tutte le scelte e com'è andata ({len(_cs)})"):
                _cfg_t = {"Prezzo": st.column_config.NumberColumn("Prezzo", format="%.2f"),
                          "Bersaglio": st.column_config.NumberColumn("Bersaglio", format="+%.1f%%")}
                for _v in _vend:
                    _cfg_t[_ETV_BREVE[_v].capitalize()] = st.column_config.NumberColumn(
                        _ETV_BREVE[_v].capitalize(), format="%+.2f%%")
                st.dataframe(pd.DataFrame([dict(
                    {"Giorno": c["giorno"], "Titolo": c["ticker"], "Nome": c["nome"],
                     "Prezzo": c["prezzo"],
                     "Che cosa ne ha fatto il sistema": _origine_viva(c["origine"])},
                    **{_ETV_BREVE[_v].capitalize(): c.get(_v) for _v in _vend},
                    **{"Bersaglio": c.get("soglia_pct"),
                       "Periodo": ("prima delle regole" if c["retro"] else "prova vera")})
                    for c in sorted(_cs, key=lambda c: (c["giorno"], c["ticker"]), reverse=True)]),
                    hide_index=True, use_container_width=True, column_config=_cfg_t)
                st.caption("Una casella vuota vuol dire che quell'esito non è ancora maturato. "
                           "«Bersaglio» è il guadagno a cui si sarebbe venduto con la vendita al "
                           "bersaglio.")
        else:
            st.info("⏳ Questo metodo non ha ancora scelto niente con queste impostazioni.")

    # -----------------------------------------------------------------------
    # CALENDARIO: gli stessi metodi divisi per periodo di scelta
    # -----------------------------------------------------------------------
    elif _mtab == "calendario":
        st.markdown("## 📅 Calendario dei risultati")
        st.caption("Gli stessi metodi, divisi per il periodo in cui hanno scelto: si vede se un metodo "
                   "va bene sempre o solo in certe settimane, e se sta migliorando o peggiorando. La "
                   "resa di un periodo matura nei giorni successivi.")
        _cg1, _cg2 = st.columns([1, 2])
        _gran = _cg1.segmented_control(
            "Raggruppa per", ["settimana", "mese"], default="settimana",
            format_func=lambda k: "📆 Settimana" if k == "settimana" else "🗓️ Mese",
            required=True, key="met_gran") or "settimana"
        _svc = _cg2.segmented_control("Vendendo", list(_vend), default=_vend[1],
                                      format_func=lambda k: _ETV[k], required=True,
                                      key="met_vend_c") or _vend[1]
        _cal = fu.calendario_metodi(_cm, _svc, _gran, _amt, _fee, _mper)
        _ordine = ["sistema_vero"] + _metodi_veri
        if not any((p["celle"].get(k) or {}).get("n") for p in _cal for k in _ordine):
            st.info("⏳ Nessun risultato maturo con questa regola di vendita: il calendario si riempie "
                    "man mano che le scelte maturano.")
        else:
            st.dataframe(pd.DataFrame([dict(
                {"Periodo": p["etichetta"]},
                **{_nome_m(k): ((p["celle"].get(k) or {}).get("med")
                                if (p["celle"].get(k) or {}).get("n") else None) for k in _ordine})
                for p in _cal]), hide_index=True, use_container_width=True,
                column_config={_nome_m(k): st.column_config.NumberColumn(_nome_m(k), format="%+.2f%%")
                               for k in _ordine})
            st.caption("Ogni casella è la resa tipica delle scelte fatte in quel periodo. Vuota: "
                       "nessun caso maturo.")
            _segui = st.selectbox("Quale metodo seguire nel tempo", _metodi_veri,
                                  format_func=lambda k: _info[k]["nome"], key="met_cal_sel")
            _netto_c = f"Netto medio su €{_amt:,.0f}"
            _righe_c = []
            for p in _cal:
                c = p["celle"].get(_segui) or {}
                v = p["celle"].get("sistema_vero") or {}
                _righe_c.append({
                    "Periodo": p["etichetta"], "Scelte": c.get("scelte") or 0,
                    "Casi maturi": c.get("n") or 0,
                    "Resa tipica": (c.get("med") if c.get("n") else None),
                    "In guadagno": (c.get("hit") if c.get("n") else None),
                    _netto_c: (c.get("netto_medio") if c.get("n") else None),
                    "In tasca in tutto": (c.get("netto_totale") if c.get("n") else None),
                    "Sistema vero, resa tipica": (v.get("med") if v.get("n") else None)})
            st.dataframe(pd.DataFrame(_righe_c), hide_index=True, use_container_width=True,
                         column_config={
                             "Resa tipica": st.column_config.NumberColumn("Resa tipica", format="%+.2f%%"),
                             "In guadagno": st.column_config.NumberColumn("In guadagno", format="%d%%"),
                             _netto_c: st.column_config.NumberColumn(_netto_c, format="%+.2f €"),
                             "In tasca in tutto": st.column_config.NumberColumn("In tasca in tutto", format="%+.2f €"),
                             "Sistema vero, resa tipica": st.column_config.NumberColumn(
                                 "Sistema vero, resa tipica", format="%+.2f%%")})
            _per = list(reversed(_cal))
            _fc = go.Figure()
            for _k, _colr, _nm in ((_segui, _COL_MET, _info[_segui]["nome"]),
                                   ("sistema_vero", _COL_VIVO, "⭐ Il sistema vero")):
                _pts = [(p["etichetta"], (p["celle"].get(_k) or {}).get("med"),
                         (p["celle"].get(_k) or {}).get("n") or 0) for p in _per]
                _pts = [x for x in _pts if x[1] is not None and x[2]]
                if _pts:
                    _fc.add_trace(go.Scatter(
                        x=[x[0] for x in _pts], y=[x[1] for x in _pts], mode="lines+markers",
                        name=_nm, line=dict(color=_colr, width=2), marker=dict(size=8),
                        customdata=[x[2] for x in _pts],
                        hovertemplate=_nm + " · %{x}: %{y:+.2f}% (%{customdata} casi)<extra></extra>"))
            if _fc.data:
                _fc.add_hline(y=0, line=dict(color="gray", width=1))
                _fc.update_layout(height=320, margin=dict(t=50, b=10, l=10, r=10),
                                  yaxis_title="Resa tipica (%)", hovermode="closest",
                                  legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
                _fc.update_xaxes(fixedrange=True, categoryorder="array",
                                 categoryarray=[p["etichetta"] for p in _per])
                _fc.update_yaxes(fixedrange=True)
                st.plotly_chart(_fc, use_container_width=True, key="met_calendario", config=_CFG)

    # -----------------------------------------------------------------------
    # CONTRO IL SISTEMA VERO: giornata per giornata, prova vera separata, e un verdetto onesto
    # -----------------------------------------------------------------------
    elif _mtab == "confronto":
        st.markdown("## ⚖️ Ogni metodo contro il sistema vero")
        st.caption("Il confronto si fa **giornata per giornata**: le occasioni dello stesso giorno "
                   "salgono e scendono insieme, quindi la domanda giusta non è «chi ha la resa più "
                   "alta» ma «in quante giornate il metodo ha scelto meglio del sistema vero». Conta "
                   "la **prova vera**, cioè i giorni da quando le regole sono state fissate: quelli "
                   "prima sono serviti a sceglierle. Si decide sulla vendita dopo un mese, e non "
                   "prima di 30 occasioni e 15 giornate.")
        _vc = [v for v in _vend if v != "soglia"]
        _cfg_c = {"Metodo, resa tipica": st.column_config.NumberColumn("Metodo, resa tipica", format="%+.2f%%"),
                  "Metodo, in guadagno": st.column_config.NumberColumn("Metodo, in guadagno", format="%d%%"),
                  "Sistema vero, resa tipica": st.column_config.NumberColumn("Sistema vero, resa tipica", format="%+.2f%%"),
                  "Sistema vero, in guadagno": st.column_config.NumberColumn("Sistema vero, in guadagno", format="%d%%")}
        for _k in _metodi_veri:
            _m = _info[_k]
            with st.container(border=True):
                st.markdown(f"### {_m['nome']}")
                st.caption(f"{_m['breve'][:1].upper()}{_m['breve'][1:]}. Regole fissate il "
                           f"{_data_it(_m['definito_il'])}.")
                _rr = []
                for _pk, _pet in (("prova", "Prova vera"), ("prima", "Prima delle regole")):
                    for _v in _vc:
                        _b = fu.confronto_col_vivo(_cm, _k, _v, _pk)
                        _o, _vv = _b["ombra"], _b["vivo"]
                        _rr.append({
                            "Periodo": _pet, "Vendendo": _ETV_BREVE[_v],
                            "Metodo, casi": _o["quante"], "Metodo, resa tipica": _o["mediana"],
                            "Metodo, in guadagno": _o["in_guadagno_pct"],
                            "Sistema vero, casi": _vv["quante"],
                            "Sistema vero, resa tipica": _vv["mediana"],
                            "Sistema vero, in guadagno": _vv["in_guadagno_pct"],
                            "Giornate vinte dal metodo": (
                                f"{_b['giornate_ombra_meglio']} su {_b['giornate_con_entrambi']}"
                                if _b["giornate_con_entrambi"] else "—")})
                st.dataframe(pd.DataFrame(_rr), hide_index=True, use_container_width=True,
                             column_config=_cfg_c)
                _vdt = fu.verdetto_metodo(_cm, _k)
                (st.success if _vdt["stato"] == "ok" else
                 st.error if _vdt["stato"] == "no" else st.info)(_vdt["testo"])
        st.caption("«Sistema vero» sono le occasioni che il sistema ha comprato nelle **stesse "
                   "giornate** in cui il metodo ha scelto qualcosa: così il confronto non dipende da "
                   "quali giorni sono capitati a ciascuno.")

    st.caption("**Regole ferme.** Le regole di un metodo non si cambiano mai: cambiarle riscriverebbe "
               "a posteriori che cosa avrebbe scelto, e la prova non varrebbe più niente. Chi vuole "
               "regole diverse ne definisce uno nuovo, che parte da zero. Tutte le scelte restano in "
               "archivio per sempre, giorno per giorno."
               + (f" Conti aggiornati al **{_cm['aggiornato']}**."
                  if _cm.get("aggiornato") and not _cm.get("anteprima") else ""))
    st.stop()


# ===========================================================================
# SEZIONE: DIARIO DEI DATI — il registro permanente di tutto ciò che gli scenari misurano
# ===========================================================================
if section.startswith("Diario"):
    page_header("Diario dei dati",
                "Tutto quello che il sistema mette a verbale sulla vita di un'occasione, "
                "evento per evento, con i valori del momento in cui è avvenuto.")
    if not fu.cloud_mode():
        try:
            fu.aggiorna_eventi()
        except Exception:
            pass
    _rie = fu.diario_riepilogo()
    st.caption("A che serve questa sezione: gli scenari misurano quanto avresti guadagnato "
               "comprando in un certo momento. Perché la misura valga qualcosa, i valori di quel "
               "momento devono essere **scritti quando il momento avviene** — non ricostruiti dopo. "
               "Qui vedi cosa è stato scritto, quando, e con quali numeri. Le righe non si "
               "modificano e non si cancellano mai.")

    if not _rie["righe"]:
        st.info("⏳ **Il diario è vuoto: è appena entrato in funzione.** Si riempie da solo al "
                "primo giro del sorvegliante automatico, e da lì in avanti ogni occasione lascia "
                "una traccia a ogni passaggio. I dati dei giorni scorsi non ci sono, per scelta: "
                "erano ricostruiti a posteriori e non affidabili.")
    else:
        _d1, _d2, _d3 = st.columns(3)
        _d1.metric("Eventi a verbale", f"{_rie['righe']}")
        _d2.metric("Occasioni seguite", f"{_rie['episodi']}")
        _d3.metric("In funzione dal", _rie["dal"] or "—")

    # I NOMI, e soprattutto A CHE SERVE ogni evento, si RICAVANO dall'elenco degli scenari: non si
    # riscrivono a mano. Quando gli scenari sono passati da quattro a cinque questa tabella era
    # rimasta indietro e diceva tre cose false — che l'ingresso in osservazione non fosse un momento
    # d'acquisto, che la salita del 2% lo fosse, e che i momenti fossero quattro. Un elenco scritto
    # due volte prima o poi divergerà: ora c'è una sola fonte.
    _NOMI_EV = {
        "ingresso_osservazione": "👀 Entra in osservazione",
        "ingresso_anticipo": "🔭 Entra in «In anticipo»",
        "fine_osservazione": "⏳ Finisce l'osservazione",
        "salita_2pct": "📈 È salito del 2%",
        "promozione": "📌 Entra in Monitoraggio",
        "fine_verifica": "✅ Finisce la verifica",
        "uscita": "🚪 Esce dal Monitoraggio",
    }
    _SERVE_EV = {
        "ingresso_osservazione": "apre l'episodio: da qui il sistema lo segue",
        "ingresso_anticipo": "il pre-segnale diventa solido (convenienza almeno 65)",
        "fine_osservazione": "finiscono i giorni di osservazione (3 breve / 7 lungo)",
        "salita_2pct": "il prezzo è risalito del 2%: è la condizione che apre la promozione",
        "promozione": "entra nel Monitoraggio",
        "fine_verifica": "finiscono i giorni di verifica (5 breve / 10 lungo)",
        "uscita": "chiude l'episodio: il sistema la toglie",
    }
    # quale evento è il momento d'acquisto di quale scenario, col suo NUMERO: è il numero che si
    # legge sulle schede (1️⃣…5️⃣), quindi lega la tabella alle sotto-sezioni senza ripetere i nomi
    # (che, annidati fra virgolette, diventavano illeggibili). Niente grassetto: dentro una tabella
    # non viene reso e si vedrebbero gli asterischi.
    _ACQ_DI = {_ev: _i for _i, (_k, _ev, _n, _a) in enumerate(fu.SCENARI_ACQUISTO, 1)}
    _ET_EV = {_e: (_NOMI_EV.get(_e, _e),
                   (f"🛒 acquisto dello scenario {_ACQ_DI[_e]}" if _e in _ACQ_DI
                    else _SERVE_EV.get(_e, "")))
              for _e in fu.EVENTI}
    st.markdown("### Che cosa viene messo a verbale")
    st.dataframe(pd.DataFrame([{
        "Evento": _ET_EV[e][0], "A che serve": _ET_EV[e][1],
        "Quante volte": _rie["per_evento"].get(e, 0),
    } for e in fu.EVENTI]), use_container_width=True, hide_index=True)
    st.caption(f"**{len(_ACQ_DI)} di questi eventi sono un momento d'acquisto** di uno scenario: è "
               f"per questo che il prezzo e i numeri di qualità di quel giorno devono essere esatti. "
               f"Gli altri {len(fu.EVENTI) - len(_ACQ_DI)} servono a delimitare l'episodio e a "
               f"spiegare il percorso, ma su di essi non si compra.")
    st.caption("L'ordine è quello del percorso tipico, ma **i tre eventi centrali possono "
               "scambiarsi**: un'occasione entra in «In anticipo» quando la convenienza sale a 65, "
               "che di solito avviene *durante* l'osservazione e non dopo (sui dati: 41 righe su "
               "42), e il prezzo può fare il 2% prima o dopo che l'osservazione finisca. L'unica "
               "cosa garantita è che la promozione arriva dopo entrambe, perché le richiede tutte "
               "e due.")

    _epi = fu.diario_episodi()
    if _epi:
        st.markdown("### Le occasioni, una per una")
        _righe_ep = []
        for _eid, _ep in sorted(_epi.items(), key=lambda kv: -len(kv[1]["eventi"])):
            _ev = _ep["eventi"]
            _righe_ep.append({
                "Titolo": _ep["ticker"],
                "Tipo": "⚡ Breve" if _ep["kind"] == "short" else "🏛️ Lungo",
                "Eventi": f"{len(_ev)} su {len(fu.EVENTI)}",
                **{_ET_EV[e][0]: (str((_ev.get(e) or {}).get("data") or "")[:10] or "—")
                   for e in fu.EVENTI},
            })
        st.dataframe(pd.DataFrame(_righe_ep), use_container_width=True, hide_index=True)
        st.caption("Una riga per occasione, e in ogni colonna il giorno in cui quell'evento è "
                   "avvenuto. Le caselle con «—» sono eventi non ancora accaduti: per esempio la "
                   "fine della verifica arriva 5 giorni di Borsa dopo la promozione (10 per il "
                   "lungo periodo).")

        _scelto = st.selectbox("Guarda i numeri di un'occasione", sorted(_epi.keys()),
                               format_func=lambda k: f"{_epi[k]['ticker']} — dal {k.split(':')[-1]}")
        if _scelto:
            _ev = _epi[_scelto]["eventi"]
            st.dataframe(pd.DataFrame([{
                "Evento": _ET_EV[e][0],
                "Quando": (str((_ev.get(e) or {}).get("data") or "")[:16] or "—"),
                "Prezzo": (_ev.get(e) or {}).get("prezzo"),
                "Convenienza": (_ev.get(e) or {}).get("conv"),
                "Salita": (_ev.get(e) or {}).get("prob_gain"),
                "Perdita": (_ev.get(e) or {}).get("prob_loss"),
                "Scritto il": (str((_ev.get(e) or {}).get("scritto_il") or "")[:16] or "—"),
            } for e in fu.EVENTI if e in _ev]), use_container_width=True, hide_index=True,
                column_config={
                    "Prezzo": st.column_config.NumberColumn(format="%.2f"),
                    "Convenienza": st.column_config.NumberColumn(format="%d"),
                    "Salita": st.column_config.NumberColumn("📈 Salita", format="%d%%"),
                    "Perdita": st.column_config.NumberColumn("📉 Perdita", format="%d%%"),
                    "Scritto il": st.column_config.TextColumn("Scritto il",
                        help="Quando il sistema ha messo a verbale la riga. Se è molto vicino alla "
                             "colonna «Quando», i valori sono quelli veri di quel momento e non "
                             "una ricostruzione."),
                })
            st.caption("La colonna **Scritto il** è la garanzia: se coincide con «Quando», quei "
                       "numeri sono stati registrati mentre il momento avveniva. È la differenza "
                       "fra un dato misurato e un dato ricostruito.")

            # --- LE SOGLIE CANDIDATE DI QUESTA OCCASIONE ----------------------------------------
            # Perché sono più di una: il bersaglio storico dell'app (la media a 50 giorni) misurato
            # sui dati veri viene toccato solo nel 23% dei casi, e il tasso crolla con la distanza
            # (entro il 5% viene raggiunto sempre, oltre il 50% mai). Nessuna formula alternativa è
            # però risultata migliore. Quindi si registrano tutte alla data dell'acquisto e si
            # misurerà quale funziona, invece di deciderlo a tavolino.
            st.markdown("##### 🎯 Le soglie di vendita a verbale, formula per formula")
            _righe_sog = []
            for _e in fu.EVENTI:
                _r = _ev.get(_e) or {}
                _sog = _r.get("soglie") or {}
                if not _sog:
                    continue
                _dist = fu.distanze_soglie(_r.get("prezzo"), _sog, _r.get("atr"))
                _esiti = _r.get("res_soglia") or {}
                for _nome, _lab in fu.SOGLIE_NOMI.items():
                    _liv = _sog.get(_nome)
                    _d = _dist.get(_nome) or {}
                    _es = _esiti.get(_nome) or {}
                    _righe_sog.append({
                        "Momento": _NOMI_EV.get(_e, _e),
                        "Formula": _lab + (" ⭐" if _nome == fu.SOGLIA_USATA else ""),
                        "Prezzo pagato": _r.get("prezzo"),
                        "Soglia": _liv,
                        "Distanza": (_d.get("pct") if _liv is not None else None),
                        "In ATR": (_d.get("atr") if _liv is not None else None),
                        "Toccata?": ("—" if not _es else ("✅ sì" if _es.get("toccato") else "❌ no")),
                        "Dopo giorni": (_es.get("giorni") if _es else None),
                        "Risultato": (_es.get("ret") if _es else None),
                    })
            if not _righe_sog:
                st.caption("Nessuna soglia a verbale per questa occasione: le soglie si registrano "
                           "solo sui momenti in cui si compra, e da quando questa funzione è in "
                           "funzione.")
            else:
                st.dataframe(pd.DataFrame(_righe_sog), use_container_width=True, hide_index=True,
                             column_config={
                                 "Prezzo pagato": st.column_config.NumberColumn(format="%.2f"),
                                 "Soglia": st.column_config.NumberColumn(format="%.2f",
                                     help="Il prezzo a cui quella formula dice di vendere. Vuoto "
                                          "quando la formula darebbe un valore sotto il prezzo "
                                          "pagato: un obiettivo già raggiunto non è un obiettivo, e "
                                          "in quel caso non viene creata nessuna cella."),
                                 "Distanza": st.column_config.NumberColumn(format="%+.1f%%",
                                     help="Quanto deve salire il prezzo per toccare la soglia. È il "
                                          "numero che predice se verrà toccata, molto più della "
                                          "formula: entro il 5% viene raggiunta quasi sempre, oltre "
                                          "il 50% praticamente mai."),
                                 "In ATR": st.column_config.NumberColumn(format="%.1f",
                                     help="La stessa distanza misurata in «giornate tipiche» del "
                                          "titolo. Serve a confrontare titoli tranquilli e titoli "
                                          "che si muovono molto: 4 ATR sono lontani per tutti."),
                                 "Dopo giorni": st.column_config.NumberColumn(format="%d",
                                     help="Quanti giorni sono passati fra l'acquisto e il momento in "
                                          "cui la soglia è stata toccata."),
                                 "Risultato": st.column_config.NumberColumn(format="%+.2f%%",
                                     help="Il rendimento di quella vendita: la soglia se è stata "
                                          "toccata, altrimenti la chiusura di fine finestra (30 "
                                          "giorni, un anno per il lungo periodo)."),
                             })
                st.caption("La formula con la ⭐ è quella che alimenta la colonna «alla soglia» negli "
                           "scenari: la più bassa fra la media a 50 giorni e prezzo più 4 ATR. Tiene "
                           "la logica storica dell'app e taglia i bersagli assurdi — nel registro "
                           "vecchio ce n'era uno a +531%, che non poteva essere raggiunto da nessuno. "
                           "Le altre vengono calcolate e conservate per poterle confrontare fra "
                           "qualche mese sulle stesse occasioni: è un confronto appaiato, quindi "
                           "servono molti meno casi che misurandole separatamente.")
    st.stop()

# ===========================================================================
# SEZIONE: ARCHIVIO — l'esperienza del sistema, giorno per giorno
# ===========================================================================
if section.startswith("Archivio"):
    page_header("Archivio",
                "Tutto quello che il sistema ha visto e pensato, giorno per giorno. "
                "È da qui che con il tempo si capisce che aspetto hanno le occasioni "
                "che fanno guadagnare e quelle che fanno perdere.")
    st.caption("Come è fatto: **una pagina per ogni giornata**, e le pagine dei giorni passati non "
               "si riaprono mai in scrittura. Scrivere i dati di oggi non può toccare nessun altro "
               "giorno, come su un'agenda di carta. Nel caso peggiore in assoluto si perdono le "
               "righe di oggi — mai un giorno di un mese scorso.")

    def _fmt_val(x, dec=2):
        """Un numero in italiano, o un trattino se non c'e."""
        try:
            return ("%.*f" % (dec, float(x))).replace(".", ",")
        except (TypeError, ValueError):
            return "—"

    def _fmt_pct(x, dec=2):
        try:
            return ("%+.*f%%" % (dec, float(x))).replace(".", ",")
        except (TypeError, ValueError):
            return "—"

    _arc_tab = st.segmented_control(
        "Cosa guardare",
        ["copertura", "calendario", "occasione", "imparato"],
        default="copertura", required=True, key="arc_tab",
        format_func=lambda k: {"copertura": "📦 Cosa c'è dentro",
                               "calendario": "📅 Calendario",
                               "occasione": "🔎 Una singola occasione",
                               "imparato": "🧠 Cosa se ne impara"}.get(k, k)) or "copertura"

    # ---------------------------------------------------------------- copertura
    if _arc_tab == "copertura":
        # Il conteggio lo fa già il lavoro automatico a ogni passata: rifarlo qui rileggeva 60
        # giorni di profili da GitHub (misurato: 50 s). Il pulsante lo rifà dal vivo, come prima.
        _cop, _cop_quando = (None, None) if st.session_state.get("arc_cop_vivo") else fu.copertura_salvata()
        if _cop is None:
            _cop = fu.copertura_archivio()
        _st = fu.stato_archivio()
        _cq1, _cq2 = st.columns([3, 1])
        if _cop_quando:
            _cq1.caption(f"🤖 Conteggio del sistema delle {str(_cop_quando)[11:16]} del "
                         f"{str(_cop_quando)[8:10]}/{str(_cop_quando)[5:7]}: lo rifà a ogni passata.")
            if _cq2.button("🔄 Ricalcola adesso", use_container_width=True, key="arc_cop_ricalcola",
                           help="Rilegge 60 giorni di profili: ci vuole circa un minuto."):
                st.session_state["arc_cop_vivo"] = True
                st.rerun()
        else:
            _cq1.caption("🔎 Conteggio fatto adesso.")
        if not _cop["righe_totali"]:
            st.info("⏳ L'archivio è vuoto: si riempie da solo, a partire dal primo giro del "
                    "lavoro automatico dopo la messa in funzione. Ogni giro registra le occasioni "
                    "che il sistema compra e quelle che boccia, col motivo del rifiuto.")
        _c = st.columns(4)
        _c[0].metric("Righe in archivio", _cop["righe_totali"])
        _c[1].metric("Occasioni comprate", _cop["occasioni_comprate"],
                     help="Contate sugli ultimi due mesi. Il totale in archivio, sopra, copre "
                          "tutta la storia.")
        _c[2].metric("Occasioni bocciate", _cop["bocciate"],
                     help="Sono le più preziose: senza contro-esempi non si impara niente. "
                          "Quelle bocciate pur avendo un buon giudizio sono il caso più "
                          "informativo che esista.")
        _c[3].metric("Giorni coperti", _cop["giorni_coperti"])
        st.caption(f"I riquadri centrali e le tabelle qui sotto sono calcolati sugli ultimi due "
                   f"mesi (dal {data_it(_cop['dettagli_dal'])}): aprire questa pagina non deve "
                   f"scaricare tutto l'archivio ogni volta. Il numero di righe in archivio invece "
                   f"è quello vero e completo — lo sa l'elenco dei file, senza aprirne nessuno.")
        # LA COPERTURA DEL SETTORE, in chiaro. Il 21/08/2026 solo 8 occasioni su 22 avevano il
        # contesto settoriale: il sistema prende il settore da due fonti con nomi diversi e il
        # collegamento all'ETF di riferimento falliva in silenzio. Ora c'e una tabella di sinonimi,
        # e questo riquadro esiste perche se il buco si ripresenta si veda subito.
        _q_com = _cop.get("occasioni_comprate") or 0
        _q_set = _cop.get("con_contesto_settore") or 0
        if _q_com:
            _pc_set = 100 * _q_set / _q_com
            _msg = (f"Occasioni con il contesto del settore a verbale: **{_q_set} su {_q_com}** "
                    f"({_pc_set:.0f}%).")
            if _cop.get("senza_settore"):
                _msg += (f" {_cop['senza_settore']} non hanno il settore perché la fonte non lo ha "
                         "dato: per quelle resta il contesto del mercato, non quello del settore.")
            # LE BOCCIATE, contate a parte. Sono la maggioranza delle righe e sul breve periodo il
            # settore non viene nemmeno chiesto (costa una chiamata in più per titolo), quindi la
            # loro copertura è molto più bassa: mescolarla con quella delle comprate nascondeva
            # entrambe. Sono i contro-esempi, cioè metà del valore dell'archivio.
            _b_tot = _cop.get("bocciate") or 0
            _b_set = _cop.get("bocciate_con_settore") or 0
            if _b_tot:
                _msg += (f" Fra le **bocciate**, invece, ce l'hanno {_b_set} su {_b_tot} "
                         f"({100 * _b_set / _b_tot:.0f}%): sul breve periodo il settore non viene "
                         f"chiesto, perché costerebbe una chiamata in più per ogni titolo guardato.")
            if _cop.get("settore_non_riconosciuto"):
                st.warning("⚠️ " + _msg + " Nomi di settore che il sistema **non riesce a "
                           "collegare** al loro settore di riferimento: "
                           + ", ".join(f"«{x}»" for x in _cop["settore_non_riconosciuto"][:8])
                           + ". Per queste occasioni il confronto col settore non viene registrato.")
            elif _pc_set < 80:
                st.warning("⚠️ " + _msg)
            else:
                st.caption(_msg)

        if _cop.get("senza_profilo"):
            st.caption(f"Di quelle bocciate, **{_cop['senza_profilo']}** sono a verbale col solo "
                       "nome e il motivo, senza caratteristiche: sono i due punti ciechi del "
                       "sistema — i titoli con troppa poca storia e quelli oltre il tetto "
                       "dell'universo, che non vengono nemmeno aperti. Registrarne il nome serve "
                       "a poter controllare, fra qualche mese, se quel tetto ci costa occasioni.")

        if _cop["per_motivo_di_scarto"]:
            st.markdown("##### Perché sono state bocciate")
            _righe_m = [{"Motivo": fu.MOTIVI_SCARTO.get(k, k or "—"), "Quante": v}
                        for k, v in sorted(_cop["per_motivo_di_scarto"].items(),
                                           key=lambda kv: -kv[1])]
            st.dataframe(pd.DataFrame(_righe_m), use_container_width=True, hide_index=True)
            st.caption("Il motivo viene preso **nell'istante del rifiuto**. Non è un dettaglio: a "
                       "posteriori metà delle bocciature non è ricostruibile, e senza il motivo non "
                       "si scopre mai che è il filtro a sbagliare invece del titolo.")

        if _cop["per_momento"]:
            st.markdown("##### In quale momento sono state comprate")
            _nomi_mom = {ev: nome for _c2, ev, nome, _a in fu.SCENARI_ACQUISTO}
            st.dataframe(pd.DataFrame([{"Momento": _nomi_mom.get(k, k or "—"), "Quante": v}
                                       for k, v in sorted(_cop["per_momento"].items(),
                                                          key=lambda kv: -kv[1])]),
                         use_container_width=True, hide_index=True)

        st.markdown("##### I file dell'archivio")
        _aree = [{"Archivio": {"archivio/profili": "Profili delle occasioni",
                               "archivio/esiti": "Com'è andata",
                               "archivio/mondo": "Com'era il mondo",
                               "archivio/settori": "Come stavano i settori",
                               "archivio/notizie": "Notizie col riassunto",
                               "archivio/scatti": "Scatti del monitoraggio",
                               "archivio/osservazioni": "Punti di osservazione",
                               "archivio/regole": "Regole del giorno",
                               "archivio/ombra": "Scelte dei metodi in ombra",
                               "archivio/metodi_avvii": "Avvio dei metodi"}.get(a, a),
                  "File": d["file"], "Righe": d["righe"], "Dal": d["primo"], "Al": d["ultimo"]}
                 for a, d in sorted(_st["aree"].items())]
        if _aree:
            st.dataframe(pd.DataFrame(_aree), use_container_width=True, hide_index=True)
        if _st.get("salvataggi_falliti"):
            st.error("⚠️ Salvataggi non riusciti su: " + ", ".join(_st["salvataggi_falliti"])
                     + ". I dati di quel giro potrebbero non essere stati conservati sul "
                       "server: va controllato il collegamento al deposito dei dati.")
        if _st.get("in_coda"):
            st.warning(f"{_st['in_coda']} righe sono in attesa di essere salvate. Non sono perse: "
                       "restano in coda e il prossimo giro riprova.")

        st.markdown("##### Cosa NON finisce in archivio")
        st.caption("Dichiarato qui invece di scoprirlo fra un anno. «Registriamo tutto» è una frase "
                   "che va verificata, non ripetuta.")
        for _x in _cop["non_registrate"]:
            st.markdown(f"- {_x}")
        if st.button("Ricontrolla i conteggi dei file",
                     help="Riallinea l'elenco dell'archivio ai file che esistono davvero. Serve "
                          "solo se un salvataggio è rimasto a metà: non cancella niente, "
                          "ricontrolla i numeri."):
            _rip = fu.ripara_indice()
            st.success(f"Controllati. Conteggi corretti: {_rip['riparate']}.")
            if _rip.get("dettagli"):
                st.dataframe(pd.DataFrame(_rip["dettagli"]), use_container_width=True,
                             hide_index=True)

    # ---------------------------------------------------------------- calendario
    elif _arc_tab == "calendario":
        _giorni = fu.giorni_archivio()
        if not _giorni:
            st.info("⏳ Nessuna giornata in archivio per ora. La prima pagina del calendario "
                    "compare dopo il primo giro del lavoro automatico.")
        else:
            _g = st.selectbox("Giornata", _giorni, index=0, key="arc_giorno",
                              format_func=lambda g: data_it(g),
                              help="Ogni giornata è un file suo. Aprire una giornata non tocca "
                                   "le altre.")
            _pag = fu.giornata(_g)
            _m = _pag.get("mondo") or {}
            st.markdown(f"### {data_it(_g)}")

            if _m:
                st.markdown("##### Com'era il mondo quel giorno")
                _reg = (_m.get("regime") or {})
                _cm = st.columns(5)
                _cm[0].metric("Paura", _fmt_val((_m.get("paura") or {}).get("valore")),
                              help="L'indice della paura: sotto 18 mercato calmo, sopra 35 crash.")
                _cm[1].metric("Clima", _reg.get("etichetta") or "—")
                _cm[2].metric("S&P 500 a 1 mese",
                              _fmt_pct((_m.get("sp500") or {}).get("var_1m")))
                _cm[3].metric("Curva dei tassi", _fmt_val(_m.get("curva_tassi")),
                              help="Tasso a 10 anni meno quello a 3 mesi. Negativa = il mercato "
                                   "teme una recessione.")
                _amp = (_m.get("ampiezza_mercato") or {}).get("a_5_giorni") or {}
                _cm[4].metric("Titoli in salita", _fmt_pct(_amp.get("in_salita_pct")),
                              help="Quanti dei titoli guardati stavano salendo. È la differenza "
                                   "fra «è scesa lei» e «è scesa tutta la borsa».")
                _altri = [("nasdaq", "Nasdaq"), ("piccole", "Società piccole"),
                          ("europa", "Europa"), ("dollaro", "Dollaro"), ("petrolio", "Petrolio"),
                          ("oro", "Oro"), ("rame", "Rame"),
                          ("obbl_rischiose", "Obbligazioni rischiose"),
                          ("obbl_lunghe", "Obbligazioni lunghe"),
                          ("tasso_10a", "Tasso a 10 anni"), ("tasso_3m", "Tasso a 3 mesi")]
                _rm = [{"Indicatore": _lab, "Valore": (_m.get(_k) or {}).get("valore"),
                        "5 giorni": (_m.get(_k) or {}).get("var_5g"),
                        "1 mese": (_m.get(_k) or {}).get("var_1m"),
                        "3 mesi": (_m.get(_k) or {}).get("var_3m")}
                       for _k, _lab in _altri if _m.get(_k)]
                if _rm:
                    with st.expander("Tutti gli indicatori del mondo di quel giorno"):
                        st.dataframe(pd.DataFrame(_rm), use_container_width=True, hide_index=True,
                                     column_config={
                                         "Valore": st.column_config.NumberColumn(format="%.2f"),
                                         "5 giorni": st.column_config.NumberColumn(format="%+.2f%%"),
                                         "1 mese": st.column_config.NumberColumn(format="%+.2f%%"),
                                         "3 mesi": st.column_config.NumberColumn(format="%+.2f%%")})

            if _pag.get("settori"):
                st.markdown("##### Come stavano i settori")
                st.dataframe(pd.DataFrame([
                    {"Settore": s.get("settore"), "1 mese": s.get("var_1m"),
                     "3 mesi": s.get("var_3m"),
                     "Meglio o peggio dell'indice (1 mese)": s.get("forza_var_1m")}
                    for s in sorted(_pag["settori"],
                                    key=lambda s: -(s.get("forza_var_1m") or -99))]),
                    use_container_width=True, hide_index=True, column_config={
                        "1 mese": st.column_config.NumberColumn(format="%+.2f%%"),
                        "3 mesi": st.column_config.NumberColumn(format="%+.2f%%"),
                        "Meglio o peggio dell'indice (1 mese)":
                            st.column_config.NumberColumn(
                                format="%+.2f%%",
                                help="Quanto il settore ha fatto meglio o peggio del mercato. "
                                     "È così che «il settore era in crisi» diventa un numero.")})

            _co1, _co2 = st.columns(2)
            _co1.metric("Occasioni comprate", len(_pag["occasioni"]))
            _co2.metric("Occasioni bocciate", len(_pag["scartate"]))

            def _tab_profili(righe, scarti):
                _out = []
                for p in righe:
                    _t = p.get("titolo") or {}
                    _r = {"Titolo": p.get("ticker"), "Tipo": ("Breve" if p.get("kind") == "short"
                                                              else "Lungo"),
                          "Prezzo": p.get("prezzo"), "Giudizio": p.get("convenienza"),
                          "Forza RSI": _t.get("rsi"), "Sceso dai massimi": _t.get("dd_high"),
                          "Settore": p.get("settore"), "Trovata fra": p.get("origine")}
                    if scarti:
                        _r["Perché bocciata"] = fu.MOTIVI_SCARTO.get(p.get("motivo"),
                                                                     p.get("motivo") or "—")
                    else:
                        _nomi = {ev: nome for _c3, ev, nome, _a in fu.SCENARI_ACQUISTO}
                        _r["Momento"] = _nomi.get(p.get("momento"), p.get("momento") or "—")
                    _out.append(_r)
                return pd.DataFrame(_out)

            _cfg = {"Prezzo": st.column_config.NumberColumn(format="%.2f"),
                    "Forza RSI": st.column_config.NumberColumn(format="%.0f"),
                    "Sceso dai massimi": st.column_config.NumberColumn(format="%+.1f%%")}
            if _pag["occasioni"]:
                st.markdown("##### Le occasioni comprate quel giorno")
                st.dataframe(_tab_profili(_pag["occasioni"], False), use_container_width=True,
                             hide_index=True, column_config=_cfg)
            if _pag["scartate"]:
                st.markdown("##### Le occasioni bocciate quel giorno")
                st.dataframe(_tab_profili(_pag["scartate"], True), use_container_width=True,
                             hide_index=True, column_config=_cfg)
                st.caption("Queste righe sono il contro-esempio. Senza di loro si imparerebbe solo "
                           "fra le prescelte, e non si scoprirebbe mai se è il filtro d'ingresso a "
                           "sbagliare.")
            if _pag.get("notizie"):
                st.markdown("##### Le notizie di quel giorno")
                for _n in _pag["notizie"]:
                    with st.expander(f"{_n.get('ticker')} — {_n.get('tono') or 'tono non valutato'}"
                                     f" · {_n.get('quante')} notizie"):
                        if _n.get("bandiere_rosse"):
                            st.warning("Segnali di allarme trovati nei titoli: "
                                       + ", ".join(_n["bandiere_rosse"]))
                        for _v in (_n.get("notizie") or []):
                            _fo = fu.testo_sicuro(_v.get('fonte') or "fonte ignota")
                            st.markdown(f"**{fu.testo_sicuro(_v.get('titolo'))}** — *{_fo}*, "
                                        f"{data_it(_v.get('data'))}")
                            if _v.get("riassunto"):
                                st.caption(fu.testo_sicuro(_v["riassunto"])
                                           + (" […]" if _v.get("riassunto_tagliato") else ""))
            if _pag.get("esiti_maturati"):
                st.markdown("##### Gli esiti maturati quel giorno")
                st.dataframe(pd.DataFrame([
                    {"Titolo": e.get("ticker"), "Comprata il": e.get("comprato_il"),
                     "Dopo": e.get("orizzonte"), "Risultato": e.get("resa"),
                     "Massimo toccato": e.get("max_toccato"),
                     "Minimo toccato": e.get("min_toccato"),
                     "Giorni al massimo": e.get("giorni_al_massimo")}
                    for e in _pag["esiti_maturati"]]), use_container_width=True, hide_index=True,
                    column_config={
                        "Risultato": st.column_config.NumberColumn(format="%+.2f%%"),
                        "Massimo toccato": st.column_config.NumberColumn(
                            format="%+.2f%%",
                            help="Il punto più alto raggiunto prima della scadenza. Due occasioni "
                                 "che finiscono uguali sono cose diverse se una è passata da +15%."),
                        "Minimo toccato": st.column_config.NumberColumn(format="%+.2f%%")})

    # ---------------------------------------------------------------- una occasione
    elif _arc_tab == "occasione":
        _giorni = fu.giorni_archivio()
        if not _giorni:
            st.info("⏳ Nessuna occasione in archivio per ora.")
        else:
            _gg = st.selectbox("Giornata", _giorni, index=0, key="arc_occ_giorno",
                               format_func=lambda g: data_it(g))
            _pag = fu.giornata(_gg)
            _scelte = [p.get("id") for p in _pag["profili"]]
            if not _scelte:
                st.info("Quella giornata non contiene occasioni.")
            else:
                def _etichetta(pid):
                    _p = next((x for x in _pag["profili"] if x.get("id") == pid), {})
                    _q = ("bocciata: " + str(fu.MOTIVI_SCARTO.get(_p.get("motivo"),
                                                                  _p.get("motivo") or ""))
                          if _p.get("scartata") else "comprata")
                    return f"{_p.get('ticker')} — {_q}"

                _pid = st.selectbox("Occasione", _scelte, index=0, key="arc_occ",
                                    format_func=_etichetta)
                _tutto = fu.apri_occasione(_pid)
                _p = _tutto.get("profilo") or {}
                st.markdown(f"### {_p.get('ticker')} — {_p.get('nome') or ''}")
                st.caption(f"Identificativo in archivio: `{_pid}`")
                _k1 = st.columns(4)
                _k1[0].metric("Prezzo", _fmt_val(_p.get("prezzo")))
                _k1[1].metric("Giudizio", _p.get("convenienza") if _p.get("convenienza")
                              is not None else "—")
                _k1[2].metric("Tipo", "Breve" if _p.get("kind") == "short" else "Lungo")
                _k1[3].metric("Trovata fra", _p.get("origine") or "—",
                              help="Da quale lista di mercato è stata pescata.")
                if _p.get("scartata"):
                    st.warning("**Bocciata**: " + str(fu.MOTIVI_SCARTO.get(
                        _p.get("motivo"), _p.get("motivo") or "—"))
                        + (f" (valore: {_p.get('motivo_dettaglio')})"
                           if _p.get("motivo_dettaglio") is not None else ""))
                else:
                    _nomi = {ev: nome for _c4, ev, nome, _a in fu.SCENARI_ACQUISTO}
                    st.success("**Comprata** nel momento: "
                               + str(_nomi.get(_p.get("momento"), _p.get("momento") or "—")))

                st.markdown("##### Com'era il titolo in quell'istante")
                _t = _p.get("titolo") or {}
                _etich = {
                    "rsi": "Forza (RSI)", "dd_high": "Sceso dai massimi",
                    "perf_5d": "Ultimi 5 giorni", "perf_1m": "Ultimo mese",
                    "perf_1y": "Ultimo anno", "hist_z": "Rispetto alla sua media storica",
                    "sortino": "Qualità della salita", "ulcer": "Quanto ha fatto soffrire",
                    "maxdd": "Caduta peggiore", "atr_pct": "Movimento tipico giornaliero",
                    "rr": "Rischio contro rendimento", "rvol": "Scambi rispetto al solito",
                    "avg_dollar_vol": "Scambi al giorno", "rebound_pot": "Rimbalzo possibile",
                    "above_sma200": "Sopra la media a 200 giorni", "below_bb": "Sotto la banda bassa",
                    "target_price": "Bersaglio", "stop_price": "Prezzo di uscita",
                    "bench_5d": "L'indice negli ultimi 5 giorni", "pe": "Prezzo sugli utili",
                    "pb": "Prezzo sul patrimonio", "ps": "Prezzo sui ricavi",
                    "fscore": "Solidità dei conti", "sector": "Settore", "industry": "Industria",
                }
                _rt = [{"Caratteristica": fu.nome_caratteristica(k), "Valore": v}
                       for k, v in _t.items() if k in fu.NOMI_CARATTERISTICHE]
                _rt += [{"Caratteristica": k, "Valore": v} for k, v in _t.items()
                        if k not in fu.NOMI_CARATTERISTICHE]
                st.dataframe(pd.DataFrame(_rt), use_container_width=True, hide_index=True)

                if _p.get("fattori"):
                    st.markdown("##### Da cosa era composto il giudizio")
                    st.caption("Non solo il totale: i pezzi. Serve a imparare **quale** parte del "
                               "giudizio funziona, invece di sapere solo che «giudizio 72 va bene».")
                    st.dataframe(pd.DataFrame([{"Pezzo del giudizio": fu.nome_caratteristica(k),
                                                "Valore": v}
                                               for k, v in _p["fattori"].items()]),
                                 use_container_width=True, hide_index=True)
                if _p.get("soglie"):
                    st.markdown("##### Le soglie di vendita a verbale")
                    st.dataframe(pd.DataFrame([{"Formula": fu.SOGLIE_NOMI.get(k, k), "Prezzo": v}
                                               for k, v in _p["soglie"].items()]),
                                 use_container_width=True, hide_index=True,
                                 column_config={"Prezzo": st.column_config.NumberColumn(
                                     format="%.2f")})

                _nz = _tutto.get("notizie") or {}
                st.markdown("##### Perché il prezzo era quello: le notizie di quel giorno")
                if not _nz:
                    st.caption("Nessuna notizia a verbale per questo titolo in quella giornata. Le "
                               "notizie hanno un tetto di chiamate per giro: le ricevono i momenti "
                               "d'acquisto e le bocciature con un buon giudizio.")
                else:
                    st.markdown(f"Tono complessivo: **{_nz.get('tono') or 'non valutato'}**")
                    if _nz.get("bandiere_rosse"):
                        st.warning("Segnali di allarme: " + ", ".join(_nz["bandiere_rosse"]))
                    for _v in (_nz.get("notizie") or []):
                        _fo = fu.testo_sicuro(_v.get('fonte') or "fonte ignota")
                        st.markdown(f"**{fu.testo_sicuro(_v.get('titolo'))}** — *{_fo}*, "
                                    f"{data_it(_v.get('data'))}")
                        if _v.get("riassunto"):
                            st.caption(fu.testo_sicuro(_v["riassunto"])
                                       + (" […]" if _v.get("riassunto_tagliato") else ""))

                _mo = _tutto.get("mondo") or {}
                _se = _tutto.get("settore") or {}
                if _mo or _se:
                    st.markdown("##### E com'era il resto: il mondo e il suo settore")
                    _cw = st.columns(4)
                    _cw[0].metric("Paura", _fmt_val((_mo.get("paura") or {}).get("valore")))
                    _cw[1].metric("Clima", (_mo.get("regime") or {}).get("etichetta") or "—")
                    _cw[2].metric("Settore a 1 mese", _fmt_pct(_se.get("var_1m")))
                    _cw[3].metric("Settore contro l'indice", _fmt_pct(_se.get("forza_var_1m")),
                                  help="Negativo = il settore andava peggio del mercato. "
                                       "È la crisi di settore, misurata.")

                _es = _tutto.get("esiti") or []
                st.markdown("##### Com'è andata")
                if not _es:
                    st.info("⏳ Nessun esito ancora maturo. Il primo arriva 7 giorni dopo "
                            "l'acquisto, poi a 30 giorni e a un anno.")
                else:
                    st.dataframe(pd.DataFrame([
                        {"Dopo": e.get("orizzonte"), "Risultato": e.get("resa"),
                         "Massimo toccato": e.get("max_toccato"),
                         "Giorni al massimo": e.get("giorni_al_massimo"),
                         "Minimo toccato": e.get("min_toccato"),
                         "Giorni al minimo": e.get("giorni_al_minimo"),
                         "Dati sospetti": ("sì" if e.get("dati_sospetti") else "no")}
                        for e in _es]), use_container_width=True, hide_index=True,
                        column_config={
                            "Risultato": st.column_config.NumberColumn(format="%+.2f%%"),
                            "Massimo toccato": st.column_config.NumberColumn(format="%+.2f%%"),
                            "Minimo toccato": st.column_config.NumberColumn(format="%+.2f%%")})

    # ---------------------------------------------------------------- imparato
    else:
        st.caption("Qui non c'è nessun modello: c'è una differenza fra due mediane, col numero di "
                   "casi accanto. È voluto. Un modello addestrato su duecento casi trova "
                   "regolarità nel rumore e le presenta con la stessa faccia sicura di quelle "
                   "vere: sarebbe il modo più elegante di sbagliare. Prima si accumula.")
        _ck1, _ck2 = st.columns(2)
        _kind = _ck1.segmented_control("Tipo", ["short", "long"], default="short", required=True,
                                       key="arc_imp_kind",
                                       format_func=lambda k: ("Breve periodo" if k == "short"
                                                              else "Lungo periodo")) or "short"
        # «sistema» e' la vendita VERA — si vende quando il sistema toglie l'occasione — ed e'
        # l'unica strategia che si potrebbe davvero eseguire: sta per prima.
        # E il valore predefinito e' «7 giorni» e non «30»: a 30 giorni non c'e' ancora nulla, e
        # una pagina che si apre su una vista vuota sembra rotta quando invece sta lavorando.
        _oriz = _ck2.segmented_control("Vendendo", ["sistema", "7g", "30g", "365g"],
                                       default="7g", required=True, key="arc_imp_oriz",
                                       format_func=lambda k: {
                                           "sistema": "🚪 Quando il sistema toglie l'occasione",
                                           "7g": "dopo 7 giorni", "30g": "dopo 30 giorni",
                                           "365g": "dopo un anno"}[k]) or "7g"
        # Si legge la sintesi GIA CALCOLATA dal lavoro automatico: ricalcolarla qui vorrebbe dire
        # riscaricare tutto l'archivio a ogni clic, e fra un anno sono centinaia di file.
        _s = fu.sintesi_pronta(kind=_kind, orizzonte=_oriz)
        _q1, _q2, _q3 = st.columns(3)
        _q1.metric("Occasioni che hanno guadagnato", _s["quante_guadagnano"],
                   help="OCCASIONI distinte, non righe: la stessa occasione compare in più scenari "
                        "e contarla più volte gonficerebbe la fiducia.")
        _q2.metric("Occasioni che hanno perso", _s["quante_perdono"])
        _q3.metric("Giornate coperte", _s.get("giornate_totali") or 0,
                   help="Da quante giornate diverse vengono questi casi. Sessanta casi di un giorno "
                        "valgono molto meno di sessanta casi di venti giorni, perché le occasioni "
                        "dello stesso giorno salgono e scendono insieme.")
        if _oriz == "sistema":
            # CHIUSE E APERTE, SEPARATE. Il sistema esce solo in perdita (70 uscite su 70 per stop o
            # perdita prolungata, nessuna per bersaglio raggiunto): contare solo le chiuse mostrava
            # il 15% in guadagno mentre le 94 aperte stavano al 64%. Due numeri, non uno.
            _ch, _ap = _s.get("chiuse") or {}, _s.get("aperte") or {}
            _k1, _k2 = st.columns(2)
            _k1.metric("Chiuse dal sistema", _ch.get("quante") or 0,
                       (f"mediana {_ch['mediana']:+.2f}% · in guadagno {_ch['in_guadagno_pct']}%"
                        if _ch.get("mediana") is not None else None), delta_color="off",
                       help="Occasioni che il sistema ha già tolto. Attenzione: le regole di "
                            "uscita scattano quasi solo sulle perdite, quindi qui si vedono "
                            "soprattutto i casi andati male.")
            _k2.metric("Ancora aperte (al prezzo più recente)", _ap.get("quante") or 0,
                       (f"mediana {_ap['mediana']:+.2f}% · in guadagno {_ap['in_guadagno_pct']}%"
                        if _ap.get("mediana") is not None else None), delta_color="off",
                       help="Posizioni che il sistema tiene ancora, al prezzo di oggi. Non sono "
                            "risultati: sono scommesse in corso. Ma senza di loro la misura "
                            "racconterebbe solo chi ha perso.")
            st.caption("**Perché due numeri.** Le regole di uscita del sistema scattano sulle "
                       "perdite — stop, «in perdita da troppi giorni» — e praticamente mai sui "
                       "guadagni: chi va bene resta dentro. Quindi «chi è uscito» è per costruzione "
                       "un insieme di perdenti, e «chi è dentro» di vincenti non ancora chiusi. "
                       "La verità sulla strategia sta in mezzo, e si vede solo tenendoli separati. "
                       "Questa misura esiste solo per le occasioni poi promosse in monitoraggio: le "
                       "altre il sistema non le ha mai tenute, quindi per i momenti «in osservazione» "
                       "e «in anticipo» guarda anche le vendite a 7 e 30 giorni.")
        if _s.get("righe_guadagno") is not None:
            st.caption(f"Le righe misurate sono {_s.get('righe_guadagno', 0)} in guadagno e "
                       f"{_s.get('righe_perdita', 0)} in perdita: sono più delle occasioni perché "
                       "ogni occasione compare in più scenari. Il giudizio guarda le occasioni.")
        if _s.get("da_file") and _s.get("calcolata_il"):
            st.caption(f"Conti aggiornati al **{_s['calcolata_il']}**. Si rifanno due volte al "
                       "giorno: le mediane non cambiano perché sono arrivati due esiti, e "
                       "ricalcolarle a ogni apertura vorrebbe dire riscaricare tutto l'archivio.")
        if not _s["caratteristiche"]:
            st.info("⏳ Non ci sono ancora esiti maturi con questa combinazione. La prima misura "
                    "utile arriva quando ci sono decine di casi per lato: al ritmo attuale, "
                    "qualche settimana per i 7 giorni e un paio di mesi per i 30.")
        else:
            st.warning(_s["avvertenza"])
            _CONF = {"confermata": "✅ sì", "non confermata": "➖ no",
                     "si rovescia": "❌ si rovescia", "dati insufficienti": "⏳ pochi dati"}
            st.dataframe(pd.DataFrame([
                {"Caratteristica": (fu.nome_caratteristica(k)
                                    + (" ↺" if v.get("doppione_di") else "")
                                    + (" 🌍" if v.get("contesto_di_giornata") else "")),
                 "Chi ha guadagnato": v["chi_guadagna"],
                 "Chi ha perso": v["chi_perde"], "Differenza": v["differenza"],
                 "Quanto separa": v.get("separazione"),
                 "Occasioni +": v.get("occasioni_guadagno"),
                 "Occasioni −": v.get("occasioni_perdita"),
                 "Giornate d'accordo": (f"{v.get('giornate_concordi')} su {v.get('giornate')}"
                                        if v.get("giornate") else "—"),
                 "Si conferma?": _CONF.get(v.get("conferma"), v.get("conferma")),
                 "Ci si può credere?": v["solidita"]}
                for k, v in _s["caratteristiche"].items()]),
                use_container_width=True, hide_index=True, column_config={
                    "Differenza": st.column_config.NumberColumn(
                        format="%+.3f",
                        help="La differenza grezza fra le due mediane. Non è confrontabile fra "
                             "caratteristiche diverse: gli scambi giornalieri si misurano in "
                             "milioni, la qualità della salita in unità."),
                    "Quanto separa": st.column_config.NumberColumn(
                        format="%.2f",
                        help="Quanto i due gruppi sono distanti, misurato in «larghezze tipiche» "
                             "dei valori: QUESTO si può confrontare fra caratteristiche diverse, e "
                             "la classifica è ordinata su questo. Sotto 0,2 la separazione è "
                             "trascurabile anche se la differenza grezza sembra grande."),
                    "Occasioni +": st.column_config.NumberColumn(
                        format="%d", help="Occasioni distinte in guadagno, non righe."),
                    "Occasioni −": st.column_config.NumberColumn(format="%d"),
                    "Giornate d'accordo": st.column_config.TextColumn(
                        help="In quante giornate la differenza va nello stesso verso del totale. "
                             "Se è 3 su 12, quella differenza è costruita da poche giornate "
                             "fortunate e non da un comportamento costante."),
                    "Si conferma?": st.column_config.TextColumn(
                        help="La metà più vecchia dei dati serve a SCOPRIRE, la più recente a "
                             "CONFERMARE. «Si rovescia» significa che nella metà recente la "
                             "differenza va nel verso opposto: quasi sempre era rumore."),
                })
            st.caption("**Come si legge, in ordine.** Prima «ci si può credere» e «occasioni»: "
                       "sotto le 30 occasioni per lato nessuna differenza significa niente. Poi "
                       "«quanto separa», che è l'unica colonna confrontabile fra caratteristiche "
                       "diverse — la differenza grezza no, perché ognuna ha la sua unità di misura. "
                       "Poi «giornate d'accordo»: una differenza costruita da due giornate non è un "
                       "comportamento. Infine «si conferma»: si confrontano sei formule per cinque "
                       "scenari e tre orizzonti, quindi qualcosa sembrerà buono per caso — è "
                       "matematica, non sfortuna. La difesa è scoprire su una metà dei dati e "
                       "verificare sull'altra.")
            st.caption("Il segno 🌍 marca le grandezze che descrivono **il giorno, non il titolo**: "
                       "l'andamento dell'indice è lo stesso per tutte le occasioni di una giornata, "
                       "quindi dice «comprare quando il mercato saliva è andato meglio» — vero e "
                       "utile, ma con poche settimane di dati è soprattutto il racconto di quali "
                       "giorni sono stati fortunati. Sta in fondo di proposito.")
            st.caption("Il segno ↺ marca le caratteristiche che dicono la **stessa cosa** di "
                       "un'altra vista da un altro lato (per esempio «quanto è a sconto» e «quanto "
                       "è scesa dai massimi»): restano in tabella ma non competono per i primi "
                       "posti, altrimenti lo stesso segnale occuperebbe due righe.")
            if _s.get("meta_taglio"):
                st.caption(f"La divisione fra le due metà cade al **{data_it(_s['meta_taglio'])}**. "
                           "Se una caratteristica non si conferma può essere rumore, **oppure** può "
                           "valere solo in certi mercati: una regola buona a borsa calma può non "
                           "tenere a borsa tesa, e non è un difetto — è un'informazione. Per "
                           "distinguerle guarda com'era il mondo nelle due metà, in "
                           "«📅 Calendario»: l'archivio lo registra ogni giorno per questo.")
    st.stop()

# ===========================================================================
# SEZIONE: ATTUALITÀ — notizie recenti divise per azienda/ETF
# ===========================================================================
if section.startswith("Attualità"):
    page_header("Attualità",
                "Le notizie più recenti dei mercati, divise per azienda ed ETF.")
    st.caption("Le notizie più recenti, divise per azienda/ETF. Una scheda per ciascun titolo più una per il mercato generale. "
               "Aggiungi i titoli che vuoi seguire; la traduzione in italiano segue l'interruttore nella barra laterale.")

    default_focus = watchlist if watchlist else ["AAPL", "MSFT", "NVDA"]
    foc_raw = st.text_input("Aziende/ETF da seguire (ticker separati da virgola)",
                            value=", ".join(default_focus), key="news_focus")
    focus = [t.strip().upper() for t in foc_raw.replace(";", ",").split(",") if t.strip()][:15]

    # --- Filtro per giorno ---
    fc1, fc2 = st.columns([1, 2])
    filtra_giorno = fc1.checkbox("📅 Filtra per giorno", value=False,
                                 help="Mostra solo le notizie pubblicate in una data specifica.")
    giorno = None
    if filtra_giorno:
        giorno = fc2.date_input("Giorno", value=datetime.date.today(),
                                max_value=datetime.date.today(), key="news_day")
        st.caption("ℹ️ Le fonti gratuite forniscono solo le notizie degli **ultimi giorni**: "
                   "date più lontane nel tempo potrebbero non avere risultati.")

    def render_news(src, header, n=8, day=None):
        st.markdown(f"#### {header}")
        news = fu.get_news(src, count=20 if day else n,
                           day=day.isoformat() if day else None)
        if not news:
            st.caption("Nessuna notizia per il giorno scelto." if day
                       else "Nessuna notizia disponibile per questo titolo.")
            return
        for it in news:
            title = it["title"]
            brief = fu.summarize_text(it["summary"], max_sentences=2)
            if translate_news:
                title = fu.translate_text(title)
                brief = fu.translate_text(brief)
            meta = " · ".join([x for x in (it["publisher"], it["date"]) if x])
            if it["url"]:
                st.markdown(f"**[{title}]({it['url']})**")
            else:
                st.markdown(f"**{title}**")
            if meta:
                st.caption(meta)
            if brief:
                st.markdown(f"📝 **In breve:** {brief}")
            else:
                st.caption("Riassunto non disponibile — apri l'articolo per i dettagli.")
            st.markdown("<hr style='margin:4px 0;border:none;border-top:1px solid rgba(255,255,255,0.12)'>", unsafe_allow_html=True)

    # UNA SCHEDA ALLA VOLTA (18/12/2026). Con le schede di prima Streamlit preparava TUTTE le schede
    # a ogni apertura, anche quelle che non si guardano: per ogni titolo seguito il profilo, 8
    # notizie e 16 traduzioni. Ora si scarica solo quello che si sceglie qui.
    labels = ["🌍 Mercato generale"] + focus
    if st.session_state.get("news_scelta") not in labels:
        st.session_state.pop("news_scelta", None)
    _news_scelta = st.segmented_control("Notizie di", labels, default=labels[0], key="news_scelta",
                                        required=True) or labels[0]
    if _news_scelta == labels[0]:
        st.markdown("#### Le aziende del momento")
        st.caption(
            "Classifiche aggiornate del mercato USA: chi sale, chi scende e chi viene più scambiato oggi. "
            "Clicca un ticker e incollalo nella ricerca per analizzarlo in dettaglio."
        )

        def show_screen(name, vmin_color):
            df = fu.get_screen(name, count=12)
            if df.empty:
                st.info("Classifica non disponibile al momento.")
                return
            df = df.set_index("Ticker")
            fmt = {"Prezzo": "{:,.2f}", "Var %": "{:+.2f}%", "Volume": "{:,.0f}", "Cap.": "{:,.0f}"}
            sty = df.style.format(fmt, na_rep="n/d")
            try:
                sty = sty.background_gradient(subset=["Var %"], cmap="RdYlGn", vmin=-vmin_color, vmax=vmin_color)
            except Exception:
                pass
            st.dataframe(sty, use_container_width=True)

        g1, g2, g3 = st.tabs(["🚀 In crescita oggi", "📉 In perdita oggi", "🔥 Più scambiati"])
        with g1:
            st.markdown("**Maggiori rialzi della giornata** (day gainers)")
            show_screen("day_gainers", 15)
        with g2:
            st.markdown("**Maggiori ribassi della giornata** (day losers)")
            show_screen("day_losers", 15)
        with g3:
            st.markdown("**Titoli più scambiati** per volume (most actives)")
            st.caption("Sono i titoli con il **maggior numero di scambi** oggi (volume più alto): tanti compratori "
                       "e venditori, quindi molto **movimento e attenzione** del momento — spesso per una notizia. "
                       "«Più scambiato» **non** vuol dire buono o cattivo: indica solo che oggi se ne parla e si muove molto.")
            show_screen("most_actives", 8)

        st.markdown("---")
        # Le notizie generali, già tradotte e riassunte, le prepara il sistema ogni 3 ore per l'app
        # del telefono: se sono recenti si leggono da lì (misurato: 11 s per rifarle qui).
        _att = (fu.read_data_json("telefono_attualita.json", None)
                if (fu.cloud_mode() and not giorno and translate_news) else None)
        if (isinstance(_att, dict) and _att.get("notizie")
                and fu.ore_trascorse(_att.get("aggiornato")) <= 6):
            st.markdown("#### S&P 500 — notizie generali di mercato")
            st.caption(f"🤖 Raccolte e tradotte dal sistema alle {str(_att['aggiornato'])[11:16]}.")
            for it in _att["notizie"]:
                meta = " · ".join([x for x in (it.get("fonte"), it.get("data")) if x])
                st.markdown(f"**[{it['titolo']}]({it['url']})**" if it.get("url") else f"**{it.get('titolo')}**")
                if meta:
                    st.caption(meta)
                if it.get("breve"):
                    st.markdown(f"📝 **In breve:** {it['breve']}")
                else:
                    st.caption("Riassunto non disponibile — apri l'articolo per i dettagli.")
                st.markdown("<hr style='margin:4px 0;border:none;border-top:1px solid rgba(255,255,255,0.12)'>", unsafe_allow_html=True)
        else:
            render_news("^GSPC", "S&P 500 — notizie generali di mercato", 10, day=giorno)
    else:
        t = _news_scelta
        info_t = fu.get_info(t)
        nm = info_t.get("shortName") or info_t.get("longName") or t
        render_news(t, f"{nm} ({t})", 8, day=giorno)
    st.stop()

# ---------------------------------------------------------------------------
# CARICAMENTO DATI
# ---------------------------------------------------------------------------
if not ticker:
    st.markdown(
        "<div class='hero'><h2>Analisi Finanziaria</h2>"
        "<p>Capisci un'azienda, un ETF o un indice e valutane la convenienza, con spiegazioni in parole "
        "semplici. Cerca un nome nella barra a sinistra, oppure parti da uno dei suggerimenti qui sotto.</p></div>",
        unsafe_allow_html=True,
    )

    def suggestion_grid(title, items):
        st.markdown(f"#### {title}")
        cols = st.columns(len(items))
        for col, (sym, label) in zip(cols, items):
            if col.button(label, key=f"sugg_{sym}", use_container_width=True):
                st.session_state["ticker"] = sym
                st.rerun()

    suggestion_grid("Azioni famose", [
        ("AAPL", "Apple"), ("MSFT", "Microsoft"),
        ("NVDA", "Nvidia"), ("ENI.MI", "Eni"), ("ISP.MI", "Intesa Sanpaolo"),
    ])
    suggestion_grid("ETF popolari", [
        ("VWCE.DE", "Vanguard All-World"), ("CSSPX.MI", "S&P 500"),
        ("SWDA.MI", "MSCI World"), ("EIMI.MI", "Mercati Emergenti"),
    ])
    suggestion_grid("Indici di mercato", [
        ("^GSPC", "S&P 500"), ("^FTSEMIB.MI", "FTSE MIB"),
        ("^IXIC", "Nasdaq"), ("^STOXX50E", "Euro Stoxx 50"),
    ])
    st.markdown("---")
    st.caption("⚠️ Strumento a scopo informativo. **Non è consulenza finanziaria.**")
    st.stop()

with st.spinner(f"Scarico i dati di {ticker}…"):
    hist = fu.get_history(ticker, period=period)
    info = fu.get_info(ticker, merge=True)   # combina tutte le fonti → meno campi «n/d»

if hist.empty:
    st.error(
        f"Nessun dato trovato per **{ticker}**. "
        "Controlla il simbolo (per Milano aggiungi `.MI`, per gli indici usa `^`)."
    )
    st.stop()

hist = fu.add_indicators(hist)
name = info.get("longName") or info.get("shortName") or ticker
currency = info.get("currency", "")
fund = fu.is_fund(info) or fu.is_known_etf(ticker)
fdata = fu.get_fund_data(ticker, info) if fund else None

# ---------------------------------------------------------------------------
# INTESTAZIONE
# ---------------------------------------------------------------------------
_exch = info.get("exchange", "") or ""
page_header(name, f"<b>{ticker}</b>"
            + (f" · {_exch}" if _exch else "")
            + (f" · Valuta: {currency}" if currency else ""))

last_close = hist["Close"].iloc[-1]
prev_close = hist["Close"].iloc[-2] if len(hist) > 1 else last_close
delta = last_close - prev_close
delta_pct = (delta / prev_close * 100) if prev_close else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ultimo prezzo", f"{last_close:,.2f} {currency}", f"{delta:+,.2f} ({delta_pct:+.2f}%)",
          help="Ultima quotazione disponibile e variazione rispetto alla chiusura precedente.")
perf = (hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100
c2.metric(f"Performance ({period_label})", f"{perf:+.2f}%",
          help="Variazione percentuale del prezzo sull'intero periodo selezionato.")
c3.metric("Volatilità annua", f"{fu.annualized_volatility(hist['Close']) * 100:.1f}%",
          help=fu.help_for("Volatilità annua"))
if fund:
    aum = info.get("totalAssets") or (fdata or {}).get("total_assets")
    c4.metric("Patrimonio (AUM)", fu._fmt_big(aum), help=fu.help_for("Patrimonio (AUM)"))
else:
    c4.metric("Capitalizzazione", fu._fmt_big(info.get("marketCap")),
              help=fu.help_for("Capitalizzazione"))

# --- Trasparenza dati: fonte dei fondamentali, data ultimo prezzo, stato FMP ---
st.caption(fu.data_status_line(info, hist)
           + "  ·  _i dati gratuiti possono avere ritardo (chiusura del giorno) o ripiegare su altre fonti._")

# --- Semaforo / verdetto sintetico ---
verdict = fu.overall_verdict(info, hist, fund, fdata)
vcol1, vcol2 = st.columns([1, 2.4])
with vcol1:
    if verdict["score"] is not None:
        gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=verdict["score"],
            number={"suffix": "/100", "font": {"size": 26}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": verdict["color"]},
                "steps": [
                    {"range": [0, 40], "color": "#ffe3e0"},
                    {"range": [40, 66], "color": "#fff3cd"},
                    {"range": [66, 100], "color": "#d8f5e0"},
                ],
            },
        ))
        gauge.update_layout(height=180, margin=dict(t=10, b=10, l=20, r=20))
        show_chart(gauge, use_container_width=True)
    else:
        st.markdown(f"<div style='font-size:2.4em;text-align:center'>{verdict['emoji']}</div>",
                    unsafe_allow_html=True)
with vcol2:
    st.markdown(
        f"<div style='padding:14px 16px;border-radius:10px;background:{verdict['color']}14;"
        f"border-left:6px solid {verdict['color']}'>"
        f"<div style='font-size:1.25em;font-weight:700;color:{verdict['color']}'>"
        f"{verdict['emoji']} {verdict['label']}</div>"
        f"<div style='margin-top:6px;color:#c9d1d9'>{verdict['line']}</div></div>",
        unsafe_allow_html=True,
    )
    st.caption("Verdetto sintetico calcolato dai segnali analizzati. **Non è un consiglio di investimento.**")

# --- Sintesi automatica in linguaggio naturale ---
with st.expander("🧠 Sintesi automatica — leggi il titolo a parole", expanded=True):
    if fund:
        st.markdown(fu.fund_commentary(ticker, fdata, info, hist, period_label))
    else:
        st.markdown(fu.generate_commentary(ticker, info, hist, period_label))
    st.caption(
        "Commento generato automaticamente dai dati (regole quantitative, nessun consiglio di acquisto). "
        "Verifica sempre con altre fonti prima di investire."
    )

# ---------------------------------------------------------------------------
# TAB
# ---------------------------------------------------------------------------
fund_tab_label = "🧺 Composizione ETF" if fund else "💰 Analisi Fondamentale"
tab_over, tab_fund, tab_tech, tab_sim, tab_cmp, tab_news = st.tabs(
    ["📊 Panoramica", fund_tab_label, "📈 Analisi Tecnica", "💶 Simulatore",
     "⚖️ Confronto / Screener", "📰 Notizie"]
)

# ============================ PANORAMICA ===================================
with tab_over:
    st.subheader("Andamento del prezzo")

    # Selettore del periodo, direttamente sul grafico
    CHART_PERIODS = {"1 giorno": "1d", "1 settimana": "5d", "1 mese": "1mo", "6 mesi": "6mo",
                     "1 anno": "1y", "5 anni": "5y", "Tutto": "max"}
    cp_label = st.radio("Periodo del grafico", list(CHART_PERIODS.keys()),
                        index=4, horizontal=True, key="chart_period")
    # Periodi brevi (giorno/settimana) → prezzo intraday ~15 min; periodi lunghi → un valore al giorno
    hist_c = chart_history(ticker, CHART_PERIODS[cp_label])
    _intraday_c = bool(hist_c.attrs.get("intraday"))

    st.caption("👀 La linea mostra l'andamento del prezzo nel periodo scelto: **verde** se in rialzo, "
               "**rossa** se in calo. Cambia periodo qui sopra. "
               + ("Nei periodi brevi il prezzo è **intraday** (giorno ~15 min · settimana ~1 ora); "
                  "negli altri è un valore al giorno (chiusura). I dati esistono solo nelle ore di "
                  "apertura della borsa: a mercato chiuso non ci sono scambi." if _intraday_c
                  else "In questo periodo è un valore al giorno (chiusura)."))
    if hist_c.empty:
        st.info("Nessun dato per il periodo scelto.")
    else:
        closes = hist_c["Close"]
        up = closes.iloc[-1] >= closes.iloc[0]
        line_color = "#1a7f37" if up else "#cf222e"
        fill_color = "rgba(26,127,55,0.12)" if up else "rgba(207,34,46,0.12)"
        ymin, ymax = float(closes.min()), float(closes.max())
        pad = (ymax - ymin) * 0.12 or (ymax * 0.02) or 1.0
        _htfmt = "%d %b %H:%M" if _intraday_c else "%d %b %Y"
        fig = go.Figure(go.Scatter(
            x=hist_c.index, y=closes, mode="lines",
            line=dict(color=line_color, width=2), fill="tozeroy", fillcolor=fill_color,
            hovertemplate="%{x|" + _htfmt + "} · %{y:.2f} " + str(currency) + "<extra></extra>",
        ))
        fig.update_layout(
            height=420, margin=dict(t=10, b=10, l=10, r=10),
            xaxis_rangeslider_visible=False, hovermode="x unified", showlegend=False,
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(range=[ymin - pad, ymax + pad], showgrid=True, gridcolor="rgba(128,128,128,0.15)"),
            xaxis=dict(showgrid=False),
        )
        show_chart(fig, use_container_width=True)
        perf_c = (closes.iloc[-1] / closes.iloc[0] - 1) * 100
        _last_lbl = hist_c.index[-1].strftime("%d/%m/%Y %H:%M" if _intraday_c else "%d/%m/%Y")
        st.caption(f"Variazione nel periodo «{cp_label}»: **{perf_c:+.1f}%** · 📅 ultimo dato: {_last_lbl}")

    colA, colB = st.columns([1, 1])
    with colA:
        st.subheader("Scheda azienda")
        for k, v in fu.overview_metrics(info, hist).items():
            st.markdown(f"**{k}:** {v}")
    with colB:
        st.subheader("Descrizione")
        summary = info.get("longBusinessSummary")
        if summary:
            if translate_news:
                summary = fu.translate_text(summary)
            st.write(summary)
        else:
            st.write("Descrizione non disponibile per questo strumento.")

# ======================== ANALISI FONDAMENTALE =============================
with tab_fund:
  if fund:
    # ---------------- VISTA ETF / FONDO ----------------
    st.subheader("Composizione e caratteristiche dell'ETF")
    st.caption("Per un fondo contano costi, diversificazione, asset e settori — non i bilanci di una singola azienda.")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Categoria", fdata.get("category") or "n/d")
    m2.metric("Gestore", (fdata.get("family") or "n/d"))
    ter = fdata.get("expense_ratio")
    m3.metric("TER (costo annuo)", f"{ter*100:.2f}%" if ter else "n/d", help=fu.help_for("TER (costo annuo)"))
    m4.metric("Patrimonio (AUM)", fu._fmt_big(fdata.get("total_assets")), help=fu.help_for("Patrimonio (AUM)"))

    if ter and fdata.get("expense_ratio_source") == "tabella interna":
        st.caption("ℹ️ TER da tabella interna (yfinance non lo fornisce per questo ETF UCITS): valore indicativo, "
                   "verificalo sul KID dell'emittente.")
    elif not ter:
        st.caption("ℹ️ TER non disponibile: cercalo sul sito dell'emittente — è il fattore di costo più importante.")

    if not expert:
        st.info("👀 **Cosa guardare:** un ETF è un paniere di tanti titoli. Conta che i **costi (TER)** siano bassi, "
                "che sia **diversificato** (nessun titolo troppo grande) e ampio come patrimonio.")

    colL, colR = st.columns(2)

    # Asset allocation (torta)
    with colL:
        st.markdown("#### Asset allocation")
        st.caption("👀 Come sono divisi i soldi del fondo tra azioni, obbligazioni e liquidità: definisce rischio e rendimento attesi.")
        ac = fdata.get("asset_classes") or {}
        if ac:
            labels = [fu.ASSET_IT.get(k, k) for k in ac]
            vals = [v * 100 for v in ac.values()]
            figa = go.Figure(go.Pie(labels=labels, values=vals, hole=0.45, sort=True))
            figa.update_traces(textinfo="label+percent")
            figa.update_layout(height=320, margin=dict(t=10, b=10), showlegend=False)
            show_chart(figa, use_container_width=True)
        else:
            st.caption("Dati di composizione non disponibili.")

    # Settori (barre)
    with colR:
        st.markdown("#### Esposizione settoriale")
        st.caption("👀 A quali settori dell'economia sei più esposto. Le barre più lunghe = settori dove il fondo investe di più.")
        sw = fdata.get("sector_weightings") or {}
        if sw:
            items = sorted(sw.items(), key=lambda kv: kv[1])
            figs = go.Figure(go.Bar(
                x=[v * 100 for _, v in items],
                y=[fu.SECTOR_IT.get(k, k) for k, _ in items],
                orientation="h", marker_color="#0969da",
            ))
            figs.update_layout(height=320, margin=dict(t=10, b=10), xaxis_title="%")
            show_chart(figs, use_container_width=True)
        else:
            st.caption("Ripartizione settoriale non disponibile.")

    # Top holdings
    st.markdown("#### Principali titoli in portafoglio")
    st.caption("👀 Le aziende più presenti nel fondo. Se i primi 10 pesano poco (<25%) il fondo è ben diversificato.")
    th = fdata.get("top_holdings") or []
    if th:
        df_th = pd.DataFrame(
            [(s, n, p * 100) for s, n, p in th],
            columns=["Ticker", "Nome", "Peso %"],
        ).set_index("Ticker")
        conc = df_th["Peso %"].sum()
        st.dataframe(
            df_th.style.format({"Peso %": "{:.2f}%"})
            .background_gradient(subset=["Peso %"], cmap="Blues"),
            use_container_width=True,
        )
        st.caption(f"I primi {len(df_th)} titoli pesano circa il {conc:.1f}% del fondo "
                   f"({'concentrazione elevata' if conc > 50 else 'buona diversificazione'}).")

        # --- Andamento dei titoli che compongono l'ETF (un grafico per titolo) ---
        st.markdown("#### Andamento dei titoli che lo compongono")
        st.caption("👀 Un grafico per ciascun titolo principale del fondo, ognuno con la propria scala, "
                   "con la performance nel periodo scelto.")
        HPER = {"1 mese": "1mo", "6 mesi": "6mo", "1 anno": "1y", "Tutto": "max"}
        hsel = st.radio("Periodo", list(HPER.keys()), index=2, horizontal=True, key="etf_holdings_period")
        with st.spinner("Scarico l'andamento dei titoli…"):
            hdata = []
            for s, n, p in th[:10]:
                if not s:
                    continue
                hh = fu.get_history(s, period=HPER[hsel])
                if hh.empty:
                    continue
                cc = hh["Close"].dropna()
                if cc.empty or float(cc.iloc[0]) == 0:
                    continue
                perf = (float(cc.iloc[-1]) / float(cc.iloc[0]) - 1) * 100
                hdata.append((s, n, p, cc, perf))
        if hdata:
            hcols = st.columns(2)
            for i, (s, n, p, cc, perf) in enumerate(hdata):
                with hcols[i % 2]:
                    col = "#1a7f37" if perf >= 0 else "#cf222e"
                    nm = (n or "")[:26].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    st.markdown(
                        f"<b>{s}</b> <span style='color:#8b94a3;font-size:0.85em'>{nm}</span><br>"
                        f"<span style='color:#8b94a3;font-size:0.85em'>peso {p*100:.1f}%</span> · "
                        f"<span style='color:{col};font-weight:600'>{perf:+.1f}%</span>",
                        unsafe_allow_html=True)
                    fg = go.Figure(go.Scatter(x=cc.index, y=cc, mode="lines",
                                              line=dict(color=col, width=1.8)))
                    fg.update_layout(height=170, margin=dict(t=6, b=6, l=6, r=6), showlegend=False,
                                     yaxis_title=None, xaxis_title=None,
                                     plot_bgcolor="rgba(0,0,0,0)")
                    show_chart(fg)
            st.caption("Performance dal primo giorno del periodo. Per l'analisi dettagliata di un titolo, "
                       "cercane il ticker nella barra a sinistra.")
        else:
            st.caption("Andamento dei titoli non disponibile al momento (dati non recuperabili).")
    else:
        st.caption("Elenco titoli non disponibile.")

    # Descrizione
    desc = fdata.get("description") or info.get("longBusinessSummary") or ""
    if desc:
        if translate_news:
            desc = fu.translate_text(desc)
        st.markdown("#### Descrizione")
        st.write(desc)

    with st.expander("📖 Glossario — capire un ETF"):
        for key in ["ETF", "TER (costo annuo)", "Patrimonio (AUM)", "Asset allocation",
                    "Diversificazione", "Top holdings", "Settori"]:
            st.markdown(f"**{key}** — {fu.GLOSSARY.get(key, '')}")

  else:
    # ---------------- VISTA AZIENDA ----------------
    st.subheader("Analisi fondamentale")
    st.caption(
        "Misura la qualità e il valore dell'azienda dai suoi bilanci. "
        "🟢 favorevole · 🟡 neutro · 🔴 sfavorevole (soglie indicative generali)."
    )

    blocks = fu.fundamental_blocks(info)
    if not expert:
        st.info("👀 **Cosa guardare:** se prevalgono i 🟢, l'azienda è solida e a un prezzo ragionevole. "
                "I 🔴 sono i punti deboli. Attiva la modalità *Esperto* per vedere tutti gli indicatori.")
        keep = ["Valutazione (è caro o conveniente?)", "Redditività (quanto guadagna bene?)"]
        view_blocks = {k: v for k, v in blocks.items() if k in keep}
    else:
        view_blocks = blocks

    cols = st.columns(2)
    for i, (block_name, rows) in enumerate(view_blocks.items()):
        with cols[i % 2]:
            st.markdown(f"#### {block_name}")
            for row in rows:
                label, value, judgement = row[0], row[1], row[2]
                reason = row[3] if len(row) > 3 else ""
                badge(label, value, judgement, fu.help_for(label), reason)
            st.write("")

    # Sintesi conteggio segnali (sempre su tutti i blocchi)
    all_rows = [r for rows in blocks.values() for r in rows]
    pos = sum(1 for r in all_rows if r[2] == "positivo")
    neg = sum(1 for r in all_rows if r[2] == "negativo")
    neu = sum(1 for r in all_rows if r[2] == "neutro")
    st.markdown("---")
    st.markdown(
        f"**Bilancio dei segnali fondamentali:** "
        f"🟢 {pos} favorevoli · 🟡 {neu} neutri · 🔴 {neg} sfavorevoli"
    )
    if pos + neg + neu == 0:
        st.info("Dati fondamentali non disponibili per questo strumento.")

    # (Rimosso il confronto con i bilanci SEC: metteva a confronto dati TTM con dati annuali,
    # quindi mostrava sempre valori "differiti" e talvolta numeri incoerenti. I valori mostrati
    # restano quelli delle fonti indicate nell'indicatore «📡 dati» in cima alla pagina.)

    with st.expander("📖 Glossario — cosa significano questi indicatori"):
        for label, *_ in all_rows:
            txt = fu.help_for(label)
            if txt:
                st.markdown(f"**{label}** — {txt}")

# =========================== ANALISI TECNICA ===============================
with tab_tech:
    st.subheader("Analisi tecnica")
    st.caption("Studia l'andamento di prezzo e volumi per valutare trend e momentum (utile per il timing).")

    # Selettore di periodo (come nella Panoramica)
    CHART_PERIODS_T = {"1 settimana": "5d", "1 mese": "1mo", "6 mesi": "6mo",
                       "1 anno": "1y", "5 anni": "5y", "Tutto": "max"}
    cpt_label = st.radio("Periodo del grafico", list(CHART_PERIODS_T.keys()),
                         index=3, horizontal=True, key="tech_period")
    hist_t = fu.add_indicators(fu.get_history(ticker, period=CHART_PERIODS_T[cpt_label]))

    if hist_t.empty:
        st.info("Nessun dato per il periodo scelto.")
    elif not expert:
        # Modalità Principiante: solo prezzo + medie mobili, con spiegazione
        st.info("👀 **Cosa guardare:** la linea blu è il prezzo. Quando sta **sopra** la media a 50 giorni "
                "(verde) il trend è positivo, quando sta **sotto** è negativo.")
        figp = go.Figure()
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["Close"], name="Prezzo", line=dict(color="#0969da")))
        if hist_t["SMA50"].notna().any():
            figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["SMA50"], name="Media 50 giorni", line=dict(color="#1a7f37", width=1.4)))
        if hist_t["SMA200"].notna().any():
            figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["SMA200"], name="Media 200 giorni", line=dict(color="#d29922", width=1.4)))
        figp.update_layout(height=420, margin=dict(t=10, b=10), legend=dict(orientation="h"))
        show_chart(figp, use_container_width=True)
        st.caption("Su periodi brevi (1 settimana/1 mese) le medie mobili possono non comparire: servono più dati.")
    else:
        # Modalità Esperto: prezzo + Bollinger + RSI + MACD
        figp = make_subplots(
            rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
            row_heights=[0.55, 0.22, 0.23],
            subplot_titles=("Prezzo + Medie mobili + Bande di Bollinger", "RSI (14)", "MACD"),
        )
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["Close"], name="Prezzo", line=dict(color="#0969da")), row=1, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["SMA20"], name="SMA 20", line=dict(width=1)), row=1, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["SMA50"], name="SMA 50", line=dict(width=1)), row=1, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["BB_up"], name="Bollinger sup", line=dict(width=0.5, dash="dot", color="gray")), row=1, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["BB_low"], name="Bollinger inf", line=dict(width=0.5, dash="dot", color="gray"), fill="tonexty", fillcolor="rgba(150,150,150,0.08)"), row=1, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["RSI"], name="RSI", line=dict(color="#8250df")), row=2, col=1)
        figp.add_hline(y=70, line=dict(color="red", width=0.7, dash="dash"), row=2, col=1)
        figp.add_hline(y=30, line=dict(color="green", width=0.7, dash="dash"), row=2, col=1)
        figp.add_trace(go.Bar(x=hist_t.index, y=hist_t["MACD_hist"], name="Istogramma", marker_color="#bbb"), row=3, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["MACD"], name="MACD", line=dict(color="#0969da")), row=3, col=1)
        figp.add_trace(go.Scatter(x=hist_t.index, y=hist_t["MACD_signal"], name="Signal", line=dict(color="#cf222e")), row=3, col=1)
        figp.update_layout(height=720, margin=dict(t=30, b=10), legend=dict(orientation="h"))
        show_chart(figp, use_container_width=True)
        st.markdown(
            "**Cosa mostra ogni grafico (in parole semplici):**\n\n"
            "- **📈 Prezzo + medie + Bollinger** *(grafico in alto)*: la linea blu è il **prezzo**; le medie mobili "
            "(20 e 50 giorni) indicano la **direzione del trend**; le due linee grigie tratteggiate (bande di "
            "Bollinger) sono la fascia «normale» — quando il prezzo le **tocca o le sfora** è a un estremo "
            "(insolitamente alto o basso).\n"
            "- **📊 RSI** *(grafico centrale, 0-100)*: misura la **foga** di acquisti/vendite. **Sopra 70** = "
            "ipercomprato (caro, può correggere); **sotto 30** = ipervenduto (sceso molto, può rimbalzare); "
            "in mezzo = neutro.\n"
            "- **📉 MACD** *(grafico in basso)*: misura lo **slancio** (momentum). Quando la **linea blu supera la "
            "rossa** lo slancio diventa positivo (possibile rialzo); quando le scende sotto, negativo. "
            "Le barre grigie mostrano quanto è forte lo slancio."
        )

    st.markdown("#### Segnali tecnici attuali")
    tsum = fu.technical_summary(hist)
    if tsum:
        st.markdown(
            f"<div style='padding:10px 14px;border-radius:10px;background:{tsum['color']}14;"
            f"border-left:6px solid {tsum['color']};margin-bottom:6px'>"
            f"<span style='font-size:1.15em;font-weight:700;color:{tsum['color']}'>"
            f"{tsum['emoji']} {tsum['label']}</span></div>",
            unsafe_allow_html=True,
        )
        st.markdown("👉 " + tsum["line"])
        st.caption("Sintesi dei singoli segnali qui sotto. Indicazione tecnica, **non un consiglio**.")

    signals = fu.technical_signals(hist)
    if signals:
        st.write("")
        scols = st.columns(2)
        for i, (label, value, judgement) in enumerate(signals):
            with scols[i % 2]:
                badge(label, value, judgement, fu.help_for(label))
    else:
        st.info("Storico insufficiente per calcolare i segnali (servono più dati).")

    with st.expander("📖 Glossario — gli strumenti dell'analisi tecnica"):
        for key in ["SMA", "EMA", "Bande di Bollinger", "RSI (14)", "MACD",
                    "Golden cross", "Death cross", "Volatilità annua"]:
            st.markdown(f"**{key}** — {fu.GLOSSARY.get(key, '')}")

# ============================= SIMULATORE ==================================
with tab_sim:
    st.subheader("Simulatore: quanto avresti guadagnato?")
    st.caption("Scopri quanto varrebbe oggi un investimento fatto in passato, confrontato col mercato.")

    hsim = fu.get_history(ticker, period="max")
    if hsim.empty or len(hsim) < 2:
        st.info("Storico insufficiente per la simulazione.")
    else:
        dmin = hsim.index[0].date()
        dmax = hsim.index[-1].date()
        default_start = max(dmin, dmax - datetime.timedelta(days=365 * 5))

        ic1, ic2, ic3 = st.columns(3)
        amount = ic1.number_input("Importo investito (€)", min_value=10.0, value=1000.0, step=100.0)
        start = ic2.date_input("Data dell'investimento", value=default_start,
                               min_value=dmin, max_value=dmax)
        bench_choice = ic3.selectbox(
            "Confronta con", ["Automatico", "S&P 500", "FTSE MIB", "Nasdaq", "Nessuno"],
            help="Il benchmark è il mercato di riferimento: serve a capire se l'investimento ha fatto meglio o peggio della media.",
        )
        bench_map = {"Automatico": fu.default_benchmark(ticker), "S&P 500": "^GSPC",
                     "FTSE MIB": "^FTSEMIB.MI", "Nasdaq": "^IXIC", "Nessuno": None}
        benchmark = bench_map[bench_choice]

        res = fu.simulate_investment(ticker, amount, start, benchmark)
        if not res:
            st.info("Nessun dato disponibile per la data scelta. Prova una data più recente.")
        else:
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Valore oggi", f"{res['final']:,.0f} {currency}")
            r2.metric("Guadagno/Perdita", f"{res['gain']:+,.0f} {currency}", f"{res['gain_pct']:+.1f}%")
            r3.metric("Rendimento annuo medio", f"{res['cagr']:+.1f}%",
                      help="CAGR: il tasso di crescita annuo composto equivalente nel periodo.")
            r4.metric("Quote acquistate", f"{res['shares']:,.2f}")

            figv = go.Figure()
            figv.add_trace(go.Scatter(x=res["df"].index, y=res["df"]["Titolo"],
                                      name=ticker, line=dict(color="#0969da", width=2), fill="tozeroy",
                                      fillcolor="rgba(9,105,218,0.08)"))
            if "Benchmark" in res["df"]:
                figv.add_trace(go.Scatter(x=res["df"].index, y=res["df"]["Benchmark"],
                                          name=f"Benchmark ({benchmark})", line=dict(color="#9a6700", dash="dot")))
            figv.add_hline(y=amount, line=dict(color="gray", width=1, dash="dash"),
                           annotation_text="Capitale iniziale")
            figv.update_layout(height=420, margin=dict(t=10, b=10), legend=dict(orientation="h"),
                               yaxis_title=f"Valore ({currency})")
            show_chart(figv, use_container_width=True)

            # Sintesi a parole + confronto col mercato
            verb = "guadagnato" if res["gain"] >= 0 else "perso"
            msg = (f"Investendo **{amount:,.0f} {currency}** in **{name}** il {start.strftime('%d/%m/%Y')}, "
                   f"oggi avresti **{res['final']:,.0f} {currency}**: hai {verb} "
                   f"**{abs(res['gain']):,.0f} {currency}** ({res['gain_pct']:+.1f}%) "
                   f"in {res['years']:.1f} anni.")
            if res.get("bench_final") is not None:
                diff = res["final"] - res["bench_final"]
                if diff >= 0:
                    msg += (f" Lo stesso importo sul mercato di riferimento varrebbe "
                            f"{res['bench_final']:,.0f} {currency}: hai fatto **meglio del mercato** "
                            f"di {diff:,.0f} {currency}.")
                else:
                    msg += (f" Lo stesso importo sul mercato di riferimento varrebbe "
                            f"{res['bench_final']:,.0f} {currency}: hai fatto **peggio del mercato** "
                            f"di {abs(diff):,.0f} {currency}.")
            st.success(msg)
            st.caption("👀 **Cosa guardare:** l'area blu è il valore del tuo investimento nel tempo; "
                       "la linea tratteggiata è il capitale di partenza. Sopra = sei in guadagno. "
                       "Rendimenti passati non garantiscono rendimenti futuri.")

    # ---------------- PROIEZIONE FUTURA (scenari ipotetici) ----------------
    st.markdown("---")
    st.markdown("### 🔮 Proiezione futura — scenari ipotetici")
    st.caption("Scenari ipotetici costruiti dai dati storici del titolo: danno un'idea degli ordini di grandezza, "
               "non sono una previsione del prezzo.")

    base_hist = hsim if not hsim.empty else hist
    ann_ret_hist, vol_hist = fu.hist_return_vol(base_hist)
    # Volatilità EWMA (più reattiva: cattura il volatility clustering) — usata per la fascia
    try:
        _lr = np.log(base_hist["Close"] / base_hist["Close"].shift(1)).dropna().values
        ewma_v = fu.ewma_vol(_lr)
    except Exception:
        ewma_v = None
    if ann_ret_hist is None:
        st.info("Storico insufficiente per una proiezione.")
    else:
        vol_used = ewma_v if ewma_v else vol_hist
        default_ret = float(np.clip(ann_ret_hist * 100, -15.0, 25.0))
        # Rendimento atteso "automatico": per le azioni dai fondamentali (earnings yield + crescita),
        # per ETF/indici dallo storico. Clampato per prudenza.
        _fdr = fu.fundamental_drift(info) if not fund else None
        auto_ret = float(np.clip((_fdr * 100) if _fdr is not None else default_ret, -15.0, 25.0))
        auto_src = "fondamentali (earnings yield + crescita)" if _fdr is not None else "storico"
        pc1, pc2, pc3, pc4 = st.columns(4)
        f_initial = pc1.number_input("Capitale iniziale (€)", min_value=0.0, value=1000.0, step=100.0, key="proj_init")
        f_monthly = pc2.number_input("Versamento mensile (€)", min_value=0.0, value=0.0, step=50.0, key="proj_month",
                                     help="PAC: quanto aggiungi ogni mese. Lascia 0 per un investimento una tantum.")
        f_years = pc3.slider("Orizzonte (anni)", 1, 30, 10, key="proj_years")
        with pc4:
            auto_on = st.checkbox("🤖 Rendimento automatico", value=True, key="proj_auto",
                                  help="Stima da sola il rendimento annuo atteso: dai fondamentali per le azioni, "
                                       "dallo storico per ETF/indici. Togli la spunta per impostarlo a mano.")
            if auto_on:
                f_ret = auto_ret
                st.metric("Rendimento annuo atteso", f"{f_ret:.1f}%")
                st.caption(f"calcolato da: {auto_src}")
            else:
                f_ret = st.slider("Rendimento annuo atteso (%)", -10.0, 30.0, round(default_ret, 1), 0.5,
                                  key="proj_ret",
                                  help=f"Storico annuo: {ann_ret_hist*100:.1f}%. Decide solo il *centro* del ventaglio, non la sua forma.")

        method_label = st.radio(
            "Modello di incertezza", ["Bootstrap reale (consigliato)", "t-Student (code grasse)", "Normale (gaussiana)"],
            horizontal=True, key="proj_method",
            help="Come viene disegnata la FORMA dell'incertezza (non la direzione). Il **bootstrap dei rendimenti reali** "
                 "ricampiona la storia vera del titolo → cattura code grasse e periodi turbolenti, dando probabilità più "
                 "oneste. La normale sottostima gli estremi.")
        method = {"Bootstrap reale (consigliato)": "bootstrap", "t-Student (code grasse)": "tstudent",
                  "Normale (gaussiana)": "normale"}[method_label]
        with st.expander("ℹ️ Cosa sono i modelli di incertezza?"):
            st.markdown(
                "Tutti e tre partono dallo **stesso rendimento atteso** (il centro del ventaglio): cambia solo "
                "**come disegnano l'incertezza** attorno, cioè quanto considerano probabili gli scenari estremi.\n\n"
                "- **Bootstrap reale (consigliato):** ricampiona a caso pezzi della **storia vera** del titolo. "
                "Riproduce code grasse e periodi turbolenti come sono successi davvero → probabilità più oneste, "
                "soprattutto sul rischio di forti perdite.\n"
                "- **t-Student (code grasse):** una campana con le **code più spesse** della normale → dà più peso "
                "agli estremi (crolli e balzi), ma senza usare la storia specifica del titolo.\n"
                "- **Normale (gaussiana):** la classica campana. Semplice, ma **sottostima gli eventi estremi** "
                "(nella realtà i crolli capitano più spesso) → la fascia può sembrare troppo stretta.")
        mlr = fu.monthly_logrets(base_hist)
        if method == "bootstrap" and mlr is None:
            st.caption("ℹ️ Storico mensile insufficiente per il bootstrap: uso il modello normale.")

        proj = fu.project_future(f_initial, f_monthly, f_years, f_ret / 100.0, vol_used,
                                 method=method, month_logrets=mlr)
        tot = proj["total_invested"]
        # Scenari coerenti col ventaglio Monte Carlo: prudente=10°, base=mediana, ottimistico=90°
        end_pru, end_base, end_opt = proj["p10"][-1], proj["p50"][-1], proj["p90"][-1]

        q1, q2, q3, q4 = st.columns(4)
        q1.metric("💶 Totale versato", f"{tot:,.0f} {currency}")
        q2.metric("🟡 Scenario base (mediana)", f"{end_base:,.0f} {currency}",
                  f"{(end_base/tot-1)*100:+.0f}%" if tot else None)
        q3.metric("🔴 Prudente (10%)", f"{end_pru:,.0f} {currency}",
                  f"{(end_pru/tot-1)*100:+.0f}%" if tot else None)
        q4.metric("🟢 Ottimistico (10%)", f"{end_opt:,.0f} {currency}",
                  f"{(end_opt/tot-1)*100:+.0f}%" if tot else None)

        pb = proj.get("p_below_invested")
        if pb is not None:
            tone = st.success if pb <= 20 else st.warning if pb <= 40 else st.error
            tone(f"📉 **Probabilità di finire SOTTO il totale versato a {f_years} anni: ~{pb}%** "
                 f"_(modello: {proj['method_label']})_. Più alta = più rischio di chiudere in perdita.")

        x = proj["x_years"]
        figf = go.Figure()
        figf.add_trace(go.Scatter(x=x, y=proj["p90"], name="Ottimistico (90°)",
                                  line=dict(color="#1a7f37", dash="dot", width=1)))
        figf.add_trace(go.Scatter(x=x, y=proj["p10"], name="Fascia probabile (80% degli scenari)", fill="tonexty",
                                  fillcolor="rgba(9,105,218,0.10)", line=dict(color="#cf222e", dash="dot", width=1)))
        figf.add_trace(go.Scatter(x=x, y=proj["p50"], name="Andamento mediano", line=dict(color="#0969da", width=2.5)))
        figf.add_trace(go.Scatter(x=x, y=proj["invested"], name="Totale versato", line=dict(color="gray", dash="dash")))
        figf.update_layout(height=440, margin=dict(t=10, b=10), legend=dict(orientation="h"),
                           xaxis_title="Anni da oggi", yaxis_title=f"Valore ({currency})")
        show_chart(figf, use_container_width=True)
        st.caption("👀 **Cosa guardare:** la linea blu è l'andamento **mediano** simulato; la **fascia azzurra** "
                   "racchiude l'80% degli scenari possibili (tra il bordo rosso = prudente e quello verde = ottimistico). "
                   "La linea grigia è quanto hai versato in totale: dove la fascia ci sta sopra, sei in guadagno. "
                   "**Più la fascia è ampia, maggiore è l'incertezza** (titoli volatili = fascia larga).")

# ========================= CONFRONTO / SCREENER ============================
with tab_cmp:
    st.subheader("Confronto tra titoli (Screener)")
    st.caption(
        "Confronta più aziende sulle metriche chiave e ottieni un **punteggio sintetico (0-100)** "
        "che premia valutazioni convenienti, buona redditività e basso debito."
    )

    default_list = f"{ticker}, MSFT, GOOGL"
    raw = st.text_area("Ticker da confrontare (separati da virgola)", value=default_list, height=70)
    tickers = [t.strip().upper() for t in raw.replace(";", ",").split(",") if t.strip()]

    if st.button("Confronta", type="primary") and tickers:
        with st.spinner("Scarico e confronto i dati…"):
            rows = []
            errors = []
            for t in tickers[:15]:  # limite di sicurezza
                try:
                    rows.append(fu.screener_row(t))
                except Exception as e:
                    errors.append(f"{t}: {e}")
        if errors:
            st.caption("Alcuni ticker non sono stati caricati: " + " · ".join(errors))
        if rows:
            df_cmp = pd.DataFrame(rows).set_index("Ticker")
            df_cmp = df_cmp.sort_values("Punteggio", ascending=False, na_position="last")

            # Tabella display: percentuali in numero ×100
            disp = df_cmp.copy()
            for c in ["ROE", "Margine", "Div%", "Cresc.ricavi", "Perf.1A", "Volatilità"]:
                disp[c] = disp[c] * 100
            # Medaglie nella colonna Ticker (bloccata a sinistra → la classifica resta sempre visibile)
            _medals = {0: "🥇", 1: "🥈", 2: "🥉"}
            disp.index = [f"{_medals.get(i, '')} {t}".strip() for i, t in enumerate(disp.index)]

            # Legenda sempre visibile delle colonne
            with st.expander("📖 Cosa significano le colonne (leggimi)", expanded=True):
                st.markdown(
                    "- **Azienda** — nome del titolo.\n"
                    "- **⭐ Punteggio (0-100)** — voto sintetico complessivo: più alto e più verde = meglio. "
                    "Premia prezzo conveniente, buona redditività e basso debito.\n"
                    "- **Prezzo** — ultima quotazione.\n"
                    "- **P/E** (prezzo/utili) — quante volte gli utili annui paghi il titolo. **Più basso = più conveniente.**\n"
                    "- **P/B** (prezzo/patrimonio) — prezzo rispetto al valore di libro. Sotto 1 = paghi meno del patrimonio.\n"
                    "- **ROE** — rendimento del capitale proprio. **Più alto = azienda più redditizia** (>15% è buono).\n"
                    "- **Margine netto** — quanta parte dei ricavi diventa utile. Più alto = meglio.\n"
                    "- **Debito/Equity** — quanto debito ha rispetto al capitale. **Più basso = meno rischio.**\n"
                    "- **Dividendo** — quanto rende in cedole all'anno (in %).\n"
                    "- **Crescita ricavi** — di quanto sono cresciuti i ricavi nell'ultimo anno.\n"
                    "- **Performance 1 anno** — variazione del prezzo negli ultimi 12 mesi.\n"
                    "- **Volatilità** — quanto oscilla il prezzo in un anno. **Più alta = più rischio.**"
                )

            show_all = st.checkbox(
                "Mostra tutte le metriche", value=False,
                help="Disattivata mostra solo le colonne essenziali (entrano nello schermo). Attivala per vedere anche P/B, margine, debito, crescita, volatilità.",
            )
            essential = ["Nome", "Punteggio", "Prezzo", "P/E", "ROE", "Div%", "Perf.1A"]
            full = ["Nome", "Punteggio", "Prezzo", "P/E", "P/B", "ROE", "Margine",
                    "Deb/Eq", "Div%", "Cresc.ricavi", "Perf.1A", "Volatilità"]
            col_order = full if show_all else essential

            st.caption("👀 Ordinate dal **punteggio più alto** (barra verde) al più basso. "
                       "Passa il mouse sull'intestazione per un promemoria.")
            st.dataframe(
                disp,
                use_container_width=True,
                column_order=col_order,
                height=min(60 + 38 * len(disp), 460),
                column_config={
                    "Ticker": st.column_config.TextColumn("Ticker", width="small"),
                    "Nome": st.column_config.TextColumn("Azienda", width="large"),
                    "Punteggio": st.column_config.ProgressColumn(
                        "⭐ Punteggio", min_value=0, max_value=100, format="%.0f",
                        help=fu.help_for("Punteggio sintetico")),
                    "Prezzo": st.column_config.NumberColumn("Prezzo", format="%.2f"),
                    "P/E": st.column_config.NumberColumn("P/E", format="%.1f",
                        help="Prezzo/Utili: quante volte gli utili paghi il titolo. Più basso = più conveniente."),
                    "P/B": st.column_config.NumberColumn("P/B", format="%.2f",
                        help="Prezzo/Patrimonio. Sotto 1 = paghi meno del valore di libro."),
                    "ROE": st.column_config.NumberColumn("ROE", format="%.1f%%",
                        help="Rendimento del capitale proprio. Più alto = più redditizia."),
                    "Margine": st.column_config.NumberColumn("Margine netto", format="%.1f%%",
                        help="Percentuale di ricavi che resta come utile."),
                    "Deb/Eq": st.column_config.NumberColumn("Debito/Equity", format="%.0f",
                        help="Debito rispetto al capitale proprio. Più basso = meno rischio."),
                    "Div%": st.column_config.NumberColumn("Dividendo", format="%.2f%%",
                        help="Rendimento da dividendo annuo."),
                    "Cresc.ricavi": st.column_config.NumberColumn("Crescita ricavi", format="%.1f%%",
                        help="Crescita dei ricavi sull'anno."),
                    "Perf.1A": st.column_config.NumberColumn("Performance 1 anno", format="%.1f%%",
                        help="Variazione del prezzo negli ultimi 12 mesi."),
                    "Volatilità": st.column_config.NumberColumn("Volatilità", format="%.1f%%",
                        help="Oscillazione annua del prezzo. Più alta = più rischio."),
                },
            )
            podio = []
            for med, t in zip(["🥇", "🥈", "🥉"], df_cmp.index[:3]):
                nm = df_cmp.loc[t, "Nome"]
                sc = df_cmp.loc[t, "Punteggio"]
                podio.append(f"{med} **{t}** ({nm}) — {sc:.0f}/100" if pd.notna(sc) else f"{med} **{t}** ({nm})")
            st.success("🏆 **Classifica per punteggio sintetico:**  \n" + "  \n".join(podio)
                       + "  \n\n_Sintesi quantitativa indicativa, non un consiglio di acquisto._")

            # Grafico performance normalizzata
            st.markdown("#### Andamento a confronto (base 100)")
            st.caption("👀 **Cosa guardare:** tutti partono da 100. La linea che sale di più ha reso di più "
                       "nel periodo (a parità di punto di partenza).")
            figc = go.Figure()
            for t in df_cmp.index:
                h = fu.get_history(t, period=period)
                if not h.empty:
                    norm = h["Close"] / h["Close"].iloc[0] * 100
                    figc.add_trace(go.Scatter(x=h.index, y=norm, name=t))
            figc.update_layout(height=420, margin=dict(t=10, b=10), yaxis_title="Base 100", legend=dict(orientation="h"))
            show_chart(figc, use_container_width=True)

# =============================== NOTIZIE ===================================
with tab_news:
    st.subheader(f"📰 Notizie su {name}")
    st.caption(
        "Le notizie più recenti che riguardano questo titolo. "
        "Le classifiche di mercato (chi sale, chi scende, i più scambiati) e le notizie generali "
        "le trovi nella sezione **📰 Attualità** (barra laterale a sinistra)."
    )

    nfc1, nfc2 = st.columns([1, 2])
    filtra_g = nfc1.checkbox("📅 Filtra per giorno", value=False, key="ticker_news_filter")
    giorno_t = None
    if filtra_g:
        giorno_t = nfc2.date_input("Giorno", value=datetime.date.today(),
                                   max_value=datetime.date.today(), key="ticker_news_day")
        st.caption("ℹ️ Le fonti gratuite coprono solo gli **ultimi giorni**: date più lontane potrebbero non avere risultati.")

    def show_news(source_ticker):
        news = fu.get_news(source_ticker, count=20 if giorno_t else 10,
                           day=giorno_t.isoformat() if giorno_t else None)
        if not news:
            st.caption("Nessuna notizia per il giorno scelto." if giorno_t
                       else "Nessuna notizia disponibile per questo titolo.")
            return
        for n in news:
            title = n["title"]
            brief = fu.summarize_text(n["summary"], max_sentences=2)
            if translate_news:
                title = fu.translate_text(title)
                brief = fu.translate_text(brief)
            url = n["url"]
            meta = " · ".join([x for x in (n["publisher"], n["date"]) if x])
            if url:
                st.markdown(f"**[{title}]({url})**")
            else:
                st.markdown(f"**{title}**")
            if meta:
                st.caption(meta)
            if brief:
                st.markdown(f"📝 **In breve:** {brief}")
            else:
                st.caption("Riassunto non disponibile — apri l'articolo per i dettagli.")
            st.markdown("<hr style='margin:4px 0;border:none;border-top:1px solid rgba(255,255,255,0.12)'>", unsafe_allow_html=True)

    show_news(ticker)

st.markdown("---")
st.caption(
    "Dati: Yahoo Finance via yfinance · App a scopo informativo/didattico. "
    "Le decisioni di investimento comportano rischi: nessuna parte di questa app costituisce consulenza finanziaria."
)
