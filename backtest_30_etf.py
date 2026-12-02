"""Backtest buy & hold dei 30 principali ETF quotati negli USA (per patrimonio gestito).

Per ogni ETF calcola CAGR e massimo drawdown sui prezzi rettificati
(dividendi reinvestiti), in dollari, con dati giornalieri da Yahoo Finance.

Uso:
    python backtest_30_etf.py [DATA_INIZIO] [CARTELLA_OUTPUT]
    es. python backtest_30_etf.py 2006-06-05 output

Produce due confronti:
  - "Storico completo": dalla prima quotazione di ogni ETF (o dalla data di
    inizio, se successiva) a oggi;
  - "Periodo comune": tutti gli ETF sullo stesso intervallo, dal giorno in cui
    il più giovane è quotato, così i numeri sono confrontabili tra loro.
"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ETF = {
    "VOO": "Vanguard S&P 500",
    "IVV": "iShares Core S&P 500",
    "SPY": "SPDR S&P 500",
    "VTI": "Vanguard Total Stock Market",
    "QQQ": "Invesco Nasdaq 100",
    "VUG": "Vanguard Growth",
    "VEA": "Vanguard FTSE Developed Markets",
    "IEFA": "iShares Core MSCI EAFE",
    "VTV": "Vanguard Value",
    "BND": "Vanguard Total Bond Market",
    "AGG": "iShares Core US Aggregate Bond",
    "IWF": "iShares Russell 1000 Growth",
    "GLD": "SPDR Gold Shares",
    "IEMG": "iShares Core MSCI Emerging Markets",
    "VGT": "Vanguard Information Technology",
    "IJH": "iShares Core S&P Mid-Cap",
    "VIG": "Vanguard Dividend Appreciation",
    "VXUS": "Vanguard Total International Stock",
    "VWO": "Vanguard FTSE Emerging Markets",
    "IJR": "iShares Core S&P Small-Cap",
    "VO": "Vanguard Mid-Cap",
    "SCHD": "Schwab US Dividend Equity",
    "IWM": "iShares Russell 2000",
    "RSP": "Invesco S&P 500 Equal Weight",
    "XLK": "Technology Select Sector SPDR",
    "BNDX": "Vanguard Total International Bond",
    "IWD": "iShares Russell 1000 Value",
    "VB": "Vanguard Small-Cap",
    "EFA": "iShares MSCI EAFE",
    "ITOT": "iShares Core S&P Total US Stock Market",
}


def scarica(ticker):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    par = {"period1": 0, "period2": int(time.time()), "interval": "1d",
           "events": "div,splits", "includeAdjustedClose": "true"}
    r = requests.get(url, params=par, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    s = pd.Series(adj, index=idx, name=ticker).dropna()
    return s[~s.index.duplicated(keep="last")]


def metriche(s):
    anni = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / anni) - 1
    dd = s / s.cummax() - 1
    return {"Dal": s.index[0].date(), "Anni": round(anni, 1),
            "CAGR": cagr, "Max DD": dd.min(), "Data Max DD": dd.idxmin().date()}


def tabella(prezzi, inizio):
    righe = {t: metriche(s[s.index >= inizio]) for t, s in prezzi.items()}
    df = pd.DataFrame(righe).T
    df.insert(0, "Nome", [ETF[t] for t in df.index])
    return df.sort_values("CAGR", ascending=False)


def main():
    inizio = pd.Timestamp(sys.argv[1] if len(sys.argv) > 1 else "2006-06-05")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "output")
    out.mkdir(exist_ok=True)

    prezzi = {t: scarica(t) for t in ETF}
    completo = tabella(prezzi, inizio)
    comune_da = max(inizio, max(s.index[0] for s in prezzi.values()))
    comune = tabella(prezzi, comune_da)

    fmt = {"CAGR": "{:.1%}".format, "Max DD": "{:.1%}".format}
    for titolo, df in (("STORICO COMPLETO", completo), (f"PERIODO COMUNE dal {comune_da.date()}", comune)):
        print(f"\n{titolo}\n" + df.to_string(formatters=fmt))

    with pd.ExcelWriter(out / "Backtest_30_ETF.xlsx") as xw:
        completo.to_excel(xw, sheet_name="Storico completo")
        comune.to_excel(xw, sheet_name="Periodo comune")


if __name__ == "__main__":
    main()
