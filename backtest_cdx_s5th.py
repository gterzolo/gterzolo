"""
Backtest strategia CDX Z-score + S5TH (portafoglio multi-asset, in EUR).

Regole (segnale calcolato sulla data settimanale del foglio "Dati",
eseguito all'apertura del lunedì della settimana successiva):
  - Z-score CDX <= 1                -> 100% Asset 1
  - Z-score CDX  > 1                -> 100% Asset 2 (XEON)
  - Se in Asset 2 e S5TH < 20 (flag "BUY" col. J) -> 50% Asset 1 / 50% XEON
  - Da 50/50: quando Z-score torna <= 1 -> 100% Asset 1

Asset 1: BRK-B 10%, EXUS 33%, Emergenti (EEM) 4%, QQQ 40%,
         primi 7 titoli VUG (Mag 7, equipesati) 10%, Bitcoin 3%.
Proxy per storici mancanti:
  EXUS  (dal 2024)  -> EFA (MSCI EAFE)
  XEON  (dal 2008)  -> EONIA BCE capitalizzato (-0,10% annuo di TER)
  BTC   (dal 09/2014)-> QQQ
  META (dal 2012) / TSLA (dal 2010) -> Mag 7 ripartito sui titoli disponibili
Ribilanciamento ai pesi target a ogni ingresso e al primo lunedì operativo
di ogni anno. Niente costi di transazione né tasse.

Uso: python backtest_cdx_s5th.py FILE.xlsx PRICE_DIR OUT_DIR
(PRICE_DIR contiene i JSON di Yahoo chart API e eonia.csv della BCE)
"""
import json
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

XLSX, PXDIR, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)

MAG7 = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"]
# primi 7 titoli di VUG al 31/12 dell'anno precedente (report annuali Vanguard su SEC EDGAR)
TOP7 = pd.read_csv(Path(__file__).with_name("vug_top7_storici.csv"), index_col="anno_utilizzo")
TOP7 = {y: [r[f"ticker_{i}"] for i in range(1, 8)] for y, r in TOP7.iterrows()}
ALL_TOP7 = sorted({t for v in TOP7.values() for t in v})
ASSET1 = {"BRK": 0.10, "EXUS": 0.33, "EM": 0.04, "QQQ": 0.40, "MAG7": 0.10, "BTC": 0.03}


# ---------------------------------------------------------------- prezzi
def yahoo(t):
    r = json.load(open(PXDIR / f"{t}.json"))["chart"]["result"][0]
    q, adj = r["indicators"]["quote"][0], r["indicators"]["adjclose"][0]["adjclose"]
    idx = pd.to_datetime(r["timestamp"], unit="s").normalize()
    df = pd.DataFrame({"open": q["open"], "close": q["close"], "adj": adj}, index=idx)
    df = df[~df.index.duplicated(keep="last")].dropna()
    f = df["adj"] / df["close"]
    return pd.DataFrame({"o": df["open"] * f, "c": df["adj"]})


fx = yahoo("EURUSD=X")  # USD per 1 EUR


def to_eur(df):
    f = fx.reindex(df.index).ffill()
    return pd.DataFrame({"o": df["o"] / f["o"], "c": df["c"] / f["c"]})


def splice(old, new, start):
    """old fino a start (escluso), poi new riscalato per continuità."""
    new = new[new.index >= start]
    k = old["c"][old.index < start].iloc[-1] / new["o"].iloc[0]
    return pd.concat([old[old.index < start], new * k])


px = {}
for t in sorted(set(["BRK-B", "EFA", "EEM", "QQQ", "VUG", "BTC-USD"] + MAG7 + ALL_TOP7)):
    px[t] = to_eur(yahoo(t))
px["EXUS"] = splice(px["EFA"], yahoo("EXUS.DE"), yahoo("EXUS.DE").index[0])

# XEON: EONIA capitalizzato fino al primo prezzo XEON.DE, poi XEON.DE
eon = pd.read_csv(PXDIR / "eonia.csv", usecols=["TIME_PERIOD", "OBS_VALUE"])
eon.index = pd.to_datetime(eon.pop("TIME_PERIOD"))
eon = eon["OBS_VALUE"].sort_index()
days = pd.Series(eon.index, index=eon.index).diff().dt.days.fillna(1)
eon_idx = ((1 + (eon.shift(1).fillna(eon.iloc[0]) / 100 - 0.001) * days / 360).cumprod())
eon_df = pd.DataFrame({"o": eon_idx, "c": eon_idx})
xe = yahoo("XEON.DE")
px["XEON"] = splice(eon_df, xe, xe.index[0])

cal = px["QQQ"].index.union(px["XEON"].index)
cal = cal[(cal >= "2006-01-01")]


CL = pd.DataFrame({t: d["c"] for t, d in px.items()}).sort_index().ffill()
OP = pd.DataFrame({t: d["o"] for t, d in px.items()}).reindex(CL.index)
OP = OP.fillna(CL.shift(1))  # se il titolo non quota quel giorno: ultima chiusura
CL, OP = CL.reindex(cal), OP.reindex(cal)


# ---------------------------------------------------------------- segnali
wb = openpyxl.load_workbook(XLSX, data_only=True)["Dati"]
rows = []
for r in wb.iter_rows(min_row=4, values_only=True):
    if r[0] is None or not isinstance(r[15], (int, float)):
        continue
    rows.append({"data": pd.Timestamp(r[0]), "z": float(r[15]),
                 "s5th_buy": r[9] == "BUY", "stato_file": r[8]})
sig = pd.DataFrame(rows)


def run_states(use_s5th=True, entra=lambda z: z <= 1, esce=lambda z: z > 1):
    """entra(z): condizione per tornare al 100% Asset 1 (da XEON o da 50/50);
    esce(z): condizione per passare da Asset 1 a XEON."""
    st, out = None, []
    for z, buy in zip(sig["z"], sig["s5th_buy"]):
        if st in (None, "IN"):
            st = "OUT" if esce(z) else "IN"
        elif entra(z):
            st = "IN"
        elif st == "OUT" and buy and use_s5th:
            st = "IN50%"
        out.append(st)
    return out


sig["stato"] = run_states(True)
sig["stato_solo_z"] = run_states(False)
# variante richiesta: entra con Z < 1,05, esce con Z > 0,95 (alla lettera)
sig["stato_v1"] = run_states(True, entra=lambda z: z < 1.05, esce=lambda z: z > 0.95)
# variante a isteresi classica: entra con Z < 0,95, esce con Z > 1,05
sig["stato_v2"] = run_states(True, entra=lambda z: z < 0.95, esce=lambda z: z > 1.05)
# sovrapposta con uguaglianze: esce con Z >= 0,95, rientra con Z <= 1,05
sig["stato_ov"] = run_states(True, entra=lambda z: z <= 1.05, esce=lambda z: z >= 0.95)
sig["stato_v3"] = run_states(True, entra=lambda z: z < 1.1, esce=lambda z: z > 0.9)
sig["stato_v4"] = run_states(True, entra=lambda z: z < 0.9, esce=lambda z: z > 1.1)
# lunedì della settimana successiva alla data del segnale
sig["esecuzione"] = sig["data"] + pd.to_timedelta(7 - sig["data"].dt.weekday, unit="D")


# ---------------------------------------------------------------- motore
def tickers_for(day, mag7_vug=False):
    """pesi target per singolo ticker dell'Asset 1 al giorno day.
    mag7_vug: False = 7 titoli di oggi, True = ETF VUG, "storico" = top 7 VUG dell'anno"""
    w = {"BRK-B": .10, "EXUS": .33, "EEM": .04, "QQQ": .40}
    if mag7_vug == "storico":
        for t in TOP7[day.year]:
            w[t] = w.get(t, 0) + .10 / 7
    elif mag7_vug:
        w["VUG"] = .10
    else:
        avail = [t for t in MAG7 if px[t].index[0] <= day]
        for t in avail:
            w[t] = .10 / len(avail)
    if px["BTC-USD"].index[0] <= day:
        w["BTC-USD"] = .03
    else:
        w["QQQ"] += .03
    return w


def backtest(states, mag7_vug=False, annual=True, short=None):
    """short=None: in uscita si va in XEON.
    short="out": quando FUORI si va short −100% Asset 1 (collaterale in XEON);
                 a METÀ 50% Asset 1 long + 50% XEON.
    short="full": anche a METÀ la quota non investita è short (+50% long, −50% short)."""
    target = {"IN": 1.0, "IN50%": 0.5, "OUT": 0.0}
    short_w = {None: {}, "out": {"OUT": 1.0}, "full": {"OUT": 1.0, "IN50%": 0.5}}[short]
    plan = {}  # data esecuzione -> stato
    prev = None
    for d, s in zip(sig["esecuzione"], states):
        if s != prev:
            plan[d] = s
        prev = s
    start = sig["esecuzione"].iloc[0]
    units, state, nav, trades, cash = {}, None, [], [], 0.0
    last_year = None
    exec_days = sorted(plan)
    pend = list(exec_days)
    for day in cal[cal >= start]:
        do = None
        while pend and pend[0] <= day:
            do = plan[pend.pop(0)]
        reb = annual and state in ("IN", "IN50%") and day.year != last_year and do is None \
            and day.weekday() == 0
        if do is not None or reb or not units:
            new_state = do if do is not None else state
            if new_state is None:
                new_state = states[0]
            # liquida tutto ai prezzi di apertura disponibili
            val = sum(u * OP.at[day, t] for t, u in units.items()) + cash if units else 100.0
            sw = short_w.get(new_state, 0.0)
            w = {t: x * (target[new_state] - sw) for t, x in tickers_for(day, mag7_vug).items()}
            w["XEON"] = 1 - target[new_state]
            cash = val * sw  # incasso della vendita allo scoperto (non remunerato)
            units = {}
            for t, x in w.items():
                if x == 0:
                    continue
                units[t] = val * x / OP.at[day, t]
            if do is not None and do != state:
                trades.append((day, state, do, val))
            state = new_state
            last_year = day.year
        v = sum(u * CL.at[day, t] for t, u in units.items()) + cash
        nav.append((day, v, state))
    df = pd.DataFrame(nav, columns=["data", "nav", "stato"]).set_index("data")
    return df, trades


def stats(nav, name):
    s = nav["nav"]
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    dd = s / s.cummax() - 1
    r = s.pct_change().dropna()
    vol = r.std() * np.sqrt(252)
    rf = px["XEON"]["c"].reindex(s.index).ffill()
    ex = (r - rf.pct_change().reindex(r.index).fillna(0))
    sharpe = ex.mean() / ex.std() * np.sqrt(252)
    neg = r[r < 0].std() * np.sqrt(252)
    return {"Strategia": name, "Valore finale (base 100)": s.iloc[-1],
            "Rendimento totale": s.iloc[-1] / s.iloc[0] - 1, "CAGR": cagr,
            "Volatilità annua": vol, "Max drawdown": dd.min(),
            "Data max DD": dd.idxmin().date(), "Sharpe (vs XEON)": sharpe,
            "Sortino": (cagr) / neg if neg else np.nan, "Calmar": cagr / -dd.min()}


def write_report(summary, weekly, annual, trades, sig, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from openpyxl.chart import LineChart, Reference
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    # ---- grafico PNG
    main = ["Z-score + S5TH 50%", "Solo Z-score", "Buy & Hold Asset 1", "Solo XEON"]
    cols = ["#2a6fdb", "#8c8c8c", "#e07b39", "#3aa76d"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True,
                                 gridspec_kw={"height_ratios": [3, 1.3]})
    for k, c in zip(main, cols):
        n = res[k][0]["nav"]
        a1.plot(n.index, n, label=k, color=c, lw=1.6 if k == main[0] else 1.1)
        a2.plot(n.index, n / n.cummax() - 1, color=c, lw=1.6 if k == main[0] else 1.0)
    st = res[main[0]][0]["stato"]
    for lvl, col in (("OUT", "#f4c7c3"), ("IN50%", "#fde8b8")):
        m = (st == lvl).astype(int)
        a1.fill_between(st.index, 0, 1, where=m == 1, transform=a1.get_xaxis_transform(),
                        color=col, alpha=.6, lw=0)
    a1.set_yscale("log")
    a1.set_ylabel("Valore (base 100, EUR, scala log)")
    a1.set_title("Backtest CDX Z-score + S5TH — giugno 2006 / novembre 2026 "
                 "(rosso = XEON, giallo = 50/50)")
    a1.legend(loc="upper left", frameon=False)
    a1.grid(alpha=.3)
    a2.set_ylabel("Drawdown")
    a2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    a2.grid(alpha=.3)
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "backtest_cdx_s5th.png", dpi=150)

    # ---- Excel
    wbk = openpyxl.Workbook()
    hdr = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="4A6FA5")

    def table(ws, df, r0=1, fmts=None):
        for j, c in enumerate(df.columns, 1):
            x = ws.cell(r0, j, str(c))
            x.font, x.fill = hdr, fill
            x.alignment = Alignment(wrap_text=True, vertical="center")
        for i, row in enumerate(df.itertuples(index=False), r0 + 1):
            for j, v in enumerate(row, 1):
                if isinstance(v, (pd.Timestamp,)):
                    v = v.date()
                if isinstance(v, float) and np.isnan(v):
                    v = None
                x = ws.cell(i, j, v)
                if fmts and df.columns[j - 1] in fmts:
                    x.number_format = fmts[df.columns[j - 1]]
        for j, c in enumerate(df.columns, 1):
            ws.column_dimensions[get_column_letter(j)].width = max(12, min(28, len(str(c)) + 2))

    ws = wbk.active
    ws.title = "Riepilogo"
    pct = "0.0%"
    table(ws, summary, 1, {"Rendimento totale": pct, "CAGR": pct, "Volatilità annua": pct,
                           "Max drawdown": pct, "% tempo in Asset 1 (equiv.)": pct,
                           "Valore finale (base 100)": "#,##0", "Sharpe (vs XEON)": "0.00",
                           "Sortino": "0.00", "Calmar": "0.00", "Data max DD": "dd/mm/yyyy"})
    ws.column_dimensions["A"].width = 26
    ws.row_dimensions[1].height = 32
    notes = [
        "REGOLE",
        "Segnale sulla data settimanale del foglio Dati (col. P Z-score CDX, col. J flag S5TH 'BUY' = S5TH < 20).",
        "Esecuzione all'apertura del lunedì della settimana successiva (se mercato chiuso: ultima chiusura disponibile).",
        "Z-score <= 1 -> 100% Asset 1;  Z-score > 1 -> 100% XEON.",
        "Se in XEON e S5TH < 20 -> 50% Asset 1 / 50% XEON; al ritorno di Z-score <= 1 -> 100% Asset 1.",
        "Gli stati calcolati coincidono al 100% con la colonna I del foglio Dati.",
        "V1: torna al 100% Asset 1 con Z < 1,05, esce in XEON con Z > 0,95 (soglie come richieste).",
        "V2: soglie invertite (isteresi): torna al 100% con Z < 0,95, esce con Z > 1,05.",
        "V3: torna al 100% Asset 1 con Z < 1,1, esce in XEON con Z > 0,9 (soglie come richieste).",
        "V4: soglie invertite (isteresi): torna al 100% con Z < 0,9, esce con Z > 1,1.",
        "",
        "ASSET 1: BRK-B 10% | EXUS 33% | Emergenti (EEM) 4% | QQQ 40% | Top 7 VUG 10% | Bitcoin 3%",
        "Top 7 VUG = AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA equipesati (1,43% ciascuno).",
        "Ribilanciamento ai pesi target a ogni ingresso e al primo lunedì operativo di ogni anno.",
        "Tutto in EUR (titoli USA convertiti con EUR/USD). Dividendi reinvestiti. Nessun costo né tassa.",
        "",
        "PROXY PER STORICI MANCANTI",
        "EXUS (Xtrackers MSCI World ex USA, quotato da 03/2024): EFA (iShares MSCI EAFE) fino a 03/2024.",
        "XEON (quotato da 01/2008): EONIA BCE capitalizzato giornalmente, meno 0,10% annuo di TER.",
        "Bitcoin (dati dal 17/09/2014): prima di quella data il 3% è in QQQ.",
        "META (dal 05/2012) e TSLA (dal 06/2010): fino ad allora il 10% è diviso sui titoli Mag 7 già quotati.",
        "",
        "ATTENZIONE",
        "La quota 'Top 7 VUG' usa i 7 titoli di OGGI: è una scelta col senno di poi (survivorship bias) che",
        "gonfia il risultato. Le righe '(Mag7→VUG)' sostituiscono quella quota con l'ETF VUG intero, come verifica.",
        "Lo Z-score usa i dati CDX del file; il valore storico del flag S5TH è quello inserito nel foglio Dati.",
    ]
    r0 = len(summary) + 4
    for i, t in enumerate(notes):
        c = ws.cell(r0 + i, 1, t)
        if t.isupper():
            c.font = Font(bold=True)

    ws = wbk.create_sheet("Rendimenti annuali")
    a = annual.reset_index().rename(columns={"index": "Anno"})
    table(ws, a, 1, {c: pct for c in annual.columns})
    ws.cell(len(a) + 3, 1, "2006 parziale (dal 05/06/2006); 2026 fino al 27/11/2026.")

    ws = wbk.create_sheet("Equity settimanale")
    w = weekly.reset_index().rename(columns={"data": "Data"})
    table(ws, w, 1, {**{c: "#,##0.00" for c in weekly.columns[:-1]}, "Data": "dd/mm/yyyy"})
    ch = LineChart()
    ch.title, ch.height, ch.width = "Valore portafoglio (base 100, EUR)", 12, 26
    ch.y_axis.scaling.logBase = 10
    ch.y_axis.title = "EUR"
    for j in range(2, 6):
        ch.add_data(Reference(ws, min_col=j, min_row=1, max_row=len(w) + 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=len(w) + 1))
    ch.x_axis.number_format = "yyyy"
    for s_ in ch.series:
        s_.smooth = False
        s_.graphicalProperties.line.width = 15000
    ws.add_chart(ch, "J2")

    ws = wbk.create_sheet("Operazioni")
    table(ws, trades, 1, {"Valore ptf": "#,##0.00", "Data esecuzione": "dd/mm/yyyy"})

    ws = wbk.create_sheet("Segnali")
    sg = sig[["data", "z", "s5th_buy", "stato", "esecuzione"]].copy()
    sg.columns = ["Data segnale", "Z-score CDX", "S5TH < 20", "Posizione da eseguire", "Lunedì esecuzione"]
    sg["S5TH < 20"] = sg["S5TH < 20"].map({True: "SI", False: ""})
    table(ws, sg, 1, {"Data segnale": "dd/mm/yyyy", "Lunedì esecuzione": "dd/mm/yyyy",
                      "Z-score CDX": "0.00"})
    wbk.save(OUT / "Backtest_CDX_S5TH.xlsx")


res = {}
res["Z-score + S5TH 50%"] = backtest(sig["stato"].tolist())
res["Solo Z-score"] = backtest(sig["stato_solo_z"].tolist())
res["Buy & Hold Asset 1"] = backtest(["IN"] * len(sig))
res["Solo XEON"] = backtest(["OUT"] * len(sig), annual=False)
res["Z+S5TH (Mag7→VUG)"] = backtest(sig["stato"].tolist(), mag7_vug=True)
res["B&H Asset 1 (Mag7→VUG)"] = backtest(["IN"] * len(sig), mag7_vug=True)
res["V1: entra <1,05 esce >0,95"] = backtest(sig["stato_v1"].tolist())
res["V1 (Mag7→VUG)"] = backtest(sig["stato_v1"].tolist(), mag7_vug=True)
res["V2: entra <0,95 esce >1,05"] = backtest(sig["stato_v2"].tolist())
res["V2 (Mag7→VUG)"] = backtest(sig["stato_v2"].tolist(), mag7_vug=True)
res["V3: entra <1,1 esce >0,9"] = backtest(sig["stato_v3"].tolist())
res["V3 (Mag7→VUG)"] = backtest(sig["stato_v3"].tolist(), mag7_vug=True)
res["V4: entra <0,9 esce >1,1"] = backtest(sig["stato_v4"].tolist())
res["V4 (Mag7→VUG)"] = backtest(sig["stato_v4"].tolist(), mag7_vug=True)
res["V2 (Top7 storici)"] = backtest(sig["stato_v2"].tolist(), mag7_vug="storico")
res["B&H Asset 1 (Top7 storici)"] = backtest(["IN"] * len(sig), mag7_vug="storico")
res["Z+S5TH (Top7 storici)"] = backtest(sig["stato"].tolist(), mag7_vug="storico")
res["V1 (Top7 storici)"] = backtest(sig["stato_v1"].tolist(), mag7_vug="storico")
res["V1 SHORT (fuori = -100%)"] = backtest(sig["stato_v1"].tolist(), mag7_vug="storico", short="out")
res["V2 SHORT (fuori = -100%)"] = backtest(sig["stato_v2"].tolist(), mag7_vug="storico", short="out")
res["Soglia 1 SHORT (Top7 storici)"] = backtest(sig["stato"].tolist(), mag7_vug="storico", short="out")
res["Sovrapposta >=0,95/<=1,05"] = backtest(sig["stato_ov"].tolist(), mag7_vug="storico")
res["Sovrapposta >=0,95/<=1,05 SHORT"] = backtest(sig["stato_ov"].tolist(), mag7_vug="storico", short="out")
res["V2 SHORT anche a metà"] = backtest(sig["stato_v2"].tolist(), mag7_vug="storico", short="full")

summary = pd.DataFrame([stats(v[0], k) for k, v in res.items()])
summary["N. uscite"] = [sum(1 for t in v[1] if t[2] == "OUT" and t[1] in ("IN", "IN50%"))
                        for v in res.values()]
summary["N. cambi di posizione"] = [sum(1 for t in v[1] if t[1] is not None) for v in res.values()]
summary["% tempo in Asset 1 (equiv.)"] = [
    v[0]["stato"].map({"IN": 1, "IN50%": .5, "OUT": 0}).mean() for v in res.values()]

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 20)
print(summary.to_string())

# validazione vs stati già presenti nel file (col. I, sfasata di 1 riga)
chk = sig.copy()
chk["file_next"] = chk["stato_file"].shift(-1)
m = chk.dropna(subset=["file_next"])
print("concordanza stati con col. I del file:", (m["stato"] == m["file_next"]).mean(),
      "diff:", m.loc[m["stato"] != m["file_next"], ["data", "z", "s5th_buy", "stato", "file_next"]].head(20).to_string())

# salvataggi per il report
main_nav = res["Z-score + S5TH 50%"][0]
weekly = pd.DataFrame({k: v[0]["nav"] for k, v in res.items()}).resample("W-FRI").last().dropna(how="all")
weekly["Stato strategia"] = main_nav["stato"].resample("W-FRI").last()
annual = pd.DataFrame({k: v[0]["nav"].resample("YE").last() for k, v in res.items()})
first = pd.DataFrame({k: [v[0]["nav"].iloc[0]] for k, v in res.items()}, index=[annual.index[0] - pd.offsets.YearEnd()])
annual = pd.concat([first, annual]).pct_change().dropna(how="all")
annual.index = annual.index.year
trades = pd.DataFrame(res["Z-score + S5TH 50%"][1], columns=["Data esecuzione", "Da", "A", "Valore ptf"])
trades["Da"] = trades["Da"].fillna("—")

write_report(summary, weekly, annual, trades, sig, res)
pd.to_pickle({"summary": summary, "weekly": weekly, "annual": annual, "trades": trades,
              "signals": sig, "daily": pd.DataFrame({k: v[0]["nav"] for k, v in res.items()}),
              "states": pd.DataFrame({k: v[0]["stato"] for k, v in res.items()}),
              "all_trades": {k: v[1] for k, v in res.items()}},
             OUT / "results.pkl")
