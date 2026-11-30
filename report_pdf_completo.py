"""
Report PDF unico: V1 (con XEON), V2 (con XEON) e V2 con vendita allo scoperto.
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
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "output")
R = pd.read_pickle(OUT / "results.pkl")
TOP7 = pd.read_csv(Path(__file__).with_name("vug_top7_storici.csv"))

# ------------------------------------------------------------ versioni
V1, V2, V2S = "V1 (Top7 storici)", "V2 (Top7 storici)", "V2 SHORT (fuori = -100%)"
V1S, V2S2 = "V1 SHORT (fuori = -100%)", "V2 SHORT anche a metà"
BH, XE, ORIG = "B&H Asset 1 (Top7 storici)", "Solo XEON", "Z+S5TH (Top7 storici)"
STATE = {V1: "stato_v1", V2: "stato_v2", V2S: "stato_v2"}
NAME = {V1: "V1 con XEON", V2: "V2 con XEON", V2S: "V2 con scoperto",
        BH: "Asset 1 sempre investito", XE: "Solo XEON"}
MAIN = [V1, V2, V2S]

# colori: palette categoriale di riferimento (dataviz), ordine fisso
COL = {V2: "#257de0", BH: "#f47230", V1: "#00b894", V2S: "#6a4ce2", XE: "#8c8c8c"}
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
    "kpi": ParagraphStyle("k", fontName="DVB", fontSize=15, leading=18, textColor=INK, alignment=TA_CENTER),
    "kpil": ParagraphStyle("kl", fontName="DV", fontSize=7.5, leading=9.5, textColor=INK2,
                           alignment=TA_CENTER),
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
    sty = [("FONT", (0, 0), (-1, 0), "DVB", font), ("FONT", (0, 1), (-1, -1), "DV", font),
           ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
           ("ALIGN", (right_from, 0), (-1, -1), "CENTER" if center else "RIGHT"),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
           ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#d9d9d9"))]
    if zebra:
        sty += [("BACKGROUND", (0, i), (-1, i), ZEBRA) for i in range(2, len(data), 2)]
    t.setStyle(TableStyle(sty))
    return t


def swatch(k, head=False):
    """quadratino colorato + nome, per legare tabelle e grafici"""
    if head:
        return P(f'<font color="{COL[k]}">■</font> <font color="white"><b>{NAME[k]}</b></font>', "cell")
    return P(f'<font color="{COL[k]}">■</font> {NAME[k]}', "cell")


# ------------------------------------------------------------ dati
summ = R["summary"].set_index("Strategia")
daily, states, sig, ann = R["daily"], R["states"], R["signals"], R["annual"]
start, end = daily[V2].dropna().index[[0, -1]]
img = {}


def save(fig, name):
    p = OUT / f"_pdfc_{name}.png"
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    img[name] = p


def dd(k):
    s = daily[k].dropna()
    return s / s.cummax() - 1


# ------------------------------------------------------------ grafici
# 1. capitale (V1 e V2 si sovrappongono quasi del tutto: V1 più sottile, tratteggiata)
fig, ax = plt.subplots(figsize=(7.4, 4.3))
style = {BH: (1.1, "-"), V1: (1.0, (0, (4, 2))), V2: (1.7, "-"), V2S: (1.7, "-")}
for k in (BH, V1, V2, V2S):
    s = daily[k].dropna()
    ax.plot(s.index, s, color=COL[k], lw=style[k][0], ls=style[k][1], label=NAME[k])
ends = sorted([(daily[k].dropna().iloc[-1], k) for k in (BH, V1, V2, V2S)])
last_y = 0
for v, k in ends:  # etichette finali senza sovrapposizioni
    y = max(v, last_y * 1.13) if last_y else v
    ax.annotate(num(v, 0), (daily[k].dropna().index[-1], y), xytext=(5, 0), textcoords="offset points",
                va="center", fontsize=7.5, color=INK)
    last_y = y
ax.set_yscale("log")
ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: num(v, 0)))
ax.yaxis.set_minor_formatter(mt.NullFormatter())
ax.set_ylabel("Valore di 100 € (scala log)")
h, l = ax.get_legend_handles_labels()
ax.legend(h[::-1], l[::-1], loc="upper left", fontsize=8)
save(fig, "equity")

# 2. drawdown: un pannello per versione, stessa scala, Asset 1 come riferimento grigio chiaro
fig, axs = plt.subplots(3, 1, figsize=(7.4, 4.6), sharex=True, sharey=True)
ref = dd(BH)
for ax, k in zip(axs, MAIN):
    ax.fill_between(ref.index, ref, 0, color=COL[BH], alpha=.18, lw=0, label=NAME[BH])
    d = dd(k)
    ax.plot(d.index, d, color=COL[k], lw=1.2, label=NAME[k])
    ax.set_title(f"{NAME[k]}  ·  massimo {pct0(d.min())}", loc="left", fontsize=8.5, color=INK)
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
    ax.set_yticks([0, -.25, -.5])
axs[0].legend(loc="lower left", fontsize=7, ncol=2)
fig.tight_layout(h_pad=.6)
save(fig, "dd")

# 3. rolling 3 anni
fig, ax = plt.subplots(figsize=(7.4, 2.6))
for k in (BH, V2, V2S):
    s = daily[k].dropna()
    roll = (s / s.shift(756)) ** (1 / 3) - 1
    ax.plot(roll.index, roll, color=COL[k], lw=1.5 if k != BH else 1.1, label=NAME[k])
ax.axhline(0, color=INK2, lw=.6)
ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.set_ylabel("CAGR su 3 anni")
ax.set_ylim(top=ax.get_ylim()[1] * 1.25)
ax.legend(loc="upper left", fontsize=8, ncol=3)
save(fig, "rolling")

# 4. rendimenti annuali: V2, V2 scoperto, Asset 1 (V1 quasi identica a V2: solo in tabella)
bars = [V2, V2S, BH]
a = ann[bars]
fig, ax = plt.subplots(figsize=(7.4, 2.9))
x = np.arange(len(a))
bw = .8 / len(bars)
for j, k in enumerate(bars):
    ax.bar(x - .4 + bw * (j + .5), a[k], bw * .92, color=COL[k], label=NAME[k])
ax.set_xticks(x, a.index, rotation=90)
ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.axhline(0, color=INK2, lw=.6)
ax.set_ylim(top=a.values.max() * 1.3)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", fontsize=8, ncol=3)
save(fig, "annual")

# ------------------------------------------------------------ documento
doc = SimpleDocTemplate(str(OUT / "Report_Backtest_Completo.pdf"), pagesize=A4,
                        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=15 * mm,
                        title="Backtest CDX Z-score + S5TH — V1, V2 e V2 con scoperto")
W = A4[0] - 32 * mm


def footer(c, d):
    c.saveState()
    c.setFont("DV", 7)
    c.setFillColor(colors.HexColor(INK2))
    c.drawString(16 * mm, 9 * mm, f"Backtest CDX Z-score + S5TH · V1, V2, V2 con scoperto · dati al {it_date(end)}"
                 " · simulazione storica, non è una consulenza")
    c.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Pag. {d.page}")
    c.restoreState()


story = [P("Backtest strategia CDX Z-score + S5TH", "h1"),
         P(f"Tre versioni a confronto · dal {it_date(start)} al {it_date(end)} · valori in euro", "sub"),
         Spacer(1, 8)]

# KPI: tabella compatta
kpi = [["", "Rendimento annuo", "Perdita massima", "100 € diventano", "Sharpe"]]
for k in MAIN + [BH]:
    r = summ.loc[k]
    kpi.append([swatch(k), pct0(r["CAGR"]), pct0(r["Max drawdown"]),
                num(r["Valore finale (base 100)"], 0) + " €", num(r["Sharpe (vs XEON)"])])
t = tbl(kpi, [W * .32] + [W * .17] * 4, font=9.5)
t.setStyle(TableStyle([("FONT", (1, 1), (-1, -2), "DVB", 10.5), ("TOPPADDING", (0, 1), (-1, -1), 5),
                       ("BOTTOMPADDING", (0, 1), (-1, -1), 5)]))
story += [t, Spacer(1, 10)]

story += [P("Le regole comuni", "h2"),
          P("Ogni settimana si guarda lo <b>Z-score del CDX</b> (foglio Dati, colonna P) e l'<b>S5TH</b>, "
            "la percentuale di titoli dell'S&amp;P 500 sopra la media a 200 giorni (colonna J). "
            "L'operazione si esegue all'apertura del <b>lunedì della settimana successiva</b>. "
            "Le posizioni possibili sono tre:"),
          Spacer(1, 4)]
pos = [["Posizione", "Quando", "Cosa si ha in portafoglio"],
       ["DENTRO", "Z-score sotto la soglia di rientro", "100% Asset 1"],
       ["FUORI", "Z-score sopra la soglia di uscita", P("100% XEON <i>oppure</i> −100% Asset 1 allo scoperto "
                                                         "(a seconda della versione)", "cell")],
       ["METÀ", "da FUORI, se l'S5TH scende sotto 20", "50% Asset 1 + 50% XEON"]]
story += [tbl(pos, [W * .14, W * .38, W * .48], right_from=9), Spacer(1, 4),
          P("Da METÀ si torna DENTRO quando lo Z-score scende sotto la soglia di rientro. "
            "Se lo Z-score è tra le due soglie non si fa nulla.", "small"),
          Spacer(1, 8)]

story += [P("Cosa cambia tra le tre versioni", "h2")]
ver = [["Versione", "Esce se Z-score…", "Rientra se Z-score…", "Quando è FUORI"],
       [swatch(V1), "> 0,95", "< 1,05", "100% XEON"],
       [swatch(V2), "> 1,05", "< 0,95", "100% XEON"],
       [swatch(V2S), "> 1,05", "< 0,95", P("−100% Asset 1 allo scoperto, capitale in XEON a garanzia", "cell")]]
story += [tbl(ver, [W * .26, W * .17, W * .19, W * .38], right_from=1, center=True), Spacer(1, 4),
          P("Nella V1 le soglie si sovrappongono: tra 0,95 e 1,05 la strategia esce se è dentro e rientra se è "
            "fuori, quindi in quella fascia la posizione può cambiare ogni settimana. Nella V2 la fascia è una "
            "zona neutra in cui non si fa nulla.", "small"),
          Spacer(1, 8)]

story += [P("Asset 1", "h2")]
a1 = [["Componente", "Peso", "Strumento usato nel backtest"],
      ["Berkshire Hathaway", "10%", "BRK-B"],
      ["Mondo esclusi USA", "33%", "EXUS dal 03/2024, prima EFA (MSCI EAFE)"],
      ["Mercati emergenti", "4%", "EEM"],
      ["Nasdaq 100", "40%", "QQQ"],
      ["Primi 7 titoli di VUG", "10%", "i 7 più grandi di VUG a fine anno precedente (pag. 9)"],
      ["Bitcoin", "3%", "BTC dal 17/09/2014, prima QQQ"],
      ["XEON (monetario)", "—", "XEON dal 01/2008, prima EONIA − 0,10% annuo"]]
story += [tbl(a1, [W * .28, W * .1, W * .62], right_from=9)]

last = sig.iloc[-1]
story += [Spacer(1, 8), P("Situazione attuale", "h2"),
          P(f"Ultimo dato {it_date(last['data'])}: Z-score <b>{num(last['z'])}</b>. Tutte e tre le versioni "
            "sono <b>FUORI</b>: in XEON per V1 e V2, allo scoperto per la V2 con scoperto. "
            "Si rientra quando lo Z-score scende sotto 1,05 (V1) o 0,95 (V2), oppure al 50% se prima l'S5TH "
            "scende sotto 20.")]
story.append(PageBreak())

# pag 2: grafici
story += [P("Andamento del capitale", "h2"),
          P("100 € investiti il 05/06/2006. V1 (tratteggiata) e V2 sono quasi sovrapposte: le soglie diverse "
            "cambiano poche operazioni."),
          Spacer(1, 3), Image(str(img["equity"]), W, W * 4.3 / 7.4 * 1.03), Spacer(1, 6),
          P("Perdite dai massimi", "h2"),
          P("Di quanto il portafoglio era sotto il suo massimo precedente. In arancione chiaro, per confronto, "
            "l'Asset 1 sempre investito."),
          Spacer(1, 3), Image(str(img["dd"]), W, W * 4.6 / 7.4 * 1.03)]
story.append(PageBreak())

# pag 3: confronto completo
story += [P("Tutti i numeri a confronto", "h2")]
rows = [(V1, NAME[V1]), (V2, NAME[V2]), (V2S, NAME[V2S]), (V1S, "V1 con scoperto"),
        (V2S2, "V2 con scoperto anche a METÀ"), (ORIG, "Originale (soglia 1) con XEON"),
        (BH, NAME[BH]), (XE, NAME[XE])]
cmp_ = [["", "CAGR", "Max DD", "Data max DD", "Volatilità", "Sharpe", "Calmar", "Uscite", "Cambi"]]
for k, lab in rows:
    r = summ.loc[k]
    cmp_.append([swatch(k) if k in COL else P(lab, "cell"), pct0(r["CAGR"]), pct0(r["Max drawdown"]),
                 it_date(r["Data max DD"]) if r["Max drawdown"] < -.05 else "—",
                 pct0(r["Volatilità annua"]), num(r["Sharpe (vs XEON)"]), num(r["Calmar"]),
                 str(int(r["N. uscite"])), str(int(r["N. cambi di posizione"]))])
t = tbl(cmp_, [W * x for x in (.25, .08, .09, .12, .1, .08, .08, .1, .1)], font=8)
t.setStyle(TableStyle([("LINEBELOW", (0, 3), (-1, 3), .8, HEAD), ("LINEBELOW", (0, 6), (-1, 6), .8, HEAD)]))
story += [t, Spacer(1, 4),
          P("Le prime tre righe sono le versioni di questo report. Le tre successive sono varianti provate per "
            "confronto. Sharpe = rendimento in eccesso rispetto a XEON diviso la volatilità. Calmar = CAGR diviso "
            "la perdita massima: più è alto, meglio la strategia ripaga il rischio di perdita. Cambi = numero di "
            "operazioni in 20 anni.", "small"),
          Spacer(1, 10), P("Rendimento annuo sui 3 anni precedenti", "h2"),
          P("Per ogni giorno, il rendimento annuo ottenuto nei 3 anni precedenti. V1 non è mostrata perché "
            "quasi identica alla V2."),
          Spacer(1, 3), Image(str(img["rolling"]), W, W * 2.6 / 7.4 * 1.03)]
story.append(PageBreak())

# pag 4: anni
story += [P("Rendimenti anno per anno", "h2"), Image(str(img["annual"]), W, W * 2.9 / 7.4 * 1.08),
          Spacer(1, 5)]
yrs = ann.index
yt = [["Anno", swatch(V1, 1), swatch(V2, 1), swatch(V2S, 1), swatch(BH, 1)]]
yst = []
for i, y in enumerate(yrs, 1):
    vals = [ann.loc[y, k] for k in (V1, V2, V2S, BH)]
    yt.append([str(y) + ("*" if y in (yrs[0], yrs[-1]) else "")] + [pct(v) for v in vals])
    best = int(np.argmax(vals[:3]))
    if max(vals[:3]) - min(vals[:3]) > .005:
        yst.append(("FONT", (best + 1, i), (best + 1, i), "DVB", 8))
    for j, v in enumerate(vals, 1):
        if v < 0:
            yst.append(("TEXTCOLOR", (j, i), (j, i), BAD))
t = tbl(yt, [W * .12] + [W * .22] * 4, font=8)
t.setStyle(TableStyle(yst))
story += [t, P("In grassetto la migliore delle tre versioni nell'anno; in rosso gli anni negativi. "
               "* 2006 dal 05/06, 2026 fino al 27/11.", "small")]
story.append(PageBreak())


# pag 5: mesi (due mappe)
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


story += [P("Rendimenti mensili", "h2"),
          P("Verde = mese positivo, rosso = negativo; più intenso il colore, più grande il movimento.", "small"),
          P(f'<font color="{COL[V2]}">■</font> V2 con XEON', "h3"), heat(V2), Spacer(1, 8),
          P(f'<font color="{COL[V2S]}">■</font> V2 con scoperto', "h3"), heat(V2S),
          P("La V1 con XEON è quasi identica alla V2 e non è riportata.", "small")]
story.append(PageBreak())


# pag 6-7: operazioni
def ops_table(k, out_label):
    tr = pd.DataFrame(R["all_trades"][k], columns=["d", "da", "a", "v"]).dropna(subset=["da"])
    lab = {"IN": "DENTRO", "OUT": "FUORI", "IN50%": "METÀ"}
    rows_t = []
    for i, r in enumerate(tr.itertuples(), 1):
        z = sig.loc[sig["esecuzione"] <= r.d, "z"].iloc[-1]
        rows_t.append([str(i), it_date(r.d), lab[r.da] + " → " + lab[r.a], num(z)])
    hdr = ["#", "Lunedì", "Cambio", "Z-score"]
    half = (len(rows_t) + 1) // 2
    cw = [W * .05, W * .12, W * .2, W * .09]
    tl = tbl([hdr] + rows_t[:half], cw, right_from=3, font=7.2)
    trr = tbl([hdr] + rows_t[half:], cw, right_from=3, font=7.2)
    outer = Table([[tl, trr]], colWidths=[W / 2, W / 2])
    outer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return len(rows_t), outer


n2, o2 = ops_table(V2, "")
story += [P(f"Operazioni della V2 ({n2} cambi di posizione)", "h2"),
          P("Valgono sia per la V2 con XEON sia per la V2 con scoperto: i segnali sono gli stessi, cambia solo "
            "cosa si fa quando si è FUORI. Z-score = valore della settimana precedente che ha dato il segnale.",
            "small"), Spacer(1, 4), o2]
story.append(PageBreak())
n1, o1 = ops_table(V1, "")
story += [P(f"Operazioni della V1 ({n1} cambi di posizione)", "h2"),
          P("Con le soglie sovrapposte la V1 opera più spesso: per esempio con lo Z-score a 0,98 esce il "
            "26/05/2025 e rientra la settimana dopo, mentre la V2 resta investita. Z-score = valore della "
            "settimana precedente che ha dato il segnale.", "small"), Spacer(1, 4), o1]
story.append(PageBreak())

# pag 8: periodi fuori
o = states[V2].dropna() == "OUT"
grp = (o != o.shift()).cumsum()
ep = []
for _, idx in o[o].groupby(grp[o]).groups.items():
    i0, i1 = daily.index.get_loc(idx[0]) - 1, daily.index.get_loc(idx[-1])
    f = lambda k: daily[k].iloc[i1] / daily[k].iloc[i0] - 1
    ep.append((idx[0], idx[-1], (idx[-1] - idx[0]).days // 7 + 1, f(BH), f(V2), f(V2S)))
win = sum(e[5] > 0 for e in ep)
et = [["#", "Dal", "Al", "Sett.", "Asset 1", "Con XEON", "Con scoperto"]]
est = []
for i, e in enumerate(ep, 1):
    et.append([str(i), it_date(e[0]), it_date(e[1]), str(e[2]), pct(e[3]), pct(e[4]), pct(e[5])])
    est.append(("TEXTCOLOR", (6, i), (6, i), GOOD if e[5] > 0 else BAD))
t = tbl(et, [W * .06, W * .15, W * .15, W * .1, W * .17, W * .17, W * .2], font=8)
t.setStyle(TableStyle(est))
story += [P("Ogni periodo FUORI della V2: XEON o scoperto?", "h2"),
          P(f"Ogni riga è un periodo in cui la V2 era FUORI. Lo scoperto ha guadagnato in <b>{win} periodi su "
            f"{len(ep)}</b>. Il vantaggio viene soprattutto dai grandi ribassi (2008, fine 2018, 2020, 2022, "
            "2025); nei falsi allarmi lo scoperto perde un po', mentre XEON resta fermo."),
          Spacer(1, 4), t, Spacer(1, 3),
          P("Il periodo comprende la variazione del giorno di uscita, dalla chiusura precedente all'apertura. "
            "\"Asset 1\" = cosa sarebbe successo restando investiti.", "small")]
story.append(PageBreak())

# pag 9: top 7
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

# pag 10: metodo e limiti
story += [P("Come è stato fatto il backtest", "h2")]
notes = [
    "<b>Periodo.</b> Dal primo Z-score disponibile nel file (01/06/2006, prima operazione il 05/06/2006) "
    f"all'ultimo dato ({it_date(end)}).",
    "<b>Segnali.</b> Z-score CDX dalla colonna P e flag S5TH &lt; 20 dalla colonna J del foglio Dati. "
    "Con soglia unica 1 gli stati calcolati coincidono al 100% con la colonna I del file.",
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
for n in notes:
    story += [P(n), Spacer(1, 4)]
story += [Spacer(1, 4), P("Limiti da tenere presenti", "h2")]
lim = [
    "Nessuna commissione, spread o tassa. Con circa 3 cambi di posizione l'anno (V2) l'impatto è contenuto ma "
    "reale; la V1 opera di più.",
    "Lo scoperto non include il costo del prestito dei titoli, che per il Bitcoin può essere alto. Con lo "
    f"scoperto la perdita non ha un limite: ha perso in {len(ep) - win} periodi su {len(ep)}, il peggiore "
    f"{pct(min(e[5] for e in ep))}.",
    "Da un conto italiano lo scoperto si fa di solito con futures (per esempio sul Nasdaq 100), CFD o ETF "
    "short, ciascuno con costi e rischi propri. Per i 7 titoli di VUG e il Bitcoin non è semplice.",
    "I 7 titoli di VUG pesano in modo uguale, non in proporzione alla loro dimensione.",
    f"Il 3% in Bitcoin pesa molto in alcuni anni (2017: {pct(ann.loc[2017, V2])} per la V2).",
    "Le soglie sono state scelte confrontando poche alternative sul passato (1; 0,95/1,05; 0,9/1,1). "
    "Le differenze sono piccole, ma ciò che ha funzionato meglio nel passato non è garantito in futuro.",
    "Il flag S5TH storico è quello inserito nel file.",
]
for n in lim:
    story += [P("• " + n), Spacer(1, 3)]

doc.build(story, onFirstPage=footer, onLaterPages=footer)
for p in img.values():
    p.unlink()
print("ok", OUT / "Report_Backtest_Completo.pdf")
