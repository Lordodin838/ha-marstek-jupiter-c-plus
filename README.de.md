<p align="center">
  <img src="https://raw.githubusercontent.com/Lordodin838/ha-marstek-jupiter-c-plus/main/custom_components/marstek_jupiter/brand/icon@2x.png" alt="Logo" width="112">
</p>

<h1 align="center">Marstek Jupiter C+</h1>

<p align="center">
  Lokale Home-Assistant-Integration für den Marstek Jupiter C+<br>
  über Modbus TCP (Elfin EW11 / EE11)
</p>

<p align="center">
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/releases"><img src="https://img.shields.io/github/v/release/Lordodin838/ha-marstek-jupiter-c-plus?label=Version" alt="Version"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Default-41BDF5" alt="HACS"></a>
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Lordodin838/ha-marstek-jupiter-c-plus/validate.yml?label=Tests" alt="Tests"></a>
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/custom_components/marstek_jupiter/quality_scale.yaml"><img src="https://img.shields.io/badge/Quality_Scale-Platinum-7FB8C8" alt="Quality Scale: Platinum"></a>
</p>

<p align="center">
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/README.md">🇬🇧 English</a> · <b>🇩🇪 Deutsch</b>
</p>

---

## Auf einen Blick

- ✅ **Einrichtung über die Oberfläche** – keine YAML, keine Cloud, keine
  Zusatzpakete
- ⚡ **Leistung, Ladezustand und Netz alle 10 s** – aus *einer* Anfrage,
  also aus demselben Augenblick
- 🔋 **Energiezähler fürs Energie-Dashboard** – PV, Batterie geladen und
  entladen, ohne Riemann-Helfer
- 🛡️ **Robust gegen die Eigenheiten des Elfin** – verirrte und
  verspätete Antworten werden erkannt und verworfen
- 🧾 **Fehlercode im Klartext** – als Meldung unter *Reparaturen* und als Ereignis für Push-Nachrichten
- 🔁 **Umstieg von YAML** – wie Entity-IDs und Verlauf erhalten bleiben,
  steht im Abschnitt zur Migration weiter unten

Getestet mit Firmware 143.39.213.110 (davor 142.37.213.110), Gerätetyp Jupiter C 800 W – siehe
*Unterstützte Geräte*.

---

## Wofür

- **Energie-Dashboard:** PV-Ertrag, Batterie geladen und entladen und
  Ladezustand ohne eigene Helfer.
- **Überschuss nutzen:** Ladezustand und Netzleistung alle 10 s, aus
  derselben Abfrage – als Auslöser für Verbraucher, die bei vollem
  Speicher laufen sollen.
- **Bescheid wissen, wenn etwas nicht stimmt:** Fehlercode als Meldung
  unter *Reparaturen* und als Ereignis für Push-Nachrichten.
- **Akku beobachten:** Zellspannung höchste und niedrigste Zelle und ihre
  Differenz – eine wachsende Differenz zeigt eine alternde Zelle lange,
  bevor die Kapazität sichtbar nachlässt.
- **Firmware-Updates nachvollziehen:** Registerabzug vorher und nachher
  (Dienst `register_dump`) – Marstek veröffentlicht keine Änderungslisten.

---

## Unterstützte Geräte

| | Stand |
|---|---|
| Jupiter C 800 W | getestet, Firmware 143.39.213.110 und 142.37.213.110 |
| Jupiter C 600 W / 1000 W, Jupiter E 600 W / 800 W / 1000 W | erkannt am Gerätetyp, nicht getestet |
| Umsetzer Elfin EE11C (LAN) | getestet, Einstellungen siehe *Installation* |
| Umsetzer Elfin EW11 (WLAN) | gleiche Modbus-TCP-Funktion, nicht getestet |
| Venus-Serie und andere Marstek-Speicher | nicht unterstützt, andere Registerkarte |

Die Registerkarte stammt aus Messungen an einem Gerät. Andere Modelle der
Jupiter-Reihe melden ihren Typ im selben Register und sollten dieselbe
Karte haben – Rückmeldungen dazu gern als
[Issue](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues).

---

## Installation

**Über HACS**

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Lordodin838&repository=ha-marstek-jupiter-c-plus&category=integration)

1. HACS öffnen – ab Home Assistant 2026.11 eingebaut als
   *Einstellungen → Marketplace* – und nach *Marstek Jupiter C+* suchen,
   oder den Button oben verwenden
2. *Herunterladen* und Home Assistant neu starten
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen →
   Marstek Jupiter C+*
4. Daten des Umsetzers eingeben – fertig

| Feld | Standard | Bedeutung |
|---|---|---|
| IP-Adresse | – | Adresse des Elfin-Umsetzers (im Router fest vergeben) |
| Port | 502 | Modbus-TCP-Port, wie im Elfin eingestellt |
| Modbus-Adresse des Geräts | 1 | Adresse des Jupiter am RS485-Bus |

Bei der Einrichtung liest die Integration das Gerät einmal zur Probe;
ist der Umsetzer nicht erreichbar oder schon belegt, erscheint *Keine
Antwort*. Das Gerät wird über seine MAC-Adresse erkannt: Es lässt sich
nicht doppelt einrichten, und ein erneutes Hinzufügen mit neuer
IP-Adresse aktualisiert den bestehenden Eintrag.

Neue Versionen meldet Home Assistant danach von selbst unter
*Einstellungen → Updates*.

> Früher unter *Benutzerdefinierte Repositories* eingetragen? Die
> Integration steht jetzt in der HACS-Standardliste – den Eintrag kannst
> du entfernen, die installierte Integration bleibt erhalten.

**Einstellungen des Elfin**

| Einstellung | Wert |
|---|---|
| Serielle Schnittstelle | 115200 Bd, 8 / None / 1 |
| Protokoll | Modbus |
| Flow Control | Half Duplex |
| CLI | Disabled |
| Netzwerk | TCP Server, Port 502, Route UART |

> ⚠️ Der Umsetzer verträgt **nur eine Verbindung**. Kein zweites
> Programm und kein zweites Modbus-Paket parallel betreiben.

<details>
<summary><b>Installation von Hand</b></summary>

`marstek_jupiter.zip` aus dem
[neuesten Release](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/releases/latest)
herunterladen, den Ordner `config/custom_components/marstek_jupiter/`
anlegen und das ZIP dort hinein entpacken – die Dateien liegen im Archiv
direkt, ohne Unterordner. Danach neu starten.

**Der Ordner muss exakt `marstek_jupiter` heißen.** Home Assistant
findet die Entitätsnamen über den Ordnernamen, nicht über die
`manifest.json`. Heißt er anders – etwa `Marstek Jupiter C+` nach dem
Entpacken –, laufen zwar alle Werte, aber jede Entität heißt wie das
Gerät und bekommt eine ID wie `sensor.marstek_jupiter_c_15`. Die
Integration schreibt in diesem Fall eine Warnung ins Protokoll. Über
HACS installiert kann das nicht passieren.

</details>

---

## Entitäten

47 Entitäten am Gerät „Marstek Jupiter C+". Jede lässt sich in der
Oberfläche umbenennen.

**Leistung und Batterie** · alle 10 s

| Entität | Einheit |
|---|---|
| PV1–4 Leistung | W |
| PV1–4 Spannung | V |
| PV1–4 Strom | A |
| PV Gesamtleistung | W |
| Netzleistung ¹ | W |
| Batterieleistung (berechnet) ² | W |
| Batterie Lade- / Entladeleistung ³ | W |
| Ladezustand | % |
| Batteriespannung | V |
| Temperatur ⁴ | °C |

¹ positiv = Abgabe, negativ = Bezug<br>
² PV − Netzleistung; positiv = laden, negativ = entladen<br>
³ aus ² aufgeteilt, jeweils nur positiv – Ladeleistung beim Laden, Entladeleistung beim Entladen<br>
⁴ Temperatur im Gerät, folgt der Umgebung; −30 bis 70 °C

**Energie** · für das Energie-Dashboard

| Entität | Quelle | Einheit |
|---|---|---|
| PV Energie | aufsummiert | kWh |
| Batterie geladen | aufsummiert | kWh |
| Batterie entladen | aufsummiert | kWh |
| Tages- / Monatsertrag | Gerätezähler | kWh |
| Tages- / Monatseinspeisung | Gerätezähler | kWh |

**Zellen** · alle 60 s

| Entität | Einheit |
|---|---|
| Zellspannung max / min | V |
| Zellspannungs-Differenz | mV |

Unter 50 mV Differenz ist ein gesunder Pack, über 100 mV läuft eine
Zelle davon.

**Status und Diagnose**

| Entität | Takt |
|---|---|
| Fehlercode, Fehlercode Klartext | 60 s |
| PV1–4 Status, Wechselrichter Status | 300 s |
| EMS-, INV-, MPPT-, BMS-, Display-Version | 60 s |
| Geräte-ID, Gerätetyp | 60 s |
| MAC-Adresse, Kommunikationsmodul-Firmware | 1 h |

Standardmäßig abgeschaltet: *Geräte-ID*, *Gerätetyp (Code)* und
*MAC-Adresse*.

<details>
<summary><b>Registerkarte</b></summary>

| Register | Inhalt |
|---|---|
| `0x0001`–`0x000C` | PV1–4 je Spannung, Strom, Leistung |
| `0x000D` | Netzleistung, **int16** |
| `0x000E` | Temperatur, **int16** |
| `0x000F` | Batteriespannung |
| `0x0010` | Ladezustand |
| `0x0011` | Fehlercode (dezimal, Handbuch hexadezimal) |
| `0x0013`–`0x001A` | Tages-/Monatsertrag, Tages-/Monatseinspeisung, uint32 |
| `0x001B` | Geräte-ID |
| `0x001C`–`0x001F`, `0x0022` | EMS, INV, MPPT, BMS, Display |
| `0x0020` / `0x0021` | Zellspannung max / min |
| `0x0025` | Gerätetyp |
| `0x1004`–`0x1008` | PV1–4 Status, Wechselrichter Status |
| `0x1100`–`0x1105` | MAC-Adresse, ASCII |
| `0x1200`–`0x1205` | Firmware Kommunikationsmodul, ASCII |

Mitgelesen, aber ohne eigene Entität: `0x0012`, `0x0023`, `0x0024` und
die Statusflags `0x1000`–`0x1003`, `0x1009`, `0x100A`. Wer sie
untersuchen will, nimmt die Dienste unten.

Gar nicht gelesen: `0x0026`–`0x002A`. Es gibt sie – der Datenblock reicht
lückenlos bis `0x002A` –, aber `0x0026`–`0x0029` antworten erst nach rund
3,6 s, und ihre Bedeutung ist unbekannt.

**Was das Gerät nicht liefert:** kein Register für die
DC-Batterieleistung (`0x000E` ist es nicht), keines für die Entladetiefe
keine Einzelspannungen der 16 Zellen.
`0x4000`–`0x43FF` ist write-only. Diese Integration schreibt nicht ins
Gerät.

</details>

---

## Energie-Dashboard

| Bereich | Entität |
|---|---|
| Solar | PV Energie |
| Batterie – in die Batterie | Batterie geladen |
| Batterie – aus der Batterie | Batterie entladen |
| Batterie – Ladezustand | Ladezustand |

Die drei Zähler summiert die Integration selbst aus den 10-s-Werten. Sie
zählt nur Runden, in denen die Leistungen frisch gelesen wurden; fällt
die Verbindung länger als 60 s aus, wird die Lücke nicht hochgerechnet.
Der Stand überlebt Neustarts. „Geladen“ enthält die Wandlungsverluste
(rund 6 %).

---

## Fehlermeldungen

Meldet das Gerät einen Fehlercode, zeigt Home Assistant ihn unter
*Einstellungen → Reparaturen* an, mit dem Klartext aus dem Handbuch.
Steht der Code wieder auf 0, verschwindet die Meldung von selbst.

Zusätzlich feuert die Integration bei jeder Änderung das Ereignis
`marstek_jupiter_error` – damit lässt sich eine Push-Nachricht bauen:

```yaml
triggers:
  - trigger: event
    event_type: marstek_jupiter_error
    event_data:
      active: true
actions:
  - action: notify.mobile_app_dein_handy
    data:
      title: "Jupiter C+ Fehler {{ trigger.event.data.code_hex }}"
      message: "{{ trigger.event.data.description }}"
```

| Feld | Inhalt |
|---|---|
| `active` | `true` = Fehler steht an, `false` = behoben |
| `code` / `code_hex` | z. B. `1062` / `0x426` |
| `description` | Klartext aus der Tabelle des Handbuchs |
| `previous_code` | Code vor der Änderung |

---

## Einstellungen

*Einstellungen → Geräte & Dienste → Marstek Jupiter C+ → Konfigurieren*

| Einstellung | Standard | Bereich |
|---|---|---|
| Schneller Takt (Leistungen, Ladezustand) | 10 s | 5–300 s |
| Langsamer Takt (Zähler, Versionen) | 60 s | 30–3600 s |
| Statusflags | 300 s | 30–3600 s |
| Zeitüberschreitung | 5 s | 1–30 s |
| Pause zwischen zwei Anfragen | 0,15 s | 0–2 s |

Änderungen wirken sofort, die Integration lädt sich dafür neu.

**Andere IP-Adresse, anderer Port?** *Einstellungen → Geräte & Dienste →
Marstek Jupiter C+* → ⋮ → *Neu konfigurieren*. Die Verbindung wird vor
dem Speichern geprüft, und es muss derselbe Jupiter antworten (erkannt an
der MAC-Adresse). Entitäten, Verlauf und Einstellungen bleiben erhalten.

> Faustregel: **lieber wenige Anfragen langsam als viele schnell.** Die
> Zeitüberschreitung nicht unter 5 s setzen – sonst trifft eine späte
> Antwort ein und wird der nächsten Anfrage zugeordnet.

---

## Dienste

Alle Dienste stehen bereit, sobald Home Assistant gestartet ist. Bei
mehreren eingerichteten Jupiter wählt das optionale `entry_id` das
Gerät; bei nur einem wird es automatisch genommen. Ist kein Jupiter
geladen, bricht der Dienst mit einer Fehlermeldung ab.

<details>
<summary><b><code>marstek_jupiter.register_dump</code> – Registerabzug</b></summary>

Vollständiger Abzug des lesbaren Registerraums, zum Beispiel vor und
nach einem Firmware-Update. Marstek veröffentlicht keine Changelogs.

```yaml
action: marstek_jupiter.register_dump
data:
  label: vor-update
  sweep: false
```

Ergebnis als `.json` und `.txt` in `config/marstek_jupiter/`. Der Abzug
läuft über dieselbe Verbindung wie die laufende Abfrage und kann sich
mit ihr nicht überschneiden. Jeder Wert wird dreimal gelesen; unsichere
Werte stehen mit `NEIN` in der Textdatei.

`sweep: true` tastet zusätzlich den ganzen Adressraum ab. Das findet
Blöcke, aber keine Einzelgänger zwischen toten Nachbarn – dafür gibt es
die Vollsuche.

</details>

<details>
<summary><b><code>marstek_jupiter.full_scan</code> – Vollsuche</b></summary>

Fragt jede Adresse einzeln ab und findet so auch ein Register zwischen
toten Nachbarn. Der ganze Adressraum dauert rund neun Stunden (etwa
zwei Adressen pro Sekunde – eine nicht vorhandene Adresse kostet rund
0,2 s, dazwischen kommt die laufende Abfrage dran). Die Suche läuft im
Hintergrund, die Abfrage der Integration läuft weiter.

```yaml
action: marstek_jupiter.full_scan
data:
  label: vollsuche
  start: 0
  end: 65535
```

- Alle fünf Minuten erscheint der Stand als Benachrichtigung, am Ende
  eine Zusammenfassung; dazu das Ereignis `marstek_jupiter_full_scan`.
- Jede Adresse landet sofort in `config/marstek_jupiter/vollsuche_<label>.jsonl`,
  der Bericht in `….txt`. Nach einem Neustart oder
  `marstek_jupiter.full_scan_stop` setzt derselbe Aufruf mit derselben
  Bezeichnung dort fort; `restart: true` legt die alte Datei beiseite und
  beginnt neu.
- Bleibt eine Adresse stumm, wird sie nach einer Pause ein zweites Mal
  gefragt. Kommt dann eine eindeutige Antwort, steht sie als Aussetzer im
  Bericht, nicht als Fund.
- **Für `0x0026`–`0x0029` muss der Modbus-Timeout des Gateways fest auf
  mindestens 4500 ms stehen** – sie antworten erst nach rund 3,6 s. Auf
  *Auto* erscheinen sie als auffällig.

</details>

<details>
<summary><b><code>marstek_jupiter.read_register</code> – Einzelabfrage</b></summary>

```yaml
action: marstek_jupiter.read_register
data:
  address: 42
  count: 1
  data_type: uint16
response_variable: ergebnis
```

</details>

---

## Umstieg von einer YAML-Lösung

<details>
<summary><b>Entity-IDs und Verlauf erhalten</b></summary>

Die Integration vergibt eigene Entity-IDs. Wer Dashboards, Automationen
und Langzeitstatistiken ohne Nacharbeit weiternutzen möchte, benennt
die neuen Entitäten nach der Migration manuell auf die alten IDs um.

**Reihenfolge:**

1. Altes Paket entfernen (oder deaktivieren), zum Beispiel
   `jupiter_c_plus_modbus.yaml` → `jupiter_c_plus_modbus.yaml.aus`,
   samt der zugehörigen Template-Sensoren.
2. **Home Assistant neu starten.** Die alten Entitäten stehen jetzt auf
   *wird nicht mehr bereitgestellt*.
3. Sie unter *Einstellungen → Geräte & Dienste → Entitäten* löschen
   (filtern, auswählen, *Ausgewählte entfernen*). Damit sind ihre
   Entity-IDs frei; Verlauf und Statistik bleiben gespeichert.
4. Integration hinzufügen.
5. Jede neue Entität öffnen → ⚙️ und die *Entitäts-ID* auf die alte
   ändern. Verlauf und Statistik laufen weiter.

Schritte 1–3 zuerst: Solange das alte Paket läuft, fragen zwei Programme
denselben Umsetzer ab, und seine Antworten geraten durcheinander. Meldet
*Entwicklerwerkzeuge → Statistiken* danach eine geänderte Einheit, dort
die Einheit der alten Statistik anpassen.

| bisherige Entity-ID | neue Entität (Umbenennungsziel) |
|---|---|
| `sensor.jupiter_modbus_pv1..4_voltage/current/power` | PV1–4 Spannung/Strom/Leistung |
| `sensor.jupiter_modbus_grid_power`, `_battery_voltage`, `_battery_soc` | Netzleistung, Batteriespannung, Ladezustand |
| `sensor.jupiter_modbus_daily/monthly_generation/grid` | Gerätezähler |
| `sensor.jupiter_modbus_cell_voltage_max/min` | Zellspannungen |
| `sensor.jupiter_modbus_*_version`, `_device_id`, `_device_type`, `_mac`, `_comm_version` | Diagnose |
| `sensor.jupiter_diag_0011` | Fehlercode |
| `binary_sensor.jupiter_modbus_pv1..4_status`, `_inv_status` | Status |
| `sensor.jupiter_modbus_total_pv_power` | PV Gesamtleistung |
| `sensor.jupiter_battery_power_calculated` | Batterieleistung (berechnet) |
| `sensor.jupiter_cell_voltage_delta` | Zellspannungs-Differenz |
| `sensor.jupiter_error_code_text` | Fehlercode Klartext |
| `sensor.jupiter_temperature_filtered` | Temperatur |
| `sensor.jupiter_modbus_device_type_text` | Gerätetyp |

</details>

---

## Integration entfernen

1. *Einstellungen → Geräte & Dienste → Marstek Jupiter C+* → ⋮ →
   *Löschen*. Damit verschwinden das Gerät, alle Entitäten und eine
   offene Fehlermeldung unter *Reparaturen*. Aufgezeichneter Verlauf und
   Langzeitstatistiken bleiben in der Datenbank, bis der Recorder sie
   aufräumt.
2. Bei Installation über HACS / den Marketplace: dort öffnen → ⋮ →
   *Entfernen*, danach Home Assistant neu starten. Bei manueller
   Installation den Ordner `config/custom_components/marstek_jupiter`
   löschen und neu starten.
3. Optional: Registerabzüge des Dienstes `register_dump` liegen in
   `config/marstek_jupiter/` – den Ordner löschen, wenn sie nicht mehr
   gebraucht werden.

Der Elfin-Umsetzer behält seine Einstellungen; auf den Jupiter selbst
schreibt die Integration nie.

---

## Bekannte Einschränkungen

- **Nur lesend.** Die Integration schreibt nichts auf das Gerät –
  Ladeleistung, Entladegrenzen oder Zeitpläne lassen sich damit nicht
  einstellen.
- **Eine Verbindung.** Der Elfin verträgt nur einen Modbus-Client. Ein
  zweites Programm am selben Umsetzer vertauscht die Antworten.
- **Was das Gerät nicht liefert,** gibt es auch hier nicht: keine
  Batterieleistung als Messwert (sie wird aus PV und Netz berechnet), keine
  Spannungen der 16 Einzelzellen, keine Entladetiefe.
- **Alarme der Marstek-App** wie 1345 (Kälteschutz) kommen nicht über
  Modbus, nur Fehlercodes.
- **Kurze Fehler** zwischen zwei Abfragen können unbemerkt bleiben; der
  Fehlercode wird alle 60 s gelesen.

---

## Fehlersuche

<details>
<summary><b>Alle Entitäten heißen „Marstek Jupiter C+"</b></summary>

Der Ordnername stimmt nicht, siehe *Installation von Hand*. Ordner nach
`marstek_jupiter` umbenennen und neu starten.

</details>

<details>
<summary><b>Entitäten bleiben „nicht verfügbar"</b></summary>

Ein Leseblock ist dreimal hintereinander gescheitert. Prüfen:

1. Hängt ein zweites Programm am Umsetzer?
2. Steht die Zeitüberschreitung unter 5 s?
3. Stimmen die Einstellungen des Elfin?

Welcher Block betroffen ist, steht im Protokoll und in den
Diagnosedaten der Integration.

</details>

<details>
<summary><b>Modbus-Exception 2 oder 3</b></summary>

**2:** Die Startadresse gibt es nicht – nach einem Firmware-Update kann
sich die Registerkarte verschoben haben. `register_dump` vorher und
nachher vergleichen.
**3:** Eine Anfrage umfasst mehr als 8 Register, oder sie beginnt gültig
und reicht über das Ende des Bereichs (z. B. 8 Register ab `0x1008`).
`count` verkleinern.

</details>

<details>
<summary><b>Alarmcode 1345 aus der Marstek-App oder -Cloud</b></summary>

Nur bei Frost beobachtet (Gerätetemperatur bei oder unter 0 °C), jeweils
etwa eine Minute alle paar Minuten. 1345 = 0x541 steht nicht im Handbuch;
der Code liegt zwischen den Batterie-Codes und ist sehr wahrscheinlich der
Kälteschutz der Batterie – LiFePO4-Zellen dürfen unter 0 °C nicht geladen
werden. Es ist ein Alarm, kein Fehler: Register `0x0011` bleibt auf 0,
diese Integration meldet ihn deshalb nicht.

</details>

---

## Technischer Hintergrund

<details>
<summary><b>Warum nicht die Modbus-Integration von Home Assistant?</b></summary>

Der Elfin hat zwei Eigenheiten, an denen eine gewöhnliche
Modbus-Konfiguration scheitert:

1. **Er bearbeitet immer nur eine Anfrage.** Kommen zwei kurz
   hintereinander, ordnet er Antworten falsch zu – sichtbar als
   *richtiger Wert im falschen Sensor*, etwa ein Ladezustand von 3308 %.
2. **Er reicht fremde Antworten mit passender Transaction-ID durch.**

Die Integration bringt deshalb einen eigenen Transport mit: eine
Verbindung, ein Lock, strenge Prüfung von Transaction-ID, Protokoll-ID,
Unit-ID und Länge. Dazu liest sie in Blöcken statt Register für
Register:

| | YAML, Einzelregister | diese Integration |
|---|---|---|
| Anfragen pro Minute | rund 48 | **15,4** |
| PV, Netz, Ladezustand | verschiedene Anfragen | **eine Anfrage** |
| PV-Spannungen und -Ströme | 121 s | 10 s |

Weil die berechnete Batterieleistung die Differenz aus PV und
Netzleistung ist, müssen beide aus demselben Augenblick stammen – sonst
schwankt das Ergebnis ohne physikalischen Grund.

</details>

<details>
<summary><b>Plausibilitätsfilter</b></summary>

Enthält eine Antwort einen Rohwert außerhalb physikalisch möglicher
Grenzen, wird die ganze Antwort verworfen, die letzten guten Werte bleiben
stehen. Die Grenzen stehen in `const.py` unter `VALID_RANGES`.

Außerdem müssen die Werte einer Antwort zueinander passen: PV-Leistung
höchstens Spannung × Strom je Eingang, Batteriespannung passend zu
16 Zellen (±2,0 V). Grund ist der Elfin: Er ordnet gelegentlich eine
verspätete Antwort vom RS485-Bus der nächsten Anfrage zu. Gleich lange
Blöcke sind dann vertauscht, ohne dass Transaktionsnummer oder Länge es
verraten – beobachtet am 13.12.2026, Ladezustand 0 % und PV4 407 W bei
0 V für eine Abfrage. Eine verworfene Antwort zählt als gescheiterte
Lesung; erst drei in Folge machen den Block nicht verfügbar.

Gelegentlich schickt das Gerät eine Antwort nur aus Nullen. Enthält der
Block einen Wert, der nie 0 sein kann (Batterie- oder Zellspannung), wird
die ganze Antwort verworfen – sonst kämen Ladezustand 0 % und
Temperatur 0 °C durch.

Die Netzleistung wird als **int16** gelesen. Die verbreitete
Community-Karte führt `0x000D` als unsigned – ein Netzbezug erschiene
dann als rund 65 000 W.

Auch die Temperatur (`0x000E`) wird als **int16** gelesen: Unter null
liefert das Gerät zum Beispiel 65516 = −2,0 °C. Angenommen werden Werte
zwischen −30 und 70 °C.

</details>

<details>
<summary><b>Eigenheiten des Geräts</b></summary>

- **Die Netzleistung pendelt.** Das ist echt: die CT-Regelung fährt der
  Hauslast nach und überschwingt. Ein Shelly am Hausanschluss zeigt
  dasselbe. Nicht wegfiltern.
- **Nach einem Firmware-Update** kann die Phasendiagnose auf 0 stehen –
  das Gerät einmal neu starten.
- **Fehlercode 426 = Netz getrennt.** Steht nicht im Handbuch; am
  13.12.2026 zweimal beobachtet: Er kommt Sekunden nach dem Ziehen des
  Netzsteckers und verschwindet, wenn das Netz wieder da ist.
- **`0x0011` ist der Fehlercode**, nicht der Batteriestrom. Das Register
  liefert dezimal, was das Handbuch hexadezimal notiert
  (1062 = 0x426).
- **`0x0020` / `0x0021` sind Zellspannungen**, keine Temperaturen: Wert
  mal 16 Zellen ergibt die Batteriespannung.

</details>

<details>
<summary><b>Tests</b></summary>

`python3 -m pytest tests/` läuft ohne Home Assistant (Python
3.12 oder neuer; die CI prüft 3.12, 3.13 und 3.14 – Letzteres nutzt
Home Assistant 2026.12). Ein Simulator bildet die Eigenheiten des Geräts nach:
höchstens 8 Register, Exception bei Bereichsüberschreitung, verirrte
und verspätete Antworten. Geprüft werden unter anderem:

- jede benötigte Adresse liegt in einem Leseblock
- eine verirrte Antwort verfälscht den Ladezustand nicht
- 20 gleichzeitige Anfragen bleiben getrennt
- die Energiezähler rechnen richtig und überbrücken keine Ausfälle

`python -m mypy` prüft den Code streng gegen eine echte
Home-Assistant-Version (`pip install -r requirements_typing.txt`,
Python 3.14).

</details>

<details>
<summary><b>Integration Quality Scale</b></summary>

Home Assistant bewertet Integrationen auf seiner
[Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
von Bronze bis Platin – allerdings nur Integrationen, die fest in Home
Assistant eingebaut sind. Eigene Integrationen, auch die im Marktplatz,
bekommen keine offizielle Stufe.

Diese Integration richtet sich trotzdem nach den Regeln. Die aktuelle
Selbsteinschätzung ist **Platin**: alle Regeln aller Stufen sind erfüllt. Jede
Regel mit Stand (`done` = erfüllt, `todo` = offen, `exempt` = entfällt)
und kurzer Begründung steht in [`quality_scale.yaml`](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/custom_components/marstek_jupiter/quality_scale.yaml).

</details>

---

MIT-Lizenz · [Fehler melden](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues)
