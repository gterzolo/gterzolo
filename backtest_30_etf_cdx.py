"""Strategia CDX Z-score + S5TH applicata a ciascuno di 30 ETF.

Tre liste: "usa" (30 principali ETF USA), "intl" (30 principali ETF quotati
in Europa, Giappone e Australia) ed "estero" (ETF quotati negli USA e indici
di borsa su azioni europee, giapponesi e australiane, tutti con storico dal 2006).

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
Tutto in EUR (ETF convertiti dalla valuta di quotazione), dividendi reinvestiti, niente costi né tasse.
Ribilanciamento 50/50 al primo lunedì dell'anno quando si è a METÀ.

Uso: python backtest_30_etf_cdx.py FILE.xlsx PRICE_DIR OUT_DIR [usa|intl|estero|brk]
(PRICE_DIR: JSON Yahoo già scaricati + eonia.csv; i JSON mancanti vengono scaricati)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import requests

from backtest_30_etf import ETF

XLSX, PXDIR, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
LISTA = sys.argv[4] if len(sys.argv) > 4 else "usa"

ETF_INTL = {
    # Europa (Xetra, Euronext, Londra)
    "SXR8.DE": "iShares Core S&P 500 (CSPX)",
    "EUNL.DE": "iShares Core MSCI World (IWDA)",
    "VWRL.AS": "Vanguard FTSE All-World",
    "VUSA.AS": "Vanguard S&P 500",
    "CW8.PA": "Amundi MSCI World",
    "XDWD.DE": "Xtrackers MSCI World",
    "IUSQ.DE": "iShares MSCI ACWI",
    "IS3N.DE": "iShares Core MSCI EM IMI",
    "SXRV.DE": "iShares Nasdaq 100",
    "EUNK.DE": "iShares Core MSCI Europe",
    "EXSA.DE": "iShares Stoxx Europe 600",
    "EXW1.DE": "iShares Core Euro Stoxx 50",
    "EXS1.DE": "iShares Core DAX",
    "ISF.L": "iShares Core FTSE 100",
    # Giappone (Tokyo)
    "1306.T": "Nomura NEXT FUNDS TOPIX",
    "1305.T": "iFreeETF TOPIX",
    "1348.T": "MAXIS TOPIX",
    "1475.T": "iShares Core TOPIX",
    "1321.T": "Nomura NEXT FUNDS Nikkei 225",
    "1330.T": "Amova (Nikko) Nikkei 225",
    "1320.T": "iFreeETF Nikkei 225",
    "1346.T": "MAXIS Nikkei 225",
    # Australia (ASX)
    "VAS.AX": "Vanguard Australian Shares (ASX 300)",
    "STW.AX": "SPDR S&P/ASX 200",
    "IOZ.AX": "iShares Core S&P/ASX 200",
    "A200.AX": "BetaShares Australia 200",
    "IVV.AX": "iShares S&P 500 (AUD)",
    "VTS.AX": "Vanguard US Total Market (AUD)",
    "VGS.AX": "Vanguard MSCI International Shares",
    "NDQ.AX": "BetaShares Nasdaq 100 (AUD)",
}
# Azioni di Europa, Giappone e Australia con storico dal 2006: ETF quotati negli USA
# (dividendi reinvestiti) e indici di borsa locali (solo prezzo, tranne il DAX che è
# un indice "performance" e include i dividendi).
ETF_ESTERO = {
    "VGK": "ETF Vanguard FTSE Europe",
    "IEV": "ETF iShares Europe (S&P Europe 350)",
    "EZU": "ETF iShares MSCI Eurozone",
    "FEZ": "ETF SPDR Euro Stoxx 50",
    "EWG": "ETF iShares MSCI Germania",
    "EWU": "ETF iShares MSCI Regno Unito",
    "EWQ": "ETF iShares MSCI Francia",
    "EWI": "ETF iShares MSCI Italia",
    "EWP": "ETF iShares MSCI Spagna",
    "EWL": "ETF iShares MSCI Svizzera",
    "EWN": "ETF iShares MSCI Olanda",
    "EWD": "ETF iShares MSCI Svezia",
    "EWK": "ETF iShares MSCI Belgio",
    "EWO": "ETF iShares MSCI Austria",
    "EWJ": "ETF iShares MSCI Giappone",
    "JPXN": "ETF iShares JPX-Nikkei 400 (Giappone)",
    "EWA": "ETF iShares MSCI Australia",
    "VPL": "ETF Vanguard FTSE Pacifico (Giappone+Australia)",
    "EPP": "ETF iShares MSCI Pacifico escl. Giappone",
    "^STOXX": "Indice Stoxx Europe 600",
    "^GDAXI": "Indice DAX (Germania)",
    "^FTSE": "Indice FTSE 100 (Regno Unito)",
    "^FCHI": "Indice CAC 40 (Francia)",
    "FTSEMIB.MI": "Indice FTSE MIB (Italia)",
    "^IBEX": "Indice IBEX 35 (Spagna)",
    "^AEX": "Indice AEX (Olanda)",
    "^SSMI": "Indice SMI (Svizzera)",
    "^N225": "Indice Nikkei 225 (Giappone)",
    "^AXJO": "Indice S&P/ASX 200 (Australia)",
    "^AORD": "Indice All Ordinaries (Australia)",
}
ETF = {"usa": ETF, "intl": ETF_INTL, "estero": ETF_ESTERO,
       "brk": {"BRK-B": "Berkshire Hathaway B", "SPY": "SPDR S&P 500 (confronto)"}}[LISTA]
FILE_OUT = {"usa": "Backtest_30_ETF_CDX.xlsx", "intl": "Backtest_30_ETF_Intl_CDX.xlsx",
            "estero": "Backtest_30_Europa_Giappone_Australia_CDX.xlsx",
            "brk": "Backtest_Berkshire_CDX.xlsx"}[LISTA]

VERSIONI = {
    "V1": (lambda z: z <= 1, lambda z: z > 1),
    "V2": (lambda z: z <= 1.05, lambda z: z >= 0.95),
    "V3": (lambda z: z < 0.95, lambda z: z > 1.05),
}


# ---------------------------------------------------------------- prezzi
def yahoo(t, pulisci=False):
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
    # data locale della borsa (Sydney e Tokyo sono avanti rispetto a UTC)
    tz = r["meta"].get("exchangeTimezoneName", "UTC")
    idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(tz).tz_localize(None).normalize()
    df = pd.DataFrame({"open": q["open"], "close": q["close"], "adj": adj}, index=idx)
    df = df[~df.index.duplicated(keep="last")]
    if pulisci:
        out = pulito(df, r.get("events", {}).get("dividends", {}), tz)
    else:
        df = df.dropna()
        k = df["adj"] / df["close"]
        out = pd.DataFrame({"o": df["open"] * k, "c": df["adj"]})
    out.attrs["valuta"] = r["meta"].get("currency", "USD")
    return out


def pulito(df, dividendi, tz, salto=0.20, finestra=5):
    """Serie total return ricostruita da chiusure + dividendi, con pulizia degli errori Yahoo.

    Per i listini non USA la chiusura rettificata di Yahoo è spesso sbagliata
    (valori negativi, frazionamenti applicati male). Qui:
      - si scartano chiusure mancanti o <= 0;
      - i dividendi si reinvestono alla chiusura del giorno di stacco (ignorati se > 10% del prezzo);
      - un movimento giornaliero oltre il 20% che si annulla entro 5 giorni è un prezzo
        errato (picco): si azzera; se non si annulla è un frazionamento non registrato:
        si azzera solo quel giorno;
      - un'apertura mancante o lontana più del 15% dalla chiusura si sostituisce con
        la chiusura precedente.
    """
    df = df[(df["close"] > 0)].dropna(subset=["close"]).copy()
    div = pd.Series({pd.Timestamp(int(k), unit="s", tz="UTC").tz_convert(tz).tz_localize(None).normalize():
                     v["amount"] for k, v in dividendi.items()}, dtype=float)
    div = div.groupby(level=0).sum().reindex(df.index).fillna(0)
    c = df["close"]
    div = div.where(div < 0.10 * c, 0)
    lr = np.log((c + div) / c.shift(1)).fillna(0).to_numpy().copy()
    i = 1
    while i < len(lr):
        if abs(lr[i]) > np.log(1 + salto):
            cum = np.cumsum(lr[i:i + finestra + 1])
            back = np.where(np.abs(cum) < np.log(1.10))[0]
            if len(back):
                lr[i:i + back[0] + 1] = 0
                i += back[0] + 1
                continue
            lr[i] = 0
        i += 1
    tr = pd.Series(100 * np.exp(np.cumsum(lr)), index=c.index)
    o = df["open"]
    ok = (o > 0) & ((o / c - 1).abs() < 0.15)
    rapp = (o / c).where(ok)
    # dove l'apertura non è affidabile: chiusura precedente del total return
    op = (tr * rapp).fillna(tr.shift(1)).fillna(tr)
    return pd.DataFrame({"o": op, "c": tr})


def to_eur(df):
    """Converte in EUR usando la valuta di quotazione indicata da Yahoo."""
    val = df.attrs.get("valuta", "USD")
    if val == "EUR":
        return df.dropna()
    scala = 100.0 if val in ("GBp", "GBX") else 1.0  # Londra quota in pence
    f = yahoo("EUR" + ("GBP" if scala == 100 else val) + "=X")  # unità di valuta per 1 EUR
    f = f.reindex(df.index).ffill()
    return pd.DataFrame({"o": df["o"] / scala / f["o"], "c": df["c"] / scala / f["c"]}).dropna()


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
    CL = pd.DataFrame({"E": etf["c"], "X": XEON["c"]}).sort_index().ffill().reindex(cal)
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
    prezzi = {t: to_eur(yahoo(t, pulisci=LISTA != "usa")) for t in ETF}
    completo = tabella(prezzi, pd.Timestamp("2006-01-01"))
    inizio_comune = max(p.index[0] for p in prezzi.values())  # quando esistono tutti
    comune = tabella(prezzi, inizio_comune)
    pct = [c for c in completo.columns if "CAGR" in c or "DD" in c]
    with pd.ExcelWriter(OUT / FILE_OUT, engine="openpyxl") as xw:
        for nome, df in (("Storico completo", completo), (f"Dal {inizio_comune.year} (comune)", comune)):
            df.to_excel(xw, sheet_name=nome)
            sh = xw.sheets[nome]
            for j, col in enumerate(df.columns, start=2):
                sh.column_dimensions[sh.cell(1, j).column_letter].width = 32 if col == "Nome" else 13
                if col in pct:
                    for i in range(2, len(df) + 2):
                        sh.cell(i, j).number_format = "0.0%"
            sh.freeze_panes = "C2"
    completo.to_pickle(OUT / f"etf30_cdx_{LISTA}_completo.pkl")
    comune.to_pickle(OUT / f"etf30_cdx_{LISTA}_comune.pkl")
    pd.set_option("display.width", 250)
    for nome, df in (("STORICO COMPLETO", completo), (f"DAL {inizio_comune.date()}", comune)):
        print(f"\n{nome}\n" + df[pct].map(lambda x: f"{x:.1%}").to_string())


if __name__ == "__main__":
    main()
