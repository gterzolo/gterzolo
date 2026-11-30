"""
Excel ripulito con le sole versioni del report: V1, V2, V3, ognuna con XEON e con scoperto.
Legge output/results.pkl prodotto da backtest_cdx_s5th.py.
Uso: python excel_pulito.py [OUT_DIR]
"""
import sys
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "output")
R = pd.read_pickle(OUT / "results.pkl")
TOP7 = pd.read_csv(Path(__file__).with_name("vug_top7_storici.csv"))

# nome nel report -> chiave interna nei risultati
COMBO = {
    "V1 con XEON": "Z+S5TH (Top7 storici)",
    "V1 con scoperto": "Soglia 1 SHORT (Top7 storici)",
    "V2 con XEON": "Sovrapposta >=0,95/<=1,05",
    "V2 con scoperto": "Sovrapposta >=0,95/<=1,05 SHORT",
    "V3 con XEON": "V2 (Top7 storici)",
    "V3 con scoperto": "V2 SHORT (fuori = -100%)",
    "Asset 1 sempre investito": "B&H Asset 1 (Top7 storici)",
    "Solo XEON": "Solo XEON",
}
VER = {"V1": ("stato", "Z > 1", "Z ≤ 1", "soglia unica"),
       "V2": ("stato_ov", "Z ≥ 0,95", "Z ≤ 1,05", "soglie sovrapposte"),
       "V3": ("stato_v2", "Z > 1,05", "Z < 0,95", "zona neutra")}
POS = {"IN": "DENTRO", "OUT": "FUORI", "IN50%": "METÀ"}

summ = R["summary"].set_index("Strategia")
daily, sig, ann = R["daily"], R["signals"], R["annual"]

HDR_FONT = Font(bold=True, color="FFFFFF")
HDR_FILL = PatternFill("solid", fgColor="4A6FA5")
BOLD = Font(bold=True)
PCT, NUM, DATE = "0.0%", "#,##0.00", "dd/mm/yyyy"

wb = openpyxl.Workbook()


def header(ws, row, cols, height=32):
    for j, c in enumerate(cols, 1):
        x = ws.cell(row, j, c)
        x.font, x.fill = HDR_FONT, HDR_FILL
        x.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[row].height = height


def widths(ws, w):
    for j, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(j)].width = x


# ---------------------------------------------------------------- Riepilogo
ws = wb.active
ws.title = "Riepilogo"
ws["A1"] = "Backtest strategia CDX Z-score + S5TH — V1, V2, V3 con XEON e con scoperto"
ws["A1"].font = Font(bold=True, size=14)
start, end = daily[COMBO["V3 con XEON"]].dropna().index[[0, -1]]
ws["A2"] = f"Dal {start:%d/%m/%Y} al {end:%d/%m/%Y} · valori in euro · 100 € iniziali"
cols = ["Strategia", "Esce se", "Rientra se", "Valore finale di 100 €", "Rendimento totale", "CAGR",
        "Volatilità annua", "Perdita massima", "Data perdita massima", "Sharpe (vs XEON)", "Sortino",
        "Calmar", "N. uscite", "N. cambi di posizione", "% tempo in Asset 1"]
header(ws, 4, cols, 45)
for i, (lab, k) in enumerate(COMBO.items(), 5):
    r = summ.loc[k]
    v = lab[:2]
    ws.cell(i, 1, lab).font = BOLD if lab[:1] == "V" else Font()
    if v in VER and "XEON" in lab:
        ws.cell(i, 2, VER[v][1])
        ws.cell(i, 3, VER[v][2])
    vals = [r["Valore finale (base 100)"], r["Rendimento totale"], r["CAGR"], r["Volatilità annua"],
            r["Max drawdown"], r["Data max DD"], r["Sharpe (vs XEON)"], r["Sortino"], r["Calmar"],
            int(r["N. uscite"]), int(r["N. cambi di posizione"]), r["% tempo in Asset 1 (equiv.)"]]
    fm = [NUM, PCT, PCT, PCT, PCT, DATE, "0.00", "0.00", "0.00", "0", "0", PCT]
    for j, (x, f) in enumerate(zip(vals, fm), 4):
        c = ws.cell(i, j, x)
        c.number_format = f
widths(ws, [26, 10, 10, 13, 12, 9, 11, 11, 13, 11, 9, 9, 9, 11, 11])
if True:
    for row in ws.iter_rows(min_row=5, max_row=12, min_col=2, max_col=3):
        for x in row:
            x.alignment = Alignment(horizontal="center")

notes = [
    "LE TRE VERSIONI",
    "V1 · soglia unica: esce con Z-score > 1, rientra con Z-score ≤ 1.",
    "V2 · soglie sovrapposte: esce con Z-score ≥ 0,95, rientra con Z-score ≤ 1,05. "
    "Tra 0,95 e 1,05 valgono entrambe: se dentro esce, se fuori rientra.",
    "V3 · zona neutra: esce con Z-score > 1,05, rientra con Z-score < 0,95. Tra 0,95 e 1,05 non si fa nulla.",
    "In tutte: se si è FUORI e l'S5TH scende sotto 20 → METÀ (50% Asset 1 + 50% XEON); "
    "da METÀ si torna DENTRO con la soglia di rientro.",
    "",
    "XEON O SCOPERTO",
    "Con XEON: quando si è FUORI, 100% XEON.",
    "Con scoperto: quando si è FUORI, −100% Asset 1 allo scoperto con il capitale in XEON a garanzia. "
    "A METÀ lo scoperto si chiude (50% Asset 1 + 50% XEON).",
    "",
    "ASSET 1",
    "BRK-B 10% | EXUS 33% | Emergenti (EEM) 4% | QQQ 40% | primi 7 titoli di VUG 10% (1,43% ciascuno) | Bitcoin 3%.",
    "I 7 titoli di VUG sono, per ogni anno, i 7 più grandi di VUG al 31/12 precedente (foglio 'Top 7 VUG').",
    "",
    "IPOTESI",
    "Segnale sulla data settimanale del foglio Dati (col. P Z-score CDX, col. J flag S5TH 'BUY' = S5TH < 20).",
    "Esecuzione all'apertura del lunedì della settimana successiva.",
    "Ribilanciamento ai pesi di partenza a ogni rientro e al primo lunedì operativo di ogni anno.",
    "Tutto in EUR, dividendi reinvestiti. Nessun costo, tassa o costo di prestito titoli per lo scoperto.",
    "Sostituti: EXUS → EFA prima del 03/2024; XEON → EONIA BCE − 0,10% prima del 01/2008; "
    "Bitcoin → QQQ prima del 17/09/2014.",
    "Sharpe = rendimento in eccesso rispetto a XEON / volatilità. Calmar = CAGR / perdita massima.",
    "Risultati simulati sul passato: non garantiscono i risultati futuri e non sono una consulenza.",
]
for i, t in enumerate(notes, 15):
    c = ws.cell(i, 1, t)
    if t.isupper():
        c.font = BOLD

# ---------------------------------------------------------------- Rendimenti annuali
ws = wb.create_sheet("Rendimenti annuali")
header(ws, 1, ["Anno"] + list(COMBO))
for i, y in enumerate(ann.index, 2):
    ws.cell(i, 1, int(y))
    for j, k in enumerate(COMBO.values(), 2):
        ws.cell(i, j, ann.loc[y, k]).number_format = PCT
ws.cell(len(ann) + 3, 1, f"2006 parziale (dal {start:%d/%m/%Y}); {end:%Y} fino al {end:%d/%m/%Y}.")
widths(ws, [8] + [14] * len(COMBO))
ws.freeze_panes = "B2"

# ---------------------------------------------------------------- Equity settimanale
ws = wb.create_sheet("Equity settimanale")
wk = pd.DataFrame({lab: daily[k] for lab, k in COMBO.items()}).resample("W-FRI").last().dropna(how="all")
header(ws, 1, ["Data"] + list(COMBO))
for i, (d, row) in enumerate(wk.iterrows(), 2):
    ws.cell(i, 1, d.date()).number_format = DATE
    for j, x in enumerate(row, 2):
        ws.cell(i, j, None if pd.isna(x) else float(x)).number_format = NUM
widths(ws, [12] + [14] * len(COMBO))
ws.freeze_panes = "B2"
for title, cols_, anchor in (("Con XEON", [2, 4, 6, 8], "K2"), ("Con scoperto", [3, 5, 7, 8], "K30")):
    ch = LineChart()
    ch.title, ch.height, ch.width = f"Valore di 100 € — {title} (scala log)", 13, 26
    ch.y_axis.scaling.logBase = 10
    ch.y_axis.number_format = "#,##0"
    for j in cols_:
        ch.add_data(Reference(ws, min_col=j, min_row=1, max_row=len(wk) + 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=len(wk) + 1))
    ch.x_axis.number_format = "yyyy"
    for s in ch.series:
        s.smooth = False
        s.graphicalProperties.line.width = 15000
    ws.add_chart(ch, anchor)

# ---------------------------------------------------------------- Operazioni
ws = wb.create_sheet("Operazioni")
ws["A1"] = "Le operazioni sono le stesse con XEON e con scoperto: cambia solo cosa si fa quando si è FUORI."
ws["A1"].font = Font(italic=True)
col0 = 1
for v in VER:
    tr = pd.DataFrame(R["all_trades"][COMBO[f"{v} con XEON"]], columns=["d", "da", "a", "v"]).dropna(subset=["da"])
    ws.cell(3, col0, f"{v} · {VER[v][3]} · {len(tr)} cambi").font = BOLD
    for j, c in enumerate(["Lunedì", "Da", "A", "Z-score segnale"]):
        x = ws.cell(4, col0 + j, c)
        x.font, x.fill = HDR_FONT, HDR_FILL
        x.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    for i, r in enumerate(tr.itertuples(), 5):
        z = sig.loc[sig["esecuzione"] <= r.d, "z"].iloc[-1]
        ws.cell(i, col0, r.d.date()).number_format = DATE
        ws.cell(i, col0 + 1, POS[r.da])
        ws.cell(i, col0 + 2, POS[r.a])
        ws.cell(i, col0 + 3, float(z)).number_format = "0.00"
    for j, w in enumerate([12, 10, 10, 10]):
        ws.column_dimensions[get_column_letter(col0 + j)].width = w
    ws.column_dimensions[get_column_letter(col0 + 4)].width = 3
    col0 += 5
ws.row_dimensions[4].height = 30
ws.freeze_panes = "A5"

# ---------------------------------------------------------------- Segnali
ws = wb.create_sheet("Segnali")
cols = ["Data segnale", "Lunedì esecuzione", "Z-score CDX", "S5TH < 20", "Posizione V1", "Posizione V2",
        "Posizione V3"]
header(ws, 1, cols)
for i, r in enumerate(sig.itertuples(), 2):
    ws.cell(i, 1, r.data.date()).number_format = DATE
    ws.cell(i, 2, r.esecuzione.date()).number_format = DATE
    ws.cell(i, 3, float(r.z)).number_format = "0.00"
    ws.cell(i, 4, "SI" if r.s5th_buy else "")
    for j, v in enumerate(VER, 5):
        ws.cell(i, j, POS[getattr(r, VER[v][0])])
widths(ws, [13, 13, 11, 10, 12, 12, 12])
ws.freeze_panes = "A2"

# ---------------------------------------------------------------- Top 7 VUG
ws = wb.create_sheet("Top 7 VUG")
header(ws, 1, ["Anno", "Composizione al"] + [f"Titolo {i}" for i in range(1, 8)] + ["Fonte"])
for i, r in enumerate(TOP7.itertuples(), 2):
    ws.cell(i, 1, int(r.anno_utilizzo))
    ws.cell(i, 2, pd.Timestamp(r.data_composizione).date()).number_format = DATE
    for j in range(1, 8):
        ws.cell(i, 2 + j, getattr(r, f"ticker_{j}"))
    ws.cell(i, 10, r.fonte)
widths(ws, [7, 14] + [9] * 7 + [90])

dest = OUT / "Backtest_V1_V2_V3.xlsx"
wb.save(dest)
print("ok", dest)
