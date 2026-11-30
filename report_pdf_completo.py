"""
Report PDF unico con tre versioni della strategia, ognuna con XEON e con vendita allo scoperto:
  V1  esce con Z > 1,     rientra con Z <= 1      (soglia unica)
  V2  esce con Z >= 0,95, rientra con Z <= 1,05   (soglie sovrapposte)
  V3  esce con Z > 1,05,  rientra con Z < 0,95    (zona neutra)
Legge output/results.pkl prodotto da backtest_cdx_s5th.py.
Uso: python report_pdf_completo.py [OUT_DIR]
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
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "output")
R = pd.read_pickle(OUT / "results.pkl")
TOP7 = pd.read_csv(Path(__file__).with_name("vug_top7_storici.csv"))

# ------------------------------------------------------------ versioni
# chiavi dei risultati in results.pkl
VER = {
    "V1": {"x": "Z+S5TH (Top7 storici)", "s": "Soglia 1 SHORT (Top7 storici)", "st": "stato",
           "esce": "Z > 1", "entra": "Z ≤ 1", "tipo": "soglia unica"},
    "V2": {"x": "Sovrapposta >=0,95/<=1,05", "s": "Sovrapposta >=0,95/<=1,05 SHORT", "st": "stato_ov",
           "esce": "Z ≥ 0,95", "entra": "Z ≤ 1,05", "tipo": "soglie sovrapposte"},
    "V3": {"x": "V2 (Top7 storici)", "s": "V2 SHORT (fuori = -100%)", "st": "stato_v2",
           "esce": "Z > 1,05", "entra": "Z < 0,95", "tipo": "zona neutra"},
}
BH, XE = "B&H Asset 1 (Top7 storici)", "Solo XEON"
V3S2 = "V2 SHORT anche a metà"
VC = {"V1": "#00b894", "V2": "#257de0", "V3": "#6a4ce2"}  # colore per versione, ordine fisso
C_BH, C_XE = "#f47230", "#8c8c8c"
MARK = {"x": "■", "s": "▲"}
LAB = {"x": "con XEON", "s": "con scoperto"}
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
                         spaceBefore=4, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="DVB", fontSize=10.5, leading=14, textColor=INK,
                         spaceBefore=4, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="DV", fontSize=9, leading=13, textColor=INK),
    "cell": ParagraphStyle("c", fontName="DV", fontSize=8, leading=10, textColor=INK),
    "small": ParagraphStyle("s", fontName="DV", fontSize=7.5, leading=10, textColor=INK2),
}
P = lambda t, s="p": Paragraph(t, ST[s])
pct = lambda x, d=1: f"{x * 100:+.{d}f}%".replace(".", ",").replace("-0,0%", "0,0%").replace("+0,0%", "0,0%")
pct0 = lambda x, d=1: f"{x * 100:.{d}f}%".replace(".", ",")
num = lambda x, d=2: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
it_date = lambda d: pd.Timestamp(d).strftime("%d/%m/%Y")
HEAD = colors.HexColor("#4A6FA5")
ZEBRA = colors.HexColor("#f5f7fa")
GOOD, BAD = colors.HexColor("#1a7f37"), colors.HexColor("#c62828")


def tbl(data, widths, right_from=1, zebra=True, font=8.5, center=False):
    # intestazioni come paragrafi: vanno a capo invece di sovrapporsi
    hs = ParagraphStyle("th", fontName="DVB", fontSize=font, leading=font * 1.2, textColor=colors.white,
                        alignment=TA_CENTER)
    data = [[Paragraph(c, hs) if isinstance(c, str) and c else c for c in data[0]]] + data[1:]
    t = Table(data, colWidths=widths, repeatRows=1)
    sty = [("FONT", (0, 1), (-1, -1), "DV", font),
           ("BACKGROUND", (0, 0), (-1, 0), HEAD),
           ("ALIGN", (right_from, 1), (-1, -1), "CENTER" if center else "RIGHT"),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
           ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#d9d9d9"))]
    if zebra:
        sty += [("BACKGROUND", (0, i), (-1, i), ZEBRA) for i in range(2, len(data), 2)]
    t.setStyle(TableStyle(sty))
    return t


def name(v, kind):
    return f"{v} {LAB[kind]}"


def sw(v, kind, head=False, short=False):
    """simbolo colorato (■ XEON, ▲ scoperto) + nome della versione"""
    txt = (v + (" XEON" if kind == "x" else " scop.")) if short else name(v, kind)
    if head:
        return P(f'<font color="white">{MARK[kind]}</font> <font color="white"><b>{txt}</b></font>', "cell")
    return P(f'<font color="{VC[v]}">{MARK[kind]}</font> {txt}', "cell")


def sw_other(label, col, head=False):
    if head:
        return P(f'<font color="white"><b>{label}</b></font>', "cell")
    return P(f'<font color="{col}">■</font> {label}', "cell")


# ------------------------------------------------------------ dati
summ = R["summary"].set_index("Strategia")
daily, states, sig, ann = R["daily"], R["states"], R["signals"], R["annual"]
start, end = daily[BH].dropna().index[[0, -1]]
img = {}


def save(fig, nm):
    p = OUT / f"_pdfc_{nm}.png"
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    img[nm] = p


def ddown(k):
    s = daily[k].dropna()
    return s / s.cummax() - 1


def endlabels(ax, keys):
    last = None
    for v, k in sorted((daily[k].dropna().iloc[-1], k) for k in keys):
        y = v if last is None else max(v, last * 1.15)
        ax.annotate(num(v, 0), (daily[k].dropna().index[-1], y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=7, color=INK)
        last = y


# ------------------------------------------------------------ grafici
# 1. capitale: due pannelli, XEON e scoperto, stessa scala
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.6), sharey=True)
for ax, kind in zip(axs, ("x", "s")):
    b = daily[BH].dropna()
    ax.plot(b.index, b, color=C_BH, lw=1.0, label="Asset 1 sempre")
    for v in VER:
        s = daily[VER[v][kind]].dropna()
        ax.plot(s.index, s, color=VC[v], lw=1.3, label=v)
    endlabels(ax, [BH] + [VER[v][kind] for v in VER])
    ax.set_yscale("log")
    ax.set_title({"x": "Con XEON", "s": "Con scoperto"}[kind], loc="left", fontsize=9.5, color=INK)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: num(v, 0)))
    ax.yaxis.set_minor_formatter(mt.NullFormatter())
    ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(5))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
axs[0].set_ylabel("Valore di 100 € (scala log)")
h, l = axs[0].get_legend_handles_labels()
axs[0].legend(h[::-1], l[::-1], loc="upper left", fontsize=7.5)
fig.tight_layout(w_pad=2.5)
save(fig, "equity")

# 2. perdite dai massimi: un pannello per versione, XEON pieno e scoperto sottile
fig, axs = plt.subplots(3, 1, figsize=(7.4, 4.8), sharex=True, sharey=True)
ref = ddown(BH)
for ax, v in zip(axs, VER):
    ax.fill_between(ref.index, ref, 0, color=C_BH, alpha=.16, lw=0, label="Asset 1 sempre")
    dx, ds = ddown(VER[v]["x"]), ddown(VER[v]["s"])
    ax.plot(dx.index, dx, color=VC[v], lw=1.3, label=f"{v} con XEON")
    ax.plot(ds.index, ds, color=VC[v], lw=.8, alpha=.55, ls=(0, (3, 1.5)), label=f"{v} con scoperto")
    ax.set_title(f"{v} ({VER[v]['tipo']})  ·  massimo con XEON {pct0(dx.min())}, con scoperto {pct0(ds.min())}",
                 loc="left", fontsize=8.3, color=INK)
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
    ax.set_yticks([0, -.25, -.5])
    ax.legend(loc="lower left", fontsize=6.8, ncol=3)
fig.tight_layout(h_pad=.5)
save(fig, "dd")

# 3. rendimento sui 3 anni: V3 con XEON e con scoperto contro Asset 1
fig, ax = plt.subplots(figsize=(7.4, 2.5))
for k, c, lw, ls, lab in ((BH, C_BH, 1.1, "-", "Asset 1 sempre"),
                          (VER["V3"]["x"], VC["V3"], 1.5, "-", "V3 con XEON"),
                          (VER["V3"]["s"], VC["V3"], 1.0, (0, (3, 1.5)), "V3 con scoperto")):
    s = daily[k].dropna()
    roll = (s / s.shift(756)) ** (1 / 3) - 1
    ax.plot(roll.index, roll, color=c, lw=lw, ls=ls, label=lab)
ax.axhline(0, color=INK2, lw=.6)
ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.set_ylabel("CAGR su 3 anni")
ax.set_ylim(top=ax.get_ylim()[1] * 1.25)
ax.legend(loc="upper left", fontsize=8, ncol=3)
save(fig, "rolling")

# ------------------------------------------------------------ documento
doc = SimpleDocTemplate(str(OUT / "Report_Backtest_Completo.pdf"), pagesize=A4,
                        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=15 * mm,
                        title="Backtest CDX Z-score + S5TH — V1, V2, V3 con XEON e con scoperto")
W = A4[0] - 32 * mm


def footer(c, d):
    c.saveState()
    c.setFont("DV", 7)
    c.setFillColor(colors.HexColor(INK2))
    c.drawString(16 * mm, 9 * mm, f"Backtest CDX Z-score + S5TH · V1, V2, V3 con XEON e con scoperto · dati al "
                 f"{it_date(end)} · simulazione storica, non è una consulenza")
    c.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Pag. {d.page}")
    c.restoreState()


story = [P("Backtest strategia CDX Z-score + S5TH", "h1"),
         P(f"Tre versioni, ognuna con XEON e con scoperto · dal {it_date(start)} al {it_date(end)} · "
           "valori in euro", "sub"), Spacer(1, 8)]

# risultati
kpi = [["", "Esce se", "Rientra se", "Rendimento annuo", "Perdita massima", "100 € diventano", "Sharpe"]]
for v in VER:
    for kind in ("x", "s"):
        r = summ.loc[VER[v][kind]]
        kpi.append([sw(v, kind), VER[v]["esce"] if kind == "x" else "", VER[v]["entra"] if kind == "x" else "",
                    pct0(r["CAGR"]), pct0(r["Max drawdown"]), num(r["Valore finale (base 100)"], 0) + " €",
                    num(r["Sharpe (vs XEON)"])])
r = summ.loc[BH]
kpi.append([sw_other("Asset 1 sempre investito", C_BH), "", "", pct0(r["CAGR"]), pct0(r["Max drawdown"]),
            num(r["Valore finale (base 100)"], 0) + " €", num(r["Sharpe (vs XEON)"])])
t = tbl(kpi, [W * x for x in (.25, .1, .11, .14, .14, .14, .12)], font=8.5)
t.setStyle(TableStyle([("ALIGN", (1, 1), (2, -1), "CENTER"),
                       ("LINEBELOW", (0, 2), (-1, 2), .8, HEAD), ("LINEBELOW", (0, 4), (-1, 4), .8, HEAD),
                       ("LINEBELOW", (0, 6), (-1, 6), .8, HEAD)]
                      + [("FONT", (3, i), (3, i), "DVB", 8.5) for i in range(1, 7)]))
story += [t, Spacer(1, 3),
          P("■ = quando si è FUORI si va in XEON. ▲ = quando si è FUORI si vende allo scoperto l'Asset 1. "
            "Sharpe = rendimento in eccesso rispetto a XEON diviso la volatilità: più è alto, meglio è.", "small"),
          Spacer(1, 8)]

story += [P("Le regole", "h2"),
          P("Ogni settimana si guarda lo <b>Z-score del CDX</b> (foglio Dati, colonna P) e l'<b>S5TH</b>, la "
            "percentuale di titoli dell'S&amp;P 500 sopra la media a 200 giorni (colonna J). L'operazione si "
            "esegue all'apertura del <b>lunedì della settimana successiva</b>. Le posizioni possibili sono tre:"),
          Spacer(1, 4)]
pos = [["Posizione", "Quando", "Con XEON", "Con scoperto"],
       ["DENTRO", "Z-score sotto la soglia di rientro", "100% Asset 1", "100% Asset 1"],
       ["FUORI", "Z-score sopra la soglia di uscita", "100% XEON",
        P("−100% Asset 1 allo scoperto, capitale in XEON a garanzia", "cell")],
       ["METÀ", P("da FUORI, se l'S5TH scende sotto 20", "cell"), P("50% Asset 1 + 50% XEON", "cell"),
        P("50% Asset 1 + 50% XEON (lo scoperto si chiude)", "cell")]]
story += [tbl(pos, [W * .12, W * .3, W * .22, W * .36], right_from=9), Spacer(1, 4),
          P("Da METÀ si torna DENTRO quando lo Z-score scende sotto la soglia di rientro.", "small"),
          Spacer(1, 8)]

story += [P("Le tre versioni: cosa cambia", "h2")]
ver = [["Versione", "Esce se Z-score…", "Rientra se Z-score…", "Tra le due soglie"],
       ["V1 · soglia unica", "> 1", "≤ 1", "non c'è fascia intermedia"],
       ["V2 · soglie sovrapposte", "≥ 0,95", "≤ 1,05",
        P("valgono tutte e due le regole: se sei dentro esci, se sei fuori rientri", "cell")],
       ["V3 · zona neutra", "> 1,05", "< 0,95", P("non fai nulla, resti dove sei", "cell")]]
t = tbl(ver, [W * .25, W * .16, W * .18, W * .41], right_from=1, center=True)
t.setStyle(TableStyle([("TEXTCOLOR", (0, i), (0, i), colors.HexColor(VC[v])) for i, v in enumerate(VER, 1)]
                      + [("FONT", (0, 1), (0, -1), "DVB", 8.5)]))
story += [t, Spacer(1, 4),
          P("Esempio con lo Z-score a 1,00 per due settimane di fila, partendo DENTRO. V1: resta dentro. "
            "V2: la prima settimana esce (1,00 ≥ 0,95), la seconda rientra (1,00 ≤ 1,05). "
            "V3: resta dentro, perché 1,00 non supera 1,05.", "small"),
          Spacer(1, 8)]

story += [P("Asset 1", "h2")]
a1 = [["Componente", "Peso", "Strumento usato nel backtest"],
      ["Berkshire Hathaway", "10%", "BRK-B"],
      ["Mondo esclusi USA", "33%", "EXUS dal 03/2024, prima EFA (MSCI EAFE)"],
      ["Mercati emergenti", "4%", "EEM"],
      ["Nasdaq 100", "40%", "QQQ"],
      ["Primi 7 titoli di VUG", "10%", "i 7 più grandi di VUG a fine anno precedente (vedi elenco)"],
      ["Bitcoin", "3%", "BTC dal 17/09/2014, prima QQQ"],
      ["XEON (monetario)", "—", "XEON dal 01/2008, prima EONIA − 0,10% annuo"]]
story += [tbl(a1, [W * .28, W * .1, W * .62], right_from=9)]
last = sig.iloc[-1]
story += [Spacer(1, 8), P("Situazione attuale", "h2"),
          P(f"Ultimo dato {it_date(last['data'])}: Z-score <b>{num(last['z'])}</b>. Tutte le versioni sono "
            "<b>FUORI</b>: in XEON oppure allo scoperto.")]
story.append(PageBreak())

# pag 2: grafici
story += [P("Andamento del capitale", "h2"),
          P("100 € investiti il 05/06/2006. A sinistra le versioni con XEON, a destra le stesse con lo scoperto. "
            "V1 e V2 sono quasi sovrapposte."),
          Spacer(1, 3), Image(str(img["equity"]), W, W * 3.6 / 7.6 * 1.03), Spacer(1, 6),
          P("Perdite dai massimi", "h2"),
          P("Di quanto il portafoglio era sotto il suo massimo precedente. Linea piena = con XEON, tratteggiata = "
            "con scoperto; in arancione chiaro l'Asset 1 sempre investito."),
          Spacer(1, 3), Image(str(img["dd"]), W, W * 4.8 / 7.4 * 1.03)]
story.append(PageBreak())

# pag 3: confronto completo
story += [P("Tutti i numeri a confronto", "h2")]
cmp_ = [["", "CAGR", "Max DD", "Data max DD", "Volatilità", "Sharpe", "Calmar", "Uscite", "Cambi"]]
rows = [(sw(v, kind), VER[v][kind]) for v in VER for kind in ("x", "s")] + [
    (P("V3 con scoperto anche a METÀ", "cell"), V3S2),
    (sw_other("Asset 1 sempre investito", C_BH), BH), (sw_other("Solo XEON", C_XE), XE)]
for lab, k in rows:
    r = summ.loc[k]
    cmp_.append([lab, pct0(r["CAGR"]), pct0(r["Max drawdown"]),
                 it_date(r["Data max DD"]) if r["Max drawdown"] < -.05 else "—",
                 pct0(r["Volatilità annua"]), num(r["Sharpe (vs XEON)"]), num(r["Calmar"]),
                 str(int(r["N. uscite"])), str(int(r["N. cambi di posizione"]))])
t = tbl(cmp_, [W * x for x in (.27, .08, .09, .12, .1, .08, .08, .09, .09)], font=8)
t.setStyle(TableStyle([("LINEBELOW", (0, i), (-1, i), .8, HEAD) for i in (2, 4, 6, 7)]))
story += [t, Spacer(1, 4),
          P("\"V3 con scoperto anche a METÀ\" è una variante provata per confronto: quando l'S5TH scende sotto "
            "20 la metà non investita resta allo scoperto invece di andare in XEON. Long e short sugli stessi "
            "titoli si annullano, quindi a METÀ si è di fatto fuori mercato, e rende meno. "
            "Calmar = CAGR diviso la perdita massima. Cambi = operazioni in 20 anni.", "small"),
          Spacer(1, 10), P("Rendimento annuo sui 3 anni precedenti (V3)", "h2"),
          P("Per ogni giorno, il rendimento annuo ottenuto nei 3 anni precedenti."),
          Spacer(1, 3), Image(str(img["rolling"]), W, W * 2.5 / 7.4 * 1.03)]
story.append(PageBreak())

# pag 4: anni
cols = [(v, kind) for v in VER for kind in ("x", "s")]
yt = [["Anno"] + [sw(v, kind, head=True, short=True) for v, kind in cols] + [sw_other("Asset 1", C_BH, True)]]
yst = []
for i, y in enumerate(ann.index, 1):
    vals = [ann.loc[y, VER[v][kind]] for v, kind in cols] + [ann.loc[y, BH]]
    yt.append([str(y) + ("*" if y in (ann.index[0], ann.index[-1]) else "")] + [pct(x) for x in vals])
    for kind_i in (0, 1):  # migliore tra le tre versioni, separatamente per XEON e scoperto
        sub = vals[kind_i:6:2]
        if max(sub) - min(sub) > .005:
            j = kind_i + 2 * int(np.argmax(sub)) + 1
            yst.append(("FONT", (j, i), (j, i), "DVB", 7.8))
    yst += [("TEXTCOLOR", (j, i), (j, i), BAD) for j, x in enumerate(vals, 1) if x < 0]
t = tbl(yt, [W * .09] + [W * .13] * 7, font=7.8)
t.setStyle(TableStyle(yst + [("LINEAFTER", (j, 0), (j, -1), .8, HEAD) for j in (2, 4, 6)]))
story += [P("Rendimenti anno per anno", "h2"), t, Spacer(1, 3),
          P("In grassetto la migliore delle tre versioni nell'anno, separatamente per XEON e per scoperto; in "
            "rosso gli anni negativi. * 2006 dal 05/06, 2026 fino al 27/11.", "small")]
story.append(PageBreak())


# mesi: una pagina per versione (XEON e scoperto)
def heat(k):
    nav = daily[k].dropna()
    m = nav.resample("ME").last()
    m = pd.concat([pd.Series([nav.iloc[0]], index=[nav.index[0]]), m]).pct_change().dropna()
    mesi = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]
    grid, cst = [["Anno"] + mesi + ["Anno"]], []
    for yi, y in enumerate(sorted(set(m.index.year)), 1):
        row = [str(y)]
        for mi in range(1, 13):
            v = m[(m.index.year == y) & (m.index.month == mi)]
            if len(v):
                x_ = v.iloc[0]
                row.append(f"{x_ * 100:.1f}".replace(".", ",").replace("-0,0", "0,0"))
                a_ = min(abs(x_) / .10, 1)
                base = (0x1a, 0x9e, 0x50) if x_ > 0 else (0xd9, 0x3a, 0x3a)
                c = tuple(int(255 - (255 - b) * (.12 + .7 * a_)) for b in base)
                cst.append(("BACKGROUND", (mi, yi), (mi, yi), colors.Color(*[q / 255 for q in c])))
            else:
                row.append("")
        row.append(pct(ann.loc[y, k]))
        grid.append(row)
    t = tbl(grid, [W * .07] + [W * .067] * 12 + [W * .126], font=6.6, zebra=False)
    t.setStyle(TableStyle(cst + [("FONT", (13, 1), (13, -1), "DVB", 6.6),
                                 ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6)]))
    return t


for v in VER:
    story += [P(f"Rendimenti mensili · {v} ({VER[v]['tipo']})", "h2"),
              P("Verde = mese positivo, rosso = negativo; più intenso il colore, più grande il movimento.", "small")]
    for kind in ("x", "s"):
        story += [P(f'<font color="{VC[v]}">{MARK[kind]}</font> {name(v, kind)}', "h3"), heat(VER[v][kind]),
                  Spacer(1, 6)]
    story.append(PageBreak())


# operazioni: una pagina per versione
def ops_table(k):
    tr = pd.DataFrame(R["all_trades"][k], columns=["d", "da", "a", "v"]).dropna(subset=["da"])
    lab = {"IN": "DENTRO", "OUT": "FUORI", "IN50%": "METÀ"}
    rows_t = []
    for i, r in enumerate(tr.itertuples(), 1):
        z = sig.loc[sig["esecuzione"] <= r.d, "z"].iloc[-1]
        rows_t.append([str(i), it_date(r.d), lab[r.da] + " → " + lab[r.a], num(z)])
    hdr = ["#", "Lunedì", "Cambio", "Z-score"]
    half = (len(rows_t) + 1) // 2
    cw = [W * .05, W * .12, W * .2, W * .09]
    tl = tbl([hdr] + rows_t[:half], cw, right_from=3, font=7)
    trr = tbl([hdr] + rows_t[half:], cw, right_from=3, font=7)
    outer = Table([[tl, trr]], colWidths=[W / 2, W / 2])
    outer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return len(rows_t), outer


for v in VER:
    n, o = ops_table(VER[v]["x"])
    story += [P(f"Operazioni · {v} ({VER[v]['tipo']}) · {n} cambi di posizione", "h2"),
              P(f"Esce con {VER[v]['esce']}, rientra con {VER[v]['entra']}. Le operazioni sono le stesse con XEON e "
                "con scoperto: cambia solo cosa si fa quando si è FUORI. Z-score = valore della settimana "
                "precedente che ha dato il segnale.", "small"), Spacer(1, 4), o]
    story.append(PageBreak())


# periodi FUORI: XEON o scoperto?
def episodes(v):
    o = states[VER[v]["x"]].dropna() == "OUT"
    grp = (o != o.shift()).cumsum()
    ep = []
    for _, idx in o[o].groupby(grp[o]).groups.items():
        i0, i1 = daily.index.get_loc(idx[0]) - 1, daily.index.get_loc(idx[-1])
        f = lambda k: daily[k].iloc[i1] / daily[k].iloc[i0] - 1
        ep.append((idx[0], idx[-1], (idx[-1] - idx[0]).days // 7 + 1, f(BH), f(VER[v]["x"]), f(VER[v]["s"])))
    return ep


EP = {v: episodes(v) for v in VER}
for v in VER:
    ep = EP[v]
    win = sum(e[5] > 0 for e in ep)
    et = [["#", "Dal", "Al", "Sett.", "Asset 1", "Con XEON", "Con scoperto"]]
    est = []
    for i, e in enumerate(ep, 1):
        et.append([str(i), it_date(e[0]), it_date(e[1]), str(e[2]), pct(e[3]), pct(e[4]), pct(e[5])])
        est.append(("TEXTCOLOR", (6, i), (6, i), GOOD if e[5] > 0 else BAD))
    t = tbl(et, [W * .06, W * .15, W * .15, W * .1, W * .17, W * .17, W * .2], font=7.6)
    t.setStyle(TableStyle(est + [("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [P(f"Periodi FUORI · {v} ({VER[v]['tipo']}): XEON o scoperto?", "h2"),
              P(f"Ogni riga è un periodo in cui la {v} era FUORI. Lo scoperto ha guadagnato in <b>{win} periodi "
                f"su {len(ep)}</b>; il peggiore {pct(min(e[5] for e in ep))}, il migliore "
                f"{pct(max(e[5] for e in ep))}. \"Asset 1\" = cosa sarebbe successo restando investiti. Il "
                "periodo comprende la variazione del giorno di uscita.", "small"),
              Spacer(1, 4), t]
    story.append(PageBreak())

# top 7
tt = [["Anno"] + [str(i) for i in range(1, 8)]]
for r in TOP7.itertuples():
    tt.append([str(r.anno_utilizzo)] + [getattr(r, f"ticker_{i}") for i in range(1, 8)])
story += [P("I primi 7 titoli di VUG anno per anno", "h2"),
          P("Composizione al 31 dicembre dell'anno precedente, usata per tutto l'anno indicato, a pesi uguali "
            "(1,43% ciascuno). Fonte: report annuali di Vanguard Index Funds (Growth Index Fund) depositati "
            "alla SEC."), Spacer(1, 4),
          tbl(tt, [W * .1] + [W * .9 / 7] * 7, right_from=1, center=True), Spacer(1, 4),
          P("GE General Electric, PG Procter &amp; Gamble, JNJ Johnson &amp; Johnson, INTC Intel, WMT Walmart, "
            "CSCO Cisco, PEP PepsiCo, HPQ Hewlett-Packard, PM Philip Morris, ORCL Oracle, SLB Schlumberger, "
            "KO Coca-Cola, CMCSA Comcast, DIS Disney, HD Home Depot, V Visa, MA Mastercard, AVGO Broadcom, "
            "META Facebook/Meta, GOOGL Google/Alphabet.", "small")]
story.append(PageBreak())

# metodo e limiti
story += [P("Come è stato fatto il backtest", "h2")]
notes = [
    "<b>Periodo.</b> Dal primo Z-score disponibile nel file (01/06/2006, prima operazione il 05/06/2006) "
    f"all'ultimo dato ({it_date(end)}).",
    "<b>Segnali.</b> Z-score CDX dalla colonna P e flag S5TH &lt; 20 dalla colonna J del foglio Dati. "
    "Gli stati della V1 coincidono al 100% con la colonna I del file.",
    "<b>Esecuzione.</b> Apertura del lunedì successivo alla data del segnale. Se un mercato è chiuso si usa "
    "l'ultimo prezzo disponibile.",
    "<b>Ribilanciamento.</b> I pesi dell'Asset 1 tornano a quelli di partenza a ogni rientro e il primo lunedì "
    "di ogni anno in cui si è investiti. In quel momento si aggiorna anche la lista dei 7 titoli di VUG.",
    "<b>Scoperto.</b> Si vende allo scoperto ogni componente dell'Asset 1 con i pesi di partenza, per un totale "
    "pari al 100% del capitale. Il capitale resta in XEON come garanzia; l'incasso della vendita non rende "
    "interessi. I dividendi dei titoli venduti allo scoperto sono a carico del portafoglio. Durante lo "
    "scoperto i pesi non vengono ribilanciati. A METÀ lo scoperto viene chiuso.",
    "<b>Valuta.</b> Tutto in euro, al cambio EUR/USD del giorno. Dividendi reinvestiti.",
    "<b>Sostituti per gli storici mancanti.</b> EXUS → EFA prima del 03/2024; XEON → EONIA BCE meno 0,10% "
    "annuo prima del 01/2008; Bitcoin → QQQ prima del 17/09/2014.",
    "<b>Fonti.</b> Prezzi Yahoo Finance; EONIA Banca Centrale Europea; composizioni di VUG dai report N-CSR "
    "di Vanguard Index Funds (SEC EDGAR).",
]
for n_ in notes:
    story += [P(n_), Spacer(1, 4)]
ep3 = EP["V3"]
story += [Spacer(1, 4), P("Limiti da tenere presenti", "h2")]
lim = [
    "Nessuna commissione, spread o tassa. V1 e V2 fanno 65–67 cambi di posizione in 20 anni, la V3 56.",
    "Lo scoperto non include il costo del prestito dei titoli, che per il Bitcoin può essere alto. Con lo "
    "scoperto la perdita non ha un limite: nella V3 ha perso in "
    f"{sum(e[5] <= 0 for e in ep3)} periodi su {len(ep3)}, il peggiore {pct(min(e[5] for e in ep3))}.",
    "Da un conto italiano lo scoperto si fa di solito con futures (per esempio sul Nasdaq 100), CFD o ETF "
    "short, ciascuno con costi e rischi propri. Per i 7 titoli di VUG e il Bitcoin non è semplice.",
    "I 7 titoli di VUG pesano in modo uguale, non in proporzione alla loro dimensione.",
    f"Il 3% in Bitcoin pesa molto in alcuni anni (2017: {pct(ann.loc[2017, VER['V3']['x']])} per la V3 con XEON).",
    "Le soglie sono state scelte confrontando poche alternative sul passato. Le differenze sono piccole, ma "
    "ciò che ha funzionato meglio nel passato non è garantito in futuro.",
    "Il flag S5TH storico è quello inserito nel file.",
]
for n_ in lim:
    story += [P("• " + n_), Spacer(1, 3)]

doc.build(story, onFirstPage=footer, onLaterPages=footer)
for p in img.values():
    p.unlink()
print("ok", OUT / "Report_Backtest_Completo.pdf")
