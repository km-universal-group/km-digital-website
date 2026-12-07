# Datenmodell und Import
**SIMULIERTE DATEN – keine realen Ergebnisse.** März–Oktober 2027, Wochenblöcke je Monat (1–7, 8–14, 15–21, 22–28, 29–Monatsende). Kein Wochenblock überschreitet eine Monatsgrenze. Je Block sieben Kanalzeilen; ISO-Woche ist nicht die Aggregationseinheit. 280 Zeilen. [CSV](data-SIMULIERT.csv), [Browser-Daten](data-SIMULIERT.js), [Generator](generation.js).
## Generierung
Monatliche Paid-Budgets exakt aus D09. Synthetische CPC, Expositions-/Klickraten, Conversionraten, Saisonfaktoren und CRM-Zugänge in generation.js; keine gemessenen oder externen Werte. Klicks = gerundetes Budget/CPC bei Paid; sonst angenommene Zugänge × Saisonfaktor. Expositionen = Klicks/angenommene CTR, Direkt unbekannt. Leads sind disjunkte synthetische Ereignisse, Wochenverteilung mit deterministischen Gewichten und grössten Resten, damit Monatssummen erhalten bleiben. Offline-Service und Care-Abgänge Direkt zugeordnet, DOI-Abgänge E-Mail. Verträge werden als verzögerte CRM-Resultate modelliert, nicht als Klicks desselben Zeitblocks. Ausgangsbestände 310 Care und 2400 DOI am 1. März als Annahme aus Briefwerten 2025, keine Entwicklung 2026 modelliert. Alle Daten sind synthetisch, unabhängig von D09-Prognose-Spannen; keine Modellgüte behauptet.
## Schema
| Feld | Typ / Einheit | Ursprung bei späterer echter Integration |
|---|---|---|
| status | Text SIMULIERT | Demo bleibt simuliert; für echte Daten separate freigegebene Version |
| start,end | YYYY-MM-DD inkl., Monatsblock | Kalender, Europe/Zurich |
| channel | google/meta/linkedin/social/seo/email/direct | normalisierte Quelle |
| impressions | nichtnegative Ganzzahl oder leer für Direkt | Plattform-Ausspielungen, GSC, Mail-Zustellungen |
| clicks | Ganzzahl | Plattformklicks, GSC, Mail, Direkt-Zugänge |
| spend_rappen | Ganzzahl CHF-Rappen | tatsächliche Medienkosten, organisch 0 |
| leads | Ganzzahl | CRM dedupliziert, Summe der vier Kategorien |
| test_ride,service_online | Ganzzahl | bestätigte eindeutige Buchung |
| service_offline | Ganzzahl | Werkstattkalender, Direkt |
| b2b_leads,calls | Ganzzahl | CRM, Telefon >60s |
| care_add,care_cancel | Ganzzahl | CRM Abo-Ereignisse |
| b2b_contracts | Ganzzahl | neu unterzeichnete Arbeitgeberverträge |
| doi_add,doi_remove | Ganzzahl | DOI/Suppression |
| downloads | Ganzzahl | erfolgreicher Leadmagnetabruf |

## Importanleitung (keine echten Exporte eingespielt)
1. GL genehmigt Zwecke, Zugriffe, Anbieter und Löschfristen. Export ohne Namen, E-Mail-Adressen, Telefonnummern, Freitext. Im CRM vor Aggregation Lead-ID deduplizieren und einen Kanal zuordnen; keine Plattform-Conversions addieren.
2. Google/Meta/LinkedIn: Kosten in CHF-Rappen, Klicks/Impressionen; SEO GSC-Klicks/Impressionen, Social-Plattformen und E-Mail-Zustellungen/Klicks, GA4 Direkt-Zugänge. Kanaldefinitionen und Zeitzonen dokumentieren. Buchungs-/CRM-Exporte für bestätigte Ereignisse und Bestände. Offline-Service separat.
3. Tabellen lokal auf Monatsblöcke aggregieren. Nicht verfügbare Exposition bei Direkt leer lassen; andere fehlende Werte nicht stillschweigend zu null machen, sondern Quelle vervollständigen oder Bericht blockieren. Prüfen: keine doppelten (start,end,channel), sieben Zeilen je Block, keine negativen Zahlen, Leads = vier Kategorien, Monatssummen mit Quellsystem, keine Personendaten.
4. In einer separaten Arbeitskopie CSV nach obigem Schema vorbereiten. Die Demo bietet einen lokalen CSV-Import für **simulierte** Testdateien dieses Schemas. Echte Daten dürfen nicht als SIMULIERT importiert oder umetikettiert werden: vor produktiver Nutzung separate Version mit ehrlicher Kennzeichnung, konfigurierbaren Anfangsbeständen, zulässigem Zeitraum und Datenschutz-Freigabe erstellen. Für eine weitere synthetische Stichprobe die CSV lokal wählen; Daten bleiben im Speicher und werden nicht übertragen.
5. Nach Import Summen und drei CPL-/Quotenbeispiele gegen Rohdaten abgleichen. Export lokal testen, keine automatische Speicherung. Für produktive Daten Z7/Z8 separat erheben; dieser Datensatz enthält sie nicht. Das Demo-Dashboard bleibt als Portfolio unverändert.

Reproduktion: `node D14/generation.js` schreibt CSV und JS mit identischer Generierungslogik. Keine Server- oder Datenbankabhängigkeit. Alle Bestands- und KPI-Definitionen siehe D13.

## V2 zusätzliche Felder und Kalibrierung

Probefahrten werden mit einem Faktor 0.60 gegenüber der ursprünglichen synthetischen Rate kalibriert; das Szenario liegt damit näher am Briefziel 680 und Ausgangswert 520. Keine statistische Prognose. Zusätzliche Ganzzahlfelder: reach, engagements, saves, link_clicks (Meta und organische Social-Kanäle), email_opens, email_clicks (E-Mail). Für nicht zutreffende Kanäle 0 als Schemawert, UI zeigt nicht anwendbare Werte als Strich. Reichweite über Zeitblöcke nicht dedupliziert; E-Mail-Öffnungen sind ein synthetischer Proxy. Export und Import verwenden das erweiterte Schema. Servicequote im einzelnen Kanal ohne Offline-Nenner nicht verfügbar.

## V3 Unterziel-Szenario
[data-Unterziel-SIMULIERT.csv](data-Unterziel-SIMULIERT.csv) ist eine zweite synthetische CSV mit exakt demselben Schema und 280 Zeilen. Positive Zugänge 20% tiefer, Kosten und Abgänge unverändert. Import in D14/index.html möglich, Reset lädt die Basis. Generierung in scripts/v3_revision.py; keine externen Daten. Monatsbericht enthält die Gegenüberstellung.
