"""Strategia CDX Z-score + S5TH applicata a ciascuno dei 30 principali ETF USA.

Per ogni ETF si usa lo stesso meccanismo del backtest principale, ma al posto
dell'Asset 1 c'è il singolo ETF:
  DENTRO  -> 100% ETF
  FUORI   -> 100% XEON (variante XEON) oppure -100% ETF + XEON a garanzia (variante scoperto)
  METÀ    -> 50% ETF + 50% XEON (S5TH < 20 mentre si è FUORI)
Segnale sul venerdì del foglio "Dati", esecuzione all'apertura del lunedì dopo.
Versioni:
  V1  esce con Z > 1,      rientra con Z <= 1
  V2  esce con Z >= 0,95,  rientra con Z <= 1,05
  V3  esce con Z > 1,05,   rientra con Z < 0,95   (zona neutra)
Tutto in EUR (ETF convertiti con EURUSD), dividendi reinvestiti, niente costi né tasse.
Ribilanciamento 50/50 al primo lunedì dell'anno quando si è a METÀ.

Uso: python backtest_30_etf_cdx.py FILE.xlsx PRICE_DIR OUT_DIR
(PRICE_DIR: JSON Yahoo già scaricati + eonia.csv; i JSON mancanti vengono scaricati)
"""
import json
import sys
import time
from pathlib import Path

import openpyxl
import pandas as pd
import requests

from backtest_30_etf import ETF

XLSX, PXDIR, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
INIZIO_COMUNE = pd.Timestamp("2013-06-04")  # dal giorno in cui esistono tutti e 30

VERSIONI = {
    "V1": (lambda z: z <= 1, lambda z: z > 1),
    "V2": (lambda z: z <= 1.05, lambda z: z >= 0.95),
    "V3": (lambda z: z < 0.95, lambda z: z > 1.05),
}


# ---------------------------------------------------------------- prezzi
def yahoo(t):
    f = PXDIR / f"{t}.json"
    if not f.exists():
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}",
                         params={"period1": 0, "period2": int(time.time()), "interval": "1d",
                                 "events": "div,splits", "includeAdjustedClose": "true"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        r.raise_for_status()
        f.write_text(r.text)
    r = json.load(open(f))["chart"]["result"][0]
    q, adj = r["indicators"]["quote"][0], r["indicators"]["adjclose"][0]["adjclose"]
    idx = pd.to_datetime(r["timestamp"], unit="s").normalize()
    df = pd.DataFrame({"open": q["open"], "close": q["close"], "adj": adj}, index=idx)
    df = df[~df.index.duplicated(keep="last")].dropna()
    k = df["adj"] / df["close"]
    return pd.DataFrame({"o": df["open"] * k, "c": df["adj"]})


fx = yahoo("EURUSD=X")


def to_eur(df):
    f = fx.reindex(df.index).ffill()
    return pd.DataFrame({"o": df["o"] / f["o"], "c": df["c"] / f["c"]}).dropna()


def splice(old, new, start):
    new = new[new.index >= start]
    k = old["c"][old.index < start].iloc[-1] / new["o"].iloc[0]
    return pd.concat([old[old.index < start], new * k])


eon = pd.read_csv(PXDIR / "eonia.csv", usecols=["TIME_PERIOD", "OBS_VALUE"])
eon.index = pd.to_datetime(eon.pop("TIME_PERIOD"))
eon = eon["OBS_VALUE"].sort_index()
gg = pd.Series(eon.index, index=eon.index).diff().dt.days.fillna(1)
eon_idx = (1 + (eon.shift(1).fillna(eon.iloc[0]) / 100 - 0.001) * gg / 360).cumprod()
xe = yahoo("XEON.DE")
XEON = splice(pd.DataFrame({"o": eon_idx, "c": eon_idx}), xe, xe.index[0])

# ---------------------------------------------------------------- segnali
ws = openpyxl.load_workbook(XLSX, data_only=True)["Dati"]
righe = [{"data": pd.Timestamp(r[0]), "z": float(r[15]), "buy": r[9] == "BUY"}
         for r in ws.iter_rows(min_row=4, values_only=True)
         if r[0] is not None and isinstance(r[15], (int, float))]
sig = pd.DataFrame(righe)
sig["esecuzione"] = sig["data"] + pd.to_timedelta(7 - sig["data"].dt.weekday, unit="D")


def stati(entra, esce):
    st, out = None, []
    for z, buy in zip(sig["z"], sig["buy"]):
        if st in (None, "IN"):
            st = "OUT" if esce(z) else "IN"
        elif entra(z):
            st = "IN"
        elif st == "OUT" and buy:
            st = "IN50%"
        out.append(st)
    return pd.Series(out, index=sig["esecuzione"])


STATI = {v: stati(*f) for v, f in VERSIONI.items()}


# ---------------------------------------------------------------- motore
def simula(etf, st, short, inizio):
    """NAV giornaliero (base 100) di un ETF gestito con la sequenza di stati st."""
    cal = etf.index.union(XEON.index)
    cal = cal[(cal >= max(inizio, etf.index[0], st.index[0]))]
    CL = pd.DataFrame({"E": etf["c"], "X": XEON["c"]}).reindex(cal.union(etf.index)).ffill().reindex(cal)
    OP = pd.DataFrame({"E": etf["o"], "X": XEON["o"]}).reindex(cal).fillna(CL.shift(1)).fillna(CL)
    da_fare = st[st.ne(st.shift())]  # solo i cambi di stato
    prima = st[st.index <= cal[0]]
    stato = prima.iloc[-1] if len(prima) else st.iloc[0]
    pend = [(d, s) for d, s in da_fare.items() if d > cal[0]]
    u, cash, nav, anno = None, 0.0, [], None
    for day in cal:
        cambio = None
        while pend and pend[0][0] <= day:
            cambio = pend.pop(0)[1]
        rib = stato == "IN50%" and day.year != anno and day.weekday() == 0
        if u is None or cambio is not None or rib:
            val = 100.0 if u is None else u["E"] * OP.at[day, "E"] + u["X"] * OP.at[day, "X"] + cash
            stato = cambio or stato
            lungo = {"IN": 1.0, "IN50%": 0.5, "OUT": 0.0}[stato]
            corto = 1.0 if (short and stato == "OUT") else 0.0
            u = {"E": val * (lungo - corto) / OP.at[day, "E"], "X": val * (1 - lungo) / OP.at[day, "X"]}
            cash = val * corto
            anno = day.year
        nav.append(u["E"] * CL.at[day, "E"] + u["X"] * CL.at[day, "X"] + cash)
    return pd.Series(nav, index=cal)


def metriche(s):
    anni = (s.index[-1] - s.index[0]).days / 365.25
    return (s.iloc[-1] / s.iloc[0]) ** (1 / anni) - 1, (s / s.cummax() - 1).min()


def tabella(prezzi, inizio):
    righe = []
    for t, p in prezzi.items():
        r = {"ETF": t, "Nome": ETF[t], "Dal": max(inizio, p.index[0], sig["esecuzione"].iloc[0]).date()}
        bh = p["c"][p.index >= r["Dal"].isoformat()]
        r["B&H CAGR"], r["B&H Max DD"] = metriche(bh)
        for v, st in STATI.items():
            for short, nome in ((False, "XEON"), (True, "scoperto")):
                c, d = metriche(simula(p, st, short, inizio))
                r[f"{v} {nome} CAGR"], r[f"{v} {nome} Max DD"] = c, d
        righe.append(r)
    return pd.DataFrame(righe).set_index("ETF").sort_values("V1 XEON CAGR", ascending=False)


def main():
    prezzi = {t: to_eur(yahoo(t)) for t in ETF}
    completo = tabella(prezzi, pd.Timestamp("2006-01-01"))
    comune = tabella(prezzi, INIZIO_COMUNE)
    pct = [c for c in completo.columns if "CAGR" in c or "DD" in c]
    with pd.ExcelWriter(OUT / "Backtest_30_ETF_CDX.xlsx", engine="openpyxl") as xw:
        for nome, df in (("Dal 2006", completo), ("Dal 2013 (comune)", comune)):
            df.to_excel(xw, sheet_name=nome)
            sh = xw.sheets[nome]
            for j, col in enumerate(df.columns, start=2):
                sh.column_dimensions[sh.cell(1, j).column_letter].width = 32 if col == "Nome" else 13
                if col in pct:
                    for i in range(2, len(df) + 2):
                        sh.cell(i, j).number_format = "0.0%"
            sh.freeze_panes = "C2"
    completo.to_pickle(OUT / "etf30_cdx_2006.pkl")
    comune.to_pickle(OUT / "etf30_cdx_2013.pkl")
    pd.set_option("display.width", 250)
    for nome, df in (("DAL 2006", completo), ("DAL 2013", comune)):
        print(f"\n{nome}\n" + df[pct].map(lambda x: f"{x:.1%}").to_string())


if __name__ == "__main__":
    main()
