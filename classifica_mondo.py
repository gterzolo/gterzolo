"""Classifica unica CAGR / Max DD: ETF USA + Europa, Giappone e Australia (tutti con storico dal 05/06/2006).

Usa i risultati salvati da backtest_30_etf_cdx.py (liste "usa" ed "estero").
Uso: python classifica_mondo.py OUT_DIR
"""
import sys
from pathlib import Path

import pandas as pd

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "output")
AREA = {"Giappone": ["EWJ", "JPXN", "^N225"], "Australia": ["EWA", "^AXJO", "^AORD"],
        "Pacifico": ["VPL", "EPP"]}
VAR = ["B&H", "V1 XEON", "V1 scoperto", "V2 XEON", "V2 scoperto", "V3 XEON", "V3 scoperto"]

usa = pd.read_pickle(OUT / "etf30_cdx_usa_completo.pkl")
usa = usa[pd.to_datetime(usa["Dal"]) <= pd.Timestamp("2006-06-05")]
ALTRO = {"EFA": "Sviluppati ex USA", "VWO": "Emergenti", "GLD": "Oro", "AGG": "Obbligazioni USA"}
usa["Area"] = [ALTRO.get(t, "USA") for t in usa.index]
est = pd.read_pickle(OUT / "etf30_cdx_estero_completo.pkl")
est["Area"] = [next((a for a, l in AREA.items() if t in l), "Europa") for t in est.index]
tutti = pd.concat([usa, est])
for v in VAR:
    tutti[f"{v} CAGR/DD"] = tutti[f"{v} CAGR"] / -tutti[f"{v} Max DD"]
tutti = tutti.sort_values("V1 XEON CAGR/DD", ascending=False)
col = ["Area", "Nome", "Dal"] + [f"{v} {m}" for v in VAR for m in ("CAGR", "Max DD", "CAGR/DD")]
tutti = tutti[col]
tutti.to_pickle(OUT / "classifica_mondo.pkl")
with pd.ExcelWriter(OUT / "Classifica_USA_Europa_Giappone_Australia.xlsx", engine="openpyxl") as xw:
    tutti.to_excel(xw, sheet_name="Classifica")
    sh = xw.sheets["Classifica"]
    for j, c in enumerate(tutti.columns, start=2):
        sh.column_dimensions[sh.cell(1, j).column_letter].width = 34 if c == "Nome" else 12
        fmt = "0.00" if "CAGR/DD" in c else "0.0%" if ("CAGR" in c or "DD" in c) else None
        if fmt:
            for i in range(2, len(tutti) + 2):
                sh.cell(i, j).number_format = fmt
    sh.freeze_panes = "D2"
print(tutti.groupby("Area").size())
