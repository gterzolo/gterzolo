# Strategia CDX Z-score + S5TH

Una strategia semplice che decide **una volta a settimana** se stare investiti in azioni oppure
uscire dal mercato. Lo scopo è evitare la parte peggiore dei crolli di borsa senza rinunciare ai
rialzi.

Esistono tre versioni. Le regole sono quasi le stesse e cambiano solo in due punti: le soglie e cosa
si fa quando si esce.

| Versione | In breve | Rendimento annuo | Perdita massima | 100 € diventano |
|---|---|---|---|---|
| **V1 con XEON** | soglie 0,95 / 1,05 sovrapposte, fuori = monetario | 17,1% | −21,5% | 2.518 € |
| **V2 con XEON** | soglie 0,95 / 1,05 con zona neutra, fuori = monetario | 17,4% | −21,5% | 2.627 € |
| **V2 con scoperto** | come V2, ma fuori = vendita allo scoperto | **21,1%** | −24,1% | **4.992 €** |
| *Sempre investiti* | *per confronto* | *14,7%* | *−48,7%* | *1.632 €* |

Backtest dal giugno 2006 al novembre 2026, in euro. Il report completo, con grafici, tabelle ed
elenco di tutte le operazioni, è in
[`output/Report_Backtest_Completo.pdf`](output/Report_Backtest_Completo.pdf).

> Sono risultati simulati sul passato, senza costi né tasse. Non garantiscono i risultati futuri e
> non sono una consulenza finanziaria.

**Quale scegliere?**
- **V2 con XEON** è la più semplice e la più tranquilla: quando si esce i soldi stanno nel monetario.
  È quella consigliata per iniziare.
- **V2 con scoperto** rende di più, ma quando si esce si scommette sul ribasso. Se la borsa invece
  sale, si perde. Richiede strumenti e un'esperienza in più.
- **V1** dà risultati quasi identici alla V2 ma fa più operazioni (67 invece di 56 in 20 anni). Non ha
  vantaggi: è riportata solo per confronto.

---

## 1. L'idea in due righe

- Quando il **mercato del credito è tranquillo** si sta investiti in azioni (Asset 1).
- Quando il **mercato del credito si agita** si esce: nel monetario XEON, oppure allo scoperto.

Il mercato del credito di solito si accorge dei problemi prima della borsa. Per misurarlo si usa
il **CDX**, un indice del costo dell'assicurazione contro il fallimento delle aziende americane:
quando sale in fretta, gli investitori hanno paura.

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
- Z-score **sopra 1**: il CDX è salito molto più del solito, quindi c'è tensione.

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

| Versione | Cosa si fa |
|---|---|
| V1 e V2 con XEON | 100% in **XEON** (Xtrackers EUR Overnight Rate Swap), un monetario in euro |
| V2 con scoperto | **vendita allo scoperto** di tutto l'Asset 1 per il 100% del capitale; il capitale resta in XEON come garanzia |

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

Ci sono tre posizioni possibili:

| Posizione | V1 e V2 con XEON | V2 con scoperto |
|---|---|---|
| **DENTRO** | 100% Asset 1 | 100% Asset 1 |
| **FUORI** | 100% XEON | −100% Asset 1 allo scoperto, capitale in XEON |
| **METÀ** | 50% Asset 1 + 50% XEON | 50% Asset 1 + 50% XEON (lo scoperto si chiude) |

### Regole della V2 (con XEON o con scoperto)

| Se sei… | e succede che… | allora… |
|---|---|---|
| DENTRO | Z-score **sopra 1,05** | **esci** → FUORI |
| FUORI | S5TH **sotto 20** | **rientra a metà** → METÀ |
| FUORI o METÀ | Z-score **sotto 0,95** | **rientra del tutto** → DENTRO |
| qualsiasi | Z-score **tra 0,95 e 1,05** | **non fai nulla** |

```
            Z > 1,05                    S5TH < 20
  DENTRO ─────────────▶  FUORI  ─────────────────▶  METÀ
    ▲                      │                          │
    │      Z < 0,95        │         Z < 0,95         │
    └──────────────────────┴──────────────────────────┘
```

La fascia tra 0,95 e 1,05 è una **zona neutra**: serve a non entrare e uscire di continuo quando lo
Z-score oscilla intorno a 1. Quando sei a METÀ, un nuovo S5TH sotto 20 non cambia nulla: resti a metà
finché lo Z-score non scende sotto 0,95.

### Regole della V1

Uguali alla V2, ma con le soglie **invertite**: si esce con Z-score **sopra 0,95** e si rientra con
Z-score **sotto 1,05**. Tra 0,95 e 1,05 valgono entrambe le condizioni: se sei dentro esci, se sei
fuori rientri. In quella fascia la posizione può quindi cambiare ogni settimana, e per questo la V1
fa più operazioni senza rendere di più.

---

## 5. La routine settimanale

**Venerdì (o nel weekend): controlla**

1. Aggiorna il valore del CDX nel foglio Dati (colonna D) e leggi lo **Z-score** (colonna P).
2. Se sei FUORI, guarda anche l'**S5TH**: è sotto 20?
3. Applica la tabella delle regole e decidi se cambiare posizione.

**Lunedì: esegui**

4. Se c'è da cambiare posizione, fai gli ordini **all'apertura di lunedì**.
5. Se non c'è niente da fare, non fai niente. Succede nella maggior parte delle settimane: la V2
   cambia posizione circa 3 volte all'anno.

**Primo lunedì di gennaio: ribilancia**

6. Se sei DENTRO o a METÀ, riporta l'Asset 1 ai pesi di partenza (10 / 33 / 4 / 40 / 10 / 3):
   vendi un po' di ciò che è cresciuto troppo e compra ciò che è rimasto indietro.
7. Aggiorna la lista dei 7 titoli di VUG: vendi quelli usciti e compra quelli entrati.

Anche **ogni volta che rientri** compri l'Asset 1 direttamente con i pesi di partenza.

---

## 6. Come iniziare oggi

1. **Guarda l'ultimo Z-score** nel foglio Dati e stabilisci la posizione della strategia.
   - Al 27/11/2026 lo Z-score è **1,66**: tutte e tre le versioni sono **FUORI** dal 19/10/2026.
2. **Mettiti nella stessa posizione della strategia**, non in quella che preferisci:
   - **con XEON:** metti il capitale in XEON;
   - **con scoperto:** metti il capitale in XEON e apri lo scoperto sull'Asset 1 per un valore pari al
     capitale;
   - se la strategia fosse DENTRO, compreresti l'Asset 1 con i pesi della tabella; se fosse a METÀ,
     metà Asset 1 e metà XEON.
3. **Da quel momento segui solo la routine settimanale.**

**Versamenti e prelievi.** I soldi nuovi seguono la posizione del momento: se sei FUORI vanno in XEON
(e, nella versione con scoperto, si aumenta lo scoperto della stessa cifra); se sei DENTRO vanno
nell'Asset 1 con i pesi di partenza, così servono anche a ribilanciare.

---

## 7. La versione con scoperto in pratica

Vendere allo scoperto significa guadagnare quando un titolo scende e perdere quando sale.

- **Come si fa.** Da un conto italiano di solito non si vendono allo scoperto direttamente i titoli,
  ma si usano futures (per esempio sul Nasdaq 100), CFD o ETF "short". Ognuno ha costi e rischi
  propri: per esempio gli ETF short giornalieri perdono valore nel tempo se il mercato oscilla.
- **Non tutto è facile da coprire.** Per il Nasdaq 100 e l'S&P 500 ci sono futures molto liquidi;
  per i 7 titoli di VUG, per EXUS o per il Bitcoin trovare uno strumento adatto è più complicato.
- **Funziona nei crolli, perde nei falsi allarmi.** Su 24 uscite lo scoperto ha guadagnato 12 volte.
  Il guadagno viene quasi tutto da pochi grandi ribassi (2008, fine 2018, 2020, 2022, 2025). La
  perdita peggiore in una singola uscita è stata −9,7%, durante il falso allarme di
  dicembre 2014–febbraio 2015.
- **La perdita non ha un limite.** Se la borsa sale molto mentre sei allo scoperto, perdi.
- **Il backtest non conta** il costo del prestito dei titoli venduti allo scoperto, che per il Bitcoin
  può essere alto.

---

## 8. Esempi dal passato

| | V1 con XEON | V2 con XEON | V2 con scoperto | Sempre investiti |
|---|---|---|---|---|
| 2008, crisi finanziaria | −5,9% | −5,9% | **+22,8%** | −37,9% |
| 2020, Covid | +34,3% | +34,3% | **+62,6%** | +23,8% |
| 2022, ribassi | −5,2% | −5,2% | **+19,3%** | −20,0% |

**Covid, 2020 (V2)**
- 27/02/2020: lo Z-score sale a 1,30 → lunedì 02/03 si esce.
- 12/03/2020: la borsa crolla e l'S5TH scende sotto 20 → lunedì 16/03 si rientra a metà, vicino ai
  minimi.
- 04/06/2020: lo Z-score torna a 0,52 → lunedì 08/06 si rientra del tutto.

**Falso allarme, ottobre 2026 (V2)**
- 02/10: Z-score 1,11 → si esce. 09/10: Z-score 0,73 → si rientra. 16/10: Z-score 1,56 → si esce di
  nuovo.
- Capita: a volte la strategia esce e rientra a breve distanza. Con XEON il costo è piccolo; con lo
  scoperto si può perdere qualche punto.

---

## 9. Cose da sapere prima di iniziare

- **Disciplina.** La strategia funziona solo se si seguono le regole sempre, anche quando sembrano
  sbagliate: uscire mentre la borsa sale, o rientrare mentre crolla.
- **Si perde ancora.** La perdita massima nel backtest è stata −21,5% con XEON e −24,1% con lo
  scoperto, e ci sono anni negativi. La strategia riduce i crolli, non li elimina.
- **A volte si resta indietro.** In alcuni anni tranquilli (per esempio 2014, 2015, 2023) restare
  sempre investiti ha reso di più, perché la strategia era uscita per un allarme che non si è
  concretizzato.
- **Costi e tasse.** Il backtest non li considera. Con circa 3 operazioni all'anno sono contenuti, ma
  ogni uscita fa pagare le tasse sui guadagni realizzati.
- **Bitcoin.** Il 3% in Bitcoin è volatile e in alcuni anni pesa molto sul risultato.
- **Soglie.** I valori 0,95 / 1,05 sono stati scelti confrontando poche alternative sul passato. Le
  differenze tra le alternative erano piccole, ma nulla garantisce che restino le migliori in futuro.

---

## File del progetto

| File | Contenuto |
|---|---|
| [`output/Report_Backtest_Completo.pdf`](output/Report_Backtest_Completo.pdf) | report con le tre versioni: grafici, tabelle ed elenco delle operazioni |
| [`output/Backtest_CDX_S5TH.xlsx`](output/Backtest_CDX_S5TH.xlsx) | tutti i numeri del backtest, comprese le varianti provate |
| [`vug_top7_storici.csv`](vug_top7_storici.csv) | i primi 7 titoli di VUG anno per anno, dai report Vanguard depositati alla SEC |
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
