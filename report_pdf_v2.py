"""
Report PDF della strategia V2 (rientro Z < 0,95, uscita Z > 1,05, S5TH 50%).
Legge output/results.pkl prodotto da backtest_cdx_s5th.py.
Uso: python report_pdf_v2.py [OUT_DIR] [short]
  con "short" crea il report della variante con vendita allo scoperto quando si è fuori.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "output")
R = pd.read_pickle(OUT / "results.pkl")
# versione principale: primi 7 titoli di VUG ricostruiti anno per anno (vug_top7_storici.csv)
V2, V2V, V2T = "V2 (Top7 storici)", "V2 (Mag7→VUG)", "V2: entra <0,95 esce >1,05"
BH, BHV, BHT = "B&H Asset 1 (Top7 storici)", "B&H Asset 1 (Mag7→VUG)", "Buy & Hold Asset 1"
XE, ORIG = "Solo XEON", "Z+S5TH (Top7 storici)"
SHORT = len(sys.argv) > 2 and sys.argv[2] == "short"
V2X = V2  # V2 con XEON
if SHORT:
    V2, V2S2 = "V2 SHORT (fuori = -100%)", "V2 SHORT anche a metà"
    V2V = V2X  # colonna di confronto: la stessa strategia con XEON
NOME = "V2 con vendita allo scoperto" if SHORT else "V2"
PDF = "Report_Backtest_V2_Scoperto.pdf" if SHORT else "Report_Backtest_V2.pdf"
PG7 = 8 if SHORT else 7
LAB_OUT = "Allo scoperto (−100%)" if SHORT else "In XEON"
TOP7 = pd.read_csv(Path(__file__).with_name("vug_top7_storici.csv"))

# ------------------------------------------------------------ stile
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", FD + "DejaVuSans-Bold.ttf"))
for f in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"):
    font_manager.fontManager.addfont(FD + f)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6,
                     "legend.frameon": False})

ST = {
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=19, leading=24, textColor=INK),
    "sub": ParagraphStyle("sub", fontName="DV", fontSize=10, leading=14, textColor=INK2),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=13, leading=17, textColor=INK,
                         spaceBefore=6, spaceAfter=6),
    "p": ParagraphStyle("p", fontName="DV", fontSize=9, leading=13, textColor=INK),
    "small": ParagraphStyle("s", fontName="DV", fontSize=7.5, leading=10, textColor=INK2),
    "kpi": ParagraphStyle("k", fontName="DVB", fontSize=18, leading=22, textColor=INK,
                          alignment=TA_CENTER),
    "kpil": ParagraphStyle("kl", fontName="DV", fontSize=8, leading=10, textColor=INK2,
                           alignment=TA_CENTER),
}
P = lambda t, s="p": Paragraph(t, ST[s])
pct = lambda x, d=1: f"{x * 100:+.{d}f}%".replace(".", ",").replace("-0,0%", "0,0%").replace("+0,0%", "0,0%")
pct0 = lambda x, d=1: f"{x * 100:.{d}f}%".replace(".", ",")
num = lambda x, d=2: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
it_date = lambda d: pd.Timestamp(d).strftime("%d/%m/%Y")

HEAD = colors.HexColor("#4A6FA5")


def tbl(data, widths, align_right_from=1, zebra=True, font=8.5):
    t = Table(data, colWidths=widths, repeatRows=1)
    sty = [("FONT", (0, 0), (-1, 0), "DVB", font), ("FONT", (0, 1), (-1, -1), "DV", font),
           ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
           ("ALIGN", (align_right_from, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
           ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#d9d9d9"))]
    if zebra:
        for i in range(2, len(data), 2):
            sty.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f5f7fa")))
    t.setStyle(TableStyle(sty))
    return t


# ------------------------------------------------------------ metriche
summ = R["summary"].set_index("Strategia")
daily, states, sig = R["daily"], R["states"], R["signals"]
nav = daily[V2].dropna()
start, end = nav.index[0], nav.index[-1]
s2 = summ.loc[V2]

# ------------------------------------------------------------ grafici
img = {}


def save(fig, name):
    p = OUT / f"_pdf_{name}.png"
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    img[name] = p


# 1. equity + drawdown
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.4, 6.4), sharex=True,
                             gridspec_kw={"height_ratios": [2.4, 1]})
st = states[V2].dropna()
for lvl, col, lab in (("OUT", "#f6d5d2", LAB_OUT), ("IN50%", "#fdebc2", "50% Asset 1")):
    a1.fill_between(st.index, 0, 1, where=(st == lvl).values, transform=a1.get_xaxis_transform(),
                    color=col, lw=0, label=lab)
lines = [(BH, ORANGE, "Asset 1 sempre investito", 1.1), (XE, AQUA, "Solo XEON", 1.1)]
if SHORT:
    lines.append((V2X, "#8c8c8c", "Strategia V2 con XEON", 1.1))
lines.append((V2, BLUE, "Strategia " + NOME, 1.8))
for k, c, lab, lw in lines:
    s = daily[k].dropna()
    a1.plot(s.index, s, color=c, lw=lw, label=lab)
    a2.plot(s.index, s / s.cummax() - 1, color=c, lw=lw if k == V2 else .9)
    a1.annotate(num(s.iloc[-1], 0), (s.index[-1], s.iloc[-1]), xytext=(4, 0),
                textcoords="offset points", va="center", fontsize=8, color=INK)
a1.set_yscale("log")
a1.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: num(v, 0)))
a1.yaxis.set_minor_formatter(mt.NullFormatter())
a1.set_ylabel("Valore (100 € iniziali, scala log)")
h, l = a1.get_legend_handles_labels()
order = list(range(len(h) - 1, 1, -1)) + [0, 1]  # linee (dalla principale), poi le bande
a1.legend([h[i] for i in order], [l[i] for i in order], loc="upper left", fontsize=8)
a2.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
a2.set_ylabel("Drawdown")
a2.axhline(0, color=INK2, lw=.6)
save(fig, "equity")

# 2. rendimenti annuali
bars = [(V2, BLUE, "Strategia " + NOME)] + ([(V2X, "#8c8c8c", "V2 con XEON")] if SHORT else []) \
    + [(BH, ORANGE, "Asset 1 sempre investito")]
ann = R["annual"][[k for k, _, _ in bars]]
fig, ax = plt.subplots(figsize=(7.4, 3.0))
x = np.arange(len(ann))
bw = .8 / len(bars)
for j, (k, c, lab) in enumerate(bars):
    ax.bar(x - .4 + bw * (j + .5), ann[k], bw * .95, color=c, label=lab)
ax.set_xticks(x, ann.index, rotation=90)
ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.axhline(0, color=INK2, lw=.6)
ax.set_ylim(top=ann.values.max() * 1.3)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", fontsize=8, ncol=3)
save(fig, "annual")

# 3. rendimenti rolling 3 anni
fig, ax = plt.subplots(figsize=(7.4, 2.6))
for k, c, lab, _ in [l_ for l_ in lines if l_[0] != XE]:
    s = daily[k].dropna()
    roll = (s / s.shift(756)) ** (1 / 3) - 1
    ax.plot(roll.index, roll, color=c, lw=1.6 if k == V2 else 1.1, label=lab)
ax.axhline(0, color=INK2, lw=.6)
ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.set_ylabel("CAGR su 3 anni")
ax.legend(loc="upper left", fontsize=8, ncol=3)
save(fig, "rolling")

# ------------------------------------------------------------ PDF
doc = SimpleDocTemplate(str(OUT / PDF), pagesize=A4,
                        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=15 * mm,
                        bottomMargin=15 * mm, title="Backtest strategia CDX Z-score + S5TH — " + NOME)
W = A4[0] - 32 * mm


def footer(c, d):
    c.saveState()
    c.setFont("DV", 7)
    c.setFillColor(colors.HexColor(INK2))
    c.drawString(16 * mm, 9 * mm, "Backtest CDX Z-score + S5TH — Versione " + NOME + " · dati al "
                 + it_date(end) + " · simulazione storica, non è una consulenza")
    c.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Pag. {d.page}")
    c.restoreState()


story = []
story += [P("Backtest strategia CDX Z-score + S5TH", "h1"),
          P(f"Versione {NOME} · dal {it_date(start)} al {it_date(end)} · valori in euro", "sub"),
          Spacer(1, 8)]

# KPI
bh = summ.loc[BH]
kpis = [(pct0(s2["CAGR"]), "Rendimento annuo (CAGR)", f"Asset 1 sempre: {pct0(bh['CAGR'])}"),
        (pct0(s2["Max drawdown"]), "Perdita massima", f"Asset 1 sempre: {pct0(bh['Max drawdown'])}"),
        (num(s2["Valore finale (base 100)"] / 100, 1) + "x", "Capitale moltiplicato",
         f"Asset 1 sempre: {num(bh['Valore finale (base 100)'] / 100, 1)}x"),
        (num(s2["Sharpe (vs XEON)"]), "Sharpe", f"Asset 1 sempre: {num(bh['Sharpe (vs XEON)'])}")]
cells = [[[P(v, "kpi"), P(l, "kpil"), P(c, "kpil")] for v, l, c in kpis]]
kt = Table(cells, colWidths=[W / 4] * 4)
kt.setStyle(TableStyle([("BOX", (i, 0), (i, 0), .5, colors.HexColor("#d9d9d9")) for i in range(4)]
                       + [("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f5f7fa")),
                          ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
story += [kt, Spacer(1, 10)]

story += [P("Regole", "h2"),
          P("Ogni settimana si guarda lo Z-score del CDX (foglio Dati, colonna P) e il flag S5TH "
            "(colonna J). L'operazione si esegue all'apertura del <b>lunedì della settimana successiva</b>."),
          Spacer(1, 4)]
if SHORT:
    rules = [["Situazione", "Condizione", "Azione"],
             ["Investito in Asset 1", "Z-score > 1,05", P("Vendo tutto e vado <b>allo scoperto −100%</b> "
                                                          "sull'Asset 1; il capitale resta in XEON a garanzia")],
             ["Allo scoperto", "S5TH < 20", "Chiudo lo scoperto: 50% Asset 1, 50% XEON"],
             ["Allo scoperto o al 50%", "Z-score < 0,95", "Chiudo lo scoperto, torno al 100% Asset 1"],
             ["Qualsiasi", "Z-score tra 0,95 e 1,05", "Nessuna operazione"]]
else:
    rules = [["Situazione", "Condizione", "Azione"],
             ["Investito in Asset 1", "Z-score > 1,05", "Vendo tutto, 100% XEON"],
             ["In XEON", "S5TH < 20", "Compro 50% Asset 1, 50% resta in XEON"],
             ["In XEON o al 50%", "Z-score < 0,95", "Torno al 100% Asset 1"],
             ["Qualsiasi", "Z-score tra 0,95 e 1,05", "Nessuna operazione"]]
story += [tbl(rules, [W * .28, W * .3, W * .42], align_right_from=9), Spacer(1, 10)]

story += [P("Asset 1", "h2")]
a1 = [["Componente", "Peso", "Strumento usato nel backtest"],
      ["Berkshire Hathaway", "10%", "BRK-B"],
      ["EXUS (mondo ex USA)", "33%", "EXUS dal 03/2024, prima EFA (MSCI EAFE)"],
      ["Mercati emergenti", "4%", "EEM"],
      ["Nasdaq 100", "40%", "QQQ"],
      ["Primi 7 titoli di VUG", "10%", "I 7 più grandi di VUG a fine anno precedente (pag. " + str(PG7) + ")"],
      ["Bitcoin", "3%", "BTC dal 17/09/2014, prima QQQ"],
      ["Asset 2: XEON" + (" (garanzia)" if SHORT else ""), "—",
       "XEON dal 01/2008, prima tasso EONIA − 0,10% annuo"]]
story += [tbl(a1, [W * .3, W * .1, W * .6], align_right_from=9), Spacer(1, 10)]

last = sig.iloc[-1]
pos = {"OUT": "allo scoperto −100% sull'Asset 1, capitale in XEON" if SHORT else "100% XEON",
       "IN": "100% Asset 1", "IN50%": "50% Asset 1 / 50% XEON"}[last["stato_v2"]]
story += [P("Situazione attuale", "h2"),
          P(f"Ultimo dato: {it_date(last['data'])}, Z-score {num(last['z'])}. "
            f"Posizione: <b>{pos}</b>. Si tornerà al 100% Asset 1 quando lo Z-score scenderà sotto 0,95, "
            f"oppure al 50% se prima l'S5TH scende sotto 20.")]
story.append(PageBreak())

# Pag 2: grafico
story += [P("Andamento del capitale e perdite dai massimi", "h2"),
          P(f"100 € investiti all'inizio. In rosso i periodi {'allo scoperto' if SHORT else 'in XEON'}, "
            "in giallo quelli al 50%. "
            "Il grafico in basso mostra di quanto il portafoglio era sotto il suo massimo precedente."),
          Spacer(1, 4), Image(str(img["equity"]), W, W * 6.4 / 7.4 * 0.98)]
story.append(PageBreak())

# Pag 3: tabella confronto + rolling
story += [P("Confronto con le alternative", "h2")]
if SHORT:
    rows = [(V2, "Strategia V2 allo scoperto"), (V2S2, "Scoperto anche quando al 50%"),
            (V2X, "Strategia V2 con XEON"), (BH, "Asset 1 sempre investito"), (XE, "Solo XEON")]
else:
    rows = [(V2, "Strategia V2"), (V2V, "Strategia V2 con l'ETF VUG"),
            (ORIG, "Versione originale (soglia 1)"),
            (BH, "Asset 1 sempre investito"), (BHV, "Asset 1 sempre, con l'ETF VUG"), (XE, "Solo XEON")]
cmp_ = [["", "CAGR", "Max DD", "Volatilità", "Sharpe", "100 € →", "Uscite"]]
for k, lab in rows:
    r = summ.loc[k]
    cmp_.append([lab, pct0(r["CAGR"]), pct0(r["Max drawdown"]), pct0(r["Volatilità annua"]),
                 num(r["Sharpe (vs XEON)"]), num(r["Valore finale (base 100)"], 0),
                 str(int(r["N. uscite"]))])
t = tbl(cmp_, [W * .36] + [W * .64 / 6] * 6)
t.setStyle(TableStyle([("FONT", (0, 1), (-1, 1), "DVB", 8.5)]))
story += [t, Spacer(1, 4),
          P(("\"Scoperto anche quando al 50%\": quando l'S5TH scende sotto 20 la metà non investita resta "
             "allo scoperto invece di andare in XEON. " if SHORT else
             "\"Con l'ETF VUG\" usa l'intero ETF al posto dei 7 titoli. ")
            + "In tutte le righe i 7 titoli di VUG sono, anno per anno, quelli che erano davvero i più grandi "
            "in quel momento (elenco a pag. " + str(PG7) + "). Sharpe calcolato sul rendimento in eccesso rispetto a XEON.",
            "small"),
          Spacer(1, 10),
          P("Rendimento annuo su 3 anni (rolling)", "h2"),
          P("Per ogni giorno, il rendimento annuo ottenuto nei 3 anni precedenti."),
          Spacer(1, 4), Image(str(img["rolling"]), W, W * 2.6 / 7.4 * 1.02)]
story.append(PageBreak())

# Pag 4: rendimenti annuali
story += [P("Rendimenti anno per anno", "h2"), Image(str(img["annual"]), W, W * 3.0 / 7.4 * 1.08),
          Spacer(1, 6)]
ann_all = R["annual"][[V2, V2V, BH]]
dd_y = {k: daily[k].dropna().groupby(daily[k].dropna().index.year).apply(
    lambda s: (s / s.cummax() - 1).min()) for k in (V2, BH)}
expo = states[V2].dropna().map({"IN": 1, "IN50%": .5, "OUT": -1 if SHORT else 0}).groupby(
    states[V2].dropna().index.year).mean()
yt = [["Anno", "V2 scoperto" if SHORT else "V2", "V2 XEON" if SHORT else "V2 VUG", "Asset 1",
       "V2 − Asset 1", "DD V2", "DD Asset 1", "Esposizione" if SHORT else "% investito"]]
for y, r in ann_all.iterrows():
    yt.append([str(y) + ("*" if y in (ann_all.index[0], ann_all.index[-1]) else ""),
               pct(r[V2]), pct(r[V2V]), pct(r[BH]), pct(r[V2] - r[BH]),
               pct0(dd_y[V2][y]), pct0(dd_y[BH][y]), pct(expo[y], 0) if SHORT else pct0(expo[y], 0)])
t = tbl(yt, [W * .09] + [W * .13] * 7, font=7.8)
sty = []
for i, (y, r) in enumerate(ann_all.iterrows(), 1):
    d = r[V2] - r[BH]
    sty.append(("TEXTCOLOR", (4, i), (4, i), colors.HexColor("#1a7f37" if d > 0 else "#c62828")))
t.setStyle(TableStyle(sty))
story += [t, P("* 2006 parziale (dal 05/06), 2026 fino al 27/11. " + (
    "\"Esposizione\" = esposizione media dell'anno all'Asset 1 (+100% investito, +50% a metà, "
    "−100% allo scoperto)." if SHORT else
    "\"% investito\" = quota media dell'anno in Asset 1 (50% conta metà)."), "small")]
story.append(PageBreak())

# Pag 5: mappa mensile
story += [P("Rendimenti mensili della strategia " + NOME, "h2"),
          P("Verde = mese positivo, rosso = negativo; più intenso il colore, più grande il movimento.")]
m = nav.resample("ME").last()
m = pd.concat([pd.Series([nav.iloc[0]], index=[nav.index[0]]), m]).pct_change().dropna()
m.index = pd.DatetimeIndex(m.index)
mesi = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]
grid = [["Anno"] + mesi + ["Anno"]]
cell_st = []
for yi, y in enumerate(sorted(set(m.index.year)), 1):
    row = [str(y)]
    for mi in range(1, 13):
        v = m[(m.index.year == y) & (m.index.month == mi)]
        if len(v):
            x = v.iloc[0]
            row.append(f"{x * 100:.1f}".replace(".", ",").replace("-0,0", "0,0"))
            a = min(abs(x) / .10, 1)
            base = (0x1a, 0x9e, 0x50) if x > 0 else (0xd9, 0x3a, 0x3a)
            col = tuple(int(255 - (255 - b) * (.15 + .7 * a)) for b in base)
            cell_st.append(("BACKGROUND", (mi, yi), (mi, yi), colors.Color(*[c / 255 for c in col])))
        else:
            row.append("")
    row.append(pct(ann_all.loc[y, V2]))
    grid.append(row)
t = tbl(grid, [W * .07] + [W * .067] * 12 + [W * .126], font=7, zebra=False)
t.setStyle(TableStyle(cell_st + [("FONT", (13, 1), (13, -1), "DVB", 7)]))
story += [Spacer(1, 4), t]
story.append(PageBreak())

# Pag 6: operazioni
tr = pd.DataFrame(R["all_trades"][V2], columns=["d", "da", "a", "v"]).dropna(subset=["da"])
lab = {"IN": "100% Asset 1", "OUT": "Scoperto" if SHORT else "100% XEON", "IN50%": "50% / 50%"}
sig_by_exec = sig.set_index("esecuzione")
rows_t = []
for i, r in enumerate(tr.itertuples(), 1):
    z = sig_by_exec["z"].get(pd.Timestamp(r.d) - pd.Timedelta(days=0))
    z = sig.loc[sig["esecuzione"] <= r.d, "z"].iloc[-1]
    rows_t.append([str(i), it_date(r.d), lab[r.da], lab[r.a], num(z), num(r.v, 0)])
story += [P(f"Elenco delle operazioni ({len(rows_t)} cambi di posizione)", "h2"),
          P("Data = lunedì di esecuzione. Z-score = valore della settimana precedente che ha dato il segnale. "
            "Valore = portafoglio partito da 100 €.", "small"), Spacer(1, 4)]
hdr = ["#", "Data", "Da", "A", "Z", "Valore"]
half = (len(rows_t) + 1) // 2
L, Rr = rows_t[:half], rows_t[half:]
cw = [W * .035, W * .085, W * .115, W * .115, W * .045, W * .055]
tl, trt = tbl([hdr] + L, cw, align_right_from=4, font=6.8), tbl([hdr] + Rr, cw, align_right_from=4, font=6.8)
outer = Table([[tl, trt]], colWidths=[W / 2, W / 2])
outer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
story += [outer]
story.append(PageBreak())

# Pag extra (solo scoperto): risultato di ogni periodo fuori
if SHORT:
    o = states[V2].dropna() == "OUT"
    grp = (o != o.shift()).cumsum()
    ep = []
    for _, idx in o[o].groupby(grp[o]).groups.items():
        i0 = daily.index.get_loc(idx[0]) - 1
        i1 = daily.index.get_loc(idx[-1])
        rs = daily[V2].iloc[i1] / daily[V2].iloc[i0] - 1
        rx = daily[V2X].iloc[i1] / daily[V2X].iloc[i0] - 1
        rb = daily[BH].iloc[i1] / daily[BH].iloc[i0] - 1
        ep.append((idx[0], idx[-1], (idx[-1] - idx[0]).days // 7 + 1, rb, rx, rs))
    et = [["#", "Dal", "Al", "Settimane", "Asset 1", "Con XEON", "Allo scoperto"]]
    est = []
    for i, e in enumerate(ep, 1):
        et.append([str(i), it_date(e[0]), it_date(e[1]), str(e[2]), pct(e[3]), pct(e[4]), pct(e[5])])
        est.append(("TEXTCOLOR", (6, i), (6, i), colors.HexColor("#1a7f37" if e[5] > 0 else "#c62828")))
    win = sum(e[5] > 0 for e in ep)
    story += [P("Come è andato ogni periodo allo scoperto", "h2"),
              P(f"Ogni riga è un periodo in cui la strategia era fuori dall'Asset 1. Lo scoperto ha guadagnato in "
                f"<b>{win} periodi su {len(ep)}</b>. Il guadagno viene soprattutto dai grandi ribassi "
                "(2008, fine 2018, 2020, 2022, 2025); nei falsi allarmi lo scoperto perde un po'."),
              Spacer(1, 4)]
    t = tbl(et, [W * .06, W * .15, W * .15, W * .12, W * .16, W * .16, W * .2])
    t.setStyle(TableStyle(est))
    story += [t, Spacer(1, 4),
              P("Il periodo comprende la variazione del giorno di uscita (dalla chiusura precedente all'apertura). "
                "\"Asset 1\" = cosa sarebbe successo restando investiti.", "small")]
    story.append(PageBreak())

# Pag 7: composizione storica top 7
story += [P("I primi 7 titoli di VUG anno per anno", "h2"),
          P("Composizione al 31 dicembre dell'anno precedente, usata per tutto l'anno indicato. "
            "Fonte: report annuali di Vanguard Index Funds (Growth Index Fund) depositati alla SEC."),
          Spacer(1, 4)]
tt = [["Anno"] + [str(i) for i in range(1, 8)]]
for r in TOP7.itertuples():
    tt.append([str(r.anno_utilizzo)] + [getattr(r, f"ticker_{i}") for i in range(1, 8)])
t = tbl(tt, [W * .1] + [W * .9 / 7] * 7, align_right_from=9)
t.setStyle(TableStyle([("ALIGN", (1, 0), (-1, -1), "CENTER")]))
story += [t, Spacer(1, 4),
          P("GE General Electric, PG Procter & Gamble, JNJ Johnson & Johnson, INTC Intel, WMT Walmart, "
            "CSCO Cisco, PEP PepsiCo, HPQ Hewlett-Packard, PM Philip Morris, ORCL Oracle, SLB Schlumberger, "
            "KO Coca-Cola, CMCSA Comcast, DIS Disney, HD Home Depot, V Visa, MA Mastercard, AVGO Broadcom, "
            "META Facebook/Meta, GOOGL Google/Alphabet.", "small")]
story.append(PageBreak())

# Pag 8: metodo
story += [P("Come è stato fatto il backtest", "h2")]
notes = [
    "<b>Periodo.</b> Dal primo Z-score disponibile nel file (01/06/2006, prima operazione il 05/06/2006) "
    f"all'ultimo dato ({it_date(end)}).",
    "<b>Segnali.</b> Z-score CDX dalla colonna P e flag S5TH &lt; 20 dalla colonna J del foglio Dati. "
    "Con soglia 1 gli stati calcolati coincidono al 100% con la colonna I del file.",
    "<b>Esecuzione.</b> Apertura del lunedì successivo alla data del segnale. Se un mercato è chiuso si usa "
    "l'ultimo prezzo disponibile.",
    "<b>Ribilanciamento.</b> I pesi dell'Asset 1 vengono riportati a quelli di partenza a ogni rientro e "
    "il primo lunedì di ogni anno in cui si è investiti.",
    "<b>Valuta.</b> Tutto in euro: i titoli in dollari sono convertiti al cambio EUR/USD del giorno. "
    "Dividendi reinvestiti.",
    "<b>Costi.</b> Nessuna commissione, nessuno spread, nessuna tassa. Con 56 cambi di posizione in "
    "20 anni l'impatto è contenuto ma reale.",
] + ([
    "<b>Scoperto.</b> Quando si esce si vende allo scoperto ogni componente dell'Asset 1 con i pesi di "
    "partenza, per un totale pari al 100% del capitale. Il capitale resta in XEON come garanzia; l'incasso "
    "della vendita allo scoperto non rende interessi. I dividendi dei titoli venduti allo scoperto sono a "
    "carico del portafoglio. Durante lo scoperto i pesi non vengono ribilanciati.",
] if SHORT else []) + [
    "<b>Primi 7 titoli di VUG.</b> Per ogni anno si usano i 7 titoli più grandi del fondo Vanguard "
    "Growth Index (VUG) al 31 dicembre precedente, presi dai report annuali ufficiali depositati alla SEC. "
    "Pesi uguali (1,43% ciascuno), aggiornati al ribilanciamento di inizio anno o al primo rientro.",
    "<b>Sostituti per gli storici mancanti.</b> EXUS → EFA prima del 03/2024; XEON → EONIA BCE "
    "meno 0,10% annuo prima del 01/2008; Bitcoin → QQQ prima del 17/09/2014.",
    "<b>Fonti.</b> Prezzi Yahoo Finance, EONIA dalla Banca Centrale Europea, composizioni di VUG dai "
    "report N-CSR di Vanguard Index Funds (SEC EDGAR).",
]
for n in notes:
    story += [P(n), Spacer(1, 5)]
story += [Spacer(1, 6), P("Limiti da tenere presenti", "h2")]
lim = [
    "I 7 titoli di VUG pesano in modo uguale (1,43% ciascuno), non in proporzione alla loro dimensione."
    + ("" if SHORT else f" Usando l'intero ETF VUG il CAGR sarebbe {pct0(summ.loc[V2V, 'CAGR'])} "
                        f"invece di {pct0(s2['CAGR'])}."),
    f"Il 3% in Bitcoin pesa molto in alcuni anni (2017: {pct(R['annual'].loc[2017, V2])} di portafoglio).",
    "Le soglie 0,95 / 1,05 sono state scelte guardando i risultati passati tra alcune alternative "
    "(1; 1,05/0,95; 1,1/0,9; 0,9/1,1). Le differenze tra le versioni sono piccole, ma il risultato "
    "migliore nel passato non garantisce di esserlo anche in futuro.",
    "Il flag S5TH storico è quello inserito nel file.",
] + ([
    "Il backtest non considera il costo del prestito dei titoli venduti allo scoperto, che per il Bitcoin "
    "può essere alto.",
    "Con lo scoperto la perdita non ha un limite: se la borsa sale molto mentre si è fuori, si perde. "
    f"Lo scoperto ha perso in {len(ep) - win} periodi su {len(ep)}; il peggiore è stato "
    f"{pct(min(e[5] for e in ep))}.",
    "In pratica, da un conto italiano lo scoperto si fa di solito con futures (per esempio sul Nasdaq 100), "
    "CFD o ETF short, ciascuno con costi e rischi propri. Non per tutte le componenti (per esempio i 7 "
    "titoli di VUG o il Bitcoin) è facile trovare uno strumento adatto.",
] if SHORT else [])
for n in lim:
    story += [P("• " + n), Spacer(1, 4)]

doc.build(story, onFirstPage=footer, onLaterPages=footer)
for p in img.values():
    p.unlink()
print("ok", OUT / PDF)
