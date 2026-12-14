# Changelog

## 2.0.0

The integration now meets every rule of the Home Assistant Integration
Quality Scale (self-assessment: **Platinum**, up from Bronze in 1.3.0).
The major version marks that milestone – **nothing breaks**: entity IDs,
history, options and automations stay as they are. Tested on the device
with firmware 142.37.213.110 and 143.39.213.110 and the Elfin EE11C.

Die Integration erfüllt jetzt jede Regel der Home Assistant Integration
Quality Scale (Selbsteinschätzung: **Platin**, in 1.3.0 Bronze). Die neue
Hauptversion markiert diesen Schritt – **es bricht nichts**: Entity-IDs,
Verlauf, Einstellungen und Automationen bleiben, wie sie sind. Am Gerät
getestet mit Firmware 142.37.213.110 und 143.39.213.110 und dem Elfin
EE11C.

### New

- **Change the connection without removing the integration:**
  *Reconfigure* changes IP address, port and Modbus unit ID. The
  connection is checked first, and the same Jupiter has to answer (MAC
  address). Entities, history and options are kept. Because the Elfin
  accepts only one connection, the running poll hands it over for the
  test; the entry is reloaded once, and only if something changed.
- **Full Modbus register scan (`marstek_jupiter.full_scan`).** Scans the
  whole Modbus address space of the Jupiter (0x0000–0xFFFF) and shows
  which holding registers the device answers. Unlike the register dump,
  which only probes in blocks, it asks every address on its own and so
  also finds a single register between unused addresses. Useful after a
  firmware update, to see whether Marstek added or moved registers. Runs
  in the background while the integration keeps polling (about nine hours
  for the whole range, or a chosen range only), posts its progress every
  five minutes and ends with a report of all registers found. Started
  again with the same label, an interrupted scan continues where it
  stopped; `marstek_jupiter.full_scan_stop` stops it.

### Fixed

- **No more brief nonsense values.** Now and then the Elfin hands a late
  answer to the next request, so values of one block landed in another –
  for one poll the state of charge could drop to 0 % or a PV input could
  show power at 0 V. A response now has to be consistent (PV power at most
  voltage × current, battery voltage matching the cells, every value
  within its limits); otherwise it is discarded and the last good values
  stay.
- **No more brief drops to 0 % and 0.0 °C.** The device sometimes sends a
  response made of zeros only; it is now discarded.
- **Device off at startup:** one log line instead of a traceback, and one
  connection attempt per round instead of three per block – the setup no
  longer hangs for over a minute.
- **README:** Modbus exceptions 2 and 3 were described the wrong way
  round. Measured: 2 = the start address does not exist; 3 = more than 8
  registers or a request running past the end of a range. The
  `read_register` action gives the matching hint for each code.
- **Minimum Home Assistant version is now 2024.12.0.** On 2024.11 the
  *Configure* dialog (options) could not be opened – this was already the
  case in 1.3.0. HACS offers the update from 2024.12 on.

### Changed

- **Log when a register block fails and recovers:** one warning, one info
  line on recovery. A Modbus exception is logged once per code instead of
  on every poll.
- **Error code 426 is shown as "Netz getrennt" (grid disconnected).** It
  is not in the manual; the device reports it as soon as the grid
  connection is cut.
- **Error messages and action fields translated** (English and German);
  icons for the error text sensor and all actions.
- **Register dump:** the areas `0x1100`–`0x1105` and `0x1200`–`0x1205` are
  labelled as MAC address and communication module.
- **`PARALLEL_UPDATES = 0`** for sensors and binary sensors.
- **Strict typing:** the code passes `mypy --strict` against Home
  Assistant 2026.12; a CI job checks it on every change.
- **Tests:** coverage up from 78 % to 99 % (181 tests against a Modbus
  simulator).
- **README reorganised:** what you need, installation, entities,
  options, troubleshooting and limitations first; services, register map,
  response checks and migration from YAML further down as collapsible
  sections.

### Neu

- **Verbindung ändern, ohne die Integration zu entfernen:** *Neu
  konfigurieren* ändert IP-Adresse, Port und Modbus-Adresse. Die
  Verbindung wird vorher geprüft, und es muss derselbe Jupiter antworten
  (MAC-Adresse). Entitäten, Verlauf und Einstellungen bleiben erhalten.
  Weil der Elfin nur eine Verbindung annimmt, gibt die laufende Abfrage
  sie für den Test frei; neu geladen wird einmal und nur bei einer
  Änderung.
- **Vollständiger Modbus-Registerscan (`marstek_jupiter.full_scan`).**
  Durchsucht den ganzen Modbus-Adressraum des Jupiter (0x0000–0xFFFF) und
  zeigt, auf welchen Holding-Registern das Gerät antwortet. Anders als der
  Registerabzug, der nur blockweise abtastet, fragt er jede Adresse
  einzeln ab und findet so auch ein einzelnes Register zwischen unbenutzten
  Adressen. Nützlich nach einem Firmware-Update, um zu sehen, ob Marstek
  Register ergänzt oder verschoben hat. Läuft im Hintergrund, während die
  Integration weiter abfragt (rund neun Stunden für den ganzen Bereich,
  oder nur einen gewählten Bereich), meldet alle fünf Minuten den Stand
  und endet mit einem Bericht aller gefundenen Register. Mit derselben
  Bezeichnung neu gestartet, setzt ein unterbrochener Scan dort fort, wo er
  aufgehört hat; `marstek_jupiter.full_scan_stop` hält ihn an.

### Behoben

- **Keine kurzen Unsinnswerte mehr.** Gelegentlich ordnet der Elfin eine
  verspätete Antwort der nächsten Anfrage zu, dann landeten Werte eines
  Blocks in einem anderen – für eine Abfrage konnte der Ladezustand auf
  0 % fallen oder ein PV-Eingang Leistung bei 0 V zeigen. Eine Antwort
  muss jetzt stimmig sein (PV-Leistung höchstens Spannung × Strom,
  Batteriespannung passend zu den Zellen, jeder Wert in seinem Bereich);
  sonst wird sie verworfen, die letzten guten Werte bleiben.
- **Kein kurzer Sprung mehr auf 0 % und 0,0 °C.** Das Gerät schickt
  gelegentlich eine Antwort nur aus Nullen; sie wird jetzt verworfen.
- **Gerät beim Start aus:** eine Protokollzeile statt Traceback, und ein
  Verbindungsversuch je Runde statt drei je Block – die Einrichtung hängt
  nicht mehr über eine Minute.
- **README:** Modbus-Exception 2 und 3 waren vertauscht beschrieben.
  Gemessen: 2 = die Startadresse gibt es nicht; 3 = mehr als 8 Register
  oder eine Anfrage über das Ende eines Bereichs hinaus. Der Dienst
  `read_register` gibt zu jedem Code den passenden Hinweis.
- **Mindestversion von Home Assistant ist jetzt 2024.12.0.** Unter 2024.11
  ließ sich der Dialog *Konfigurieren* (Einstellungen) nicht öffnen – das
  war schon in 1.3.0 so. HACS bietet das Update ab 2024.12 an.

### Geändert

- **Protokoll bei Ausfall und Rückkehr eines Registerblocks:** eine
  Warnung, bei Rückkehr eine Info-Zeile. Eine Modbus-Exception steht
  einmal je Code im Protokoll statt bei jeder Abfrage.
- **Fehlercode 426 heißt „Netz getrennt“.** Er steht nicht im Handbuch;
  das Gerät meldet ihn, sobald die Verbindung zum Netz unterbrochen ist.
- **Fehlermeldungen und Felder der Dienste übersetzt** (Deutsch und
  Englisch); Symbole für den Fehlertext-Sensor und alle Dienste.
- **Registerabzug:** Die Bereiche `0x1100`–`0x1105` und `0x1200`–`0x1205`
  heißen MAC-Adresse und Kommunikationsmodul.
- **`PARALLEL_UPDATES = 0`** für Sensoren und Binärsensoren.
- **Strenge Typprüfung:** der Code besteht `mypy --strict` gegen Home
  Assistant 2026.12; ein CI-Job prüft das bei jeder Änderung.
- **Tests:** Abdeckung von 78 % auf 99 % (181 Tests gegen einen
  Modbus-Simulator).
- **README neu gegliedert:** Was du brauchst, Installation, Entitäten,
  Einstellungen, Fehlersuche und Grenzen zuerst; Dienste, Registerkarte,
  Prüfung der Antworten und Umstieg von YAML weiter unten zum Aufklappen.

---

## 1.3.0

First step towards the Home Assistant Integration Quality Scale: all Bronze
rules are now met. Minor version step because actions are now registered
differently and an entity (the duplicate "Temperature raw") was removed.

Erster Schritt zur Home Assistant Integration Quality Scale: alle
Bronze-Regeln sind erfüllt. Neue Nebenversion, weil die Dienste jetzt anders
registriert werden und eine Entität (das Duplikat „Temperatur roh“) entfallen
ist.

### Changed

- **Actions are registered at startup** (`async_setup`) instead of when the
  config entry loads. `marstek_jupiter.register_dump` and `read_register` exist
  even while no entry is loaded, so automations don't fail with "action not
  found" during startup; a call then reports a clear error instead.
- **Actions only use loaded entries.** After unloading, an entry kept its
  closed connection; calls now refuse it. Wrong or missing `entry_id` raises a
  validation error instead of a generic one.
- **Setup only through the UI**: a `marstek_jupiter:` entry in
  `configuration.yaml` is rejected with a notice.
- **Temperature sensor renamed:** "Temperature (unconfirmed)" is now
  "Temperature". Only the displayed name changes; entity ID, history and
  statistics stay.
- **README:** new section on removing the integration; setup fields, option
  ranges and the availability of the actions are now documented.
- **Tests:** the setup dialog and the options are now fully covered (100 %),
  including the connection test against the simulator. CI runs on Python
  3.12, 3.13 and 3.14 (the latter is what Home Assistant 2026.12 uses).

### Removed

- **"Temperature raw (unconfirmed)"**, disabled by default. It read the same
  register with the same scaling as "Temperature" – a leftover from the old
  YAML package, which had a raw and a filtered temperature. Its registry
  entry is cleaned up on startup.

### Geändert

- **Dienste werden beim Start registriert** (`async_setup`) statt beim Laden
  des Eintrags. `marstek_jupiter.register_dump` und `read_register` gibt es
  damit auch, solange kein Eintrag geladen ist – Automationen scheitern beim
  Start nicht mehr an „Aktion nicht gefunden“, ein Aufruf meldet dann einen
  verständlichen Fehler.
- **Dienste nutzen nur geladene Einträge.** Nach dem Entladen behielt ein
  Eintrag seine geschlossene Verbindung; Aufrufe lehnen ihn jetzt ab. Eine
  falsche oder fehlende `entry_id` löst einen Eingabefehler statt eines
  allgemeinen Fehlers aus.
- **Einrichtung nur über die Oberfläche**: ein Eintrag `marstek_jupiter:` in
  der `configuration.yaml` wird mit Hinweis abgelehnt.
- **Temperatursensor umbenannt:** „Temperatur (unbestätigt)“ heißt jetzt
  „Temperatur“. Nur der angezeigte Name ändert sich; Entity-ID, Verlauf und
  Statistiken bleiben.
- **README:** neuer Abschnitt zum Entfernen der Integration; Felder der
  Einrichtung, Wertebereiche der Einstellungen und die Verfügbarkeit der
  Dienste sind jetzt beschrieben.
- **Tests:** Einrichtungsdialog und Optionen sind jetzt vollständig abgedeckt
  (100 %), inklusive Verbindungstest gegen den Simulator. Die CI prüft auf
  Python 3.12, 3.13 und 3.14 (Letzteres nutzt Home Assistant 2026.12).

### Entfernt

- **„Temperatur roh (unbestätigt)“**, standardmäßig abgeschaltet. Las
  dasselbe Register mit derselben Umrechnung wie „Temperatur“ – ein
  Überbleibsel des alten YAML-Pakets, das eine rohe und eine gefilterte
  Temperatur hatte. Der Registereintrag wird beim Start aufgeräumt.

---

## 1.2.7

### Fixed

- **Temperature stuck at 0.0 °C in frost.** Register `0x000E` is signed: at
  -2.0 °C the device returns 65516, i.e. -20 as int16. The plausibility filter
  checked the unsigned value against 0–70 °C and discarded every reading below
  zero, so the sensor stayed on the last value above zero. The register is now
  read as int16 and accepted between -30 and 70 °C.

### Behoben

- **Temperatur blieb bei Frost auf 0,0 °C stehen.** Register `0x000E` ist
  vorzeichenbehaftet: Bei -2,0 °C liefert das Gerät 65516, als int16 also -20.
  Der Plausibilitätsfilter prüfte den vorzeichenlosen Wert gegen 0–70 °C und
  verwarf jeden Messwert unter null, der Sensor blieb auf dem letzten Wert über
  null stehen. Das Register wird jetzt als int16 gelesen und zwischen -30 und
  70 °C angenommen.

---

## 1.2.6

### Changed

- **Ready for Home Assistant 2026.11.** `DeviceInfo` is a dataclass there; the
  MAC address was added afterwards with `info["connections"] = ...`, which only
  works through a compatibility layer that HA will remove. All fields are now
  passed to the constructor. Works unchanged on older versions.
- **Integration category** `energy.solar_batteries` in `manifest.json`, so the
  integration shows up under *Energy → Solar & batteries* in the Marketplace.
- **README:** HACS is built into Home Assistant 2026.11 as the Marketplace.

### Geändert

- **Bereit für Home Assistant 2026.11.** `DeviceInfo` ist dort eine Dataclass;
  die MAC-Adresse wurde nachträglich mit `info["connections"] = ...` gesetzt,
  was nur noch über eine Übergangsschicht läuft, die HA wieder entfernt. Alle
  Felder gehen jetzt in den Konstruktor. Ältere Versionen laufen unverändert.
- **Integrationskategorie** `energy.solar_batteries` in `manifest.json`, damit
  die Integration im Marketplace unter *Energie → Solar & Batterien* erscheint.
- **README:** HACS ist ab Home Assistant 2026.11 als Marketplace eingebaut.

---

## 1.2.5

### Changed

- **Releases ship as a ZIP file.** HACS now installs `marstek_jupiter.zip` from
  the release instead of the source code, which also makes the download counter
  in HACS work. Nothing changes in the integration itself.

### Geändert

- **Releases werden als ZIP-Datei ausgeliefert.** HACS installiert jetzt
  `marstek_jupiter.zip` aus dem Release statt des Quellcodes, dadurch
  funktioniert auch der Download-Zähler in HACS. An der Integration selbst
  ändert sich nichts.

---

## 1.2.4

### Fixed

- **`register_dump` failed when the label contained a `/`.** The label went into
  the file name unchanged, so `vor/update` raised an unhandled
  `FileNotFoundError`. It now runs through `homeassistant.util.slugify` first
  (thanks to @frenck for spotting this in the HACS review).

### Behoben

- **`register_dump` scheiterte, wenn das Label ein `/` enthielt.** Das Label ging
  unverändert in den Dateinamen, `vor/update` führte zu einem unbehandelten
  `FileNotFoundError`. Es läuft jetzt vorher durch `homeassistant.util.slugify`.

---

## 1.2.3

### Fixed

- **`sensor.py` and `binary_sensor.py` still referenced `adopted_entity_ids`.**
  The `_adopt_legacy_entities` feature was removed in v1.2.2 but two files
  still called `entry.runtime_data.adopted_entity_ids`, causing a setup error
  and leaving all entities unavailable after the update. The `adopted` parameter
  and the `entity_id` override are now gone from both files.
- **Translation strings for `adopt_legacy`** removed from `strings.json`,
  `translations/en.json` and `translations/de.json`.

### Behoben

- **`sensor.py` und `binary_sensor.py` griffen noch auf `adopted_entity_ids` zu.**
  Die Legacy-Übernahme wurde in v1.2.2 entfernt, aber beide Dateien riefen noch
  `entry.runtime_data.adopted_entity_ids` auf — dadurch schlug das Setup fehl
  und alle Entitäten blieben nach dem Update nicht verfügbar. Der `adopted`-
  Parameter und die `entity_id`-Zuweisung sind jetzt in beiden Dateien entfernt.
- **Übersetzungsstrings für `adopt_legacy`** aus `strings.json`,
  `translations/en.json` und `translations/de.json` entfernt.

---

## 1.2.2

### Removed (HACS review feedback)

- **Legacy entity adoption removed.** `_adopt_legacy_entities`, the `adopt_legacy`
  config option and the `legacy_unique_id` / `legacy_platform` fields in
  `sensor.py` and `binary_sensor.py` are gone. The code looked up registry
  entries of the `modbus` and `template` platforms and deleted them — an
  integration must not remove registry entries it does not own. Migrations
  from the old YAML package are now described in the README instead: remove
  the old package, restart Home Assistant, then rename the new entities to
  the old entity IDs in the UI if you want to preserve history.
- **`manifest.json` URLs corrected.** `documentation` and `issue_tracker` still
  pointed to the old repository name `marstek-jupiter-c-plus-hacs`; both now
  point to `ha-marstek-jupiter-c-plus`.

### Entfernt (HACS-Review-Feedback)

- **Legacy-Übernahme entfernt.** `_adopt_legacy_entities`, die Option
  `adopt_legacy` und die Felder `legacy_unique_id` / `legacy_platform` in
  `sensor.py` und `binary_sensor.py` sind weggefallen. Der Code suchte
  Registrierungseinträge der Plattformen `modbus` und `template` und löschte
  sie — eine Integration darf keine ihr nicht gehörenden Einträge entfernen.
  Die Migration vom alten YAML-Paket ist jetzt im README beschrieben:
  altes Paket entfernen, Home Assistant neu starten, dann die neuen Entitäten
  in der UI auf die alten Entity-IDs umbenennen, falls Verlauf erhalten
  bleiben soll.
- **`manifest.json`-URLs korrigiert.** `documentation` und `issue_tracker`
  zeigten noch auf den alten Repository-Namen `marstek-jupiter-c-plus-hacs`;
  beide zeigen jetzt auf `ha-marstek-jupiter-c-plus`.

---

## 1.2.1

The repository is now called `ha-marstek-jupiter-c-plus` – HACS does not
accept repository names containing "HACS". The `documentation` and
`issue_tracker` URLs in the manifest and the links in both READMEs point to
the new name. No functional change; old links keep redirecting.

Das Repository heißt jetzt `ha-marstek-jupiter-c-plus` – HACS nimmt keine
Repository-Namen auf, die „HACS“ enthalten. `documentation` und
`issue_tracker` im Manifest sowie die Links in beiden READMEs zeigen auf den
neuen Namen. Am Code ändert sich nichts; alte Links leiten weiter.

---

## 1.2.0

Same content as 1.2.0b2, promoted to a stable release: battery charge and
discharge power sensors, `entry_id` for the services, pytest test suite, CI
on Python 3.11 and 3.12, MQTT error fallback removed, temperature readings
below 5 °C no longer discarded, minimum Home Assistant version 2024.11.0.
The full list is in the 1.2.0b2 section below.

Erste reguläre Version der 1.2er-Reihe, inhaltlich identisch mit 1.2.0b2:
Sensoren für Batterie-Lade- und -Entladeleistung, `entry_id` für die
Dienste, Testsuite auf pytest, CI auf Python 3.11 und 3.12,
MQTT-Fehler-Fallback entfernt, Temperaturwerte unter 5 °C werden nicht mehr
verworfen, Mindestversion Home Assistant 2024.11.0. Die vollständige Liste
steht im Abschnitt 1.2.0b2.

---

## 1.2.0b2

1.2.0b1 was cut from a tree that did not yet contain the services, test suite and CI work
described in its release notes. Everything listed there ships with this version.

1.2.0b1 wurde aus einem Stand gebaut, der die in den Release-Notes beschriebene Arbeit an
Diensten, Testsuite und CI noch nicht enthielt. Alles, was dort steht, ist mit dieser
Version tatsächlich enthalten.

### New

- **Battery charge power and battery discharge power:** two sensors derived from
  *Battery power (calculated)*. *Charge power* is positive while the battery charges
  (zero otherwise), *discharge power* positive while it discharges. Both report W with
  the `power` device class and go straight into the Energy dashboard.

### Changed

- **Services `register_dump` and `read_register`** carry full names and descriptions and
  take an optional `entry_id` that selects the instance when more than one Jupiter is
  set up. With a single instance nothing changes.
- **Test suite moved to pytest:** ten files covering the register map, decoding, the
  coordinator, the sanity filter, sensors, services, diagnostics, the error watcher and
  the TCP transport.
- **CI workflow** runs pyflakes and the full suite on Python 3.11 and 3.12 in parallel.
- **Dependabot** checks GitHub Actions versions weekly.

### Fixed

- **Temperature was discarded below 5 °C.** The plausibility range for `0x000E` started
  at 5.0 °C, so in a cold garage or outdoors every winter reading was thrown away and the
  sensor silently kept showing the last autumn value. The range now starts at 0.0 °C.
  Whether the register counts below zero as int16 is still open — readings taken in frost
  are welcome in an issue.
- **The two new power sensors would have lost their names.** They were added to the
  translation files by hand but were missing from `build_translations.py`, so the next run
  of the generator would have deleted them and every entity would have fallen back to the
  device name. Both are in the generator now, and a test checks that every entity has a
  name in every language.
- **Minimum Home Assistant version corrected** from 2024.8.0 to 2024.11.0. The integration
  uses `entry.runtime_data`, passes `config_entry` to the coordinator and relies on the
  options flow providing `config_entry` itself — on 2024.8 the setup fails instead of
  reporting a version that is too old.

### Removed

- **MQTT error fallback option:** the "MQTT error sensor as second source" field is gone
  from the options, and so is the code behind it. Error codes are read exclusively over
  Modbus, which makes the integration fully local. The trade-off: a very short fault can
  slip through between two polls. Lower the polling interval or act on the
  `marstek_jupiter_error` event if that matters to you.

### Neu

- **Batterie Ladeleistung und Batterie Entladeleistung:** zwei Sensoren, abgeleitet aus
  *Batterieleistung (berechnet)*. *Ladeleistung* ist positiv, solange die Batterie lädt
  (sonst null), *Entladeleistung* positiv, solange sie entlädt. Beide liefern W mit der
  `power`-Device-Klasse und lassen sich direkt im Energie-Dashboard verwenden.

### Geändert

- **Dienste `register_dump` und `read_register`** haben vollständige Namen und
  Beschreibungen und nehmen ein optionales `entry_id`, das bei mehreren eingerichteten
  Jupiter die gemeinte Instanz auswählt. Mit einer Instanz ändert sich nichts.
- **Testsuite auf pytest umgestellt:** zehn Dateien für Registerkarte, Dekodierung,
  Coordinator, Plausibilitätsfilter, Sensoren, Dienste, Diagnose, Fehlerbeobachter und
  TCP-Transport.
- **CI-Workflow** führt pyflakes und die volle Suite parallel auf Python 3.11 und 3.12 aus.
- **Dependabot** prüft wöchentlich die Versionen der GitHub Actions.

### Behoben

- **Temperatur wurde unter 5 °C verworfen.** Die Plausibilitätsgrenze für `0x000E` begann
  bei 5,0 °C. Steht das Gerät kalt, wurde damit den ganzen Winter jeder Messwert verworfen,
  und der Sensor zeigte unbemerkt weiter den letzten Herbstwert. Die Grenze beginnt jetzt
  bei 0,0 °C. Ob das Register unter null als int16 weiterzählt, ist offen — Messwerte bei
  Frost gerne als Issue.
- **Die zwei neuen Leistungssensoren hätten ihre Namen verloren.** Sie waren von Hand in
  die Übersetzungsdateien eingetragen, fehlten aber in `build_translations.py`; der nächste
  Lauf des Generators hätte sie gelöscht, und dann fällt jede Entität auf den Gerätenamen
  zurück. Beide stehen jetzt im Generator, und ein Test prüft, dass jede Entität in jeder
  Sprache einen Namen hat.
- **Mindestversion von Home Assistant korrigiert**, von 2024.8.0 auf 2024.11.0. Die
  Integration nutzt `entry.runtime_data`, übergibt `config_entry` an den Coordinator und
  verlässt sich darauf, dass der Options-Flow `config_entry` selbst mitbringt — auf 2024.8
  scheitert die Einrichtung, statt eine zu alte Version zu melden.

### Entfernt

- **MQTT-Fehlercode-Fallback:** das Optionsfeld „MQTT-Fehlersensor als zweite Quelle" ist
  entfallen, und mit ihm der Code dahinter. Fehlercodes werden ausschließlich über Modbus
  gelesen, die Integration ist damit vollständig lokal. Der Preis: ein sehr kurzer Fehler
  kann zwischen zwei Abfragen durchrutschen. Wen das stört, setzt den Abfragetakt herunter
  oder wertet das Ereignis `marstek_jupiter_error` aus.

---

## 1.2.0b1

Only contained the two new power sensors and Dependabot. The other items of
its release notes reached the repository with 1.2.0b2.

Enthielt tatsächlich nur die beiden neuen Leistungssensoren und Dependabot.
Die übrigen Punkte der Release-Notes kamen erst mit 1.2.0b2 ins Repository.

---

## 1.1.0

### New

- Energy meters: PV energy, battery charged, battery discharged.

### Changed

- TCP reconnect logic improved.

### Removed

- Status and diagnostic entities without a known meaning.

### Neu

- Energiezähler: PV Energie, Batterie geladen, Batterie entladen.

### Geändert

- TCP-Wiederverbindung verbessert.

### Entfernt

- Status- und Diagnose-Entitäten ohne bekannte Bedeutung.

---

## 1.0.1

### Fixed

- Setup error (`NameError` on `entry`).

### Behoben

- Fehler beim Einrichten (`NameError` bei `entry`).

---

## 1.0.0

First stable version.

Erste stabile Version.
