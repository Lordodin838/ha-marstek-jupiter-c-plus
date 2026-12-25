<p align="center">
  <img src="https://raw.githubusercontent.com/Lordodin838/ha-marstek-jupiter-c-plus/main/custom_components/marstek_jupiter/brand/icon@2x.png" alt="Logo" width="112">
</p>

<h1 align="center">Marstek Jupiter C+</h1>

<p align="center">
  Der Marstek Jupiter C+ in Home Assistant – lokal über Modbus TCP,<br>
  ohne Cloud, eingerichtet in zwei Minuten.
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

## Was die Integration kann

- ⚡ **Leistung, Ladezustand und Netz alle 10 s** – aus einer einzigen
  Abfrage, also aus demselben Augenblick
- 🔋 **Fertige Zähler fürs Energie-Dashboard** – PV, Batterie geladen und
  entladen, ohne eigene Helfer
- 🧾 **Fehler im Klartext** – als Meldung unter *Reparaturen* und als
  Ereignis für Push-Nachrichten
- 🩺 **Akku im Blick** – höchste und niedrigste Zellspannung und ihre
  Differenz zeigen eine alternde Zelle früh
- 🛡️ **Saubere Werte** – vertauschte, verspätete und leere Antworten des
  Umsetzers werden erkannt und verworfen
- ✅ **Nur über die Oberfläche** – kein YAML, keine Cloud, keine
  Zusatzpakete; die Integration liest nur und schreibt nie ins Gerät

---

## Was du brauchst

1. **Marstek Jupiter C+** – getestet mit dem Jupiter C 800 W
2. **Elfin EE11C** (LAN) oder **EW11** (WLAN) am RS485-Anschluss des Jupiter
3. **Home Assistant 2024.12** oder neuer

| Gerät | Stand |
|---|---|
| Jupiter C 800 W | ✅ getestet mit Firmware<br>144.39.213.110<br>143.39.213.110<br>142.37.213.110<br>☑️ nur Registerkarte geprüft<br>138.37.213.110 |
| Jupiter C 600 / 1000 W, Jupiter E 600 / 800 / 1000 W | ☑️ wird erkannt, nicht getestet |
| Elfin EE11C (LAN) | ✅ getestet |
| Elfin EW11 (WLAN) | ☑️ gleiche Funktion, nicht getestet |
| Venus und andere Marstek-Speicher | ❌ nicht unterstützt (andere Registerkarte) |

> ⚠️ Der Elfin nimmt **nur eine Verbindung** an. Kein zweites Programm und
> kein zweites Modbus-Paket am selben Umsetzer betreiben.

<details>
<summary><b>Einstellungen des Elfin</b></summary>

| Einstellung | Wert |
|---|---|
| Serielle Schnittstelle | 115200 Bd, 8 / None / 1 |
| Protokoll | Modbus |
| Flow Control | Half Duplex |
| CLI | Disabled |
| Netzwerk | TCP Server, Port 502, Route UART |

</details>

Rückmeldungen zu anderen Jupiter-Modellen gern als
[Issue](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues).

---

## Installation

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Lordodin838&repository=ha-marstek-jupiter-c-plus&category=integration)

1. In HACS – ab Home Assistant 2026.11 *Einstellungen → Marketplace* –
   nach **Marstek Jupiter C+** suchen oder den Button oben verwenden.
2. *Herunterladen* und Home Assistant neu starten.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen →
   Marstek Jupiter C+*.
4. Die Adresse des Elfin eintragen:

| Feld | Standard | |
|---|---|---|
| IP-Adresse | – | Adresse des Elfin, am besten im Router fest vergeben |
| Port | 502 | wie im Elfin eingestellt |
| Modbus-Adresse | 1 | Adresse des Jupiter am RS485-Bus |

Die Integration liest das Gerät einmal zur Probe und erkennt es an seiner
MAC-Adresse. Neue Versionen meldet Home Assistant danach von selbst unter
*Einstellungen → Updates*.

<details>
<summary><b>Installation von Hand</b></summary>

`marstek_jupiter.zip` aus dem
[neuesten Release](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/releases/latest)
in einen neuen Ordner `config/custom_components/marstek_jupiter/`
entpacken (die Dateien liegen im Archiv direkt, ohne Unterordner) und neu
starten.

**Der Ordner muss exakt `marstek_jupiter` heißen.** Heißt er anders,
laufen zwar alle Werte, aber jede Entität heißt wie das Gerät und bekommt
eine ID wie `sensor.marstek_jupiter_c_15`.

</details>

<details>
<summary><b>Bisher als benutzerdefiniertes Repository eingetragen?</b></summary>

Die Integration steht in der HACS-Standardliste. Den Eintrag unter
*Benutzerdefinierte Repositories* kannst du entfernen; die installierte
Integration bleibt erhalten.

</details>

---

## Entitäten

47 Entitäten am Gerät „Marstek Jupiter C+“. Alle lassen sich in der
Oberfläche umbenennen.

| Gruppe | Entitäten | Takt |
|---|---|---|
| **Leistung** | PV1–4 Leistung, Spannung, Strom · PV Gesamtleistung · Netzleistung ¹ · Batterieleistung (berechnet) ² · Batterie Lade- und Entladeleistung | 10 s |
| **Batterie** | Ladezustand · Batteriespannung · Temperatur ³ | 10 s |
| **Zellen** | Zellspannung max und min · Zellspannungs-Differenz ⁴ | 60 s |
| **Energie** | PV Energie · Batterie geladen · Batterie entladen · Tages- und Monatsertrag · Tages- und Monatseinspeisung | 10 s / 60 s |
| **Status** | Fehlercode und Klartext · PV1–4 Status · Wechselrichter Status | 60 s / 300 s |
| **Diagnose** | Versionen von EMS, Wechselrichter, MPPT, BMS und Display · Gerätetyp · Kommunikationsmodul · Geräte-ID ⁵ · MAC-Adresse ⁵ | 60 s / 1 h |

¹ positiv = Abgabe, negativ = Bezug ·
² PV minus Netzleistung; positiv = laden, negativ = entladen ·
³ im Gerät gemessen, folgt der Umgebung ·
⁴ unter 50 mV ist ein gesunder Pack, über 100 mV läuft eine Zelle davon ·
⁵ standardmäßig abgeschaltet

### Energie-Dashboard

| Bereich | Entität |
|---|---|
| Solar | PV Energie |
| Batterie – in die Batterie | Batterie geladen |
| Batterie – aus der Batterie | Batterie entladen |
| Batterie – Ladezustand | Ladezustand |

Die drei Zähler summiert die Integration selbst aus den 10-s-Werten. Fällt
die Verbindung länger als 60 s aus, wird die Lücke nicht hochgerechnet;
der Stand überlebt Neustarts. „Geladen“ enthält die Wandlungsverluste
(rund 6 %).

### Fehlermeldungen

Meldet der Jupiter einen Fehlercode, erscheint er unter *Einstellungen →
Reparaturen* mit dem Klartext aus dem Handbuch und verschwindet wieder,
sobald der Code auf 0 steht. Für eine Push-Nachricht gibt es das Ereignis
`marstek_jupiter_error`:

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

Das Ereignis enthält `active` (Fehler steht an / behoben), `code` und
`code_hex` (z. B. `1062` / `0x426`), `description` und `previous_code`.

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

Die Standardwerte passen für fast alle Anlagen. Die Zeitüberschreitung
nicht unter 5 s setzen – sonst kommt eine späte Antwort an, wenn schon die
nächste Anfrage läuft.

**Neue IP-Adresse oder anderer Port?** *Einstellungen → Geräte & Dienste →
Marstek Jupiter C+* → ⋮ → *Neu konfigurieren*. Die Verbindung wird vorher
geprüft; Entitäten, Verlauf und Einstellungen bleiben erhalten.

---

## Fehlersuche

<details>
<summary><b>Entitäten sind „nicht verfügbar“</b></summary>

Ein Registerblock ließ sich dreimal hintereinander nicht lesen. Das steht
auch als Warnung im Protokoll. Prüfen:

1. Ist der Elfin erreichbar und richtig eingestellt (siehe *Was du
   brauchst*)?
2. Hängt ein zweites Programm am Umsetzer?
3. Steht die Zeitüberschreitung unter 5 s?

Kommt die Verbindung zurück, werden die Entitäten von selbst wieder
verfügbar.

</details>

<details>
<summary><b>Alle Entitäten heißen „Marstek Jupiter C+“</b></summary>

Der Ordner heißt nicht `marstek_jupiter` – siehe *Installation von Hand*.
Umbenennen und neu starten.

</details>

<details>
<summary><b>Phasendiagnose steht nach einem Firmware-Update auf 0</b></summary>

Mehrfach nach Firmware-Updates beobachtet. Die Phasendiagnose in der
Marstek-App neu starten oder das Gerät einmal neu starten.

</details>

<details>
<summary><b>Alarm 1345 in der Marstek-App, aber keine Meldung hier</b></summary>

1345 ist sehr wahrscheinlich der Kälteschutz der Batterie (LiFePO4 darf
unter 0 °C nicht geladen werden). Es ist ein Alarm, kein Fehler: Er kommt
nicht über Modbus, der Fehlercode bleibt 0.

</details>

<details>
<summary><b>Fehlercode 426</b></summary>

Steht nicht im Handbuch. Am Gerät beobachtet: Er kommt Sekunden nach dem
Trennen vom Netz und verschwindet, wenn das Netz wieder da ist –
Klartext „Netz getrennt“.

</details>

---

## Grenzen

- **Nur lesend.** Ladeleistung, Entladegrenzen oder Zeitpläne lassen sich
  damit nicht einstellen.
- **Was das Gerät nicht liefert, gibt es auch hier nicht:** keine
  gemessene Batterieleistung (sie wird aus PV und Netz berechnet), keine
  Spannungen der 16 Einzelzellen, keine Entladetiefe.
- **Kurze Fehler** zwischen zwei Abfragen können unbemerkt bleiben; der
  Fehlercode wird alle 60 s gelesen.

---

## Dienste

Drei Dienste helfen beim Untersuchen des Geräts – vor allem rund um
Firmware-Updates. Alle laufen über dieselbe Verbindung wie die normale
Abfrage und können sich mit ihr nicht überschneiden. Sie stehen bereit,
sobald Home Assistant gestartet ist.

Sind mehrere Jupiter eingerichtet, wählt das Feld `entry_id` das Gerät;
bei nur einem wird es automatisch genommen.

| Dienst | Wofür | Dauer |
|---|---|---|
| `register_dump` | Abzug aller lesbaren Register, z. B. vor und nach einem Firmware-Update | wenige Minuten |
| `full_scan` | Modbus-Registerscan: jede Adresse einzeln – findet auch Register zwischen unbenutzten Adressen | rund 9 h, im Hintergrund |
| `read_register` | bis zu 8 Register auf einmal lesen | sofort |

Die Ergebnisse landen in `config/marstek_jupiter/`.

<details>
<summary><b>Registerabzug – <code>marstek_jupiter.register_dump</code></b></summary>

```yaml
action: marstek_jupiter.register_dump
data:
  label: vor-update
  sweep: false
```

Ergebnis als `.json` und `.txt`. Jeder Wert wird dreimal gelesen; wackelt
er dabei, steht er mit `NEIN` in der Spalte *sicher*. Zwei Abzüge vor und
nach einem Update lassen sich direkt vergleichen. Am Ende kommt das
Ereignis `marstek_jupiter_register_dump`.

`sweep: true` tastet zusätzlich den ganzen Adressraum grob ab. Das findet
neue Blöcke, aber keine Einzelgänger zwischen toten Nachbarn – dafür ist
der Modbus-Registerscan da.

</details>

<details>
<summary><b>Modbus-Registerscan – <code>marstek_jupiter.full_scan</code></b></summary>

```yaml
action: marstek_jupiter.full_scan
data:
  label: registerscan
  start: 0
  end: 65535
```

Fragt jede Adresse einzeln ab. Der ganze Adressraum dauert rund neun
Stunden (etwa zwei Adressen pro Sekunde); die Abfrage der Integration
läuft währenddessen normal weiter.

- **Stand:** alle fünf Minuten als Benachrichtigung, am Ende eine
  Zusammenfassung und das Ereignis `marstek_jupiter_full_scan`.
- **Fortsetzen:** Jede Adresse wird sofort in
  `registerscan_<label>.jsonl` geschrieben. Nach einem Neustart oder nach
  `marstek_jupiter.full_scan_stop` setzt derselbe Aufruf mit derselben
  Bezeichnung dort fort; `restart: true` legt die alte Datei beiseite und
  beginnt neu.
- **Aussetzer:** Bleibt eine Adresse stumm, wird sie nach einer Pause noch
  einmal gefragt. Kommt dann eine eindeutige Antwort, steht sie als
  Aussetzer im Bericht.
- **Elfin-Timeout:** `0x0026`–`0x0029` antworten erst nach rund 3,6 s.
  Damit sie gefunden werden, muss der Modbus-Timeout des Elfin **fest auf
  mindestens 4500 ms** stehen; auf *Auto* erscheinen sie als auffällig.

Anhalten:

```yaml
action: marstek_jupiter.full_scan_stop
```

</details>

<details>
<summary><b>Register lesen – <code>marstek_jupiter.read_register</code></b></summary>

```yaml
action: marstek_jupiter.read_register
data:
  address: 0x0010
  count: 1
  data_type: uint16
response_variable: ergebnis
```

`count` 1 bis 8; `data_type` `uint16`, `int16`, `uint32`, `int32`,
`string` (ASCII) oder `raw`.

**Modbus-Exception in der Antwort:**

| Code | Bedeutung | Abhilfe |
|---|---|---|
| 2 | Die Startadresse gibt es nicht | Adresse prüfen; nach einem Firmware-Update Registerabzug vergleichen |
| 3 | Mehr als 8 Register, oder die Anfrage beginnt gültig und reicht über das Ende des Bereichs (z. B. 8 Register ab `0x1008`) | `count` verkleinern |

</details>

---

## Technik

<details>
<summary><b>Registerkarte</b></summary>

Vermessen am Jupiter C 800 W mit einem Modbus-Registerscan über alle 65 536
Adressen. Gültig sind genau vier Bereiche mit zusammen
65 Registern: `0x0001`–`0x002A`, `0x1000`–`0x100A`, `0x1100`–`0x1105`,
`0x1200`–`0x1205`. Die Firmware-Updates auf BMS 39, EMS 143 und
EMS 144 haben daran nichts geändert.

| Register | Inhalt |
|---|---|
| `0x0001`–`0x000C` | PV1–4 je Spannung, Strom, Leistung |
| `0x000D` | Netzleistung, **int16** |
| `0x000E` | Temperatur, **int16** |
| `0x000F` | Batteriespannung |
| `0x0010` | Ladezustand |
| `0x0011` | Fehlercode (dezimal, im Handbuch hexadezimal) |
| `0x0013`–`0x001A` | Tages- und Monatsertrag, Tages- und Monatseinspeisung, je uint32 |
| `0x001B` | Geräte-ID |
| `0x001C`–`0x001F`, `0x0022` | Versionen EMS, Wechselrichter, MPPT, BMS, Display |
| `0x0020` / `0x0021` | Zellspannung max / min |
| `0x0025` | Gerätetyp |
| `0x1004`–`0x1008` | PV1–4 Status, Wechselrichter Status |
| `0x1100`–`0x1105` | MAC-Adresse, ASCII |
| `0x1200`–`0x1205` | Firmware Kommunikationsmodul, ASCII |

**Mitgelesen ohne eigene Entität:** `0x0012`, `0x0023`, `0x0024` und die
Statusflags `0x1000`–`0x1003`, `0x1009`, `0x100A`.
**Nicht gelesen:** `0x0026`–`0x002A` – vorhanden, aber `0x0026`–`0x0029`
antworten erst nach rund 3,6 s und liefern konstant 1, 0, 1, 0.
**Nicht vorhanden:** ein Register für die DC-Batterieleistung, für die
Entladetiefe oder für einzelne Zellspannungen. `0x4000`–`0x43FF` ist
write-only; diese Integration schreibt nicht.

Gelesen wird in Blöcken zu höchstens 8 Registern:

| Takt | Blöcke |
|---|---|
| 10 s | `0x0001`–`0x0008`, `0x0009`–`0x0010` |
| 60 s | `0x0011`–`0x0018`, `0x0019`–`0x0020`, `0x0021`–`0x0025` |
| 300 s | `0x1000`–`0x1007`, `0x1008`–`0x100A` |
| 1 h | `0x1100`–`0x1105`, `0x1200`–`0x1205` |

</details>

<details>
<summary><b>Warum nicht die Modbus-Integration von Home Assistant?</b></summary>

Der Elfin hat zwei Eigenheiten, an denen eine gewöhnliche
Modbus-Konfiguration scheitert:

1. **Er bearbeitet immer nur eine Anfrage.** Kommen zwei kurz
   hintereinander, ordnet er Antworten falsch zu – sichtbar als richtiger
   Wert im falschen Sensor, etwa ein Ladezustand von 3308 %.
2. **Er reicht fremde Antworten mit passender Transaktionsnummer durch**,
   und gelegentlich hängt er eine verspätete Antwort vom RS485-Bus an die
   nächste Anfrage.

Die Integration bringt deshalb einen eigenen Transport mit: eine
Verbindung, ein Lock, strenge Prüfung von Transaktionsnummer,
Protokoll-ID, Unit-ID und Länge. Dazu liest sie in Blöcken:

| | YAML, Einzelregister | diese Integration |
|---|---|---|
| Anfragen pro Minute | rund 48 | **15,4** |
| PV, Netz, Ladezustand | verschiedene Anfragen | **eine Anfrage** |
| PV-Spannungen und -Ströme | 121 s | 10 s |

Weil die berechnete Batterieleistung die Differenz aus PV und
Netzleistung ist, müssen beide aus demselben Augenblick stammen – sonst
schwankt sie ohne physikalischen Grund.

</details>

<details>
<summary><b>Prüfung der Antworten</b></summary>

Jede Antwort wird als Ganzes geprüft, bevor ihre Werte übernommen werden.
Fällt sie durch, bleiben die letzten guten Werte stehen; erst drei
gescheiterte Lesungen in Folge machen den Block nicht verfügbar.

| Prüfung | fängt ab |
|---|---|
| Jeder Wert in seinem Bereich (`VALID_RANGES` in `const.py`) | unsinnige Werte, vertauschte Blöcke |
| PV-Leistung höchstens Spannung × Strom je Eingang | vertauschte Blöcke (z. B. PV-Leistung bei 0 V) |
| Batteriespannung passt zu 16 Zellen (±2,0 V) | vertauschte Blöcke (z. B. Ladezustand 0 %) |
| Keine Antwort nur aus Nullen, wo ein Wert nie 0 sein kann | leere Antworten (Ladezustand 0 %, 0,0 °C) |

Netzleistung (`0x000D`) und Temperatur (`0x000E`) werden als **int16**
gelesen. Die verbreitete Community-Karte führt `0x000D` als unsigned – ein
Netzbezug erschiene dann als rund 65 000 W; bei Frost käme die Temperatur
als 65516 statt −2,0 °C.

</details>

<details>
<summary><b>Eigenheiten des Geräts</b></summary>

- **Die Netzleistung pendelt.** Das ist echt: Die CT-Regelung fährt der
  Hauslast nach und überschwingt. Ein Shelly am Hausanschluss zeigt
  dasselbe. Nicht wegfiltern.
- **`0x0011` ist der Fehlercode**, nicht der Batteriestrom. Das Register
  liefert dezimal, was das Handbuch hexadezimal notiert (1062 = 0x426).
- **Fehlercode 426 = Netz getrennt.** Nicht im Handbuch; das Gerät meldet
  ihn, sobald die Verbindung zum Netz unterbrochen ist.
- **`0x0020` / `0x0021` sind Zellspannungen**, keine Temperaturen: Wert mal
  16 Zellen ergibt die Batteriespannung.
- **Nach einem Firmware-Update** kann die Phasendiagnose auf 0 stehen, und
  der Tagesertrag des Geräts kann beim Neustart um 0,01 kWh zurückspringen.

</details>

<details>
<summary><b>Entwicklung</b></summary>

`python3 -m pytest tests/` läuft ohne Home Assistant (Python 3.12 oder
neuer; die CI prüft 3.12, 3.13 und 3.14). Ein Simulator bildet das Gerät
nach – höchstens 8 Register, Exceptions, verirrte und verspätete
Antworten. `python -m mypy` prüft den Code streng gegen eine echte
Home-Assistant-Version (`pip install -r requirements_typing.txt`).

**Quality Scale:** Home Assistant vergibt Stufen von Bronze bis Platin nur
an eingebaute Integrationen. Diese richtet sich trotzdem nach allen Regeln;
die Selbsteinschätzung ist **Platin**. Jede Regel mit Stand und Begründung
steht in
[`quality_scale.yaml`](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/custom_components/marstek_jupiter/quality_scale.yaml).

</details>

---

## Umstieg von einer YAML-Lösung

<details>
<summary><b>Entity-IDs und Verlauf erhalten</b></summary>

Wer den Jupiter bisher mit einem eigenen Modbus-Paket in der
`configuration.yaml` abgefragt hat, kann Dashboards, Automationen und
Langzeitstatistiken weiternutzen. Die Integration vergibt eigene
Entity-IDs; die neuen Entitäten werden danach auf die alten IDs
umbenannt.

**Reihenfolge**

1. **Altes Paket abschalten**, zum Beispiel
   `jupiter_c_plus_modbus.yaml` → `jupiter_c_plus_modbus.yaml.aus`, samt
   der zugehörigen Template-Sensoren.
2. **Home Assistant neu starten.** Die alten Entitäten stehen jetzt auf
   *wird nicht mehr bereitgestellt*.
3. **Alte Entitäten löschen** unter *Einstellungen → Geräte & Dienste →
   Entitäten* (filtern, auswählen, *Ausgewählte entfernen*). Damit sind
   ihre IDs frei; Verlauf und Statistik bleiben gespeichert.
4. **Integration hinzufügen.**
5. **Jede neue Entität umbenennen:** öffnen → ⚙️ → *Entitäts-ID* auf die
   alte ändern. Verlauf und Statistik laufen weiter.

Die Schritte 1 bis 3 zuerst: Solange das alte Paket läuft, fragen zwei
Programme denselben Umsetzer ab, und seine Antworten geraten
durcheinander. Meldet *Entwicklerwerkzeuge → Statistiken* danach eine
geänderte Einheit, dort die Einheit der alten Statistik anpassen.

**Zuordnung**

| bisherige Entity-ID | neue Entität |
|---|---|
| `sensor.jupiter_modbus_pv1..4_voltage/current/power` | PV1–4 Spannung, Strom, Leistung |
| `sensor.jupiter_modbus_grid_power`, `_battery_voltage`, `_battery_soc` | Netzleistung, Batteriespannung, Ladezustand |
| `sensor.jupiter_modbus_daily/monthly_generation/grid` | Tages- und Monatsertrag, Tages- und Monatseinspeisung |
| `sensor.jupiter_modbus_cell_voltage_max/min` | Zellspannung max / min |
| `sensor.jupiter_modbus_*_version`, `_device_id`, `_device_type`, `_mac`, `_comm_version` | Diagnose |
| `sensor.jupiter_diag_0011` | Fehlercode |
| `binary_sensor.jupiter_modbus_pv1..4_status`, `_inv_status` | PV1–4 Status, Wechselrichter Status |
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
   *Löschen*. Gerät, Entitäten und eine offene Fehlermeldung
   verschwinden; Verlauf und Statistiken bleiben, bis der Recorder sie
   aufräumt.
2. In HACS bzw. im Marketplace die Integration *entfernen* und neu
   starten (bei Installation von Hand: den Ordner
   `config/custom_components/marstek_jupiter` löschen).
3. Optional: `config/marstek_jupiter/` mit Registerabzügen und Registerscans
   löschen.

---

<p align="center">
MIT-Lizenz · <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues">Fehler melden</a> · <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/CHANGELOG.md">Änderungen</a>
</p>
