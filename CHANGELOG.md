# Changelog

## 2.0.0b7

Test version, not released.

Testversion, nicht veröffentlicht.

### Added

- **Full scan (`marstek_jupiter.full_scan`).** Reads every address of the
  chosen range on its own and so also finds single registers between dead
  neighbours, which the coarse sweep of the register dump cannot. Runs in
  the background next to the regular polling (about six hours for the
  whole address space), posts its progress as a notification every five
  minutes and writes each address to
  `config/marstek_jupiter/vollsuche_<label>.jsonl` at once. The same call
  with the same label resumes after a restart or after
  `marstek_jupiter.full_scan_stop`. Silent addresses are asked again after
  a pause; a clear answer then counts as a dropout. Fires
  `marstek_jupiter_full_scan` with the summary when done. Ported from the
  `vollsuche.py` tool of the documentation repository, which mapped the
  device on 30.09.2026.

### Neu

- **Vollsuche (`marstek_jupiter.full_scan`).** Fragt jede Adresse des
  gewählten Bereichs einzeln ab und findet so auch einzelne Register
  zwischen toten Nachbarn, was die Grobsuche des Registerabzugs nicht
  kann. Läuft im Hintergrund neben der normalen Abfrage (gut sechs
  Stunden für den ganzen Adressraum), meldet den Stand alle fünf Minuten
  als Benachrichtigung und schreibt jede Adresse sofort nach
  `config/marstek_jupiter/vollsuche_<label>.jsonl`. Derselbe Aufruf mit
  derselben Bezeichnung setzt nach einem Neustart oder nach
  `marstek_jupiter.full_scan_stop` fort. Stumme Adressen werden nach einer
  Pause noch einmal gefragt; eine eindeutige Antwort zählt dann als
  Aussetzer. Am Ende kommt das Ereignis `marstek_jupiter_full_scan` mit
  der Zusammenfassung. Übernommen aus dem Werkzeug `vollsuche.py` des
  Doku-Repositories, mit dem das Gerät am 30.09.2026 vermessen wurde.

## 2.0.0b6

Test version, not released. Found in the check of 2.0.0b5 on 13.12.2026.

Testversion, nicht veröffentlicht. Gefunden bei der Prüfung von 2.0.0b5
am 13.12.2026.

### Fixed

- **Swapped responses from the Elfin are discarded.** On 13.12.2026 the
  Elfin answered the request for `0x0009`–`0x0010` with the content of
  `0x0001`–`0x0008`. Both blocks are 8 registers long and the transaction
  ID was correct, so nothing at protocol level showed it, and every value
  was within its limits on its own: state of charge 0 %, battery 48.8 V,
  PV4 407 W at 0 V for one poll. A response now has to be consistent: PV
  power at most voltage × current for each input in the block, battery
  voltage matching 16 cells (±2.0 V, as soon as fresh cell voltages are
  known). Otherwise the whole response is discarded and the last good
  values stay; it counts as a failed read.
- **A value out of range discards the whole response.** Until 2.0.0b5
  only that one value was dropped and the rest of the response was used.
  An out-of-range value is a sign of a swapped response, for example when
  `0x0001`–`0x0008` gets the content of `0x0009`–`0x0010`.

### Changed

- **Error code 426 is shown as "Netz getrennt" (grid disconnected).** It
  is not in the manual; observed twice on 13.12.2026 right after the
  grid plug was pulled.
- **Register dump:** the areas `0x1100`–`0x1105` and `0x1200`–`0x1205` are
  labelled as MAC address and communication module instead of "status
  flags".
- **README:** tested with firmware 143.39.213.110; consistency check and
  error code 426 described.

### Behoben

- **Vertauschte Antworten des Elfin werden verworfen.** Am 13.12.2026
  beantwortete der Elfin die Anfrage für `0x0009`–`0x0010` mit dem Inhalt
  von `0x0001`–`0x0008`. Beide Blöcke sind 8 Register lang, die
  Transaktionsnummer stimmte – auf Protokollebene war nichts zu sehen, und
  jeder Wert lag für sich im gültigen Bereich: Ladezustand 0 %, Batterie
  48,8 V, PV4 407 W bei 0 V für eine Abfrage. Eine Antwort muss jetzt in
  sich stimmig sein: PV-Leistung höchstens Spannung × Strom für jeden
  Eingang im Block, Batteriespannung passend zu 16 Zellen (±2,0 V, sobald
  frische Zellspannungen vorliegen). Sonst wird die ganze Antwort
  verworfen, die letzten guten Werte bleiben; sie zählt als gescheiterte
  Lesung.
- **Ein Wert außerhalb seines Bereichs verwirft die ganze Antwort.** Bis
  2.0.0b5 wurde nur dieser eine Wert verworfen und der Rest übernommen.
  Ein Wert außerhalb des Bereichs ist ein Zeichen für eine vertauschte
  Antwort, etwa wenn `0x0001`–`0x0008` den Inhalt von `0x0009`–`0x0010`
  bekommt.

### Geändert

- **Fehlercode 426 heißt jetzt „Netz getrennt“.** Steht nicht im
  Handbuch; am 13.12.2026 zweimal direkt nach dem Ziehen des Netzsteckers
  beobachtet.
- **Registerabzug:** Die Bereiche `0x1100`–`0x1105` und `0x1200`–`0x1205`
  heißen MAC-Adresse und Kommunikationsmodul statt „Statusflags“.
- **README:** getestet mit Firmware 143.39.213.110; Stimmigkeitsprüfung
  und Fehlercode 426 beschrieben.

## 2.0.0b5

Test version, not released. Checked on the real device on 11.12.2026.

Testversion, nicht veröffentlicht. Am 11.12.2026 am echten Gerät
nachgeprüft.

### Fixed

- **README: Modbus exceptions 2 and 3 described the wrong way round.**
  Measured on the device: 2 = the start address does not exist; 3 = more
  than 8 registers, *or* a request that starts at a valid address and runs
  past the end of the range. The `read_register` action now gives the
  matching hint for each code instead of always explaining code 2.
- **No "known limitation" for `register_dump` after all.** 1.4.0b1 and
  1.4.0b3 documented that the dump misses `0x002A`. That came from the test
  simulator, which lacked `0x0026`–`0x0029`. On the device the data block
  runs without gaps to `0x002A` (`0x0026`–`0x0029` answer after about
  3.6 s, within the timeout), and the dump finds every register. Simulator
  and tests now match the device; the limitation is removed from README
  and CHANGELOG.

### Behoben

- **README: Modbus-Exception 2 und 3 waren vertauscht beschrieben.** Am
  Gerät gemessen: 2 = die Startadresse gibt es nicht; 3 = mehr als 8
  Register, *oder* eine Anfrage beginnt gültig und reicht über das Ende des
  Bereichs. Der Dienst `read_register` gibt jetzt zu jedem Code den
  passenden Hinweis, statt immer Code 2 zu erklären.
- **Doch keine „bekannte Einschränkung“ beim Registerabzug.** 1.4.0b1 und
  1.4.0b3 beschrieben, dass der Abzug `0x002A` übersieht. Das stammte aus
  dem Test-Simulator, dem `0x0026`–`0x0029` fehlten. Am Gerät reicht der
  Datenblock lückenlos bis `0x002A` (`0x0026`–`0x0029` antworten nach rund
  3,6 s, innerhalb des Timeouts), und der Abzug findet jedes Register.
  Simulator und Tests stimmen jetzt mit dem Gerät überein; die
  Einschränkung ist aus README und CHANGELOG entfernt.

## 2.0.0b4

Test version, not released. Found in the interim check of 2.0.0b3.

Testversion, nicht veröffentlicht. Gefunden bei der Zwischenprüfung von
2.0.0b3.

### Fixed

- **State of charge and temperature briefly at 0.** On 09.12.2026 the
  device answered one poll of `0x0009`–`0x0010` with zeros only. The
  plausibility filter discarded the battery voltage (0 V is impossible),
  but 0 % and 0.0 °C are valid values and got through for one round. A
  response made of zeros only is now discarded as a whole if its block
  contains a value that can never be 0 (battery or cell voltage); the last
  good values stay. It counts as a failed read, so a device that keeps
  sending zeros makes the block unavailable after three rounds. The PV
  block, where zeros are normal at night, is not affected.

### Behoben

- **Ladezustand und Temperatur kurz auf 0.** Am 09.12.2026 beantwortete
  das Gerät eine Abfrage von `0x0009`–`0x0010` nur mit Nullen. Der
  Plausibilitätsfilter verwarf die Batteriespannung (0 V ist unmöglich),
  0 % und 0,0 °C sind aber gültige Werte und kamen für eine Runde durch.
  Eine Antwort nur aus Nullen wird jetzt ganz verworfen, wenn ihr Block
  einen Wert enthält, der nie 0 sein kann (Batterie- oder Zellspannung);
  die letzten guten Werte bleiben. Sie zählt als gescheiterte Lesung –
  schickt das Gerät dauerhaft Nullen, wird der Block nach drei Runden
  nicht verfügbar. Der PV-Block, in dem nachts Nullen normal sind, ist
  nicht betroffen.

## 2.0.0b3

Test version, not released. Found while testing 2.0.0b2 on the real
device.

Testversion, nicht veröffentlicht. Gefunden beim Test von 2.0.0b2 am
echten Gerät.

### Fixed

- **"Reconfigure" reloaded the integration twice** and Home Assistant
  logged a warning ("has an update listener and should use it for
  scheduling a reload"). A loaded entry is now reloaded only by its own
  update listener, and only if the connection actually changed. An entry
  waiting for a retry – typically because the device got a new IP
  address – is reloaded by the dialog itself. The same applies when the
  same device is added again with a new address.

### Behoben

- **„Neu konfigurieren“ lud die Integration doppelt neu**, und Home
  Assistant schrieb eine Warnung ins Protokoll („has an update listener
  and should use it for scheduling a reload“). Ein geladener Eintrag wird
  jetzt nur über seinen eigenen Update-Listener neu geladen, und nur, wenn
  sich die Verbindung wirklich geändert hat. Ein Eintrag, der auf einen
  neuen Versuch wartet – typisch, wenn das Gerät eine neue IP-Adresse
  bekommen hat –, wird vom Dialog selbst neu geladen. Dasselbe gilt, wenn
  dasselbe Gerät mit neuer Adresse erneut hinzugefügt wird.

## 2.0.0b2

Test version, not released. Found while testing 2.0.0b1 on the real
device.

Testversion, nicht veröffentlicht. Gefunden beim Test von 2.0.0b1 am
echten Gerät.

### Fixed

- **"Reconfigure" always failed with "No response".** The Elfin accepts
  only one connection, and the running integration was holding it, so
  the connection test could not get through – even with the correct
  address. The running poll now releases its connection for the test and
  reconnects afterwards. Adding the same device again (to update its IP
  address) had the same problem and is fixed too.

### Behoben

- **„Neu konfigurieren“ scheiterte immer mit „Keine Antwort“.** Der Elfin
  nimmt nur eine Verbindung an, und die laufende Integration hielt sie –
  der Verbindungstest kam deshalb nicht durch, auch mit richtiger
  Adresse. Die laufende Abfrage gibt ihre Verbindung für den Test jetzt
  frei und verbindet danach wieder. Dasselbe Problem hatte das erneute
  Hinzufügen desselben Geräts (um die IP-Adresse zu aktualisieren); auch
  das ist behoben.

## 2.0.0b1

Test version, not released. The integration now meets every rule of the
Home Assistant Integration Quality Scale (self-assessment: Platinum).
The major version marks that milestone – **nothing breaks**: entity IDs,
history, options and automations stay as they are.

Testversion, nicht veröffentlicht. Die Integration erfüllt jetzt jede
Regel der Home Assistant Integration Quality Scale (Selbsteinschätzung:
Platin). Die neue Hauptversion markiert diesen Schritt – **es bricht
nichts**: Entity-IDs, Verlauf, Einstellungen und Automationen bleiben,
wie sie sind.

### Changed

- **Strict typing:** the code passes `mypy --strict` against Home
  Assistant 2026.12. A new CI job checks it on every change. The config
  entry carries its runtime data typed (`JupiterConfigEntry`).
- **Quality scale:** self-assessment raised to Platinum.

### Geändert

- **Strenge Typprüfung:** der Code besteht `mypy --strict` gegen Home
  Assistant 2026.12. Ein neuer CI-Job prüft das bei jeder Änderung. Der
  Konfigurationseintrag trägt seine Laufzeitdaten typisiert
  (`JupiterConfigEntry`).
- **Quality Scale:** Selbsteinschätzung auf Platin angehoben.

## 1.4.0b3

Test version, not released. All Gold rules of the Home Assistant
Integration Quality Scale are now met.

Testversion, nicht veröffentlicht. Alle Gold-Regeln der Home Assistant
Integration Quality Scale sind erfüllt.

### New

- **Change the connection without removing the integration:**
  *Reconfigure* on the integration changes IP address, port and Modbus
  unit ID. The connection is checked first, and the same Jupiter has to
  answer (MAC address). Entities, history and options are kept.

### Changed

- **Error messages translated.** Messages of the actions and of the setup
  come from the translation files, in English and German.
- **Device unreachable at startup** is reported as "not reachable" with
  the address; newer Home Assistant versions log it at info level instead
  of as an error.
- **Icons** of the error text sensor and both actions are in `icons.json`.
- **README:** new sections *Use cases*, *Supported devices* (tested with
  the Elfin EE11C) and *Known limitations*; how to change the connection.
- **Quality scale:** self-assessment raised to Gold.

### Neu

- **Verbindung ändern, ohne die Integration zu entfernen:** *Neu
  konfigurieren* an der Integration ändert IP-Adresse, Port und
  Modbus-Adresse. Die Verbindung wird vorher geprüft, und es muss derselbe
  Jupiter antworten (MAC-Adresse). Entitäten, Verlauf und Einstellungen
  bleiben erhalten.

### Geändert

- **Fehlermeldungen übersetzt.** Meldungen der Dienste und der Einrichtung
  kommen aus den Übersetzungsdateien, auf Deutsch und Englisch.
- **Gerät beim Start nicht erreichbar** wird als „nicht erreichbar“ mit
  Adresse gemeldet; neuere Home-Assistant-Versionen protokollieren das auf
  Info-Stufe statt als Fehler.
- **Symbole** des Fehlertext-Sensors und beider Dienste stehen in
  `icons.json`.
- **README:** neue Abschnitte *Wofür*, *Unterstützte Geräte* (getestet
  mit dem Elfin EE11C) und *Bekannte Einschränkungen*; wie man die
  Verbindung ändert.
- **Quality Scale:** Selbsteinschätzung auf Gold angehoben.

## 1.4.0b2

Test version, not released. Found while testing 1.4.0b1 with the Elfin
switched off.

Testversion, nicht veröffentlicht. Gefunden beim Test von 1.4.0b1 mit
ausgeschaltetem Elfin.

### Fixed

- **Device off at startup: one log line instead of a traceback.** If no
  block had ever been read, the coordinator passed the Modbus error on
  unchanged, and Home Assistant logged it as "Unexpected error" with a
  full traceback. It now raises `UpdateFailed`, which Home Assistant logs
  as a single line before retrying the setup.
- **Unreachable device: one connection attempt per round.** When the
  connection could not be opened, every block of the round tried again on
  its own, three times each. With the Elfin off, one round took over a
  minute and the setup hung in "initializing" just as long. The remaining
  blocks now count as failed without a new attempt.

### Behoben

- **Gerät beim Start aus: eine Protokollzeile statt Traceback.** Wurde
  noch nie ein Block gelesen, gab der Coordinator den Modbus-Fehler
  unverändert weiter, und Home Assistant protokollierte ihn als
  „Unexpected error“ mit vollem Traceback. Jetzt kommt `UpdateFailed`,
  das Home Assistant als eine Zeile protokolliert, bevor es die
  Einrichtung erneut versucht.
- **Gerät nicht erreichbar: ein Verbindungsversuch je Runde.** Kam keine
  Verbindung zustande, versuchte es jeder Block der Runde noch einmal
  selbst, jeweils dreimal. Bei ausgeschaltetem Elfin dauerte eine Runde
  über eine Minute, und die Einrichtung hing genauso lange auf
  „Initialisierung“. Die restlichen Blöcke zählen jetzt ohne neuen Versuch
  als Fehlversuch.

## 1.4.0b1

Test version, not released. All Silver rules of the Home Assistant
Integration Quality Scale are now met.

Testversion, nicht veröffentlicht. Alle Silber-Regeln der Home Assistant
Integration Quality Scale sind erfüllt.

### Changed

- **Log when a register block fails and recovers.** One warning when the
  entities of a block become unavailable, one info line when the block is
  read again. A Modbus exception (register map does not match the
  firmware) was logged on every poll; it is now logged once per code.
- **`PARALLEL_UPDATES = 0`** for sensors and binary sensors: all values
  come from the coordinator.
- **Tests:** coverage up from 78 % to 98 %. Setup, unload, removal, both
  actions and the polling logic now run against the Modbus simulator.
- **Quality scale:** self-assessment raised to Silver.

### Geändert

- **Protokoll bei Ausfall und Rückkehr eines Registerblocks.** Eine
  Warnung, wenn die Entitäten eines Blocks nicht verfügbar werden, eine
  Info-Zeile, wenn der Block wieder gelesen wird. Eine Modbus-Exception
  (Registerkarte passt nicht zur Firmware) stand bisher bei jeder Abfrage
  im Protokoll; jetzt einmal je Code.
- **`PARALLEL_UPDATES = 0`** für Sensoren und Binärsensoren: alle Werte
  kommen aus dem Coordinator.
- **Tests:** Abdeckung von 78 % auf 98 %. Einrichten, Entladen,
  Entfernen, beide Dienste und die Abfragelogik laufen jetzt gegen den
  Modbus-Simulator.
- **Quality Scale:** Selbsteinschätzung auf Silber angehoben.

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

Das Repository heißt jetzt `ha-marstek-jupiter-c-plus` — HACS nimmt keine Repository-Namen auf, die "HACS" enthalten. `documentation` und `issue_tracker` im Manifest sowie die Links in beiden READMEs zeigen auf den neuen Namen. Am Code der Integration ändert sich nichts. Alte Links leiten weiter, ein manuelles Eingreifen ist nicht nötig.

The repository is now called `ha-marstek-jupiter-c-plus` — HACS does not accept repository names containing "HACS". The `documentation` and `issue_tracker` URLs in the manifest and the links in both READMEs point to the new name. No functional change. Old links keep redirecting, nothing to do on your side.

---

## 1.2.0

Erste reguläre Version der 1.2er-Reihe, inhaltlich identisch mit 1.2.0b2: die beiden Sensoren für Batterie-Ladeleistung und -Entladeleistung, `entry_id` für die Dienste, Testsuite auf pytest, CI auf Python 3.11 und 3.12, MQTT-Fehler-Fallback entfernt, Temperaturwerte unter 5 °C werden nicht mehr verworfen, Mindestversion Home Assistant 2024.11.0. Die vollständige Auflistung mit Begründungen steht im Abschnitt 1.2.0b2 weiter unten.

Same content as 1.2.0b2, promoted to a stable release: battery charge and discharge power sensors, `entry_id` for the services, pytest test suite, CI on Python 3.11 and 3.12, MQTT error fallback removed, temperature readings below 5 °C no longer discarded, minimum Home Assistant version 2024.11.0. See the 1.2.0b2 section below for the full list.

---

## 1.2.0b2

### New

- **Battery charge power and battery discharge power:** two sensors derived from
  *Battery power (calculated)*. *Charge power* is positive while the battery charges
  (zero otherwise), *discharge power* positive while it discharges. Both report W with
  the `power` device class and go straight into the Energy dashboard.

### Improved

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

### Note

1.2.0b1 was cut from a tree that did not yet contain the services, test suite and CI work
described in its release notes. Everything listed there ships with this version.

---

### Deutsch

#### Neu

- **Batterie Ladeleistung und Batterie Entladeleistung:** zwei Sensoren, abgeleitet aus
  *Batterieleistung (berechnet)*. *Ladeleistung* ist positiv, solange die Batterie lädt
  (sonst null), *Entladeleistung* positiv, solange sie entlädt. Beide liefern W mit der
  `power`-Device-Klasse und lassen sich direkt im Energie-Dashboard verwenden.

#### Verbessert

- **Dienste `register_dump` und `read_register`** haben vollständige Namen und
  Beschreibungen und nehmen ein optionales `entry_id`, das bei mehreren eingerichteten
  Jupiter die gemeinte Instanz auswählt. Mit einer Instanz ändert sich nichts.
- **Testsuite auf pytest umgestellt:** zehn Dateien für Registerkarte, Dekodierung,
  Coordinator, Plausibilitätsfilter, Sensoren, Dienste, Diagnose, Fehlerbeobachter und
  TCP-Transport.
- **CI-Workflow** führt pyflakes und die volle Suite parallel auf Python 3.11 und 3.12 aus.
- **Dependabot** prüft wöchentlich die Versionen der GitHub Actions.

#### Behoben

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

#### Entfernt

- **MQTT-Fehlercode-Fallback:** das Optionsfeld „MQTT-Fehlersensor als zweite Quelle" ist
  entfallen, und mit ihm der Code dahinter. Fehlercodes werden ausschließlich über Modbus
  gelesen, die Integration ist damit vollständig lokal. Der Preis: ein sehr kurzer Fehler
  kann zwischen zwei Abfragen durchrutschen. Wen das stört, setzt den Abfragetakt herunter
  oder wertet das Ereignis `marstek_jupiter_error` aus.

#### Hinweis

1.2.0b1 wurde aus einem Stand gebaut, der die in den Release-Notes beschriebene Arbeit an
Diensten, Testsuite und CI noch nicht enthielt. Alles, was dort steht, ist mit dieser
Version tatsächlich enthalten.

---

## 1.2.0b1

Enthielt tatsächlich nur die beiden neuen Leistungssensoren und Dependabot. Die übrigen
Punkte der Release-Notes kamen erst mit 1.2.0b2 ins Repository.

---

## 1.1.0

- Energiezähler: PV Energie, Batterie geladen/entladen
- Status- und Diagnose-Entitäten entfernt
- TCP-Reconnect-Logik verbessert

## 1.0.1

- Bugfix: Setup-Fehler (NameError entry)

## 1.0.0

- Erste stabile Version
