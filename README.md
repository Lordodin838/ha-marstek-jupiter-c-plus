<p align="center">
  <img src="https://raw.githubusercontent.com/Lordodin838/ha-marstek-jupiter-c-plus/main/custom_components/marstek_jupiter/brand/icon@2x.png" alt="Logo" width="112">
</p>

<h1 align="center">Marstek Jupiter C+</h1>

<p align="center">
  Local Home Assistant integration for the Marstek Jupiter C+<br>
  via Modbus TCP (Elfin EW11 / EE11)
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

## At a glance

- ✅ **Set up in the UI** – no YAML, no cloud, no extra packages
- ⚡ **Power, state of charge and grid every 10 s** – from *one*
  request, so all values describe the same moment
- 🔋 **Energy counters for the Energy dashboard** – PV, battery charged
  and discharged, no Riemann helpers needed
- 🛡️ **Robust against the Elfin's quirks** – stray and late responses
  are detected and discarded
- 🧾 **Error code in plain text** – as a notice under *Repairs* and as an event for push notifications
- 🔁 **Migrate from YAML** – see the migration section below for how to
  preserve entity IDs and history

Tested with firmware 143.39.213.110 (before: 142.37.213.110), device type Jupiter C 800 W – see
*Supported devices*.

---

## Use cases

- **Energy dashboard:** PV yield, battery charged and discharged and state
  of charge without helpers of your own.
- **Use surplus power:** state of charge and grid power every 10 s, from the
  same request – as a trigger for loads that should run when the battery
  is full.
- **Know when something is wrong:** error code as a notice under *Repairs*
  and as an event for push notifications.
- **Watch the battery:** highest and lowest cell voltage and their
  difference – a growing difference shows an ageing cell long before the
  capacity visibly drops.
- **Follow firmware updates:** register dump before and after (action
  `register_dump`) – Marstek does not publish changelogs.

---

## Supported devices

| | Status |
|---|---|
| Jupiter C 800 W | tested, firmware 143.39.213.110 and 142.37.213.110 |
| Jupiter C 600 W / 1000 W, Jupiter E 600 W / 800 W / 1000 W | recognised by device type, not tested |
| Elfin EE11C converter (Ethernet) | tested, settings under *Installation* |
| Elfin EW11 converter (Wi-Fi) | same Modbus TCP function, not tested |
| Venus series and other Marstek batteries | not supported, different register map |

The register map comes from measurements on one device. Other models of
the Jupiter range report their type in the same register and should have
the same map – feedback is welcome as an
[issue](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues).

---

## Installation

**Via HACS**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Lordodin838&repository=ha-marstek-jupiter-c-plus&category=integration)

1. Open HACS – from Home Assistant 2026.11 on it is built in as
   *Settings → Marketplace* – and search for *Marstek Jupiter C+*,
   or use the button above
2. *Download* and restart Home Assistant
3. *Settings → Devices & services → Add integration →
   Marstek Jupiter C+*
4. Enter the converter's details – done

| Field | Default | Meaning |
|---|---|---|
| IP address | – | Address of the Elfin converter (give it a fixed IP in your router) |
| Port | 502 | Modbus TCP port set in the Elfin |
| Modbus unit ID | 1 | Address of the Jupiter on the RS485 bus |

Setup reads the device once to check the connection; it fails with
*No response* if the converter is unreachable or already in use. The MAC
address of the Jupiter identifies the device, so the same device cannot
be added twice – adding it again with a new IP address updates the
existing entry.

Home Assistant then reports new versions on its own under
*Settings → Updates*.

> Added the repository earlier under *Custom repositories*? It is part of
> the HACS default list now – you can remove that entry, the installed
> integration stays.

**Elfin settings**

| Setting | Value |
|---|---|
| Serial port | 115200 baud, 8 / None / 1 |
| Protocol | Modbus |
| Flow control | Half Duplex |
| CLI | Disabled |
| Network | TCP Server, port 502, route UART |

> ⚠️ The converter handles **only one connection**. Do not run a second
> program or a second Modbus package alongside.

<details>
<summary><b>Manual installation</b></summary>

Download `marstek_jupiter.zip` from the
[latest release](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/releases/latest),
create the folder `config/custom_components/marstek_jupiter/` and unpack
the ZIP into it – the files sit directly in the archive, without a
subfolder. Then restart.

**The folder must be named exactly `marstek_jupiter`.** Home Assistant
finds the entity names through the folder name, not through
`manifest.json`. If it is named differently – for example
`Marstek Jupiter C+` after unpacking an archive – all values still work,
but every entity is named after the device and gets an ID like
`sensor.marstek_jupiter_c_15`. The integration logs a warning in that
case. Installing via HACS avoids this entirely.

</details>

---

## Entities

47 entities on the device “Marstek Jupiter C+”. Each one can be renamed
in the UI.

**Power and battery** · every 10 s

| Entity | Unit |
|---|---|
| PV1–4 power | W |
| PV1–4 voltage | V |
| PV1–4 current | A |
| PV total power | W |
| Grid power ¹ | W |
| Battery power (calculated) ² | W |
| Battery charge / discharge power ³ | W |
| State of charge | % |
| Battery voltage | V |
| Temperature ⁴ | °C |

¹ positive = export, negative = import<br>
² PV − grid power; positive = charging, negative = discharging<br>
³ split from ², each only positive – charge power while charging, discharge power while discharging<br>
⁴ temperature inside the device, follows the surroundings; −30 to 70 °C

**Energy** · for the Energy dashboard

| Entity | Source | Unit |
|---|---|---|
| PV energy | accumulated | kWh |
| Battery charged | accumulated | kWh |
| Battery discharged | accumulated | kWh |
| Daily / monthly generation | device counter | kWh |
| Daily / monthly grid feed-in | device counter | kWh |

**Cells** · every 60 s

| Entity | Unit |
|---|---|
| Cell voltage max / min | V |
| Cell voltage delta | mV |

Below 50 mV the pack is healthy; above 100 mV a cell is drifting away.

**Status and diagnostics**

| Entity | Interval |
|---|---|
| Error code, error description | 60 s |
| PV1–4 status, inverter status | 300 s |
| EMS, inverter, MPPT, BMS, display version | 60 s |
| Device ID, device type | 60 s |
| MAC address, communication module firmware | 1 h |

Disabled by default: *Device ID*, *Device type (code)* and *MAC address*.

<details>
<summary><b>Register map</b></summary>

| Register | Content |
|---|---|
| `0x0001`–`0x000C` | PV1–4 voltage, current, power each |
| `0x000D` | Grid power, **int16** |
| `0x000E` | Temperature, **int16** |
| `0x000F` | Battery voltage |
| `0x0010` | State of charge |
| `0x0011` | Error code (decimal; the manual lists it in hex) |
| `0x0013`–`0x001A` | Daily/monthly generation, daily/monthly feed-in, uint32 |
| `0x001B` | Device ID |
| `0x001C`–`0x001F`, `0x0022` | EMS, INV, MPPT, BMS, display |
| `0x0020` / `0x0021` | Cell voltage max / min |
| `0x0025` | Device type |
| `0x1004`–`0x1008` | PV1–4 status, inverter status |
| `0x1100`–`0x1105` | MAC address, ASCII |
| `0x1200`–`0x1205` | Communication module firmware, ASCII |

Read but without an entity of their own: `0x0012`, `0x0023`, `0x0024`
and the status flags `0x1000`–`0x1003`, `0x1009`, `0x100A`. Use the
services below to inspect them.

Not read at all: `0x0026`–`0x002A`. They exist – the data block runs
without gaps up to `0x002A` – but `0x0026`–`0x0029` answer only after
about 3.6 s, and their meaning is unknown.

**Not provided by the device:** no register for DC battery power
(`0x000E` is not it), none for depth of discharge, no
individual voltages of the 16 cells. `0x4000`–`0x43FF` is write-only.
This integration never writes to the device.

</details>

---

## Energy dashboard

| Section | Entity |
|---|---|
| Solar | PV energy |
| Battery – energy going in | Battery charged |
| Battery – energy coming out | Battery discharged |
| Battery – state of charge | State of charge |

The integration accumulates these three counters itself from the 10 s
values. It only counts rounds in which the power values were freshly
read; if the connection drops for more than 60 s, the gap is not
extrapolated. The counters survive restarts. “Charged” includes the
conversion losses (about 6 %).

---

## Error notifications

When the device reports an error code, Home Assistant shows it under
*Settings → Repairs*, with the plain-text description from the manual.
The notice disappears by itself once the code is back to 0.

The integration also fires the event `marstek_jupiter_error` on every
change – use it for a push notification:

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

| Field | Content |
|---|---|
| `active` | `true` = error present, `false` = cleared |
| `code` / `code_hex` | e.g. `1062` / `0x426` |
| `description` | plain text from the manual's table |
| `previous_code` | code before the change |

---

## Options

*Settings → Devices & services → Marstek Jupiter C+ → Configure*

| Option | Default | Range |
|---|---|---|
| Fast interval (power, state of charge) | 10 s | 5–300 s |
| Slow interval (counters, versions) | 60 s | 30–3600 s |
| Status flags | 300 s | 30–3600 s |
| Timeout | 5 s | 1–30 s |
| Pause between requests | 0.15 s | 0–2 s |

Changes take effect immediately; the integration reloads itself.

**New IP address or port?** *Settings → Devices & services →
Marstek Jupiter C+* → ⋮ → *Reconfigure*. The connection is checked before
saving, and the same Jupiter has to answer (recognised by its MAC
address). Entities, history and options are kept.

> Rule of thumb: **few requests slowly beat many requests fast.** Do not
> set the timeout below 5 s – otherwise a late response arrives and is
> matched to the next request.

---

## Services

All actions are available as soon as Home Assistant has started. With
more than one Jupiter set up, pick the device with the optional
`entry_id`; with a single one it is used automatically. If no Jupiter is
loaded, the action stops with an error message.

<details>
<summary><b><code>marstek_jupiter.register_dump</code> – register dump</b></summary>

Full dump of the readable register space, for example before and after
a firmware update. Marstek does not publish changelogs.

```yaml
action: marstek_jupiter.register_dump
data:
  label: before-update
  sweep: false
```

Results are written as `.json` and `.txt` to `config/marstek_jupiter/`.
The dump uses the same connection as the regular polling and cannot
collide with it. Every value is read three times; uncertain values are
marked `NEIN` in the text file.

`sweep: true` additionally probes the whole address space. It finds
blocks, but not isolated registers between dead neighbours – that is
what the full scan is for.

</details>

<details>
<summary><b><code>marstek_jupiter.full_scan</code> – full scan</b></summary>

Reads every address on its own, so it also finds a register between dead
neighbours. The whole address space takes about nine hours (about two
addresses per second – an address that does not exist costs about 0.2 s,
and the running poll gets its turn in between). The scan runs in the
background; the integration keeps polling.

```yaml
action: marstek_jupiter.full_scan
data:
  label: fullscan
  start: 0
  end: 65535
```

- Progress is posted as a notification every five minutes, a summary at
  the end; plus the event `marstek_jupiter_full_scan`.
- Every address is written at once to
  `config/marstek_jupiter/vollsuche_<label>.jsonl`, the report to `….txt`.
  After a restart or `marstek_jupiter.full_scan_stop`, the same call with
  the same label resumes there; `restart: true` sets the old file aside
  and starts over.
- An address that stays silent is asked a second time after a pause. If
  that brings a clear answer, it is listed as a dropout, not as a find.
- **For `0x0026`–`0x0029` the gateway's Modbus timeout must be fixed at
  4500 ms or more** – they answer only after about 3.6 s. On *Auto* they
  show up as conspicuous.

</details>

<details>
<summary><b><code>marstek_jupiter.read_register</code> – single read</b></summary>

```yaml
action: marstek_jupiter.read_register
data:
  address: 42
  count: 1
  data_type: uint16
response_variable: result
```

</details>

---

## Migrating from a YAML setup

<details>
<summary><b>Preserving entity IDs and history</b></summary>

The integration creates its own entity IDs. If you want dashboards,
automations and long-term statistics to keep working without changes,
rename the new entities to the old IDs manually after the migration.

**Order:**

1. Remove (or disable) the old YAML package, e.g. rename
   `jupiter_c_plus_modbus.yaml` → `jupiter_c_plus_modbus.yaml.off`,
   together with its template sensors.
2. **Restart Home Assistant.** The old entities now show as
   *no longer provided*.
3. Delete them under *Settings → Devices & services → Entities*
   (filter, select, *Remove selected*). This frees their entity IDs;
   recorded history and statistics are kept.
4. Add the integration.
5. Open each new entity → ⚙️ and change its *Entity ID* to the old one.
   History and statistics continue.

Do steps 1–3 first: while the old package is loaded, two programs poll
the same converter and its responses get mixed up. If *Developer tools →
Statistics* reports a changed unit afterwards, update the unit of the old
statistics there.

| previous entity ID | new entity (rename target) |
|---|---|
| `sensor.jupiter_modbus_pv1..4_voltage/current/power` | PV1–4 voltage/current/power |
| `sensor.jupiter_modbus_grid_power`, `_battery_voltage`, `_battery_soc` | Grid power, battery voltage, state of charge |
| `sensor.jupiter_modbus_daily/monthly_generation/grid` | Device counters |
| `sensor.jupiter_modbus_cell_voltage_max/min` | Cell voltages |
| `sensor.jupiter_modbus_*_version`, `_device_id`, `_device_type`, `_mac`, `_comm_version` | Diagnostics |
| `sensor.jupiter_diag_0011` | Error code |
| `binary_sensor.jupiter_modbus_pv1..4_status`, `_inv_status` | Status |
| `sensor.jupiter_modbus_total_pv_power` | PV total power |
| `sensor.jupiter_battery_power_calculated` | Battery power (calculated) |
| `sensor.jupiter_cell_voltage_delta` | Cell voltage delta |
| `sensor.jupiter_error_code_text` | Error description |
| `sensor.jupiter_temperature_filtered` | Temperature |
| `sensor.jupiter_modbus_device_type_text` | Device type |

</details>

---

## Removing the integration

1. *Settings → Devices & services → Marstek Jupiter C+* → ⋮ →
   *Delete*. This removes the device, all its entities and an open
   error notice under *Repairs*. Recorded history and long-term
   statistics stay in the database until the recorder purges them.
2. If installed through HACS / the Marketplace: open it there → ⋮ →
   *Remove*, then restart Home Assistant. For a manual installation,
   delete the folder `config/custom_components/marstek_jupiter` and
   restart.
3. Optional: register dumps from the `register_dump` action stay in
   `config/marstek_jupiter/` – delete that folder if you no longer need
   them.

The Elfin converter keeps its settings; nothing is written to the
Jupiter itself.

---

## Known limitations

- **Read-only.** The integration never writes to the device – charge
  power, discharge limits or schedules cannot be set with it.
- **One connection.** The Elfin accepts only one Modbus client. A second
  program on the same converter mixes up the responses.
- **What the device does not provide** is not available here either: no
  measured battery power (it is calculated from PV and grid), no voltages
  of the 16 individual cells, no depth of discharge.
- **Alarms from the Marstek app** such as 1345 (cold protection) are not
  available over Modbus, only error codes.
- **Short errors** between two polls can go unnoticed; the error code is
  read every 60 s.

---

## Troubleshooting

<details>
<summary><b>All entities are called “Marstek Jupiter C+”</b></summary>

The folder name is wrong, see *Manual installation*. Rename the folder
to `marstek_jupiter` and restart.

</details>

<details>
<summary><b>Entities stay “unavailable”</b></summary>

A read block failed three times in a row. Check:

1. Is a second program connected to the converter?
2. Is the timeout below 5 s?
3. Are the Elfin settings correct?

The affected block is named in the log and in the integration's
diagnostics.

</details>

<details>
<summary><b>Modbus exception 2 or 3</b></summary>

**2:** The start address does not exist – after a firmware update the
register map may have shifted. Compare `register_dump` before and after.
**3:** A request covers more than 8 registers, or it starts at a valid
address but runs past the end of the range (e.g. 8 registers from
`0x1008`). Reduce `count`.

</details>

<details>
<summary><b>Alarm code 1345 from the Marstek app or cloud</b></summary>

Observed only in frost (device temperature at or below 0 °C), for about
a minute every few minutes. 1345 = 0x541 is not in the manual; it sits
among the battery codes and is most likely the battery's cold protection
– LiFePO4 cells must not be charged below 0 °C. It is an alarm, not an
error: register `0x0011` stays at 0, so this integration does not report
it.

</details>

---

## Technical background

<details>
<summary><b>Why not Home Assistant's Modbus integration?</b></summary>

The Elfin has two quirks that break an ordinary Modbus configuration:

1. **It handles only one request at a time.** If two arrive in quick
   succession, it mixes up the responses – visible as *the right value
   in the wrong sensor*, such as a state of charge of 3308 %.
2. **It passes through foreign responses with a matching transaction
   ID.**

The integration therefore brings its own transport: one connection, one
lock, strict checks of transaction ID, protocol ID, unit ID and length.
It also reads in blocks instead of register by register:

| | YAML, single registers | this integration |
|---|---|---|
| Requests per minute | about 48 | **15.4** |
| PV, grid, state of charge | separate requests | **one request** |
| PV voltages and currents | 121 s | 10 s |

Because the calculated battery power is the difference between PV and
grid power, both have to come from the same moment – otherwise the
result fluctuates for no physical reason.

</details>

<details>
<summary><b>Plausibility filter</b></summary>

If a response contains a raw value outside physically possible limits,
the whole response is discarded and the last good values are kept. The
limits are in `const.py` under `VALID_RANGES`.

The values of a response also have to fit together: PV power at most
voltage × current for each input, battery voltage matching 16 cells
(±2.0 V). The reason is the Elfin: now and then it hands a late answer
from the RS485 bus to the next request. Blocks of the same length are
then swapped, and neither transaction ID nor length shows it – observed on
13.12.2026, state of charge 0 % and PV4 407 W at 0 V for one poll. A
discarded response counts as a failed read; only three in a row make the
block unavailable.

Now and then the device sends a response made of zeros only. If the block
contains a value that can never be 0 (battery or cell voltage), the whole
response is discarded – otherwise a state of charge of 0 % and a
temperature of 0 °C would get through.

Grid power is read as **int16**. The widely used community map lists
`0x000D` as unsigned – grid import would then show up as about
65,000 W.

Temperature (`0x000E`) is also read as **int16**: below zero the device
returns e.g. 65516 = −2.0 °C. It is accepted between −30 and 70 °C.

</details>

<details>
<summary><b>Device quirks</b></summary>

- **Grid power oscillates.** This is real: the CT control follows the
  house load and overshoots. A Shelly at the grid connection shows the
  same. Don't filter it out.
- **After a firmware update** the phase detection may be 0 – restart the device once.
- **Error code 426 = grid disconnected.** Not in the manual; observed
  twice on 13.12.2026: it appears seconds after unplugging the grid
  connection and clears when the grid is back.
- **`0x0011` is the error code**, not the battery current. The register
  returns in decimal what the manual lists in hex (1062 = 0x426).
- **`0x0020` / `0x0021` are cell voltages**, not temperatures: value
  times 16 cells equals the battery voltage.

</details>

<details>
<summary><b>Tests</b></summary>

`python3 -m pytest tests/` runs without Home Assistant
(Python 3.12 or newer; CI runs 3.12, 3.13 and 3.14 – the latter is what Home Assistant 2026.12 uses). A simulator reproduces the device's quirks: at
most 8 registers, exceptions when a range is exceeded, stray and late
responses. Among other things it checks that:

- every required address lies in a read block
- a stray response does not corrupt the state of charge
- 20 concurrent requests stay separate
- the energy counters are correct and do not bridge outages

`python -m mypy` checks the code strictly against a real Home Assistant
version (`pip install -r requirements_typing.txt`, Python 3.14).

</details>

<details>
<summary><b>Integration Quality Scale</b></summary>

Home Assistant grades integrations on its
[Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
from Bronze to Platinum – but only integrations that ship with Home
Assistant itself. Custom integrations, including those in the
Marketplace, get no official grade.

This integration follows the rules anyway. The current self-assessment
is **Platinum**: all rules of every tier are met. Every rule with its status
(`done`, `todo`, `exempt`) and a short reason is in
[`quality_scale.yaml`](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/blob/main/custom_components/marstek_jupiter/quality_scale.yaml).

</details>

---

MIT license · [Report an issue](https://github.com/Lordodin838/ha-marstek-jupiter-c-plus/issues)
