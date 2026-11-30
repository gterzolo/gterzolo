# Strategia CDX Z-score + S5TH

Una strategia semplice che decide **una volta a settimana** se stare investiti in azioni oppure
uscire dal mercato. Lo scopo è evitare la parte peggiore dei crolli di borsa senza rinunciare ai
rialzi.

Esistono **tre versioni (V1, V2, V3)**, che si differenziano solo per le soglie di uscita e di
rientro. Ognuna si può usare in due modi:
- **con XEON:** quando si esce, i soldi vanno in un fondo monetario;
- **con scoperto:** quando si esce, si vende allo scoperto, cioè si guadagna se la borsa scende.

| Versione | Esce se Z-score… | Rientra se Z-score… | Con XEON | Con scoperto |
|---|---|---|---|---|
| **V1** · soglia unica | > 1 | ≤ 1 | 17,2% · max −21,5% | 20,7% · max −29,7% |
| **V2** · soglie sovrapposte | ≥ 0,95 | ≤ 1,05 | 17,1% · max −21,5% | 20,6% · max −29,7% |
| **V3** · zona neutra | > 1,05 | < 0,95 | **17,4%** · max −21,5% | **21,1%** · max −24,1% |
| *Sempre investiti* | | | *14,7% · max −48,7%* | |

Per ogni versione sono indicati il rendimento medio annuo e la perdita massima dal picco. Backtest
dal giugno 2006 al novembre 2026, in euro. Il report completo, con grafici, tabelle ed elenco di
tutte le operazioni, è in
[`output/Report_Backtest_Completo.pdf`](output/Report_Backtest_Completo.pdf).

> Sono risultati simulati sul passato, senza costi né tasse. Non garantiscono i risultati futuri e
> non sono una consulenza finanziaria.

**Cosa dicono i numeri**
- Le tre versioni rendono quasi uguale. La **V3** è la migliore di poco e fa meno operazioni: 56 in
  20 anni, contro 65 della V1 e 67 della V2.
- **Lo scoperto** aggiunge circa 3,5 punti di rendimento l'anno, ma con più rischio: quando si è fuori
  si scommette sul ribasso, e se la borsa invece sale si perde. Con la V3 la perdita massima resta
  vicina a quella con XEON (−24,1%); con V1 e V2 sale a −29,7%.
- Per iniziare, la scelta più semplice è **una versione con XEON**.

---

## 1. L'idea in due righe

- Quando il **mercato del credito è tranquillo** si sta investiti in azioni (Asset 1).
- Quando il **mercato del credito si agita** si esce: nel monetario XEON, oppure allo scoperto.

Il mercato del credito di solito si accorge dei problemi prima della borsa. Per misurarlo si usa il
**CDX**, un indice del costo dell'assicurazione contro il fallimento delle aziende americane: quando
sale in fretta, gli investitori hanno paura.

C'è poi un secondo indicatore, l'**S5TH**, che serve a **rientrare prima, a metà**, quando la borsa
è crollata così tanto da essere a sconto.

---

## 2. I due indicatori

### Z-score del CDX

Dice quanto il CDX di questa settimana è "anomalo" rispetto al suo andamento recente.

```
Z-score = (CDX di questa settimana − media del CDX delle ultime 60 settimane)
          ÷ deviazione standard del CDX delle ultime 60 settimane
```

- Z-score **intorno a 0**: situazione normale.
- Z-score **intorno a 1 o più**: il CDX è salito molto più del solito, quindi c'è tensione.

Nel file `Analisi_del_VIX_e_CDX.xlsx` lo Z-score è già calcolato nel foglio **Dati, colonna P**.
Basta aggiornare ogni settimana il valore del CDX in colonna D.

### S5TH

È la **percentuale di titoli dell'S&P 500 che stanno sopra la loro media mobile a 200 giorni**.
Si trova su TradingView e sulle principali piattaforme con il simbolo `S5TH`.

- S5TH **sotto 20**: meno di un titolo su cinque è in salute. La borsa è molto ipervenduta e,
  storicamente, questi momenti sono spesso vicini ai minimi.

Nel file è segnato come `BUY` nel foglio **Dati, colonna J**.

---

## 3. Cosa comprare

### Asset 1: il portafoglio azionario

| Componente | Peso | Cosa si è usato nel backtest |
|---|---|---|
| Berkshire Hathaway | 10% | BRK-B |
| Azioni mondo esclusi USA | 33% | EXUS (Xtrackers MSCI World ex USA) |
| Mercati emergenti | 4% | EEM |
| Nasdaq 100 | 40% | QQQ |
| Primi 7 titoli dell'ETF VUG | 10% | i 7 più grandi di VUG, 1,43% ciascuno |
| Bitcoin | 3% | Bitcoin |

### Quando si è fuori

| Modo | Cosa si fa |
|---|---|
| **Con XEON** | 100% in **XEON** (Xtrackers EUR Overnight Rate Swap), un monetario in euro |
| **Con scoperto** | **vendita allo scoperto** di tutto l'Asset 1 per il 100% del capitale; il capitale resta in XEON come garanzia |

**I "primi 7 titoli di VUG"** sono le 7 società più grandi dell'ETF Vanguard Growth (VUG). La lista
**si aggiorna una volta all'anno, a gennaio**, guardando le partecipazioni di VUG al 31 dicembre,
pubblicate sul sito di Vanguard. Ogni titolo pesa lo stesso: 10% ÷ 7 = 1,43%. Per il 2026 sono
Nvidia, Apple, Microsoft, Alphabet (Google), Amazon, Meta e Broadcom. Lo storico anno per anno è in
[`vug_top7_storici.csv`](vug_top7_storici.csv).

**Per chi investe dall'Italia.** QQQ ed EEM sono ETF americani e di solito non si possono comprare da
un conto europeo. Si usano gli equivalenti europei (UCITS) sullo stesso indice, per esempio un ETF sul
Nasdaq 100 e un ETF MSCI Emerging Markets. EXUS e XEON sono già ETF europei. Per il Bitcoin si può
usare un ETP quotato in Europa. Verifica sempre costi, replica e liquidità prima di comprare.

---

## 4. Le regole

### Le tre posizioni

| Posizione | Con XEON | Con scoperto |
|---|---|---|
| **DENTRO** | 100% Asset 1 | 100% Asset 1 |
| **FUORI** | 100% XEON | −100% Asset 1 allo scoperto, capitale in XEON |
| **METÀ** | 50% Asset 1 + 50% XEON | 50% Asset 1 + 50% XEON (lo scoperto si chiude) |

### Come si passa dall'una all'altra

| Se sei… | e succede che… | allora… |
|---|---|---|
| DENTRO | Z-score supera la **soglia di uscita** | **esci** → FUORI |
| FUORI | S5TH **sotto 20** | **rientra a metà** → METÀ |
| FUORI o METÀ | Z-score scende sotto la **soglia di rientro** | **rientra del tutto** → DENTRO |

```
          soglia di uscita               S5TH < 20
  DENTRO ─────────────────▶  FUORI  ─────────────────▶  METÀ
    ▲                          │                          │
    │     soglia di rientro    │     soglia di rientro    │
    └──────────────────────────┴──────────────────────────┘
```

Quando sei a METÀ, un nuovo S5TH sotto 20 non cambia nulla: resti a metà finché lo Z-score non scende
sotto la soglia di rientro.

### Le soglie delle tre versioni

| Versione | Soglia di uscita | Soglia di rientro | Cosa succede tra le due soglie |
|---|---|---|---|
| **V1** · soglia unica | Z > 1 | Z ≤ 1 | non c'è fascia intermedia: sopra 1 fuori, fino a 1 dentro |
| **V2** · soglie sovrapposte | Z ≥ 0,95 | Z ≤ 1,05 | valgono tutte e due le regole: se sei dentro esci, se sei fuori rientri |
| **V3** · zona neutra | Z > 1,05 | Z < 0,95 | non fai nulla, resti dove sei |

**Esempio.** Sei DENTRO e lo Z-score resta a 1,00 per due settimane di fila:
- **V1:** 1,00 non supera 1, quindi resti dentro.
- **V2:** la prima settimana 1,00 è ≥ 0,95 e **esci**; la seconda sei fuori e 1,00 è ≤ 1,05, quindi
  **rientri**. Finché lo Z-score resta tra 0,95 e 1,05, la V2 può cambiare posizione ogni settimana.
- **V3:** 1,00 non supera 1,05, quindi resti dentro. Per uscire lo Z-score deve superare 1,05, per
  rientrare deve scendere sotto 0,95: la fascia in mezzo evita di entrare e uscire di continuo.

---

## 5. La routine settimanale

**Venerdì (o nel weekend): controlla**

1. Aggiorna il valore del CDX nel foglio Dati (colonna D) e leggi lo **Z-score** (colonna P).
2. Se sei FUORI, guarda anche l'**S5TH**: è sotto 20?
3. Applica le regole della tua versione e decidi se cambiare posizione.

**Lunedì: esegui**

4. Se c'è da cambiare posizione, fai gli ordini **all'apertura di lunedì**.
5. Se non c'è niente da fare, non fai niente. Succede nella maggior parte delle settimane: la V3
   cambia posizione circa 3 volte all'anno, V1 e V2 poco di più.

**Primo lunedì di gennaio: ribilancia**

6. Se sei DENTRO o a METÀ, riporta l'Asset 1 ai pesi di partenza (10 / 33 / 4 / 40 / 10 / 3):
   vendi un po' di ciò che è cresciuto troppo e compra ciò che è rimasto indietro.
7. Aggiorna la lista dei 7 titoli di VUG: vendi quelli usciti e compra quelli entrati.

Anche **ogni volta che rientri** compri l'Asset 1 direttamente con i pesi di partenza.

---

## 6. Come iniziare oggi

1. **Scegli una versione** (V1, V2 o V3) e un modo (con XEON o con scoperto), e non cambiarli strada
   facendo.
2. **Guarda l'ultimo Z-score** nel foglio Dati e stabilisci la posizione della strategia.
   - Al 27/11/2026 lo Z-score è **1,66**: tutte le versioni sono **FUORI**.
3. **Mettiti nella stessa posizione della strategia**, non in quella che preferisci:
   - **con XEON:** metti il capitale in XEON;
   - **con scoperto:** metti il capitale in XEON e apri lo scoperto sull'Asset 1 per un valore pari al
     capitale;
   - se la strategia fosse DENTRO, compreresti l'Asset 1 con i pesi della tabella; se fosse a METÀ,
     metà Asset 1 e metà XEON.
4. **Da quel momento segui solo la routine settimanale.**

**Versamenti e prelievi.** I soldi nuovi seguono la posizione del momento. Se sei FUORI vanno in XEON
e, con lo scoperto, si aumenta lo scoperto della stessa cifra. Se sei DENTRO vanno nell'Asset 1 con i
pesi di partenza, così servono anche a ribilanciare.

---

## 7. Lo scoperto in pratica

Vendere allo scoperto significa guadagnare quando un titolo scende e perdere quando sale.

- **Come si fa.** Da un conto italiano di solito non si vendono allo scoperto direttamente i titoli,
  ma si usano futures (per esempio sul Nasdaq 100), CFD o ETF "short". Ognuno ha costi e rischi
  propri: per esempio gli ETF short giornalieri perdono valore nel tempo se il mercato oscilla.
- **Non tutto è facile da coprire.** Per il Nasdaq 100 e l'S&P 500 ci sono futures molto liquidi;
  per i 7 titoli di VUG, per EXUS o per il Bitcoin trovare uno strumento adatto è più complicato.
- **Funziona nei crolli, perde nei falsi allarmi.** Nella V3, su 24 uscite lo scoperto ha guadagnato
  12 volte. Il guadagno viene quasi tutto da pochi grandi ribassi (2008, fine 2018, 2020, 2022,
  2025). La perdita peggiore in una singola uscita è stata −9,7%.
- **La perdita non ha un limite.** Se la borsa sale molto mentre sei allo scoperto, perdi.
- **Il backtest non conta** il costo del prestito dei titoli venduti allo scoperto, che per il Bitcoin
  può essere alto.

---

## 8. Esempi dal passato

| Anno | V1 XEON | V1 scoperto | V2 XEON | V2 scoperto | V3 XEON | V3 scoperto | Sempre investiti |
|---|---|---|---|---|---|---|---|
| 2008, crisi finanziaria | −5,9% | +22,8% | −5,9% | +22,8% | −5,9% | +22,8% | −37,9% |
| 2018, falsi allarmi | −5,9% | −9,5% | −5,9% | −9,5% | −2,3% | −2,3% | −1,1% |
| 2020, Covid | +34,3% | +62,6% | +34,3% | +62,6% | +34,3% | +62,6% | +23,8% |
| 2022, ribassi | −5,2% | +19,3% | −5,2% | +19,3% | −5,2% | +19,3% | −20,0% |
| 2025, dazi | +15,9% | +25,9% | +14,3% | +22,6% | +15,9% | +25,9% | +10,1% |

Nei grandi ribassi le tre versioni si comportano allo stesso modo. Le differenze nascono negli anni con
molti falsi allarmi, come il 2018: lì la zona neutra della V3 evita diverse uscite inutili.

**Covid, 2020**
- 27/02/2020: lo Z-score sale a 1,30 → lunedì 02/03 si esce.
- 12/03/2020: la borsa crolla e l'S5TH scende sotto 20 → lunedì 16/03 si rientra a metà, vicino ai
  minimi.
- 04/06/2020: lo Z-score torna a 0,52 → lunedì 08/06 si rientra del tutto.

---

## 9. Cose da sapere prima di iniziare

- **Disciplina.** La strategia funziona solo se si seguono le regole sempre, anche quando sembrano
  sbagliate: uscire mentre la borsa sale, o rientrare mentre crolla.
- **Si perde ancora.** Ci sono anni negativi e perdite dal picco fino a −21,5% con XEON e fino a
  −29,7% con lo scoperto. La strategia riduce i crolli, non li elimina.
- **A volte si resta indietro.** In alcuni anni tranquilli (per esempio 2014, 2015, 2023) restare
  sempre investiti ha reso di più, perché la strategia era uscita per un allarme che non si è
  concretizzato.
- **Costi e tasse.** Il backtest non li considera. Con circa 3 operazioni all'anno sono contenuti, ma
  ogni uscita fa pagare le tasse sui guadagni realizzati.
- **Bitcoin.** Il 3% in Bitcoin è volatile e in alcuni anni pesa molto sul risultato.
- **Soglie.** I valori 0,95 / 1 / 1,05 sono stati scelti confrontando poche alternative sul passato.
  Le differenze tra le versioni sono piccole, ma nulla garantisce che la migliore nel passato resti la
  migliore in futuro.

---

## File del progetto

| File | Contenuto |
|---|---|
| [`output/Report_Backtest_Completo.pdf`](output/Report_Backtest_Completo.pdf) | report con V1, V2 e V3, ognuna con XEON e con scoperto: grafici, tabelle ed elenco delle operazioni |
| [`output/Backtest_V1_V2_V3.xlsx`](output/Backtest_V1_V2_V3.xlsx) | i numeri delle tre versioni del report: riepilogo, anni, andamento settimanale, operazioni, segnali, 7 titoli di VUG |
| [`output/Backtest_CDX_S5TH.xlsx`](output/Backtest_CDX_S5TH.xlsx) | archivio di tutte le varianti provate durante lo studio, con i nomi interni |
| [`vug_top7_storici.csv`](vug_top7_storici.csv) | i primi 7 titoli di VUG anno per anno, dai report Vanguard depositati alla SEC |
| `backtest_cdx_s5th.py` | programma che esegue il backtest |
| `report_pdf_completo.py` | programma che crea il PDF |
| `excel_pulito.py` | programma che crea l'Excel con V1, V2 e V3 |

Per rifare il backtest con dati aggiornati:

```bash
pip install -r requirements.txt
python backtest_cdx_s5th.py Analisi_del_VIX_e_CDX.xlsx CARTELLA_PREZZI output
python report_pdf_completo.py output
python excel_pulito.py output
```

`CARTELLA_PREZZI` deve contenere i prezzi giornalieri scaricati da Yahoo Finance (un file JSON per
titolo) e il file `eonia.csv` della Banca Centrale Europea.

**Nota sui nomi nel programma.** Nell'Excel di archivio e in `backtest_cdx_s5th.py` le versioni hanno ancora i
nomi interni usati durante le prove: la V1 è "Z+S5TH (Top7 storici)", la V2 è "Sovrapposta
>=0,95/<=1,05" e la V3 è "V2 (Top7 storici)".
