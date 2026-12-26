# Notwendig oder hinreichend: Lag es am Ausfall? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-notwendig-hinreichend-demo.streamlit.app/)**

Erstes Stück der Reihe zur **Ursachenzuschreibung** in der „Konzepte“-Reihe im Portfolio von [Sebastian Hanisch](https://sebastianhanisch.net) (Operations Research und Machine Learning). Alle Stücke der Reihe stellen dieselbe Leitfrage: **Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?** Hier geht es um die **Daten**.

An einem Tag mit Maschinenausfall wird ein Auftrag zu spät fertig. War der Ausfall dafür **notwendig**, wäre der Auftrag ohne ihn also pünktlich gewesen? Gefragt ist die **Wahrscheinlichkeit der Notwendigkeit (PN)**: unter den verspäteten Ausfalltagen der Anteil, der ohne Ausfall pünktlich gewesen wäre. Die Seite zeigt, welches Intervall Beobachtung, ein Versuch und beide zusammen für PN festlegen. Alle Modelle und Zahlen sind ausgedacht; keine Zahl ist eine Haftungs-, Rechts- oder Medizinaussage.

## Warum dieses Problem

„Wäre es ohne den Ausfall anders gekommen?“ ist eine Frage über denselben Tag in zwei Welten, und man sieht immer nur eine. Beobachtungsdaten allein legen PN nicht fest. Ein Versuch allein (Ausfall an zufälligen Tagen verhindern oder erzwingen) legt es beim selbstgewählten Fall im Allgemeinen auch nicht fest. Zusammen geben beide ein scharfes Intervall, das ein Punkt sein oder [0; 1] bleiben kann. Die Faustregel „Risikoverhältnis über 2, also mehr als die Hälfte“ hängt davon ab, **welches** Risikoverhältnis gemeint ist.

## Modell

Je Tag: Ursache X (1 = Ausfall), Ausgang Y (1 = Auftrag zu spät) und die **potentiellen Ausgänge** Y0 (spät ohne Ausfall) und Y1 (spät mit Ausfall); beobachtet wird Y = Y_X. Die Beobachtung gibt die Anteile a (Ausfall, spät), b (Ausfall, pünktlich), c (kein Ausfall, spät), d (kein Ausfall, pünktlich), der Versuch an **derselben Grundgesamtheit** p0 (spät ohne Ausfall) und p1 (spät mit Ausfall). Alle Anteile gelten ohne Stichprobenfehler; der **Fall** ist ein zufällig gezogener Tag mit Ausfall und verspätetem Auftrag, über den nichts weiter bekannt ist.

Zwei Datenquellen:

- **Maschinentag:** eine Maschine, sechs Aufträge in fester Reihenfolge, leerer Start, Bearbeitungsdauer 1, 2 oder 3 mit 0,3, 0,5 und 0,2. Ruhige Tage (Ankunft 0, 2, 4, 6, 8, 10) und volle Tage (0, 1, 3, 4, 6, 8); ein Ausfall legt die Maschine vor Auftrag 3 für eine einstellbare Zeit still. Die Ausfallrate ist je Tagestyp einstellbar; in der Voreinstellung ist sie an vollen Tagen höher (60 % gegen 10 %). Zu spät ist Auftrag 6, wenn seine Durchlaufzeit die Frist übersteigt. Der Ausfall hängt nicht an den Bearbeitungsdauern. Sind die Ausfallraten der beiden Tagestypen verschieden, ist der Tagestyp ein Confounder: Er wirkt über die Ankünfte auf das Verspätungsrisiko und bestimmt zugleich, wie oft die Maschine ausfällt. Das Modell legt nur die Randverteilungen je Welt fest, nicht, wie derselbe Tag in beiden Welten zusammenhängt; deshalb zeigt die Seite keine „wahre PN“.
- **Eigene Zahlen:** ganze Tage je 100 (Beobachtung und Versuch). So sind Fälle erreichbar, die der Maschinentag in den Reglergrenzen nicht liefert: Daten, die nicht zusammenpassen, PN als Punkt, das Intervall [0; 1] und eine widerlegte Monotonie.

Formeln, Voraussetzungen und Symboltabelle stehen im Expander **📐 Mathematische Formulierung** der App.

## Methodik

- **Schranken in exakten Brüchen** (`nuh_bounds.py`): Beobachtung plus Versuch nach Tian und Pearl; p1 kommt in der PN-Schranke nicht vor. Die Umschreibung auf die Ausfalltage, max(0, 1 − r0/r1) ≤ PN ≤ min(1, (1 − r0)/r1) mit r1 = a/(a+b) und r0 = (p0 − c)/(a+b), ist eine elementare Umformung.
- **Typentabellen** (`nuh_tables.py`): Bei festen Datenzahlen lässt sich unter den Ausfalltagen höchstens eine Zahl verstellen (wie viele mit und ohne Ausfall spät sind); Experiment 2 verstellt genau diese.
- **Maschinentag** (`nuh_scenario.py`): exakte Vorwärtsrechnung über die Verteilung der Fertigstellungszeit, ohne Zufall.
- **Stichprobentabelle** (`tools/nuh_make_frozen_samples.py`): exakte Zerlegung bis auf Gleitkomma, vorab gerechnet und als `nuh_frozen_samples.json` gespeichert; Gegenprobe durch Simulation mit dem eigenen SplitMix64-Generator.
- **Urteil:** „mehr als die Hälfte“, wenn die untere Schranke über 1/2 liegt, „höchstens die Hälfte“, wenn die obere höchstens 1/2 ist, sonst „offen“. „Knapp“ heißt: eine Schranke liegt höchstens 0,01 von 1/2. Angezeigte untere Schranken werden abgerundet, obere aufgerundet, auch beim Überfahren der Kurven. Ein PN-Punkt, der sich mit den gezeigten Stellen nur gerundet schreiben lässt, erscheint kaufmännisch gerundet mit „≈“ statt als Intervall. Verglichen wird in Brüchen.

Die Seite zieht keinen Zufall; deshalb gibt es weder Zufalls-Seed noch Zufalls-Knopf. Rechenaufwand je Seitenlauf: eine Vorwärtsrechnung über sechs Aufträge je Tagestyp und Welt, danach wenige Formeln und höchstens 202 Formelauswertungen für die zwei Kurven; die Rechnung ohne Diagramme brauchte im Median unter 10 ms (Richtwert von einem Entwicklungsrechner, nicht im Test).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind exakt gerechnet, außer den Stichprobenanteilen (exakt bis auf Gleitkomma). Die Spalte „Test“ nennt die Datei und den Test, der die Zahl nachrechnet.

| Frage | Befund | Test |
|---|---|---|
| Was legt **nur der Versuch** fest (Fall selbstgewählt)? | Ist über die Beobachtungstage nichts bekannt, gilt keine Zusatzannahme und ist 0 < p0 < 1 und p1 > 0, bleibt PN bei [0; 1]. Bei p0 = 0 ist PN = 1, bei p0 = 1 ist PN = 0. Mit bekanntem Anteil der Ausfalltage kann es enger sein: bei 90 % Ausfalltagen und p0 = p1 = 0,9 ist PN höchstens 1/8. Nur die Beobachtung lässt [0; 1]. | `test_oracle_typentabellen.py`: `test_nur_beobachtung_laesst_pn_bei_null_bis_eins`, `test_balken_nur_versuch_gegen_das_lineare_programm`, `test_mit_bekanntem_anteil_der_ausfalltage_ist_nur_versuch_enger`, `test_balken_nur_versuch_gegen_alle_tabellen_mit_unbekannter_beobachtung` |
| Engt Beobachtung **plus** Versuch immer ein? | Nein. Das Intervall ist genau dann [0; 1], wenn r1 ≤ r0 ≤ 1 − r1. Beispiel: 5 von 20 Ausfalltagen spät, 10 wären ohne Ausfall spät (Preset „Der Versuch engt nichts ein“). Ein Punkt ist es genau dann, wenn r0 gleich 0 oder 1 ist oder r1 = 1. | `test_claims.py`: `test_wann_das_intervall_null_bis_eins_oder_ein_punkt_ist` |
| **Hundert Tage** (20 Ausfalltage, 15 spät; ohne Ausfall 20 von 80 spät; Versuch: 30 ohne und 60 mit Ausfall von je 100 spät) | Risikoverhältnis der Beobachtung 3, des Versuchs 2, der Ausfalltage 3/2. PN in [1/3; 2/3], PS in [5/12; 3/4], PNS in [3/10; 11/20]. Die Fehlrechnung „Beobachtung wie ein Zufallsversuch“ gibt [2/3; 1], der Fall aus dem Versuch [1/2; 1], mit Monotonie ist PN = 1/3. Zwei Typentabellen mit denselben sechs Datenzahlen erreichen 1/3 und 2/3. | `test_handwerte.py`: `test_hundert_tage_von_hand`, `test_die_zwei_typentabellen_zu_denselben_daten` |
| Nur **p0** verstellt (Rest wie hundert Tage) | Zur Beobachtung passt p0 von 20 bis 40 von 100. PN: [1; 1] bei 20, [2/3; 1] bei 25, [1/3; 2/3] bei 30, [0; 1/3] bei 35, [0; 0] bei 40. „Mehr als die Hälfte“ bei 20 bis 27, „offen“ bei 28 bis 32, „höchstens die Hälfte“ bei 33 bis 40. Von 36 bis 40 widerlegen die Zahlen die Monotonie. | `test_handwerte.py`: `test_nur_eine_zahl_verstellt`, `test_schwellen_der_familie_um_p0` |
| Nur **p1** verstellt | p1 passt von 15 bis 95; das Risikoverhältnis des Versuchs läuft von 1/2 bis 19/6, PN bleibt **ohne Monotonieannahme** [1/3; 2/3]. PS, PNS und der Fall aus dem Versuch hängen an p1. Mit der Annahme widerlegt jedes p1 unter 35 die Zahlen. | `test_handwerte.py`: `test_p1_aendert_pn_nicht_aber_ps_und_den_anderen_fall` |
| Versuchs-Risikoverhältnis über 2, PN trotzdem klein? | 15 / 5 / 4 / 76 Tage beobachtet, im Versuch 18 ohne und 45 mit Ausfall spät: Risikoverhältnis der Beobachtung 15, des Versuchs 5/2, der Ausfalltage 15/14, PN in [1/15; 2/5]. | `test_handwerte.py`: `test_gegenbeispiel_versuchs_rr_ueber_zwei` |
| Wann sagt „über 2“ mehr als die Hälfte? | Unter **Exogenität** reicht ein Risikoverhältnis p1/p0 über 2 aus für PN > 1/2, nötig ist es nicht: p0 = 1/2, p1 = 3/5 (6/5) lässt PN = 1/6 und 5/6 zu. Nach Beobachtung plus Versuch gehört die Aussage dem Verhältnis der Ausfalltage: „mehr als die Hälfte“ genau dann, wenn r1/r0 > 2 oder r0 = 0, geprüft in allen 51 984 Reglerstellungen des Maschinentags und an 250 gezogenen Tabellen. | `test_handwerte.py`: `test_exogen_rr_ueber_zwei_reicht_aber_ist_nicht_noetig`; `test_claims.py`: `test_raster_des_maschinentags`; `test_oracle_typentabellen.py`: `test_r1_ueber_zwei_r0_genau_bei_urteil_ja`, `test_exogen_rr_ueber_zwei_erzwingt_pn_ueber_halb` |
| **Maschinentag, Voreinstellung** (30 % volle Tage, Ausfallrate 10 % ruhig und 60 % voll, Stillstand 2, Frist 3) | Beobachtung: 20,27 % Ausfall spät, 4,73 % Ausfall pünktlich, 16,56 % ohne Ausfall spät, 58,44 % ohne Ausfall pünktlich; Versuch p0 = 26,57 %, p1 = 69,19 %. Risikoverhältnisse 3,67 (Beobachtung), 2,60 (Versuch), 2,03 (Ausfalltage). PN aus Beobachtung plus Versuch **[0,5064; 0,7398]**: mehr als die Hälfte, **knapp** (Abstand 0,0064). Fehlrechnung [0,7276; 0,9610] (überlappt), mit Tagestyp [0,5064; 0,6626] (enger, Urteil gleich), Fall aus dem Versuch [0,615; 1], PS [0,553; 0,838], PNS [0,426; 0,640]. | `test_claims.py`: `test_voreinstellung_des_maschinentags` |
| Fall an bekanntem Tagestyp (Stillstand 2, Frist 3; hängt nicht an Anteil und Ausfallraten) | Ruhiger Tag: p0 = 0,1696, p1 = 0,6070, Versuchs-RR 3,58, PN [0,7205; 1]. Voller Tag: p0 = 0,4899, p1 = 0,8901, Versuchs-RR 1,82, PN [0,4496; 0,5731], also offen. | `test_claims.py`: `test_tagestafel_bei_stillstand_2_und_frist_3` |
| Weitere Presets | „Kurze Frist“ (Frist 2): richtig [0,292; 0,363], also höchstens die Hälfte; Fehlrechnung [0,458; 0,529], also offen; beide Intervalle haben keinen Wert gemeinsam. „Gleiche Ausfallraten“ (30 und 30 %): Fehlrechnung und richtige Rechnung sind gleich, [0,615; 1]. „Monotonie widerlegt“ (p0 = 38): [0; 0,134], die Zahlen erzwingen mindestens 3 % Tage, an denen der Ausfall pünktlich macht. | `test_claims.py`: `test_weitere_presets` |
| Was bringt der **Tagestyp** beim Fall, dessen Typ unbekannt ist? | Im Modell bewegt er die untere Schranke nie, weil der Ausfall an keinem Tagestyp das Verspätungsrisiko senkt (für alle 16 Paare aus Stillstand und Frist geprüft; dazu beide Gleichheitsregeln, für die untere und für die obere Schranke, an 400 gezogenen Schichtungen mit 2 oder 3 Schichten geprüft). **Zählung über das Reglerraster** (keine Häufigkeit): obere Schranke unverändert in 35 739 Stellungen, enger bei gleichem Urteil in 16 245, **Urteil geändert in 0** von 51 984. | `test_claims.py`: `test_raster_des_maschinentags`; `test_oracle_maschinentag.py`: `test_randrisiken_aufzaehlung_gleich_vorwaertsrechnung`; `test_oracle_typentabellen.py`: `test_schichtung_gegen_die_aufzaehlung_je_schicht` |
| Kann der Tagestyp bei anderen Daten entscheiden? | Ja. Die hundert Tage, aufgeteilt in 40 volle (Ausfall 11 spät / 1 pünktlich, ohne Ausfall 16 / 12, Versuch 25 und 30 spät) und 60 ruhige (4 / 4, 4 / 48, Versuch 5 und 30): voller Tag [2/11; 3/11], ruhiger Tag [3/4; 1], Typ unbekannt **[1/3; 7/15]**, aus „offen“ wird „höchstens die Hälfte“. | `test_oracle_typentabellen.py`: `test_hundert_tage_mit_tagestyp` |
| Und wenn der Tagestyp **des Falls** bekannt ist? | Dann ist es eine andere Frage. Zählung über das Reglerraster: am vollen Tag wird aus dem Gesamturteil „mehr als die Hälfte“ in 628 Stellungen „höchstens die Hälfte“, am ruhigen aus „höchstens die Hälfte“ in 5 250 Stellungen „mehr als die Hälfte“. | `test_claims.py`: `test_raster_des_maschinentags` |
| Beobachtung als Zufallsversuch behandeln | Im Maschinentag-Raster gibt die Fehlrechnung genau dann das richtige Intervall, wenn beide Ausfallraten gleich sind (2 736 Stellungen). „Knapp“ ist die richtige Rechnung in 2 162 der 51 984 Stellungen. | `test_claims.py`: `test_raster_des_maschinentags` |

**Anteile sind keine Stichprobe.** Wie oft sind die Stichprobenanteile, als exakte Anteile genommen, unverträglich (keine Typentabelle erzeugt genau diese sechs Zahlen), obwohl die wahren Anteile verträglich sind? Das widerlegt nicht das Modell, aus dem die Stichproben gezogen werden. Beobachtung mit n Tagen, Versuch mit je n Tagen ohne und mit Ausfall, alle drei unabhängig. Die ersten drei Zeilen zeigt auch die App; „unter 0,0001 %“ heißt nicht null.

| Anteile aus | anliegende Grenzen | n = 100 | n = 1 000 | n = 10 000 |
|---|---:|---:|---:|---:|
| Hundert Tage, p0 = 20 % | 1 | 46,5 % | 48,9 % | 49,6 % |
| Hundert Tage, p0 = 30 % | 0 | 10,1 % | 0,0001 % | unter 0,0001 % |
| Maschinentag, Voreinstellung | 0 | 4,4 % | unter 0,0001 % | unter 0,0001 % |
| Hundert Tage, p0 = 25 % | 0 | 18,4 % | 0,3374 % | unter 0,0001 % |
| 15 / 5 / 4 / 76, Versuch 18 und 45 | 0 | 12,9 % | 0,0433 % | unter 0,0001 % |
| 15 / 5 / 1 / 79, p0 = 1 %, p1 = 60 % | 1 | 34,6 % | 45,5 % | 48,6 % |
| Hundert Tage, p0 = 20 % und p1 = 15 % | 2 | 72,9 % | 75,5 % | 76,3 % |
| Hundert Tage, p0 = 20 % und p1 = 95 % | 2 | 70,7 % | 74,3 % | 75,4 % |
| 15 / 5 / 0 / 80, p0 = 0, p1 = 60 % | 1 | unter 0,0001 % | unter 0,0001 % | unter 0,0001 % |

Liegt genau eine Grenze mit einem Wert zwischen 0 und 1 an, geht der Anteil bei drei unabhängigen, gleich großen Stichproben mit wachsendem n gegen 1/2 (Begründung: Die verletzbare Differenz zweier Anteile wird symmetrisch um 0, die anderen Bedingungen halten mit wachsender Sicherheit; gerechnet nur bis n = 10 000). Davor kann er deutlich darunter liegen. Mit zwei anliegenden Grenzen liegt er in den gerechneten Beispielen über 70 %, bei einer Grenze ohne Streuung (c = p0 = 0) praktisch bei null. Test: `test_claims.py`: `test_stichprobentabelle_der_readme`. In `test_oracle_stichproben.py`: das Rechenwerkzeug gegen die volle Aufzählung (n = 12), die gespeicherten Werte gegen eine zweite Zerlegung (n = 100 und 1 000; für n = 10 000 gibt es in den Tests keinen zweiten exakten Rechenweg) und gegen die gespeicherte Simulation (100 000 Ziehungen je Zelle, Zufalls-Seed 90417). Neu gezogen wird im Testlauf nur eine Zelle (20 000 Ziehungen, Zufalls-Seed 7); die ganze Simulation zieht `tools/nuh_make_frozen_samples.py --check` neu.

## Ehrliche Grenzen

| Annahme | Was passiert, wenn sie verletzt ist |
|---|---|
| **Dieselbe Grundgesamtheit** | Beschreibt der Versuch andere Tage als die Beobachtung, gelten die Schranken nicht; passen die Zahlen gar nicht zusammen, meldet die Seite das. Passen sie zufällig zusammen, merkt sie es nicht. |
| **Der Versuch ist machbar** | Im Modell lässt sich der Ausfall an zufälligen Tagen verhindern oder erzwingen. In einem Betrieb geht das nur, soweit sich Ausfälle steuern lassen. |
| **Anteile ohne Stichprobenfehler** | Mit endlich vielen Tagen sind die Stichprobenanteile, als exakte Anteile genommen, manchmal unverträglich (Tabelle oben); Konfidenzintervalle für die Schranken sind nicht gebaut. |
| **Der Fall ist zufällig gezogen** | Wer mehr über den Tag weiß, fragt nach einer anderen Gruppe (Experiment 4). |
| **Urteil bei 1/2** | Eine Rechenschwelle, keine Rechts- oder Haftungsaussage. |

## Anzeigerundung

Weil die Seite untere Schranken abrundet und obere aufrundet, stehen manche Werte um eine Einheit der letzten Stelle anders da als kaufmännisch gerundet: Fall aus dem Versuch [0,615; 1] statt [0,616; 1], PS [0,553; 0,838] statt [0,554; 0,837], PNS [0,426; 0,640] statt [0,426; 0,639], Preset „Gleiche Ausfallraten“ [0,615; 1] statt [0,616; 1].

## Bewusst nicht enthalten

- **Mechanismen**, die festlegen, wie derselbe Tag in beiden Welten zusammenhängt (und damit eine „wahre PN“ des Maschinentags): Thema eines späteren Stücks der Reihe.
- **Zwischengrößen (Mediatoren):** Der naheliegende zweiwertige Zwischenschritt „Auftrag 6 beginnt mehr als eine Zeiteinheit nach seiner Ankunft“ vermittelt den Ausfall auf dem Maschinentag nicht vollständig: Am ruhigen Tag (Stillstand 2, Frist 3) ist der Auftrag ohne und mit Ausfall mit 0,0684 gegen 0,1316 spät, wenn er rechtzeitig beginnt, und mit 0,7695 gegen 0,8651, wenn er später beginnt (`test_oracle_maschinentag.py`: `test_ein_zweiwertiger_zwischenschritt_vermittelt_nicht_vollstaendig`). Andere Zwischengrößen sind nicht untersucht; ein eigenes Beispiel würde die Seite zu eng machen.
- **Stichproben-Regler, Simulation in der App und Konfidenzintervalle** für die Schranken; die Seite zeigt nur die feste Tabelle.
- **Quoten über zufällig gezogene Modelle** („wie oft ist die Faustregel falsch“): Sie hängen ganz an der Verteilung, aus der man zieht. Die Rasterzählungen oben sind keine Häufigkeiten aus einer Wirklichkeit.
- **Mehr als ein Tagestyp-Merkmal** oder mehr als zwei Typen im Maschinentag.
- **E-Wert, Haftung, medizinische Beispiele.**

## Abgrenzung

- [identifizierbarkeit-demo](https://github.com/sebastian-hanisch/identifizierbarkeit-demo): zwei Welten mit denselben Beobachtungsdaten und verschiedener **mittlerer** Wirkung, ohne Versuch. Hier ist der Versuch bekannt, und offen bleibt die Frage am **Einzelfall**.
- [sensitivitaet-demo](https://github.com/sebastian-hanisch/sensitivitaet-demo): E-Wert, also wie stark ein verborgener Confounder sein müsste. „Über 2“ ist hier eine Aussage über den Einzelfall bei bekannter Datenlage.
- [konfundierung-demo](https://github.com/sebastian-hanisch/konfundierung-demo), [backdoor-demo](https://github.com/sebastian-hanisch/backdoor-demo): wie ein Confounder wie der Tagestyp die **mittlere** Wirkung verzerrt und wie man ihn kontrolliert.
- Die **FAR** (Anteil, der auf die Ursache zurückgeht, 1 − p0/p1) ist erst unter Exogenität **und** Monotonie gleich PN; ohne Monotonie (bei Exogenität) ist max(0, 1 − p0/p1) nur die untere Schranke.

## Quellen

Die Spalte „Stufe“ sagt, wie weit die Quelle für die genannte Aussage gelesen wurde (Stellen am Original nachgelesen am 2026-12-26). Die Seite beansprucht nichts Neues.

| Aussage | Quelle | Stufe |
|---|---|---|
| Definitionen PN, PS, PNS; Schranken bei Beobachtung plus Versuch; Verträglichkeit; Monotonie widerlegbar; starke Exogenität (Def. 11, 12, Theorem 2) | Tian und Pearl (2000), https://ftp.cs.ucla.edu/pub/stat_ser/R271-A.pdf | im Wortlaut gelesen |
| „Risikoverhältnis über 2“ unter Exogenität hinreichend, nicht nötig | Tian und Pearl; Dawid, Musio und Fienberg, https://arxiv.org/pdf/1311.7513 | im Wortlaut gelesen |
| Schichtung nach einer beim Fall unbekannten Kovariate; §15.3: nie breiter und wann sich eine Schranke nicht verschiebt (dort mit Back-door-Annahme; die Übertragung auf r1z und r0z je Tagestyp ist eine eigene Umschreibung) | Dawid und Musio, https://arxiv.org/pdf/2104.00119 | §15.2 und §15.3 im Wortlaut gelesen |

Ein Zahlenbeispiel aus der Originalarbeit ist nicht als Test nachgerechnet (offen).

## Tests

`pytest tests/` führt **292 Tests** aus.

- **Orakel mit zweitem Rechenweg:** Aufzählung ganzzahliger Typentabellen (alle 19 448 Tabellen mit 10 Tagen und eine schnelle Aufzählung für 100 Tage) gegen Schranken, Verträglichkeit, Monotonie und Punktfälle; lineare Programme (HiGHS) gegen die PN-Schranken, den Balken „nur Versuch“ und den Tagestyp; Aufzählung aller 729 Dauerfolgen gegen die Vorwärtsrechnung (16 Paare aus Stillstand und Frist); Aufzählung je Schicht gegen die Schichtungsregeln; volle Aufzählung und scipy gegen die Stichprobentabelle.
- **Verdikte:** Die Verdikt-Texte werden gegen eine unabhängig gerechnete Wahrheit geprüft. Im Maschinentag in allen 51 984 Reglerstellungen (die Wahrheit wird dort nicht aufgezählt, sondern aus den beiden Rändern der Überschneidung neu gerechnet; Experiment 2 je Stellung an einer von drei Reglerlagen; die Zeile zum Monotonie-Kästchen nur an 64 Stellungen). Mit eigenen Zahlen gegen die Aufzählung der Typentabellen in allen 34 606 Eingaben mit Vielfachen von 10 Tagen und an 1 520 zufälligen und Rand-Eingaben mit ganzen Tagen (Experiment 2 an bis zu drei Reglerlagen). Nicht abgedeckt sind die übrigen Eingaben mit ganzen Tagen.
- **Handwerte** (Brüche gleich Brüche, dazu die Anzeige von PN-Punkten und die Werte beim Überfahren der Kurven), **Claims** (diese README), **App** (AppTest über alle Presets, jeden Regler am Minimum und Maximum je Datenquelle, alle 32 Ecken des Maschinentags, Permalink, ausblendbare Regler), **Layout**, **PDF**, **Footer**, **Laufzeit-Importe** und **Kopien**.

Übergang zum nächsten Stück der Reihe: Am ruhigen Tag (Auftrag 6, Stillstand 2, Frist 3) gibt dieselbe Dauer je Auftrag in beiden Welten genau die untere Schranke 0,7205 (`test_oracle_maschinentag.py`: `test_uebergang_ruhiger_tag_auftrag_6_gemeinsame_dauern`).

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-Oberfläche |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `nuh_bounds.py` | Schranken, Verträglichkeit, Monotonie, Risikoverhältnisse, Tagestyp |
| `nuh_constants.py` | Regler-Grenzen, Maschinentag, Farben, Presets |
| `nuh_evaluation.py` | Analyse und Verdikte als reine Funktionen |
| `nuh_format.py` | Anzeigeformate (Rundung nach außen) |
| `nuh_frozen_samples.json` | vorgerechnete Stichprobentabelle |
| `nuh_layout.py` | fester Kopf |
| `nuh_pdf_export.py` | PDF-Bericht (fpdf2) |
| `nuh_presets.py` | Permalink, Presets, Zustand ausblendbarer Regler |
| `nuh_rng.py` | SplitMix64 (nur für Simulationsprobe und Tests) |
| `nuh_scenario.py` | Datenquellen: Maschinentag und eigene Zahlen |
| `nuh_tables.py` | Typentabellen und Kartenanteile |
| `nuh_texts.py` | längere Texte und Formelblöcke |
| `nuh_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `requirements.txt` | Laufzeit-Bibliotheken |
| `requirements-dev.txt` | Laufzeit plus pytest, numpy, scipy |
| `tools/nuh_make_frozen_samples.py` | rechnet die Stichprobentabelle (`--check` vergleicht) |
| `tests/` | Tests (siehe oben); `oracle_tools.py` zählt Typentabellen ohne die Formeln der Demo auf |

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt`, dann `pytest tests/ -v`. Die Stichprobentabelle neu prüfen: `python tools/nuh_make_frozen_samples.py --check`.

Gebaut mit Streamlit, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Ursachenzuschreibung: Ausfall bis Extremjahr](https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html).
