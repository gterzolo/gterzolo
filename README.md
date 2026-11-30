# Strategia CDX Z-score + S5TH (versione V2)

Una strategia semplice che decide **una volta a settimana** se stare investiti in azioni o
parcheggiare i soldi in un fondo monetario. Lo scopo è evitare la parte peggiore dei crolli di
borsa senza rinunciare ai rialzi.

Nel backtest, dal giugno 2006 al novembre 2026, in euro:

| | Strategia V2 | Sempre investiti |
|---|---|---|
| Rendimento medio annuo | **17,4%** | 14,7% |
| Perdita massima dal picco | **−21,5%** | −48,7% |
| 100 € diventano | **2.627 €** | 1.632 € |

Il report completo, con grafici e tabelle, è in
[`output/Report_Backtest_Completo.pdf`](output/Report_Backtest_Completo.pdf).

> Questi sono risultati simulati sul passato, senza costi né tasse. Non garantiscono i
> risultati futuri e non sono una consulenza finanziaria.

---

## 1. L'idea in due righe

- Quando il **mercato del credito è tranquillo** si sta investiti in azioni (Asset 1).
- Quando il **mercato del credito si agita** si esce e si va in un fondo monetario (Asset 2).

Il mercato del credito di solito si accorge dei problemi prima della borsa. Per misurarlo si usa
il **CDX**, un indice del costo dell'assicurazione contro il fallimento delle aziende americane:
quando sale in fretta, gli investitori hanno paura.

C'è poi un secondo indicatore, l'**S5TH**, che serve a **rientrare prima** quando la borsa è
crollata così tanto da essere a sconto.

---

## 2. I due indicatori

### Z-score del CDX

Dice quanto il CDX di questa settimana è "anomalo" rispetto al suo andamento recente.

```
Z-score = (CDX di questa settimana − media del CDX delle ultime 60 settimane)
          ÷ deviazione standard del CDX delle ultime 60 settimane
```

- Z-score **intorno a 0**: situazione normale.
- Z-score **sopra 1**: il CDX è salito molto più del solito, quindi c'è tensione.

Nel file `Analisi_del_VIX_e_CDX.xlsx` lo Z-score è già calcolato nel foglio **Dati, colonna P**.
Basta aggiornare il valore del CDX (colonna D) ogni settimana.

### S5TH

È la **percentuale di titoli dell'S&P 500 che stanno sopra la loro media mobile a 200 giorni**.
Si trova su TradingView e sulle principali piattaforme con il simbolo `S5TH`.

- S5TH **sotto 20**: meno di un titolo su cinque è in salute. La borsa è molto ipervenduta, e
  storicamente questi momenti sono spesso vicini ai minimi.

Nel file è segnato come `BUY` nel foglio **Dati, colonna J**.

---

## 3. Cosa comprare

### Asset 1: portafoglio azionario

| Componente | Peso | Cosa si è usato nel backtest |
|---|---|---|
| Berkshire Hathaway | 10% | BRK-B |
| Azioni mondo esclusi USA | 33% | EXUS (Xtrackers MSCI World ex USA) |
| Mercati emergenti | 4% | EEM |
| Nasdaq 100 | 40% | QQQ |
| Primi 7 titoli dell'ETF VUG | 10% | i 7 più grandi di VUG, 1,43% ciascuno |
| Bitcoin | 3% | Bitcoin |

### Asset 2: liquidità che rende

| Componente | Peso | Strumento |
|---|---|---|
| Monetario in euro | 100% | XEON (Xtrackers EUR Overnight Rate Swap) |

**Nota per chi investe dall'Italia.** QQQ ed EEM sono ETF americani e di solito non si possono
comprare da un conto europeo. Si usano gli equivalenti europei (UCITS) sullo stesso indice: per
esempio un ETF sul Nasdaq 100 al posto di QQQ e un ETF MSCI Emerging Markets al posto di EEM.
EXUS e XEON sono già ETF europei. Per il Bitcoin si può usare un ETP quotato in Europa.
Verifica sempre costi, replica e liquidità dello strumento prima di comprarlo.

### I "primi 7 titoli di VUG"

Sono le 7 società più grandi dell'ETF Vanguard Growth (VUG). La lista **si aggiorna una volta
all'anno, a gennaio**, guardando le partecipazioni di VUG al 31 dicembre (sono pubblicate sul sito
di Vanguard). Ogni titolo pesa lo stesso, cioè 10% ÷ 7 = 1,43%.

Per il 2026 sono: Nvidia, Apple, Microsoft, Alphabet (Google), Amazon, Meta, Broadcom.
Lo storico anno per anno è in [`vug_top7_storici.csv`](vug_top7_storici.csv).

---

## 4. Le regole

Ci sono solo tre posizioni possibili:

| Posizione | Cosa hai in portafoglio |
|---|---|
| **DENTRO** | 100% Asset 1 |
| **FUORI** | 100% XEON |
| **METÀ** | 50% Asset 1 + 50% XEON |

E quattro regole per passare da una all'altra:

| Se sei… | e succede che… | allora… |
|---|---|---|
| DENTRO | Z-score **sopra 1,05** | **esci**: vendi tutto e compra XEON → FUORI |
| FUORI | S5TH **sotto 20** | **rientra a metà**: metà dell'XEON in Asset 1 → METÀ |
| FUORI o METÀ | Z-score **sotto 0,95** | **rientra del tutto**: tutto in Asset 1 → DENTRO |
| qualsiasi | Z-score **tra 0,95 e 1,05** | **non fai nulla**, resti dove sei |

La fascia tra 0,95 e 1,05 serve a evitare di entrare e uscire di continuo quando lo Z-score
oscilla intorno a 1.

Quando sei a METÀ, se l'S5TH torna sotto 20 non fai nulla: resti a metà finché lo Z-score non
scende sotto 0,95.

```
            Z > 1,05                    S5TH < 20
  DENTRO ─────────────▶  FUORI  ─────────────────▶  METÀ
    ▲                      │                          │
    │      Z < 0,95        │         Z < 0,95         │
    └──────────────────────┴──────────────────────────┘
```

---

## 5. La routine settimanale

**Venerdì (o nel weekend): controlla**

1. Aggiorna il valore del CDX nel foglio Dati (colonna D) e leggi lo **Z-score** (colonna P).
2. Se sei FUORI, guarda anche l'**S5TH**: è sotto 20?
3. Applica la tabella delle regole e decidi: cambio posizione oppure no?

**Lunedì: esegui**

4. Se c'è da cambiare posizione, fai gli ordini **all'apertura di lunedì**.
5. Se non c'è niente da fare, non fai niente. Succede nella maggior parte delle settimane:
   in 20 anni ci sono stati 56 cambi di posizione, circa 3 all'anno.

**Primo lunedì di gennaio: ribilancia**

6. Se sei DENTRO o a METÀ, riporta l'Asset 1 ai pesi di partenza (10 / 33 / 4 / 40 / 10 / 3):
   vendi un po' di ciò che è cresciuto troppo e compra ciò che è rimasto indietro.
7. Aggiorna la lista dei 7 titoli di VUG: vendi quelli usciti e compra quelli entrati.

Anche **ogni volta che rientri** compri l'Asset 1 direttamente con i pesi di partenza.

---

## 6. Come iniziare oggi

1. **Guarda l'ultimo Z-score** nel foglio Dati e stabilisci in che posizione si trova la strategia.
   Il foglio Dati, colonna I, lo riporta già.
   - Al 27/11/2026 lo Z-score è **1,66**: la strategia è **FUORI** dal 19/10/2026.
2. **Mettiti nella stessa posizione della strategia**, non in quella che preferisci:
   - se è FUORI, metti il capitale in XEON;
   - se è DENTRO, compra l'Asset 1 con i pesi della tabella;
   - se è a METÀ, metà Asset 1 e metà XEON.
3. **Da quel momento segui solo la routine settimanale.**

**Versamenti e prelievi.** I soldi nuovi seguono la posizione del momento: se sei FUORI vanno in
XEON, se sei DENTRO vanno nell'Asset 1 con i pesi di partenza. Così li usi anche per ribilanciare.

---

## 7. Esempi dal passato

**Covid, 2020**
- 27/02/2020: lo Z-score sale a 1,30 → lunedì 02/03 si esce, tutto in XEON.
- 12/03/2020: la borsa crolla, l'S5TH scende sotto 20 → lunedì 16/03 si rientra a metà, vicino ai minimi.
- 04/06/2020: lo Z-score torna a 0,52 → lunedì 08/06 si rientra del tutto.
- Risultato del 2020: **+34,3%**, contro +23,8% restando sempre investiti.

**Ribassi del 2022**
- 13/01/2022: lo Z-score sale a 1,09 → lunedì 17/01 si esce.
- 16/06/2022: S5TH sotto 20 → si rientra a metà.
- 11/08/2022: Z-score 0,82 → si rientra del tutto.
- Dopo una nuova uscita e un nuovo rientro, l'anno chiude a **−5,2%**, contro −20,0% restando sempre investiti.

**Falso allarme, ottobre 2026**
- 02/10: Z-score 1,11 → si esce. 09/10: Z-score 0,73 → si rientra. 16/10: Z-score 1,56 → si esce di nuovo.
- Capita: a volte la strategia esce e rientra a breve distanza. Fa parte del gioco e il costo è piccolo.

---

## 8. Cose da sapere prima di iniziare

- **Disciplina.** La strategia funziona solo se si seguono le regole sempre, anche quando
  sembrano sbagliate. Per esempio uscire mentre la borsa sale, o rientrare mentre crolla.
- **Si perde ancora.** La perdita massima nel backtest è stata −21,5%, e ci sono anni negativi
  (2008, 2011, 2018, 2022). La strategia riduce i crolli, non li elimina.
- **A volte si resta indietro.** In alcuni anni tranquilli (2014, 2015, 2023) restare sempre investiti
  ha reso di più, perché la strategia era uscita per un allarme che non si è concretizzato.
- **Costi e tasse.** Il backtest non li considera. Con circa 3 operazioni all'anno sono contenuti,
  ma ogni uscita fa pagare le tasse sui guadagni realizzati.
- **Bitcoin.** Il 3% in Bitcoin è volatile e in alcuni anni pesa molto sul risultato.
- **Soglie.** I valori 0,95 / 1,05 sono stati scelti confrontando poche alternative sul passato.
  Le differenze tra le alternative erano piccole, ma nulla garantisce che restino le migliori in futuro.

---

## File del progetto

| File | Contenuto |
|---|---|
| [`output/Report_Backtest_Completo.pdf`](output/Report_Backtest_Completo.pdf) | report unico con V1, V2 e V2 con scoperto: grafici, tabelle ed elenco delle operazioni |
| [`output/Backtest_CDX_S5TH.xlsx`](output/Backtest_CDX_S5TH.xlsx) | tutti i numeri del backtest, comprese le varianti provate |
| [`vug_top7_storici.csv`](vug_top7_storici.csv) | i primi 7 titoli di VUG anno per anno, dai report Vanguard alla SEC |
| `backtest_cdx_s5th.py` | programma che esegue il backtest |
| `report_pdf_completo.py` | programma che crea il PDF |

Per rifare il backtest con dati aggiornati:

```bash
pip install -r requirements.txt
python backtest_cdx_s5th.py Analisi_del_VIX_e_CDX.xlsx CARTELLA_PREZZI output
python report_pdf_completo.py output
```

`CARTELLA_PREZZI` deve contenere i prezzi giornalieri scaricati da Yahoo Finance (un file JSON per
titolo) e il file `eonia.csv` della Banca Centrale Europea.
