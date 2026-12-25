<p align="center">
  <img src="https://raw.githubusercontent.com/Lordodin838/ha-marstek-jupiter-c-plus/main/custom_components/marstek_jupiter/brand/icon@2x.png" alt="Logo" width="112">
</p>

<h1 align="center">Marstek Jupiter C+</h1>

<p align="center">
  The Marstek Jupiter C+ in Home Assistant – local over Modbus TCP,<br>
  no cloud, set up in two minutes.
</p>

<p align="center">
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/releases"><img src="https://img.shields.io/github/v/release/Lordodin838/ha-marstek-jupiter-c-plus?label=Version" alt="Version"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Default-41BDF5" alt="HACS"></a>
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Lordodin838/ha-marstek-jupiter-c-plus/validate.yml?label=Tests" alt="Tests"></a>
  <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/custom_components/marstek_jupiter/quality_scale.yaml"><img src="https://img.shields.io/badge/Quality_Scale-Platinum-7FB8C8" alt="Quality Scale: Platinum"></a>
</p>

<p align="center">
  <b>🇬🇧 English</b> · <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/README.de.md">🇩🇪 Deutsch</a>
</p>

---

## What it does

- ⚡ **Power, state of charge and grid every 10 s** – from a single
  request, so all from the same moment
- 🔋 **Ready-made meters for the Energy dashboard** – PV, battery charged
  and discharged, no helpers needed
- 🧾 **Errors in plain text** – as a notice under *Repairs* and as an
  event for push notifications
- 🩺 **Keep an eye on the battery** – highest and lowest cell voltage and
  their difference show an ageing cell early
- 🛡️ **Clean values** – swapped, late and empty responses from the
  converter are detected and discarded
- ✅ **UI only** – no YAML, no cloud, no extra packages; the integration
  only reads and never writes to the device

---

## What you need

1. **Marstek Jupiter C+** – tested with the Jupiter C 800 W
2. **Elfin EE11C** (LAN) or **EW11** (Wi-Fi) on the RS485 port of the Jupiter
3. **Home Assistant 2024.12** or newer

| Device | Status |
|---|---|
| Jupiter C 800 W | ✅ tested with firmware<br>144.39.213.110<br>143.39.213.110<br>142.37.213.110<br>☑️ register map checked only<br>138.37.213.110 |
| Jupiter C 600 / 1000 W, Jupiter E 600 / 800 / 1000 W | ☑️ recognised, not tested |
| Elfin EE11C (LAN) | ✅ tested |
| Elfin EW11 (Wi-Fi) | ☑️ same function, not tested |
| Venus and other Marstek storage | ❌ not supported (different register map) |

> ⚠️ The Elfin accepts **only one connection**. Don't run a second program
> or a second Modbus package on the same converter.

<details>
<summary><b>Elfin settings</b></summary>

| Setting | Value |
|---|---|
| Serial port | 115200 Bd, 8 / None / 1 |
| Protocol | Modbus |
| Flow control | Half Duplex |
| CLI | Disabled |
| Network | TCP Server, port 502, route UART |

</details>

Reports on other Jupiter models are welcome as an
[issue](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues).

---

## Installation

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Lordodin838&repository=ha-marstek-jupiter-c-plus&category=integration)

1. In HACS – built in as *Settings → Marketplace* from Home Assistant
   2026.11 – search for **Marstek Jupiter C+** or use the button above.
2. *Download* and restart Home Assistant.
3. *Settings → Devices & services → Add integration → Marstek Jupiter C+*.
4. Enter the address of the Elfin:

| Field | Default | |
|---|---|---|
| IP address | – | address of the Elfin, best fixed in your router |
| Port | 502 | as set in the Elfin |
| Modbus unit ID | 1 | address of the Jupiter on the RS485 bus |

The integration reads the device once as a test and recognises it by its
MAC address. Home Assistant then reports new versions under *Settings →
Updates* by itself.

<details>
<summary><b>Manual installation</b></summary>

Unpack `marstek_jupiter.zip` from the
[latest release](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/releases/latest)
into a new folder `config/custom_components/marstek_jupiter/` (the files
sit directly in the archive, without a subfolder) and restart.

**The folder must be named exactly `marstek_jupiter`.** With any other
name all values still work, but every entity is named like the device and
gets an ID like `sensor.marstek_jupiter_c_15`.

</details>

<details>
<summary><b>Added as a custom repository before?</b></summary>

The integration is in the HACS default list. You can remove the entry
under *Custom repositories*; the installed integration stays.

</details>

---

## Entities

47 entities on the device “Marstek Jupiter C+”. Each one can be renamed
in the UI.

| Group | Entities | Interval |
|---|---|---|
| **Power** | PV1–4 power, voltage, current · PV total power · Grid power ¹ · Battery power (calculated) ² · Battery charge and discharge power | 10 s |
| **Battery** | State of charge · Battery voltage · Temperature ³ | 10 s |
| **Cells** | Cell voltage max and min · Cell voltage delta ⁴ | 60 s |
| **Energy** | PV energy · Battery charged · Battery discharged · Daily and monthly generation · Daily and monthly grid feed-in | 10 s / 60 s |
| **Status** | Error code and description · PV1–4 status · Inverter status | 60 s / 300 s |
| **Diagnostics** | EMS, inverter, MPPT, BMS and display version · Device type · Communication module firmware · Device ID ⁵ · MAC address ⁵ | 60 s / 1 h |

¹ positive = export, negative = import ·
² PV minus grid power; positive = charging, negative = discharging ·
³ measured inside the device, follows the surroundings ·
⁴ below 50 mV the pack is healthy, above 100 mV a cell is drifting away ·
⁵ disabled by default

### Energy dashboard

| Section | Entity |
|---|---|
| Solar | PV energy |
| Battery – energy going in | Battery charged |
| Battery – energy coming out | Battery discharged |
| Battery – state of charge | State of charge |

The integration accumulates these three meters itself from the 10 s
values. If the connection drops for more than 60 s, the gap is not
extrapolated; the totals survive restarts. “Charged” includes the
conversion losses (about 6 %).

### Error notices

When the Jupiter reports an error code, it appears under *Settings →
Repairs* with the text from the manual and disappears once the code is
back at 0. For a push notification there is the event
`marstek_jupiter_error`:

```yaml
triggers:
  - trigger: event
    event_type: marstek_jupiter_error
    event_data:
      active: true
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: "Jupiter C+ error {{ trigger.event.data.code_hex }}"
      message: "{{ trigger.event.data.description }}"
```

The event carries `active` (error present / cleared), `code` and
`code_hex` (e.g. `1062` / `0x426`), `description` and `previous_code`.

---

## Options

*Settings → Devices & services → Marstek Jupiter C+ → Configure*

| Option | Default | Range |
|---|---|---|
| Fast interval (power, state of charge) | 10 s | 5–300 s |
| Slow interval (counters, versions) | 60 s | 30–3600 s |
| Status flags | 300 s | 30–3600 s |
| Timeout | 5 s | 1–30 s |
| Pause between two requests | 0.15 s | 0–2 s |

The defaults suit almost every setup. Don't set the timeout below 5 s –
otherwise a late answer arrives while the next request is already
running.

**New IP address or another port?** *Settings → Devices & services →
Marstek Jupiter C+* → ⋮ → *Reconfigure*. The connection is checked first;
entities, history and options are kept.

---

## Troubleshooting

<details>
<summary><b>Entities are “unavailable”</b></summary>

A register block could not be read three times in a row. This is also
logged as a warning. Check:

1. Is the Elfin reachable and set up correctly (see *What you need*)?
2. Is a second program connected to the converter?
3. Is the timeout below 5 s?

Once the connection is back, the entities become available again by
themselves.

</details>

<details>
<summary><b>All entities are named “Marstek Jupiter C+”</b></summary>

The folder is not named `marstek_jupiter` – see *Manual installation*.
Rename it and restart.

</details>

<details>
<summary><b>Phase detection shows 0 after a firmware update</b></summary>

Seen several times after firmware updates. Restart the phase detection in
the Marstek app or restart the device once.

</details>

<details>
<summary><b>Alarm 1345 in the Marstek app, but no notice here</b></summary>

1345 is most likely the battery's cold protection (LiFePO4 must not be
charged below 0 °C). It is an alarm, not an error: it is not available
over Modbus, and the error code stays at 0.

</details>

<details>
<summary><b>Error code 426</b></summary>

Not in the manual. Observed on the device: it appears seconds after the
grid connection is cut and clears when the grid is back – shown as
“Netz getrennt” (grid disconnected).

</details>

---

## Limitations

- **Read-only.** Charge power, discharge limits or schedules cannot be
  set with it.
- **What the device does not provide is not available here either:** no
  measured battery power (it is calculated from PV and grid), no voltages
  of the 16 individual cells, no depth of discharge.
- **Short errors** between two polls can go unnoticed; the error code is
  read every 60 s.

---

## Services

Three services help to examine the device – especially around firmware
updates. All of them use the same connection as the regular polling and
cannot collide with it. They are available as soon as Home Assistant has
started.

With several Jupiter devices set up, the field `entry_id` selects the
device; with only one it is picked automatically.

| Service | Purpose | Duration |
|---|---|---|
| `register_dump` | snapshot of all readable registers, e.g. before and after a firmware update | a few minutes |
| `full_scan` | Modbus register scan: every address on its own – also finds registers between unused addresses | about 9 h, in the background |
| `read_register` | read up to 8 registers at once | immediate |

Results are written to `config/marstek_jupiter/`.

<details>
<summary><b>Register dump – <code>marstek_jupiter.register_dump</code></b></summary>

```yaml
action: marstek_jupiter.register_dump
data:
  label: before-update
  sweep: false
```

Result as `.json` and `.txt`. Every value is read three times; if it
changes in between, it is marked `NEIN` in the column *sicher* (certain).
Two dumps from before and after an update can be compared directly. The
event `marstek_jupiter_register_dump` fires when done.

`sweep: true` also probes the whole address space coarsely. That finds new
blocks, but no single registers between dead neighbours – that is what
the Modbus register scan is for.

</details>

<details>
<summary><b>Modbus register scan – <code>marstek_jupiter.full_scan</code></b></summary>

```yaml
action: marstek_jupiter.full_scan
data:
  label: registerscan
  start: 0
  end: 65535
```

Reads every address on its own. The whole address space takes about nine
hours (about two addresses per second); the integration keeps polling
normally in the meantime.

- **Progress:** every five minutes as a notification, at the end a
  summary and the event `marstek_jupiter_full_scan`.
- **Resume:** every address is written to `registerscan_<label>.jsonl` at
  once. After a restart or `marstek_jupiter.full_scan_stop`, the same call
  with the same label resumes there; `restart: true` sets the old file
  aside and starts over.
- **Dropouts:** an address that stays silent is asked again after a
  pause. If that brings a clear answer, it is listed as a dropout in the
  report.
- **Elfin timeout:** `0x0026`–`0x0029` answer only after about 3.6 s. To
  find them, the Elfin's Modbus timeout must be **fixed at 4500 ms or
  more**; on *Auto* they show up as conspicuous.

To stop:

```yaml
action: marstek_jupiter.full_scan_stop
```

</details>

<details>
<summary><b>Read registers – <code>marstek_jupiter.read_register</code></b></summary>

```yaml
action: marstek_jupiter.read_register
data:
  address: 0x0010
  count: 1
  data_type: uint16
response_variable: result
```

`count` 1 to 8; `data_type` `uint16`, `int16`, `uint32`, `int32`,
`string` (ASCII) or `raw`.

**Modbus exception in the response:**

| Code | Meaning | Remedy |
|---|---|---|
| 2 | The start address does not exist | Check the address; after a firmware update compare register dumps |
| 3 | More than 8 registers, or the request starts at a valid address and runs past the end of the range (e.g. 8 registers from `0x1008`) | Reduce `count` |

</details>

---

## Technical details

<details>
<summary><b>Register map</b></summary>

Measured on a Jupiter C 800 W with a Modbus register scan over all 65,536
addresses. Exactly four ranges with 65 registers in total
are valid: `0x0001`–`0x002A`, `0x1000`–`0x100A`, `0x1100`–`0x1105`,
`0x1200`–`0x1205`. The firmware updates to BMS 39, EMS 143 and EMS 144
did not change them.

| Register | Content |
|---|---|
| `0x0001`–`0x000C` | PV1–4 voltage, current, power each |
| `0x000D` | Grid power, **int16** |
| `0x000E` | Temperature, **int16** |
| `0x000F` | Battery voltage |
| `0x0010` | State of charge |
| `0x0011` | Error code (decimal; the manual lists it in hex) |
| `0x0013`–`0x001A` | Daily and monthly generation, daily and monthly feed-in, uint32 each |
| `0x001B` | Device ID |
| `0x001C`–`0x001F`, `0x0022` | Versions EMS, inverter, MPPT, BMS, display |
| `0x0020` / `0x0021` | Cell voltage max / min |
| `0x0025` | Device type |
| `0x1004`–`0x1008` | PV1–4 status, inverter status |
| `0x1100`–`0x1105` | MAC address, ASCII |
| `0x1200`–`0x1205` | Communication module firmware, ASCII |

**Read without an entity of their own:** `0x0012`, `0x0023`, `0x0024`
and the status flags `0x1000`–`0x1003`, `0x1009`, `0x100A`.
**Not read:** `0x0026`–`0x002A` – they exist, but `0x0026`–`0x0029`
answer only after about 3.6 s and always return 1, 0, 1, 0.
**Not available:** a register for DC battery power, depth of discharge or
individual cell voltages. `0x4000`–`0x43FF` is write-only; this
integration never writes.

Registers are read in blocks of at most 8:

| Interval | Blocks |
|---|---|
| 10 s | `0x0001`–`0x0008`, `0x0009`–`0x0010` |
| 60 s | `0x0011`–`0x0018`, `0x0019`–`0x0020`, `0x0021`–`0x0025` |
| 300 s | `0x1000`–`0x1007`, `0x1008`–`0x100A` |
| 1 h | `0x1100`–`0x1105`, `0x1200`–`0x1205` |

</details>

<details>
<summary><b>Why not Home Assistant's Modbus integration?</b></summary>

The Elfin has two quirks that break an ordinary Modbus setup:

1. **It handles only one request at a time.** If two arrive close
   together, it mixes up the responses – visible as the right value in the
   wrong sensor, such as a state of charge of 3308 %.
2. **It passes on foreign responses with a matching transaction ID**, and
   now and then it hands a late answer from the RS485 bus to the next
   request.

So the integration brings its own transport: one connection, one lock,
strict checks of transaction ID, protocol ID, unit ID and length. And it
reads in blocks:

| | YAML, single registers | this integration |
|---|---|---|
| Requests per minute | about 48 | **15.4** |
| PV, grid, state of charge | separate requests | **one request** |
| PV voltages and currents | 121 s | 10 s |

Because the calculated battery power is the difference between PV and
grid power, both have to come from the same moment – otherwise it
fluctuates for no physical reason.

</details>

<details>
<summary><b>Checking the responses</b></summary>

Every response is checked as a whole before its values are used. If it
fails, the last good values stay; only three failed reads in a row make
the block unavailable.

| Check | Catches |
|---|---|
| Every value within its limits (`VALID_RANGES` in `const.py`) | nonsense values, swapped blocks |
| PV power at most voltage × current per input | swapped blocks (e.g. PV power at 0 V) |
| Battery voltage matches 16 cells (±2.0 V) | swapped blocks (e.g. state of charge 0 %) |
| No response of zeros only where a value can never be 0 | empty responses (state of charge 0 %, 0.0 °C) |

Grid power (`0x000D`) and temperature (`0x000E`) are read as **int16**.
The widely used community map lists `0x000D` as unsigned – grid import
would then show up as about 65,000 W; in frost the temperature would come
out as 65516 instead of −2.0 °C.

</details>

<details>
<summary><b>Device quirks</b></summary>

- **Grid power oscillates.** This is real: the CT control follows the
  house load and overshoots. A Shelly at the grid connection shows the
  same. Don't filter it out.
- **`0x0011` is the error code**, not the battery current. The register
  returns in decimal what the manual lists in hex (1062 = 0x426).
- **Error code 426 = grid disconnected.** Not in the manual; the device
  reports it as soon as the grid connection is cut.
- **`0x0020` / `0x0021` are cell voltages**, not temperatures: value times
  16 cells equals the battery voltage.
- **After a firmware update** the phase detection may show 0, and the
  device's daily generation may jump back by 0.01 kWh on restart.

</details>

<details>
<summary><b>Development</b></summary>

`python3 -m pytest tests/` runs without Home Assistant (Python 3.12 or
newer; CI checks 3.12, 3.13 and 3.14). A simulator reproduces the device
– at most 8 registers, exceptions, stray and late responses.
`python -m mypy` checks the code strictly against a real Home Assistant
version (`pip install -r requirements_typing.txt`).

**Quality scale:** Home Assistant awards tiers from Bronze to Platinum
only to built-in integrations. This one follows all rules anyway; the
self-assessment is **Platinum**. Every rule with its status and reason is
in
[`quality_scale.yaml`](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/custom_components/marstek_jupiter/quality_scale.yaml).

</details>

---

## Migrating from a YAML setup

<details>
<summary><b>Keep entity IDs and history</b></summary>

If you polled the Jupiter with your own Modbus package in
`configuration.yaml` so far, you can keep your dashboards, automations
and long-term statistics. The integration uses its own entity IDs; the
new entities are then renamed to the old IDs.

**Order**

1. **Switch the old package off**, for example
   `jupiter_c_plus_modbus.yaml` → `jupiter_c_plus_modbus.yaml.off`,
   together with its template sensors.
2. **Restart Home Assistant.** The old entities now show *no longer
   provided*.
3. **Delete the old entities** under *Settings → Devices & services →
   Entities* (filter, select, *Remove selected*). This frees their IDs;
   history and statistics stay stored.
4. **Add the integration.**
5. **Rename each new entity:** open it → ⚙️ → change the *Entity ID* to
   the old one. History and statistics continue.

Do steps 1 to 3 first: as long as the old package runs, two programs poll
the same converter and its responses get mixed up. If *Developer tools →
Statistics* then reports a changed unit, adjust the unit of the old
statistic there.

**Mapping**

| Previous entity ID | New entity |
|---|---|
| `sensor.jupiter_modbus_pv1..4_voltage/current/power` | PV1–4 voltage, current, power |
| `sensor.jupiter_modbus_grid_power`, `_battery_voltage`, `_battery_soc` | Grid power, battery voltage, state of charge |
| `sensor.jupiter_modbus_daily/monthly_generation/grid` | Daily and monthly generation, daily and monthly grid feed-in |
| `sensor.jupiter_modbus_cell_voltage_max/min` | Cell voltage max / min |
| `sensor.jupiter_modbus_*_version`, `_device_id`, `_device_type`, `_mac`, `_comm_version` | Diagnostics |
| `sensor.jupiter_diag_0011` | Error code |
| `binary_sensor.jupiter_modbus_pv1..4_status`, `_inv_status` | PV1–4 status, inverter status |
| `sensor.jupiter_modbus_total_pv_power` | PV total power |
| `sensor.jupiter_battery_power_calculated` | Battery power (calculated) |
| `sensor.jupiter_cell_voltage_delta` | Cell voltage delta |
| `sensor.jupiter_error_code_text` | Error description |
| `sensor.jupiter_temperature_filtered` | Temperature |
| `sensor.jupiter_modbus_device_type_text` | Device type |

</details>

---

## Removing the integration

1. *Settings → Devices & services → Marstek Jupiter C+* → ⋮ → *Delete*.
   Device, entities and an open error notice disappear; history and
   statistics stay until the recorder purges them.
2. *Remove* the integration in HACS or the Marketplace and restart (after
   a manual installation: delete the folder
   `config/custom_components/marstek_jupiter`).
3. Optional: delete `config/marstek_jupiter/` with register dumps and full
   scans.

---

<p align="center">
MIT licence · <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues">Report an issue</a> · <a href="https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/CHANGELOG.md">Changelog</a>
</p>
