"""Date mancanti del file CDS_NA_HY_5Y_2008-2026, con le date riscritte nel formato corretto.

Nel file originale il giorno è scritto come "giorno dell'anno" (es. 2011-08-220 = 8 agosto 2011).
Le righe sono trascritte dallo screenshot (righe dal 2011-02-49 in poi; quelle precedenti non erano visibili).
Uso: python date_mancanti_cds.py FILE_SEGNALI.xlsx OUT.xlsx
"""
import datetime as dt
import sys

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from pandas.tseries.holiday import GoodFriday, USFederalHolidayCalendar

GREZZE = [("2011-02-49", "2011-02-49", 1), ("2011-03-87", "2011-03-87", 1), ("2011-08-220", "2011-08-220", 1),
          ("2011-09-270", "2011-09-270", 1), ("2011-10-285", "2011-10-285", 1), ("2011-10-304", "2011-10-304", 1),
          ("2011-11-308", "2011-11-308", 1), ("2011-11-314", "2011-11-314", 1), ("2011-11-319", "2011-11-326", 6),
          ("2011-12-342", "2011-12-342", 1), ("2012-01-25", "2012-01-31", 5), ("2012-03-72", "2012-03-72", 1),
          ("2012-03-75", "2012-03-75", 1), ("2012-03-87", "2012-03-87", 1), ("2012-05-139", "2012-05-143", 3),
          ("2013-01-23", "2013-01-23", 1), ("2013-01-25", "2013-01-30", 4), ("2013-02-32", "2013-02-32", 1),
          ("2013-02-39", "2013-02-39", 1), ("2013-02-46", "2013-02-46", 1), ("2013-02-53", "2013-02-53", 1),
          ("2013-03-60", "2013-03-60", 1), ("2013-03-67", "2013-03-67", 1), ("2013-03-74", "2013-03-74", 1),
          ("2013-03-81", "2013-03-81", 1), ("2013-12-354", "2013-12-354", 1), ("2014-04-92", "2014-04-92", 1),
          ("2014-05-133", "2014-05-133", 1), ("2014-05-141", "2014-05-141", 1), ("2014-07-199", "2014-07-199", 1),
          ("2014-09-255", "2014-09-255", 1), ("2014-09-266", "2014-09-266", 1), ("2015-03-86", "2015-03-86", 1),
          ("2015-09-271", "2015-09-271", 1), ("2015-11-314", "2015-11-314", 1), ("2015-11-323", "2015-11-323", 1),
          ("2016-06-176", "2016-06-176", 1), ("2018-04-93", "2018-04-93", 1), ("2020-03-69", "2020-03-69", 1),
          ("2020-04-93", "2020-04-93", 1), ("2020-04-119", "2020-04-119", 1), ("2020-07-204", "2020-07-204", 1),
          ("2020-10-304", "2020-10-304", 1), ("2020-11-314", "2020-11-314", 1), ("2021-01-04", "2021-01-04", 1),
          ("2026-04-120", "2026-04-120", 1), ("2026-07-209", "2026-07-209", 1), ("2026-08-215", "2026-08-215", 1),
          ("2026-09-247", "2026-09-247", 1)]
EVENTI = {"2011-08-08": "Primo giorno di borsa dopo il declassamento del debito USA",
          "2016-06-24": "Giorno dopo il referendum sulla Brexit",
          "2020-03-09": "Crollo per Covid e petrolio",
          "2020-11-09": "Annuncio del vaccino Pfizer"}
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


def converti(s):
    """'AAAA-MM-GGG' con GGG = giorno dell'anno -> data. Se il numero è già un giorno del mese valido, lo usa."""
    a, m, g = (int(x) for x in s.split("-"))
    d = dt.date(a, 1, 1) + dt.timedelta(g - 1)
    return d if d.month == m else dt.date(a, m, g)


segnali = pd.read_excel(sys.argv[1], sheet_name="Dati", header=None, skiprows=3)
segnali[0] = pd.to_datetime(segnali[0], errors="coerce")
segnali = segnali.dropna(subset=[0]).set_index(0)[15]
festivi = set(USFederalHolidayCalendar().holidays("2008-01-01", "2026-12-31").date)
festivi |= {GoodFriday.dates(f"{y}-01-01", f"{y}-12-31")[0].date() for y in range(2008, 2027)}

intervalli, giorni = [], []
for i, (a, b, n) in enumerate(GREZZE, 1):
    da, al = converti(a), converti(b)
    lav = list(pd.bdate_range(da, al).date)
    intervalli.append([i, a, b, da, al, n, len(lav), "sì" if len(lav) == n else "NO"])
    for d in lav:
        z = segnali.get(pd.Timestamp(d))
        giorni.append([d, GIORNI[d.weekday()], i, "sì" if d in festivi else "no",
                       "sì" if z is not None else "no", z if z is not None else None,
                       EVENTI.get(d.isoformat(), "")])

wb = Workbook()
testa = Font(bold=True, color="FFFFFF")
fondo = PatternFill("solid", fgColor="257DE0")


def foglio(ws, intest, righe, larghezze, formati):
    ws.append(intest)
    for c in ws[1]:
        c.font, c.fill = testa, fondo
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for r in righe:
        ws.append(r)
    for j, w in enumerate(larghezze, 1):
        ws.column_dimensions[ws.cell(1, j).column_letter].width = w
    for col, f in formati.items():
        for i in range(2, len(righe) + 2):
            ws.cell(i, col).number_format = f
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


ws = wb.active
ws.title = "Giorni mancanti"
foglio(ws, ["Data", "Giorno", "Intervallo n°", "Festivo USA", "Data presente nel file segnali",
            "Z-score nel file segnali", "Evento di mercato"],
       giorni, [13, 12, 11, 11, 16, 13, 52], {1: "DD/MM/YYYY", 6: "0.00"})
foglio(wb.create_sheet("Intervalli"),
       ["N°", "Inizio (come nel file)", "Fine (come nel file)", "Inizio corretto", "Fine corretta",
        "Giorni mancanti (file)", "Giorni lavorativi nell'intervallo", "Conto torna"],
       intervalli, [5, 18, 18, 14, 14, 13, 15, 10], {4: "DD/MM/YYYY", 5: "DD/MM/YYYY"})
# versione semplice: come il file originale, con le date corrette
semplice = Workbook()
foglio(semplice.active, ["N°", "Inizio", "Fine", "Giorni mancanti"],
       [[r[0], r[3], r[4], r[5]] for r in intervalli], [6, 14, 14, 16], {2: "DD/MM/YYYY", 3: "DD/MM/YYYY"})
semplice.active.title = "Date mancanti"
semplice.save(sys.argv[2].replace(".xlsx", "_semplice.xlsx"))
note = wb.create_sheet("Note")
for riga in [
    "Fonte: screenshot del file CDS_NA_HY_5Y_2008-2026 (righe dal 2011-02-49 in poi; le righe precedenti non erano visibili).",
    "Nel file originale il numero dopo il mese è il giorno dell'anno, non il giorno del mese: es. 2011-08-220 = 220° giorno del 2011 = 08/08/2011.",
    "Festivo USA: calendario federale USA + Venerdì Santo. Nessun giorno mancante è festivo né cade nel fine settimana.",
    "Data presente nel file segnali: la data è anche una delle date settimanali del foglio Dati (colonna P = Z-score); il valore è stato quindi riempito.",
]:
    note.append([riga])
note.column_dimensions["A"].width = 140
wb.save(sys.argv[2])
print(len(intervalli), "intervalli,", len(giorni), "giorni; festivi:", sum(g[3] == "sì" for g in giorni),
      "; nel file segnali:", sum(g[4] == "sì" for g in giorni),
      "; conto che non torna:", sum(r[7] == "NO" for r in intervalli))
