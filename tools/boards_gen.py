#!/usr/bin/env python3
"""Generate everything the data of the boards decides.

Usage: boards_gen.py [--data DIR] [--out DIR] BOARD
       boards_gen.py --all

For one board, reads catalog/boards/BOARD/board.json and writes into boards/BOARD/:
  - BOARD.c               the glue the component compiles when the board is chosen: every
                          function of boards.h, those for the parts the board has set up by
                          the data, those for the parts it has not returning false
  - board.cmake           what the glue needs at link, derived from what the board has
  - display.cmake         its primary display as shown, BOARD_PIXELS and BOARD_MM, which
                          project_include.cmake gives the CMake of a program

With --all, every board and module, and beside them what names them all:
  - boards/boards.cmake   the lists CMakeLists.txt compiles by
  - Kconfig               the choice of the board, the options of the modules, the hidden
                          symbols the rules of idf_component.yml look at
  - idf_component.yml     its dependencies between the markers "# boards: dependencies
                          generated" and "# boards: end of generated"
  - README.md, README.ru.md
                          the table of the boards between "<!-- boards:table -->" and
                          "<!-- boards:end -->"

The board's sdkconfig.defaults is not generated: it is catalog/boards/BOARD/sdkconfig.defaults
already, written by hand with its reasons (tools/check_boards.py checks that it chooses the
board and the chip: CONFIG_BOARD_SELECT_<BOARD>=y, CONFIG_IDF_TARGET).

board.json is the only source of truth: the editor edits it, this generates everything else,
tools/check_boards.py checks the generated is what the data says.

The shape of the data:

  buses      the board's buses, a name each, its pins and speed its own: two devices on one
             bus (two PN532, two cs) share the bus's pins; the name is the claim of the
             host: "spi.spi2" is the chip's SPI2. A kind the component sets not up itself
             is kept as data for the program (board_bus_get)
  display    the pixel panel (a driver of DGX) or the character LCD (hd44780), its bus a
             name from buses, its cs/dc/rst/backlight its own lines (a device's, not the bus's)
  touch      on a bus of the board, with the calibration measured on it (measured: false
             marks a placeholder); x_max and y_max are the largest coordinates, and
             esp_lcd_touch_config_t takes one more, the number of coordinates
  sound      a codec on a bus (codec: an ES8311 or an ES8389), an amplifier on I2S (i2s) or the chip's own DAC on a pin (dac)
  button     its pin, active_low
  encoder    a knob that turns: its two lines, the one that leads, and the changes of them that make a step
  sd         the slot, a device on a bus of the board, its cs its own
  module     true: not a board but a device any board's bus can carry (the 2004 backpack);
             no mcu, no buses, no button of its own

Run from the repository root:

    python3 tools/boards_gen.py --all
    python3 tools/boards_gen.py jc1060p470c
"""

import argparse
import collections
import json
import pathlib
import re
import sys

import resolve
import rules

ROOT = pathlib.Path(__file__).resolve().parent.parent
FORMAT_VERSION = 2
RULES = json.loads((ROOT / "catalog" / "rules.json").read_text())
ROLES = json.loads((ROOT / "catalog" / "roles.json").read_text())
SENSOR_GROUPS = ("environment", "motion")  # the groups of roles whose devices are sensors of board_sensor_find
SENSOR_ROLES = ("power_monitor",)  # and these roles of other groups
ROLES_HEADER = pathlib.Path("include/boards_roles.h")

# the SPI buses a chip has: the name of the data ("spi2", "spi3") is the claim of
# the host, and a chip that has fewer refuses more names. A C-series chip has SPI2
# alone for the program: SOC_SPI_PERIPH_NUM 2 counts SPI1 of the flash.
I2C_HZ_DEFAULT = 400000
RESET_US, AFTER_RESET_MS = 10000, 120  # the pulse of a reset on a port expander where the library's defaults name none: a panel takes commands 120 ms after it
QUARTERS_DEFAULT = 4  # the changes of the two lines of a knob in a step, where its data gives none: a whole period
INPUT_LINES = ("in", "int", "irq", "te", "busy")  # lines of a device that only come in
STARTED_CLASSES = {"display", "touch", "audio", "button", "radio", "network"}  # the rest is kept as data
# the window of the computer is a host screen of DGX, always; its mouse a finger of DGX-DI when the board it shows has a touch (src/board_host.c)
HOST_FEATURES = {"BOARD_DISPLAY_GRAPHICS": "BOARD_SELECT_HOST", "BOARD_TOUCH": "(BOARD_SELECT_HOST && BOARD_HOST_TOUCH != 0)"}

MANIFEST_BEGIN = "  # boards: dependencies generated"
MANIFEST_END = "  # boards: end of generated"
# the boards the workflow of CI builds, one line of its matrix
WORKFLOW = pathlib.Path(".github/workflows/build.yml")
WORKFLOW_BEGIN = "        # boards: generated by tools/boards_gen.py --all from the data, do not edit here"
WORKFLOW_END = "        # boards: end of generated"
# the job that builds a board with the older versions of a library its range takes, the entries of its matrix
WINDOW_BEGIN = "          # window: generated by tools/boards_gen.py --all from the data, do not edit here"
WINDOW_END = "          # window: end of generated"
LOCAL_CMAKE = """# The boards of this program, made by tools/board_select.py: do not edit by hand. A component only for
# its Kconfig.projbuild: jef-sure/boards compiles the glue of the chosen board with its own.
idf_component_register()
"""
CATALOG_INDEX = "index.json"
TABLE_BEGIN = "<!-- boards:table -->"
TABLE_END = "<!-- boards:end -->"


def bus_parts(bus_name):
    """spi.spi2 -> ("spi", "spi2"); i2c.i2c0 -> ("i2c", "i2c0")."""
    kind, _, own = str(bus_name).partition(".")
    return kind, own or None


def bus_of(board, bus_name):
    """The board's bus by its name: {"hz": ..., "mosi": ..., ...}."""
    kind, own = bus_parts(bus_name)
    return (board.get("buses", {}).get(kind, {}) or {}).get(own) if own else None


def fill(text, values):
    """A text of a library with its {names} replaced by the values of this board."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m[1]]), text)


def fill_call(step, values):
    """A step of a library as a C call."""
    return f"{step['call']}({', '.join(fill(arg, values) for arg in step['args'])})"


def transport_of(display):
    """What the library of a display says about the kind of its bus."""
    return resolve.library(display["library"])["transports"][bus_parts(display["bus"]["bus"])[0]]


def on_bus_pace(device, buses):
    """A device whose connections to I2C run at the speed of the bus, where it has one and they name none."""
    paced = {key: {"hz": hz, **connection} for key, connection in (device.get("on") or {}).items()
             if bus_parts(key)[0] == "i2c" and (hz := (buses.get("i2c", {}).get(bus_parts(key)[1]) or {}).get("hz"))}
    return {**device, "on": {**device["on"], **paced}} if paced else device


def soft_left_alone(board):
    """The SPI buses made in software the glue does not set up: that of the commands of a display, which its library drives,
    and one whose devices are all unused."""
    taken = {key for device in board["devices"].values() if device.get("used") is not False for key in device.get("on") or ()}
    idle = {f"spi.{own}" for own in (board.get("buses") or {}).get("spi") or () if own.startswith("soft")} - taken
    return {display["commands"] for display in board.get("displays") or () if "commands" in display} | idle


def bus_step(transport, step, values):
    """The call that sets a bus up: init or shared of the transport, or that of its `with` when a value it looks at is not the default."""
    other = transport.get("with") or {"when": ()}
    defaults = transport.get("defaults") or {}
    return (other if any(values.get(name) != defaults.get(name) for name in other["when"]) else transport)[step]


def idf_name(record):
    """A library as a component of the build: one that is downloaded has its owner in the name."""
    return record["name"] if record["install"][0]["via"] == "platform" else f"{record['owner']}__{record['name']}"


def adapter_dir(record):
    """Where the code of a library lies in this component."""
    return f"adapters/{record['owner']}__{record['name']}"


def started_devices(board):
    """What the glue starts, device by device: the device, its library and the libraries that come with it."""
    sensors = [sensor for sensor in board.get("sensors") or () if sensor["start"]]
    for device in (*(board.get("displays") or ()), *board["touches"], *board["sounds"], *board["radios"], *board["ethernets"], *sensors, *board["expanders"]):
        record = resolve.library(device["library"])
        yield device, record, [resolve.library(name) for name in (record.get("adapter") or {}).get("with", ())]


def started(board):
    """What the glue starts: for each device the library, its entry for the chip and the libraries that come with it."""
    for device, record, also in started_devices(board):
        yield record, device["entry"], also


def port_of(own, prefix):
    """i2c0 -> 0, i2s1 -> 1: the number of the chip's port a bus name claims."""
    digits = own[len(prefix):] if own and own.startswith(prefix) else ""
    return int(digits) if digits.isdigit() else 0


def i2c_address(value):
    """A 7-bit I2C address from the data (0x27, "0x27" or 39), None if it is not one."""
    try:
        address = int(value, 0) if isinstance(value, str) else value
    except ValueError:
        return None
    if not isinstance(address, int) or isinstance(address, bool) or not 0x08 <= address <= 0x77:
        return None
    return address


def is_character(display):
    return bool(display) and display.get("kind") == "character"


def is_pixel(display):
    return bool(display) and display.get("kind") == "graphics"


# ---------------------------------------------------------------------------------------------
# the parts of a board: what the glue starts, read from its devices; the rest stays data
# ---------------------------------------------------------------------------------------------

MODULE_BUS = "i2c.i2c0"  # a module leaves its bus to the board it is on; the glue names this one


def through(line):
    """The device a line goes through and its bit there, for a line on a port expander; None for any other."""
    return (line["via"], line["bit"]) if isinstance(line, dict) and "bit" in line else None


def number(value):
    """A line as the number of its GPIO, None when it is not wired."""
    if value == "nc":
        return None
    return value["gpio"] if isinstance(value, dict) and "gpio" in value else value


def own_pins(device):
    """The lines of a device for its library, which takes GPIOs only. A reset on a port expander is pulsed by src/board_power.c
    before the library starts, and an interrupt there does not reach the chip: for the library neither is wired."""
    return {line: "nc" if line in ("rst", "int") and through(value) else value for line, value in (device.get("pins") or {}).items()}


def reset_of(name, device, entry):
    """The reset of a part when it is on a port expander: its line, the level that resets, and the times the entry of its library gives."""
    line = (device.get("pins") or {}).get("rst")
    if not through(line):
        return None
    defaults = entry.get("defaults") or {}
    return {"part": name, "through": through(line), "level": 1 if line.get("active") == "high" else 0,
            "hold_ms": -(-defaults.get("reset_us", RESET_US) // 1000), "after_ms": defaults.get("after_reset_ms", AFTER_RESET_MS)}


def started_by(device):
    """The library that starts a device and its entry for the chip: the one named, or the only one with an adapter."""
    libraries = device.get("libraries") or {}
    able = [name for name, entry in libraries.items() if entry.get("adapter")]
    name = device.get("library") or (able[0] if len(able) == 1 else None)
    if not libraries.get(name, {}).get("adapter"):
        raise ValueError(f"{device.get('chip')}: no library this component can start it with: {name or ', '.join(libraries) or 'none in the catalog'}")
    return {"library": name, "entry": libraries[name]}


def lines_transport(library, pins):
    """The transport of a library whose call takes these lines and no others, as gpio.4bit takes rs, en, d4 to d7."""
    for name, transport in resolve.library(library)["transports"].items():
        if {arg.strip("{}") for arg in transport["init"]["args"]} == set(pins):
            return name
    return None


def display_part(name, device, module):
    commands = {key: connection for key, connection in device["on"].items() if connection.get("role") == "control"}
    key, connection = next(((key, connection) for key, connection in device["on"].items() if key not in commands), (None, {}))
    pins, config = own_pins(device), device["config"]
    started = started_by(device)
    bus = (MODULE_BUS if module else key) if key else lines_transport(started["library"], pins)  # a part with no bus is wired by its lines
    part = {"name": name, "driver": device["chip"], "kind": config["kind"], "bus": {"bus": bus}, "primary": bool(config.get("primary")), **started}
    if commands:
        part["commands"] = next(iter(commands))
        part["bus"]["command_cs"] = number(commands[part["commands"]].get("cs"))
    chosen = ((config.get("libraries") or {}).get(part["library"]) or {}).get("panel")
    if chosen:
        part["panel_choice"] = chosen
    for field in ("cs", "address", "hz"):
        if field in connection:
            part["bus"][field] = number(connection[field])
    if "mode" in connection:
        part["bus"]["mode"] = connection["mode"]  # CPOL and CPHA: 3 for a panel whose CS is tied low
    if "dc" in pins:
        part["bus"]["dc"] = number(pins["dc"])
    if "rst" in pins:
        part["rst"] = number(pins["rst"])
    if "busy" in pins:
        part["busy"] = number(pins["busy"])  # an e-paper says on it when the glass is done
    if "backlight" in pins:
        part["backlight"] = number(pins["backlight"])
        if isinstance(pins["backlight"], dict):
            part["backlight_on_high"] = pins["backlight"].get("active", "high") == "high"
    if config["kind"] == "character":
        part["geometry"] = config["geometry"]
        part["bus"]["pins"] = {line: number(value) for line, value in pins.items()}
    else:
        part["panel"] = config["panel"]
        part.update({field: config[field] for field in ("depth_bits", "color_order", "external_vcc", "upside_down") if field in config})
        part["original_orientation"] = device["controls"]["orientation"]["start"]
    return part


def touch_part(name, device):
    key, connection = next(iter(device["on"].items()))
    pins, config = own_pins(device), device["config"]
    started = started_by(device)
    entry = started["entry"]
    part = {"name": name, "kind": entry["adapter"]["kind"], "chip": device["chip"], "bus": key, "firmware": device.get("firmware") or {}, **started}
    if part["kind"] == "esp_lcd_touch":
        part.update({"component": started["library"].split("/", 1)[1], "header": entry["header"], "cs": number(connection["cs"]), "irq": number(pins["int"])})
    elif part["kind"] == "esp_lcd_touch_i2c":
        part.update({"component": started["library"].split("/", 1)[1], "header": entry["header"], "io": (entry.get("defaults") or {}).get("io"),
                     "address": connection.get("address")})
        part.update({line: number(pins[line]) for line in ("rst", "int") if line in pins})
    else:
        part.update({line: number(pins[line]) for line in ("rst", "int") if line in pins})
    part.update({field: connection[field] for field in ("hz", "address_try") if field in connection})
    part.update({field: config[field] for field in ("over", "x_max", "y_max", "fingers", "resistive", "calibrations", "reports_hz") if field in config})
    # the fingers the library reads, when it reads fewer than the chip tells, as esp_lcd_axs15231b gives its first point for each
    most = (entry.get("limits") or {}).get("fingers")
    if most and part.get("fingers", most) > most:
        part["fingers"] = most
    return part


def sound_part(name, device):
    pins, config = device.get("pins", {}), device["config"]
    started = started_by(device)
    part = {"name": name, "kind": started["entry"]["adapter"]["kind"], "chip": device.get("chip"), **started,
            **{key: config[key] for key in ("sample_rate", "pa_voltage", "codec_dac_voltage", "mixer_volume", "clock") if key in config}}
    if part["kind"] == "dac":
        part.update({"out": number(pins["out"]), "pa": number(pins["pa"])})
    elif part["kind"] == "i2s":
        part["i2s_bus"] = next(iter(device["on"]))
        if "pa" in pins:
            part["pa"] = number(pins["pa"])  # the enable of the amplifier, as CTRL of an NS4168
    else:
        bus = next(key for key in device["on"] if key.startswith("i2c."))
        part.update({"bus": bus, "i2s_bus": next(key for key in device["on"] if key.startswith("i2s.")), "address": device["on"][bus]["address"], "pa": number(pins["pa"]),
                     "volume": device["controls"]["volume"]["start"]})
    return part


def radio_part(name, device):
    """A radio beside the chip: its library, the kind of bus it is on, and who sets its firmware (program: the component)."""
    started = started_by(device)
    key = next(iter(device.get("on") or {}), None)
    if not key:
        raise ValueError(f"{name}: a radio on no bus: the data names none")
    return {"name": name, "chip": device["chip"], "kind": started["entry"]["adapter"]["kind"], "bus": key, "transport": bus_parts(key)[0],
            "firmware": (device.get("firmware") or {}).get("set", "factory"), **started}


RMII_LINES = ("txen", "txd0", "txd1", "rxd0", "rxd1", "crs_dv", "ref_clk", "mdc", "mdio")
REF_CLK = {"from the PHY": False, "from the chip": True}  # whether the chip gives the clock of RMII


def ethernet_part(name, device, buses):
    """An Ethernet PHY on the MAC of the chip: its library, the lines of its RMII bus, its address, reset and clock, and the
    reset times its library's entry for the chip gives."""
    started = started_by(device)
    key = next(iter(device.get("on") or {}), None)
    kind, own = bus_parts(key) if key else (None, None)
    if kind != "rmii":
        raise ValueError(f"{name}: an Ethernet PHY on {key or 'no bus'}: its adapter takes one on rmii")
    lines = (buses.get("rmii") or {}).get(own) or {}
    missing = [line for line in RMII_LINES if line not in lines]
    if missing:
        raise ValueError(f"{name}: the bus {key} has no {', '.join(missing)}")
    config = device.get("config") or {}
    if config.get("ref_clk") not in REF_CLK:
        raise ValueError(f'{name}: ref_clk "{config.get("ref_clk")}": one of {", ".join(REF_CLK)}')
    defaults = started["entry"].get("defaults") or {}
    return {"name": name, "chip": device["chip"], "kind": started["entry"]["adapter"]["kind"], "bus": key, "lines": {line: lines[line] for line in RMII_LINES},
            "address": config["phy_address"], "rst": number(own_pins(device).get("rst", "nc")), "clock_out": REF_CLK[config["ref_clk"]],
            "reset_us": defaults.get("reset_us", 0), "after_reset_ms": defaults.get("after_reset_ms", 0), **started}


def sensor_roles():
    """The roles of the sensors, and each variant as role.variant (air.co2): what board_sensor_find takes."""
    found = []
    for group in ROLES["groups"]:
        for role in group["roles"]:
            if group["id"] in SENSOR_GROUPS or role["id"] in SENSOR_ROLES:
                found.append(role["id"])
                found.extend(f"{role['id']}.{variant['id']}" for variant in role.get("variants") or ())
    return found


def roles_of(device):
    """The roles of sensors a device fills, by the keys of its provides and their variants."""
    sensor = set(sensor_roles())
    found = []
    for key, given in (device.get("provides") or {}).items():
        if key in sensor:
            variant = given.get("variant") if isinstance(given, dict) else None
            found.append(f"{key}.{variant}" if variant else key)
    return found


def sensor_part(name, device):
    """A sensor: its roles, where it is on I2C, and the function of the adapter that starts its chip, None when no adapter
    does. One that an adapter starts carries its library as every started device does."""
    part = {"name": name, "chip": device.get("chip"), "roles": roles_of(device), "start": None}
    for key, connection in (device.get("on") or {}).items():
        kind, own = bus_parts(key)
        addresses = [i2c_address(value) for value in ([connection["address"]] if "address" in connection else connection.get("address_try") or [])]
        if kind == "i2c" and addresses and None not in addresses:
            part["i2c"] = {"port": port_of(own, "i2c"), "addresses": addresses, "hz": connection.get("hz", I2C_HZ_DEFAULT)}
    if startable(device):
        started = started_by(device)
        if "i2c" not in part:
            raise ValueError(f"{name}: a {device.get('chip')} its adapter starts on I2C, and the data gives it no bus or no address")
        part.update(started, start=started["entry"]["adapter"]["function"], kind=started["entry"]["adapter"]["kind"])
    return part


def named_by_a_library(chip, kinds=None):
    """Whether a record of the catalog has the chip, at any version: a build pinned to a version before it came is not asked.
    With kinds, only an entry whose adapter is of one of them counts: a chip a library drives as a display is no touch."""
    entries = [(record.get("chips") or {}).get(chip) for record in resolve.all_libraries(tuple(resolve.ROOTS)).values()]
    return any(entry is not None and (kinds is None or (entry.get("adapter") or {}).get("kind") in kinds) for entry in entries)


def startable(device):
    """Whether the library the resolver chose for a device has an adapter for its chip."""
    return bool(((device.get("libraries") or {}).get(device.get("library") or "") or {}).get("adapter"))


def kept_numbers(device):
    """The numbers of a device the component does not set up, for board_bus_get: the host or port of its bus, its
    address on I2C, its cs and its pins. A host is printed as its constant (SPI3_HOST), a port as its number."""
    numbers = {}
    for bus_name, connection in (device.get("on") or {}).items():
        kind, own = bus_parts(bus_name)
        if kind in ("spi", "qspi") and own:
            numbers["host"] = f"{own.upper()}_HOST"
        elif kind in ("i2c", "uart") and own:
            numbers["port"] = port_of(own, kind)
        if kind == "i2c" and i2c_address(connection.get("address")) is not None:
            numbers["address"] = i2c_address(connection["address"])
        if isinstance(connection.get("cs"), dict) and "gpio" in connection["cs"]:
            numbers["cs"] = connection["cs"]["gpio"]
    numbers.update({line: value["gpio"] for line, value in (device.get("pins") or {}).items() if isinstance(value, dict) and "gpio" in value})
    return numbers


def same_line(one, other):
    """Whether two lines are one wire: a GPIO, or a bit of a port expander, whatever their active levels say."""
    return through(one) == through(other) if through(one) or through(other) else number(one) == number(other)


def add_reset(resets, reset):
    """The reset of a part among those of the board: a line several parts share is one, with the longest times of them."""
    line = next((line for line in resets if line["through"] == reset["through"]), None)
    if not line:
        resets.append({**{field: value for field, value in reset.items() if field != "part"}, "parts": [reset["part"]]})
        return
    if line["level"] != reset["level"]:
        raise ValueError(f"{' and '.join((*line['parts'], reset['part']))} share a reset line, and its active level differs")
    line["parts"].append(reset["part"])
    for field in ("hold_ms", "after_ms"):
        line[field] = max(line[field], reset[field])


def expander_part(name, device):
    """A port expander the glue sets or reads lines of: its library and where it is on I2C."""
    try:
        started = started_by(device)
    except ValueError as err:
        raise ValueError(f"{name}: a line goes through it, and the glue cannot start it: {err}") from err
    if own_pins(device).get("rst", "nc") != "nc" or through((device.get("pins") or {}).get("rst")):
        raise ValueError(f"{name}: the glue does not drive the reset of a port expander yet")
    key, connection = next(iter(device["on"].items()))
    address = i2c_address(connection.get("address"))
    if bus_parts(key)[0] != "i2c" or address is None:
        raise ValueError(f"{name}: a port expander on I2C needs its address in the data of the board")
    return {"name": name, "chip": device["chip"], "bus": key, "address": address, "hz": connection.get("hz", I2C_HZ_DEFAULT), "kind": started["entry"]["adapter"]["kind"], **started}


def expanders_of(resolved, lines):
    """The port expanders these lines go through, each once, in the order of the data. The supply of an expander cannot wait
    for the expander itself."""
    used = {line["through"][0] for line in lines if line["through"]}
    needs = {name: {line["through"][0] for line in lines if line["through"] and name in line.get("feeds", ())} for name in used}
    for name in used:
        reached, ahead = set(), set(needs[name])
        while ahead:
            reached |= ahead
            ahead = set().union(*(needs[other] for other in ahead)) - reached
        if name in reached:
            raise ValueError(f"{name}: its supply is switched through itself")
    expanders = [expander_part(name, device) for name, device in resolved["devices"].items() if name in used]
    for expander in expanders:
        bits = expander["entry"]["limits"]["bits"]
        beyond = sorted({line["through"][1] for line in lines if line["through"] and line["through"][0] == expander["name"] and line["through"][1] >= bits})
        if beyond:
            raise ValueError(f"{expander['name']}: a {expander['chip']} has bits 0 to {bits - 1}, not {beyond[0]}")
    return expanders


def turned_on_gpios(device):
    """Whether a knob gives its two lines to GPIOs of the chip: one with a chip of its own does not."""
    pins = device.get("pins") or {}
    return "chip" not in device and all(isinstance(pins.get(line), dict) and "gpio" in pins[line] for line in ("a", "b"))


def encoder_part(name, device):
    """A knob, its lines in the order they change when it turns clockwise."""
    config = device.get("config") or {}
    first, second = ("b", "a") if config.get("leads") == "b" else ("a", "b")
    return {"name": name, "first": device["pins"][first]["gpio"], "second": device["pins"][second]["gpio"], "quarters": config.get("quarters", QUARTERS_DEFAULT)}


def parts_of(resolved):
    """A resolved board with the devices the glue starts as lists: displays, touches, sounds, buttons, encoders; kept for the rest."""
    module = resolved["kind"] == "module"
    board = {**resolved, "touches": [], "sounds": [], "buttons": [], "encoders": [], "radios": [], "ethernets": [], "sensors": [], "resets": [], "expanders": [], "kept": {}, "kept_notes": []}
    if module:
        board["module"] = True
    board["buses"] = {kind: {own: {key: number(value) for key, value in bus.items()} for own, bus in named.items()} for kind, named in (resolved.get("buses") or {}).items()}
    board["devices"] = {name: on_bus_pace(device, board["buses"]) for name, device in resolved["devices"].items()}
    displays = []
    for name, device in board["devices"].items():
        classes = device["classes"]
        if device.get("used") is False:
            board["kept"][name] = kept_numbers(device)
        elif "display" in classes and not module and not named_by_a_library(device.get("chip")):
            # described, and no library of the catalog names its chip yet: kept as data, and said, so a wrong chip is seen. A
            # library that has the chip only from a later version is no such case: the glue stops below that version.
            board["kept_notes"].append(f"{name} is kept as data: no library of the catalog starts the {device.get('chip')}")
            board["kept"][name] = kept_numbers(device)
        elif "display" in classes:
            displays.append(display_part(name, device, module))
        elif "touch" in classes and not module and not named_by_a_library(device.get("chip"), TOUCH_DEVICES):
            board["kept_notes"].append(f"{name} is kept as data: no library of the catalog starts the {device.get('chip')}")
            board["kept"][name] = kept_numbers(device)
        elif "touch" in classes:
            board["touches"].append(touch_part(name, device))
        elif "audio" in classes:
            board["sounds"].append(sound_part(name, device))
        elif "button" in classes:
            line = device["pins"]["in"]
            board["buttons"].append({"name": name, "pin": line.get("gpio"), "through": through(line), "active_low": line.get("active") == "low"})
        elif "encoder" in classes and not module and turned_on_gpios(device):
            board["encoders"].append(encoder_part(name, device))
            board["kept"][name] = kept_numbers(device)  # its lines stay in the table of numbers for the program
        elif "radio" in classes and device.get("library"):
            board["radios"].append(radio_part(name, device))
            board["kept"][name] = kept_numbers(device)  # its bus and lines stay in the table of numbers for the program
        elif "network" in classes and startable(device):
            board["ethernets"].append(ethernet_part(name, device, board["buses"]))
            board["kept"][name] = kept_numbers(device)
        elif roles_of(device):
            board["sensors"].append(sensor_part(name, device))
            board["kept"][name] = kept_numbers(device)  # its bus and lines stay in the table of numbers for the program
        else:
            board["kept"][name] = kept_numbers(device)
    # a touch over a display kept as data maps onto nothing the glue starts: it is kept too
    for touch in [touch for touch in board["touches"] if touch.get("over") in board["kept"]]:
        board["kept_notes"].append(f"{touch['name']} is kept as data: the display it covers, {touch['over']}, is")
        board["touches"].remove(touch)
        board["kept"][touch["name"]] = kept_numbers(resolved["devices"][touch["name"]])
    for part in (*displays, *board["touches"], *board["ethernets"]):
        reset = reset_of(part["name"], resolved["devices"][part["name"]], part["entry"])
        if reset:
            add_reset(board["resets"], reset)
    # a button on a line a started Ethernet takes is there only while the Ethernet is off
    ethernets = {ethernet["name"] for ethernet in board["ethernets"]}
    lost = [group["line"] for group in (resolved.get("shared_pins") or {}).values() if (group.get("only_while") or {}).get("device") in ethernets]
    for button in board["buttons"]:
        button["ethernet_line"] = any(same_line(resolved["devices"][button["name"]]["pins"]["in"], line) for line in lost)
    for display in displays:
        if "commands" in display:  # the wires of a bus made in software: the library of the display drives them itself
            wires = bus_of(board, display["commands"]) or {}
            display["bus"].update(command_sck=wires.get("sclk"), command_sda=wires.get("mosi"))
    if displays:
        board["displays"] = [d for d in displays if d["primary"]] + [d for d in displays if not d["primary"]]
        board["display"] = board["displays"][0]
    if "connectors" in resolved:
        board["connectors"] = {name: {**connector, "pins": [number(line) for line in connector["pins"]]} for name, connector in resolved["connectors"].items()}
    return board


def whole_mm(value):
    """Millimetres as boards.h gives them: a whole number, rounded half up."""
    return int(value + 0.5)


def shown(display):
    """The display as shown: (width, height, mm_w, mm_h) after the swap of its orientation."""
    panel = display["panel"]
    mm_w, mm_h = panel.get("mm_w", 0), panel.get("mm_h", 0)
    if display["original_orientation"].get("swap", False):
        return panel["height"], panel["width"], mm_h, mm_w
    return panel["width"], panel["height"], mm_w, mm_h


def primary_shown(board):
    """The primary display as board_display_init gives it, (width, height, mm_w, mm_h), or None. A primary group of
    two side by side is as adapters/jef-sure__dgx/board_display.c makes it: widths added, the taller height, the
    millimetres only when both members have them."""
    displays = {display["name"]: display for display in board.get("displays") or []}
    for group in (board.get("display_groups") or {}).values():
        if group.get("primary"):
            left, right = shown(displays[group["left"]]), shown(displays[group["right"]])
            sized = bool(left[2] and right[2])
            return left[0] + right[0], max(left[1], right[1]), left[2] + right[2] if sized else 0, max(left[3], right[3]) if sized else 0
    display = board.get("display")
    return shown(display) if is_pixel(display) else None


def primary_depth(board):
    """The depth of color of the primary display, in bits: the left member of a primary group of two."""
    displays = {display["name"]: display for display in board.get("displays") or []}
    for group in (board.get("display_groups") or {}).values():
        if group.get("primary"):
            return displays[group["left"]]["depth_bits"]
    return board["display"]["depth_bits"]


THROUGH_EXPANDER = ("rst", "int", "in")  # the lines of a started part that may be on a port expander: its reset, its interrupt, a button


def not_started(device):
    """What the data of a device says and the glue cannot do yet."""
    config = device.get("config") or {}
    connections = (device.get("on") or {}).values()
    found = []
    if "chip_try" in device:
        found.append("chip_try: a chip found at start")
    if "timing" in config:
        found.append("config.timing")
    if any(connection.get("format", "std") != "std" for connection in connections):
        found.append("an I2S format other than std")
    if any(connection.get("sio") for connection in connections):
        found.append("SPI with one data line")
    if any(isinstance(line, dict) and "analog" in line for line in (device.get("pins") or {}).values()):
        found.append("a button on a resistor ladder")
    if "button" in device["classes"] or startable(device):
        lines = {**(device.get("pins") or {}), **{"cs": connection["cs"] for connection in connections if "cs" in connection}}
        for line, value in lines.items():
            if isinstance(value, dict) and "gpio" not in value and not (through(value) and line in THROUGH_EXPANDER):
                found.append(f"its {line} through {value['via']}")
    if "touch" in device["classes"] and "fingers" not in config:
        found.append("a touch whose chip does not say its fingers")
    return found


def display_init(display, driver):
    """The start of a display: the init whose `for` is the kind of its bus, as rgb for a JD9165 on parallel RGB, else the
    first whose `for` names a field of its config that is true, else the first with no `for`. A field asked for that the
    init chosen does not serve refuses the display; a step may bring its own header, select and supports."""
    steps = display["entry"]["init"]
    asked = [field for field in ("upside_down",) if display.get(field)]
    kind = bus_parts(display["bus"]["bus"])[0] if display["bus"].get("bus") else None
    by_bus = next((step for step in steps if step.get("for") == kind), None)
    if by_bus and asked:
        raise ValueError(f"the library of {driver} starts no panel {asked[0].replace('_', ' ')} on {kind}")
    if by_bus:
        return by_bus
    for step in steps:
        if step.get("for") in asked:
            return step
    if asked:
        raise ValueError(f"the library of {driver} starts no panel {asked[0].replace('_', ' ')}")
    return next(step for step in steps if "for" not in step)


def display_header(shown):
    """The header of the driver of a display: its init's own, else the chip's."""
    return shown["init"].get("header", shown["entry"]["header"])


def display_select(shown):
    """The Kconfig symbols of the driver of a display: its init's own, else the chip's."""
    return shown["init"].get("select", shown["entry"]["select"])


def line_gpio(line):
    """The GPIO of a line: a number, or the gpio of an object; None for a bit of an expander or a rail of a PMIC."""
    return line if isinstance(line, int) else line.get("gpio") if isinstance(line, dict) else None


def power_lines_of(path, resolved):
    """The steps of power a GPIO or a port expander switches, in the order of the start, each with the parts it feeds, through
    the steps that take from it as well."""
    steps = resolved.get("power") or []

    def sources(step):
        given = step.get("from")
        return [item if isinstance(item, str) else item.get("name") for item in (given if isinstance(given, list) else [given] if given else [])]

    lines = []
    for at, step in enumerate(steps):
        if "line" not in step:
            continue
        gpio = line_gpio(step["line"])
        if not step.get("name") or not (isinstance(gpio, int) or through(step["line"])):
            raise ValueError(f"{path}: the glue sets only a line of supply on a GPIO or a port expander yet: {step.get('name', f'step {at}')}")
        if step.get("level") not in (0, 1):
            raise ValueError(f"{path}: {step['name']}: the level that turns it on is not given")
        names, fed = {step["name"]}, set(step.get("feeds") or ())
        for later in steps[at + 1:]:
            if later.get("name") and names & set(sources(later)):
                names.add(later["name"])
                fed.update(later.get("feeds") or ())
        parts = sorted(part for part in fed if part in resolved["devices"])
        lines.append({"name": step["name"], "gpio": gpio, "through": through(step["line"]), "level": step["level"], "delay_ms": step.get("delay_ms", 0), "feeds": parts})
    return lines


def read_board(path):
    """The data of a board, checked: what the generator needs is there and of a kind it knows."""
    data = json.loads(path.read_text())
    if data.get("format") != "jef-sure/boards":
        raise ValueError(f'not of the format jef-sure/boards: "{data.get("format")}"')
    if data.get("format_version") != FORMAT_VERSION:
        raise ValueError(f'format_version {data.get("format_version")} is not {FORMAT_VERSION}')
    try:
        resolved = resolve.resolve(data)
    except resolve.Refused as err:
        raise ValueError(f"{path}: {err}") from err
    found = rules.check(resolved, RULES)
    if found:
        raise ValueError(f"{path}: " + "; ".join(item["message"] for item in found))
    power_lines = power_lines_of(path, resolved)
    for name, device in resolved["devices"].items():
        if device.get("used") is False:
            continue
        if STARTED_CLASSES & set(device["classes"]) and not_started(device):
            raise ValueError(f"{path}: {name}: the glue cannot start this yet: {', '.join(not_started(device))}")
        if "touch" in device["classes"] and (device.get("config") or {}).get("over") == "none":
            raise ValueError(f"{path}: {name}: a touch with no display: DGX-DI has no pointer for it yet")
    data = parts_of(resolved)
    try:
        data["expanders"] = expanders_of(resolved, [*power_lines, *data["resets"], *data["buttons"]])
    except ValueError as err:
        raise ValueError(f"{path}: {err}") from err
    kinds = [sound["kind"] for sound in data["sounds"]]
    if len(set(kinds)) != len(kinds):
        raise ValueError(f"{path}: the adapter of a kind of sound drives one output yet: {', '.join(kinds)}")
    name = data.get("name")
    if not name or not isinstance(name, str) or not re.fullmatch(r"[a-z0-9_]+", name):
        raise ValueError("the name is lowercase letters, digits and _ only")
    if not data.get("title"):
        raise ValueError("no title")
    is_module = bool(data.get("module"))
    if is_module and (data["buttons"] or data["touches"] or data["sounds"]):
        raise ValueError("a module set up on its own is a display for now: name the others in modules of the board")
    target = data.get("mcu", {}).get("target")
    facts = chip_facts(target) if not is_module else None
    if not is_module and not facts:
        raise ValueError(f'catalog/mcu has no chip "{target}"')

    # the buses: a name a bus, its pins its own; an spi name is the claim of the host
    buses = data.get("buses") or {}
    if not isinstance(buses, dict):
        raise ValueError("buses is not a dictionary")
    left_alone = soft_left_alone(data)
    for name in left_alone:
        if not name.startswith("spi.soft"):
            raise ValueError(f'the commands of a display go on a bus made in software, "spi.soft0", not on {name}')
    for kind, named in buses.items():
        for own, bus in (named or {}).items():
            if kind in ("spi", "qspi"):
                if facts and own not in facts[0] and f"{kind}.{own}" not in left_alone:
                    raise ValueError(f'the chip {target} has no "{own}" to wire: {", ".join(facts[0])}')
                signals = ("mosi", "sclk") if kind == "spi" else ("d0", "d1", "d2", "d3", "sclk")  # a display may have no miso
                for signal in signals:
                    if not isinstance(bus.get(signal), int):
                        raise ValueError(f'the bus {kind}.{own} lacks its "{signal}" pin')
            elif kind == "i2c":
                if not (own.startswith("i2c") and own[3:].isdigit()):
                    raise ValueError(f'the name of an i2c bus is its port: "i2c.i2c0", not "{own}"')
                for signal in ("sda", "scl"):
                    if not isinstance(bus.get(signal), int):
                        raise ValueError(f'the bus i2c.{own} lacks its "{signal}" pin')
            elif kind == "i2s":
                if not (own.startswith("i2s") and own[3:].isdigit()):
                    raise ValueError(f'the name of an i2s bus is its port: "i2s.i2s0", not "{own}"')
                for signal in ("bclk", "ws", "dout"):
                    if not isinstance(bus.get(signal), int):
                        raise ValueError(f'the bus i2s.{own} lacks its "{signal}" pin')
                for signal in ("mclk", "din"):
                    if bus.get(signal) is not None and not isinstance(bus.get(signal), int):
                        raise ValueError(f'the bus i2s.{own} has a {signal} that is not a pin')
            elif kind == "dsi":
                if not isinstance(bus.get("lanes"), int):
                    raise ValueError(f'the bus dsi.{own} lacks its "lanes"')
            elif kind == "rgb":
                for signal in ("pclk", "hsync", "vsync"):
                    if not isinstance(bus.get(signal), int):
                        raise ValueError(f'the bus rgb.{own} lacks its "{signal}" pin')
                if bus.get("de") is not None and not isinstance(bus.get("de"), int):
                    raise ValueError(f'the bus rgb.{own} has a de that is not a pin')
                if not isinstance(bus.get("data"), list) or not all(isinstance(number(line), int) for line in bus["data"]):
                    raise ValueError(f'the data of the bus rgb.{own} is a list of pins, the lowest bit first')
            elif kind == "p8":
                for signal in ("d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "wr", "dc", "hz"):
                    if not isinstance(bus.get(signal), int):
                        raise ValueError(f'the bus p8.{own} lacks its "{signal}"')
                if bus.get("rd") is not None and not isinstance(bus.get("rd"), int):
                    raise ValueError(f'the bus p8.{own} has an rd that is not a pin')
            else:
                # a kind the component knows not how to set up: still the board's data, kept
                # for the program (an sdio of a radio, the SD pins no host is left for)
                if not bus or not isinstance(bus, dict):
                    raise ValueError(f"the bus {kind}.{own} is nothing")
                for key, value in bus.items():
                    items = value if isinstance(value, list) else [value]  # the data lines of a parallel port come as a list
                    if value is not None and not all(isinstance(item, (int, str, dict)) for item in items):
                        raise ValueError(f'the bus {kind}.{own} has a "{key}" that is neither a pin nor a parameter')

    # the display: a pixel panel of dgx or a character LCD of hd44780
    display = data.get("display")
    if is_module and not is_character(display):
        raise ValueError("a module is a character display (hd44780) for now")
    for display in data.get("displays") or ([display] if display is not None else []):
        driver = display.get("driver")
        if is_character(display):
            geometry = display.get("geometry")
            geometries = display["entry"]["supports"]["geometry"]
            if geometry not in geometries:
                raise ValueError(f'the geometry {geometry} is not one the driver {driver} takes ({", ".join(geometries)})')
            transport = display.get("bus", {})
            bus_name = transport.get("bus", "") if isinstance(transport, dict) else transport
            kind = bus_parts(bus_name)[0] if isinstance(bus_name, str) else None
            if kind == "i2c":
                if i2c_address(transport.get("address")) is None:
                    raise ValueError('a character LCD on I2C needs the 7-bit address of its backpack, e.g. "0x27"')
                if not is_module and bus_of(data, bus_name) is None:
                    raise ValueError(f'the character LCD is on the board\'s bus "{bus_name}", which the board does not wire')
            elif kind == "gpio":
                pins = transport.get("pins", {})
                for signal, pin in pins.items():
                    if not isinstance(pin, int):
                        raise ValueError(f'the character LCD on {bus_name} has a "{signal}" that is not a pin')
            else:
                ways = "; ".join(", ".join(arg.strip("{}") for arg in step["init"]["args"]) for own, step in resolve.library(display["library"])["transports"].items() if own.startswith("gpio."))
                raise ValueError(f"a character LCD is on I2C, by a PCF8574 backpack, or with no bus on the lines of one of: {ways}")
        elif is_pixel(display):
            bus_name = display.get("bus", {}).get("bus")
            if not bus_name or bus_parts(bus_name)[0] not in display["entry"]["on"]:
                raise ValueError('the display\'s bus is a name from buses: "spi.spi2", "qspi.spi2", "dsi.dsi0", "rgb.rgb0", "p8.i80", "i2c.i2c0"')
            if bus_of(data, bus_name) is None:
                raise ValueError(f'the display\'s bus "{bus_name}" is not among the board\'s buses')
            panel = display.get("panel")
            if not panel or not all(isinstance(panel.get(k), int) for k in ("width", "height")):
                raise ValueError("the panel of the display lacks its size in pixels")
            display["init"] = display_init(display, driver)
            depth = display.get("depth_bits", 16)
            depths = display["init"].get("supports", display["entry"]["supports"])["depth_bits"]
            if depth not in depths:
                raise ValueError(f'depth_bits {depth} is not one the driver {driver} takes ({", ".join(map(str, depths))})')
            if "mm_w" in panel:
                if panel["width"] > panel["height"] and panel["mm_w"] < panel["mm_h"] or \
                   panel["width"] < panel["height"] and panel["mm_w"] > panel["mm_h"]:
                    raise ValueError("the panel's pixels and its millimetres lie different ways: both are the glass as the controller scans it")
                ratio_px = panel["width"] / panel["height"]
                ratio_mm = panel["mm_w"] / panel["mm_h"]
                if abs(ratio_px - ratio_mm) / max(ratio_px, ratio_mm) > 0.2:
                    raise ValueError(f"the panel's pixels ({panel['width']}x{panel['height']}) and its millimetres ({panel['mm_w']}x{panel['mm_h']}) are not near one proportion")
            orientation = display.get("original_orientation")
            names = resolve.library(display["library"])["values"]
            if not orientation or orientation.get("x") not in names["dir_x"] or orientation.get("y") not in names["dir_y"]:
                raise ValueError("the original_orientation of the display is not left-right/right-left x top-bottom/bottom-top")
            if "orientation" not in display["entry"].get("controls", {}) and \
               (orientation["x"], orientation["y"], orientation.get("swap", False)) != ("left-right", "top-bottom", False):
                raise ValueError(f"the driver {driver} cannot turn its panel: the display starts left-right, top-bottom, not swapped")
            panels = display["entry"].get("panels")
            if panels is not None:
                sizes = [f"{row['width']}x{row['height']}" for row in panels]
                size = f"{panel['width']}x{panel['height']}"
                names = [row.get("value") for row, of in zip(panels, sizes) if of == size]
                if not names:
                    raise ValueError(f"{size} is not a panel the driver {driver} takes ({', '.join(dict.fromkeys(sizes))})")
                chosen = display.get("panel_choice")
                if chosen is not None and chosen not in names:
                    raise ValueError(f'{chosen} is not a panel of {driver} for {size}: {", ".join(names)}')
                display["panel_value"] = chosen or names[0]  # the first of the size when the board names none
                if display["panel_value"] is None and "{panel}" in display["init"]["args"]:
                    raise ValueError(f"the panel {size} of {driver} has no value for the {{panel}} of its init")
            kind = bus_parts(bus_name)[0]
            if kind == "dsi":
                for key in ("lane_mbps", "phy_ldo_chan", "phy_ldo_mv"):
                    if not isinstance(bus_of(data, bus_name).get(key), int):
                        raise ValueError(f'the bus {bus_name} of a panel lacks its "{key}"')
            if kind == "rgb":
                if not isinstance(bus_of(data, bus_name).get("hz"), int):
                    raise ValueError(f'the bus {bus_name} of a panel lacks its "hz": the pixel clock is the board\'s, measured on it')
                if len(bus_of(data, bus_name)["data"]) != depth:
                    raise ValueError(f"the bus {bus_name} has {len(bus_of(data, bus_name)['data'])} data lines for {depth} bits a pixel: a pixel goes in one clock")
            if kind == "i2c" and i2c_address(display["bus"].get("address")) is None:
                raise ValueError('a display on I2C needs its 7-bit address, e.g. "0x3C"')
            for line in display["init"].get("supports", {}).get("lines") or display["entry"]["supports"].get("lines") or {"spi": ("cs", "dc"), "qspi": ("cs",), "p8": ("cs",), "dsi": (), "rgb": (), "i2c": ()}[kind]:
                if line not in display["bus"] or line.startswith("command_") and display["bus"][line] is None:
                    raise ValueError(f'the display lacks its "{line}" line')
        else:
            raise ValueError(f'panel driver not known: "{driver}"')

    # the touch, the sound, the button, the sd slot
    for touch in data["touches"]:
        display = next((shown for shown in data.get("displays") or [] if shown["name"] == touch.get("over")), None)
        if not is_pixel(display):
            raise ValueError("a touch panel needs a graphics display: the board has none")
        if not touch.get("calibrations"):
            raise ValueError("the touch has no calibration: measure the board (dgx_di_calibrate_measure) and put it in the data; measured: false marks a placeholder")
        calibration = touch["calibration"] = touch["calibrations"][-1]  # the newest: one for the versions in use is for later
        for key in ("x_max", "y_max", "width", "height", "left_up", "right_up", "left_down", "right_down"):
            if key not in calibration:
                raise ValueError(f'the calibration lacks its "{key}"')
        if "measured" in calibration and not isinstance(calibration["measured"], bool):
            raise ValueError("calibration.measured is true or false")
        if not isinstance(touch.get("x_max"), int) or not isinstance(touch.get("y_max"), int):
            raise ValueError("the touch lacks its x_max and y_max, the range of its coordinates")
        # the glue compares these with the device and the display, and refuses a calibration that differs
        if (calibration["x_max"], calibration["y_max"]) != (touch["x_max"], touch["y_max"]):
            raise ValueError("the calibration is for another panel: its x_max/y_max differ from the touch's")
        panel = display["panel"]
        if (calibration["width"], calibration["height"]) != (panel["width"], panel["height"]):
            raise ValueError("the calibration is for another display: its width/height differ from the panel's")
        if not touch.get("bus") or bus_of(data, touch["bus"]) is None:
            raise ValueError(f'the touch\'s bus "{touch.get("bus")}" is not among the board\'s buses')
        if touch["kind"] in ("gt911", "gsl3680", "esp_lcd_touch_i2c") and bus_parts(touch["bus"])[0] != "i2c":
            raise ValueError(f'a {touch["kind"]} is on an I2C bus of the board: bus is its name, "i2c.i2c0"')
        if touch["kind"] == "gt911":
            for address in touch.get("address_try") or ["0x5d"]:
                if i2c_address(address) not in (0x5D, 0x14):
                    raise ValueError(f'a GT911 has address 0x5d or 0x14, not {address}')
        if touch["kind"] == "esp_lcd_touch_i2c":
            if i2c_address(touch.get("address")) is None:
                raise ValueError(f'a {touch["chip"]} on I2C needs its address, in its record or on the bus of the board')
            if not touch.get("io"):
                raise ValueError(f'the record of {touch["library"]} names no I2C settings of the driver for a {touch["chip"]}: defaults.io')
        if touch["kind"] == "esp_lcd_touch":
            if bus_parts(touch["bus"])[0] != "spi":
                raise ValueError('a touch of the esp_lcd_touch kind is on an SPI bus of the board: bus is its name, "spi.spi3"')
            for line in ("cs", "irq"):
                if not isinstance(touch.get(line), int):
                    raise ValueError(f'the touch lacks its "{line}" pin')
    for sound in data["sounds"]:
        if sound.get("kind") not in ("codec", "dac", "i2s"):
            raise ValueError(f'sound of a kind not known: "{sound.get("kind")}"')
        if not isinstance(sound.get("sample_rate"), int):
            raise ValueError("the sound lacks its sample_rate")
        if "mixer_volume" in sound and not (isinstance(sound["mixer_volume"], int) and 1 <= sound["mixer_volume"] <= 100):
            raise ValueError("the mixer_volume of a sound is a percent of full scale, 1 to 100")
        if sound["kind"] == "dac":
            if target != "esp32":
                raise ValueError("the DAC kind of sound is the ESP32's own: no other chip here has one")
            if sound.get("out") not in (25, 26):
                raise ValueError(f'the DAC of an ESP32 is on GPIO 25 or 26, not {sound.get("out")}')
            if sound.get("pa") is not None and not isinstance(sound.get("pa"), int):
                raise ValueError("the pa of the sound is a pin or null")
        elif sound["kind"] == "i2s":
            if bus_of(data, sound.get("i2s_bus", "")) is None or bus_parts(sound.get("i2s_bus", ""))[0] != "i2s":
                raise ValueError('the amplifier streams over a board\'s I2S bus: i2s_bus is its name, "i2s.i2s0"')
        else:
            if bus_of(data, sound.get("bus", "")) is None or bus_parts(sound.get("bus", ""))[0] != "i2c":
                raise ValueError('the codec comes on a board\'s I2C bus: bus is its name, "i2c.<own>"')
            if bus_of(data, sound.get("i2s_bus", "")) is None or bus_parts(sound.get("i2s_bus", ""))[0] != "i2s":
                raise ValueError('the codec streams over a board\'s I2S bus: i2s_bus is its name, "i2s.i2s0"')
            if sound.get("clock", "mclk") == "mclk" and not isinstance(bus_of(data, sound["i2s_bus"]).get("mclk"), int):
                raise ValueError(f'the codec needs the mclk of {sound["i2s_bus"]}, or config.clock bclk')
            if i2c_address(sound.get("address")) is None:
                raise ValueError('the codec needs its 7-bit I2C address, e.g. "0x18"')
            if not isinstance(sound.get("volume"), int):
                raise ValueError("the codec needs its volume, 0..100")
    data["power_lines"] = power_lines
    data["data_file"] = path  # read again with a library pinned to an older version: gen_c
    return data


# ---------------------------------------------------------------------------------------------
# the pins of a board, each with its owner: for the map of pins and the check of conflicts
# ---------------------------------------------------------------------------------------------

def pins_of(board):
    """Every pin the data names, as (pin, owner, direction): direction "out", "in" or "bus"."""
    pins = []
    for kind, named in (board.get("buses") or {}).items():
        for own, bus in (named or {}).items():
            for key, value in sorted((bus or {}).items()):
                # a camera drives every line of its DVP port; of the other buses only MISO and I2S DIN are inputs,
                # data lines are bidirectional and RD is driven by the chip
                inbound = kind == "dvp"
                if isinstance(value, list):  # the data lines of RGB and DVP
                    pins.extend((line["gpio"], f"{kind}.{own}.{key}{at}", "in" if inbound else "bus") for at, line in enumerate(value) if isinstance(line, dict) and "gpio" in line)
                if key in resolve.NOT_LINES or not isinstance(value, int):
                    continue
                pins.append((value, f"{kind}.{own}.{key}", "in" if inbound or key in ("miso", "din") else "bus"))
    for step in board.get("power") or []:
        if isinstance(line_gpio(step.get("line")), int):
            pins.append((line_gpio(step["line"]), f"power.{step.get('name', 'strobe')}", "out"))
    for name, device in board["devices"].items():
        for line, value in sorted((device.get("pins") or {}).items()):
            if isinstance(value, dict) and "gpio" in value:
                pins.append((value["gpio"], f"{name}.{line}", "in" if line in INPUT_LINES else "out"))
        divider = (device.get("config") or {}).get("divider") or {}
        if isinstance(divider.get("switch"), dict) and "gpio" in divider["switch"]:
            pins.append((divider["switch"]["gpio"], f"{name}.divider", "out"))
        for connection in (device.get("on") or {}).values():
            if isinstance(connection.get("cs"), dict) and "gpio" in connection["cs"]:
                pins.append((connection["cs"]["gpio"], f"{name}.cs", "out"))
    return pins


def pin_map(board):
    """Every GPIO of the chip of a board: what it can do, who has it, where it comes out and when it is free."""
    gpio = board["mcu"]["facts"]["gpio"]
    owners = {}
    for pin, owner, _ in pins_of(board):
        owners.setdefault(pin, []).append(owner)
    outside = {}
    for name, connector in (board.get("connectors") or {}).items():
        for pin in connector["pins"]:
            if isinstance(pin, int):
                outside.setdefault(pin, []).append(name)
    shared = {group["line"]["gpio"]: group for group in (board.get("shared_pins") or {}).values() if isinstance(group["line"], dict)}
    out = {}
    for pin in gpio["valid"]:
        entry = {"owners": owners.get(pin, []), "connectors": outside.get(pin, []), "strapping": pin in gpio.get("strapping", ()), "input_only": pin in gpio["input_only"]}
        entry.update(gpio.get("pins", {}).get(str(pin), {}))
        if pin in shared and "only_while" in shared[pin]:
            when = shared[pin]["only_while"]
            entry["free_while"] = f"{when['device']}.{when['control']} is {when['value']}"
        entry["state"] = "free" if not entry["owners"] else "shared" if pin in shared else "taken"
        out[pin] = entry
    return out


def chip_facts(target):
    """What a board is checked against, from catalog/mcu (tools/make_mcu.py, ESP-IDF): the SPI hosts it can wire (SPI1
    is the flash's), the GPIOs of the chip and those only for input. None for a target the catalog has not."""
    if not target:
        return None
    try:
        mcu = resolve.load("mcu", target)
    except resolve.Refused:
        return None
    gpio = mcu["gpio"]
    return tuple(f"spi{n}" for n in range(2, mcu["hosts"]["spi"] + 1)), set(gpio["valid"]), set(gpio.get("input_only") or ())


def pin_problems(board):
    """What the map of pins says is wrong: two owners of one pin, an output on an input-only GPIO, a GPIO the chip has not."""
    problems = []
    target = board.get("mcu", {}).get("target")
    facts = chip_facts(target)
    if not facts:
        return problems
    _, valid, input_only = facts
    owners = {}
    for pin, owner, direction in pins_of(board):
        if pin not in valid:
            problems.append(f"GPIO {pin} ({owner}) is no GPIO of an {target}")
        if direction != "in" and pin in input_only:
            problems.append(f"GPIO {pin} ({owner}) is input only on an {target}, and {owner} drives it")
        owners.setdefault(pin, []).append(owner)
    shared = {group["line"].get("gpio") for group in (board.get("shared_pins") or {}).values() if isinstance(group["line"], dict)}
    ladder = {line["gpio"] for device in (board.get("devices") or {}).values() for line in (device.get("pins") or {}).values() if isinstance(line, dict) and "analog" in line}
    for pin, names in sorted(owners.items()):
        if pin in shared or pin in ladder:
            continue
        if len(names) > 1:
            problems.append(f"GPIO {pin} has two owners: {', '.join(names)}")
    return problems


# ---------------------------------------------------------------------------------------------
# what a board raises: the hidden symbols of the Kconfig the rules of the manifest look at
# ---------------------------------------------------------------------------------------------

def features_of(board):
    """The hidden symbols a board or a module raises when chosen."""
    features = set()
    if board.get("display_groups"):
        features.add("BOARD_DISPLAY_GROUP")
    for record, entry, also in started(board):
        features.update(used["adapter"]["symbol"] for used in (record, *also))
        features.update(entry["adapter"].get("symbols", ()))
    return features


def install_lines(way, version):
    """How the manifest gets a library: the way it is taken, for the version the adapter asks."""
    if way["via"] == "registry":
        return [f'version: "{version}"']
    if way["via"] != "git":
        raise ValueError(f'a manifest cannot take a library through "{way["via"]}"')
    if version[0] in "^~<>=" and "{version}" in way.get("ref", ""):
        raise ValueError(f"a tag of git is one version, not the range {version}")
    lines = [f"git: {way['url']}"] + ([f"path: {way['path']}"] if "path" in way else [])
    return lines + ([f'version: "{way["ref"].replace("{version}", version)}"'] if "ref" in way else [])


def feature_deps():
    """The dependencies the rules bring, (symbol, component, its lines in the manifest, the conditions it asks beside the
    symbol): the libraries the adapters are written against."""
    deps = []
    for record in resolve.all_libraries(tuple(resolve.ROOTS)).values():
        adapter = record.get("adapter") or {}
        if "version" in adapter:
            deps.append((adapter["symbol"], f"{record['owner']}/{record['name']}", install_lines(record["install"][0], adapter["version"]), adapter.get("if", [])))
    return deps


def choice_symbol(board):
    return f"BOARD_SELECT_{board['name'].upper()}"


def bus_kinds(doc):
    """The kinds of bus a module's devices sit on, as i2c: a board without such a bus cannot carry the module."""
    return sorted({kind.split(".")[0] for device in (doc.get("devices") or {}).values() if isinstance(device, dict) for kind in (device.get("on") or {})})


def bus_symbol(kind):
    return f"BOARD_BUS_{kind.upper()}"


def module_symbol(board):
    return f"BOARD_MODULE_{board['name'].upper()}"


BUS_REQUIRES = {"i2c": "esp_driver_i2c", "i2s": "esp_driver_i2s", "spi": "esp_driver_spi", "qspi": "esp_driver_spi", "gpio": "esp_driver_gpio"}


def quoted(text):
    """A text of the data between the quotes of C or of Kconfig: a title may hold a quote or a backslash."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def commented(text):
    """A text of the data inside a comment of C, which */ would end."""
    return text.replace("*/", "* /")


def sentence(text):
    """A text of the data as a sentence: its own full stop, or one."""
    return text if text.rstrip().endswith((".", "!", "?")) else f"{text}."


def derive_requires(board):
    """What the glue needs at link, derived from what the board has."""
    requires = set()
    for kind in (board.get("buses") or {}):
        # the kinds the glue sets up itself; a kind it only keeps for the program (dsi, rmii, uart, sdio) brings nothing
        if kind in BUS_REQUIRES:
            requires.add(BUS_REQUIRES[kind])
    for record, _, also in started(board):
        requires.update(idf_name(used) for used in (record, *also))
        requires.update(record["adapter"].get("requires", ()))
    for shown in board.get("displays") or ():
        requires.update(resolve.library(shown["library"])["transports"].get(bus_parts(shown["bus"]["bus"])[0], {}).get("requires", ()))
    if board["buttons"] or board["encoders"]:
        requires.add("esp_driver_gpio")
    requires.update(board.get("extra_requires", []))
    return sorted(requires)


# ---------------------------------------------------------------------------------------------
# the C glue
# ---------------------------------------------------------------------------------------------

def c_aims(cal):
    """The places of a calibration as the initializers of dgx_di_aim_t."""
    places = [value for value in cal.values() if isinstance(value, dict) and "meant" in value]
    return [f"{{.meant_x = {p['meant'][0]}, .meant_y = {p['meant'][1]}, .x = {p['device'][0]}, .y = {p['device'][1]}}}" for p in places]


# A call of a library that returns its error, in the form orientation of a panel takes: the adapter of that library wraps it
# and logs the error (adapters/jef-sure__dgx/board_display.h).
WRAPPED_CALLS = {"dgx_screen_orientation": "board_glue_screen_orientation"}


def turned_by(entry):
    """What the table of a panel calls to turn it: the call of its driver, or the wrapper of a call that returns its error."""
    call = ((entry.get("controls") or {}).get("orientation") or {}).get("call", "NULL")
    return WRAPPED_CALLS.get(call, call)


def c_gpio(num):
    return "GPIO_NUM_NC" if num is None else f"GPIO_NUM_{num}"


def c_lines(value):
    """A line, or a list of them as the data lines of RGB come, in C."""
    return f"{{{', '.join(c_gpio(number(item)) for item in value)}}}" if isinstance(value, list) else c_gpio(value)


# The storage of DGX-DI each kind of touch panel is a device of, defined in the glue.
TOUCH_DEVICES = {"gt911": "dgx_di_esp_lcd_touch_t", "esp_lcd_touch": "dgx_di_esp_lcd_touch_t", "esp_lcd_touch_i2c": "dgx_di_esp_lcd_touch_t", "gsl3680": "dgx_di_gsl3680_t"}


def glue_of(board):
    """The C glue of the board at the versions of its libraries resolve gives: every function of boards.h, by the data or returning false."""
    name = board["name"]
    buses = board.get("buses") or {}
    display = board.get("display")
    touches, sounds, buttons = board["touches"], board["sounds"], board["buttons"]
    is_module = bool(board.get("module"))
    shown_all = board.get("displays") or ([display] if display else [])
    letters = next((shown for shown in shown_all if is_character(shown)), None)  # a character display may stand beside a pixel one
    pixel = any(is_pixel(shown) for shown in shown_all)
    character = letters is not None
    i2c_buses = sorted((buses.get("i2c") or {}).items())
    i2c_port = port_of(i2c_buses[0][0], "i2c") if i2c_buses else 0
    # dgx_spi_init() keeps its host for the display: a device beside the display needs a host
    # set up here and dgx_spi_init_on_bus(), and a display alone leaves no bus for the program
    displays = [shown for shown in board.get("displays") or [] if is_pixel(shown)]
    groups = board.get("display_groups") or {}
    display_buses = {shown["bus"]["bus"] for shown in displays}
    beside = [key for part, device in board["devices"].items() if part not in {shown["name"] for shown in displays} and device.get("used") is not False for key in device.get("on") or ()]
    beside += [name for name in display_buses if sum(shown["bus"]["bus"] == name for shown in displays) > 1]
    shared = {name for name in display_buses if bus_parts(name)[0] == "spi" and name in beside}
    soft = {bus_parts(name)[1] for name in soft_left_alone(board)}
    plain_spi = {own: bus for own, bus in (buses.get("spi") or {}).items() if own not in soft and (f"spi.{own}" in shared or f"spi.{own}" not in display_buses)}
    L = []
    out = L.append
    out("/*")
    out(f" * The glue of {name}, made by tools/boards_gen.py from {data_path(board)}: do not")
    out(" * edit by hand: edit the data and generate again (tools/check_boards.py checks the two agree).")
    if is_module:
        out(" * A module: not a board but a device the chosen board's bus carries. It gives the table of its")
        out(" * kind; the adapter of its library reads it, and the function of src/ that returns false is left out.")
    else:
        out(" * The data of the board as tables, and the functions of the parts it starts: src/ reads the")
        out(" * tables, and what the board has not returns false there, so the contract of boards.h holds")
        out(" * at link.")
    out(" */")
    out("#include \"boards.h\"")
    out("#include \"board_glue.h\"")
    out("")
    out("#include \"sdkconfig.h\"")
    out("")
    headers = []
    for record, entry, also in started(board):
        headers += [header for used in (record, *also) for header in used["adapter"].get("headers", ())] + entry["adapter"].get("headers", [])
    if character and bus_parts(letters["bus"]["bus"])[0] == "gpio":
        headers.append("driver/gpio.h")
    for shown in displays:
        headers.append(transport_of(shown)["header"])
        headers.append(display_header(shown))
    for touch in touches:
        if touch["kind"] == "esp_lcd_touch":
            headers.append(touch["header"])
            headers.append("driver/spi_common.h")
        elif touch["kind"] == "esp_lcd_touch_i2c":
            headers.append(touch["header"])
    if any(sound["kind"] != "dac" for sound in sounds):
        headers.append("driver/i2s_std.h")  # I2S_NUM_* of the table of buses
    if plain_spi or any(key == "host" for numbers in board["kept"].values() for key in numbers):
        headers.append("driver/spi_common.h")  # SPI2_HOST of the table of buses
    for header in sorted(set(headers)):
        out(f"#include <{header}>" if header in ("stdlib.h", "string.h") else f"#include \"{header}\"")
    out("")
    out(f"/* {commented(board['title'])}: {commented(sentence(board['description']))} */")
    out("")

    # ---- the pins of the board, each named by the part it serves ----
    if not is_module:
        out("/* The buses of the board. */")
        for own, bus in sorted(plain_spi.items()):
            hz = f", .hz = {bus['hz']}" if bus.get("hz") is not None else ""
            out(f"static const struct board_spi_bus board_spi_{own} = {{.host = {own.upper()}_HOST, .mosi = {c_gpio(bus['mosi'])}, .miso = {c_gpio(bus['miso'])}, .sclk = {c_gpio(bus['sclk'])}{hz}}};")
        if i2c_buses:
            out("static const struct board_i2c_pins board_i2c_buses[] = {")
            for own, bus in i2c_buses:
                out(f"    {{.port = I2C_NUM_{port_of(own, 'i2c')}, .sda = {c_gpio(bus['sda'])}, .scl = {c_gpio(bus['scl'])}}}, /* i2c.{own} */")
            out("};")
        sounding = {bus_parts(sound["i2s_bus"])[1] for sound in sounds if "i2s_bus" in sound}  # the table of buses keeps the numbers of the rest
        for own, bus in sorted(item for item in (buses.get("i2s") or {}).items() if item[0] in sounding):
            out(f"static const struct board_i2s_bus board_i2s_{own} = {{.port = I2S_NUM_{port_of(own, 'i2s')}, .mclk = {c_gpio(bus['mclk'])}, .bclk = {c_gpio(bus['bclk'])}, .ws = {c_gpio(bus['ws'])}, .dout = {c_gpio(bus['dout'])}, .din = {c_gpio(bus.get('din'))}}};")
        out("")

        # ---- every bus of the board, its numbers by name: the universal table ----
        rows = []
        for kind, named in buses.items():
            for own, bus in named.items():
                for key, value in sorted((bus or {}).items()):
                    if isinstance(value, int):
                        rows.append((f"{kind}.{own}", key, value))
                    elif isinstance(value, list):  # the data lines of a parallel port, data0 first
                        rows.extend((f"{kind}.{own}", f"{key}{at}", number(item)) for at, item in enumerate(value) if isinstance(number(item), int))
        for own, numbers in board["kept"].items():
            rows.extend((own, key, value) for key, value in sorted(numbers.items()))
        out("/* Every bus of the board, its numbers by name: the kinds the component sets up and the")
        out(" * kinds it only keeps for the program, for a program that sets its own hardware up on the")
        out(" * board's wiring instead of copying pins. */")
        if rows:
            entries = ", ".join(f'{{"{bus}", "{key}", {value}}}' for bus, key, value in rows)
            out(f"static const struct board_bus_field board_bus_fields[] = {{{entries}}};")
            out("const struct board_bus_table board_bus_table = {.fields = board_bus_fields, .count = sizeof(board_bus_fields) / sizeof(board_bus_fields[0])};")
        else:
            out("const struct board_bus_table board_bus_table = {.count = 0}; /* the board wires no bus of numbers */")
        out("")

        # ---- the shared buses as the program sees them ----
        spi_hosts = sorted({*(buses.get("spi") or {}), *(buses.get("qspi") or {})} - soft)
        fields = []
        if plain_spi:
            entries = ", ".join(f"&board_spi_{own}" for own in sorted(plain_spi))
            out("/* The SPI buses open to the program's devices. A host with only a display on it is not one of them. */")
            out(f"static const struct board_spi_bus *const board_spi_buses[] = {{{entries}}};")
            fields += [".buses = board_spi_buses", ".count = sizeof(board_spi_buses) / sizeof(board_spi_buses[0])"]
        if spi_hosts:
            taken = ", ".join(f"{own.upper()}_HOST" for own in spi_hosts)
            out(f"/* The hosts the board's buses claim, SPI and QSPI alike: {', '.join(spi_hosts)}. */")
            out(f"static const int board_spi_hosts[] = {{{taken}}};")
            fields += [".taken = board_spi_hosts", ".taken_count = sizeof(board_spi_hosts) / sizeof(board_spi_hosts[0])"]
        out(f"const struct board_spi_table board_spi_table = {{{', '.join(fields) or '.count = 0'}}};")
        if spi_hosts and board.get("mcu", {}).get("target") == "esp32":
            # ESP-IDF: spi_bus_initialize with DMA calls spi_dma_ll_reset_register, which on the ESP32 resets the one SPI DMA
            out("/* On the ESP32 both SPI hosts share one DMA, and setting up a host resets it: a transfer still on its way on the")
            out(" * other host breaks, as a picture to a display or a block of an SD card. So a program starts every part, the touch")
            out(" * and its own SPI devices too, before any other work. */")
        out("")
        if i2c_buses:
            out("/* The board's I2C buses by port: board_glue_i2c makes the master of one at the first ask. */")
            out("const struct board_i2c_table board_i2c_table = {.buses = board_i2c_buses, .count = sizeof(board_i2c_buses) / sizeof(board_i2c_buses[0])};")
        else:
            out("/* The board wires no I2C bus: nothing for board_glue_i2c to make. */")
            out("const struct board_i2c_table board_i2c_table = {.count = 0};")
        out("")

    # ---- the display ----
    if character:
        transport = letters["bus"]
        kind, width = bus_parts(transport["bus"])
        gpins = transport.get("pins", {})
        cols, rows = letters["geometry"].split("x")
        out(f"/* The character display: a {letters['geometry']} {letters['driver']} on {transport['bus']}. */")
        library = resolve.library(letters["library"])
        if kind == "i2c":
            step = library["transports"]["i2c"]["shared"]
            out("static lcd_bus_hd44780_t *character_bus(i2c_master_bus_handle_t i2c)")
            out("{")
            out(f"    return {fill_call(step, {'i2c_bus': 'i2c', 'address': format(i2c_address(transport.get('address')), '#04x'), **library['transports']['i2c']['defaults']})};")
            # a module leaves its bus to the board: the first I2C bus the board names
            where = f".i2c_port = I2C_NUM_{i2c_port if transport['bus'] == MODULE_BUS else port_of(width, 'i2c')}, .on_i2c = character_bus"
        else:
            out("static lcd_bus_hd44780_t *character_bus(void)")
            out("{")
            out(f"    return {fill_call(library['transports'][transport['bus']]['init'], collections.defaultdict(lambda: c_gpio(None), {pin: c_gpio(num) for pin, num in gpins.items()}))};")
            where = ".i2c_port = -1, .on_gpio = character_bus"
        out("}")
        out("")
        out(f"const struct board_character_panel board_character_panel = {{.geometry = HD44780_GEOMETRY_{cols}X{rows}, .cols = {cols}, .rows = {rows}, {where}}};")
        out("")
    if pixel:
        rows, group_rows = [], []
        for group_name, group in sorted(groups.items(), key=lambda item: not item[1].get("primary")):
            group_rows.append((group_name, group))
        first = len(group_rows) if any(group.get("primary") for _, group in group_rows) else 0  # a primary group stands first
        place = {shown["name"]: first + i for i, shown in enumerate(displays)}
        for i, shown in enumerate(displays):
            db = shown["bus"]
            bus_name = db["bus"]
            kind, own = bus_parts(bus_name)
            bus = bus_of(board, bus_name)
            panel = shown["panel"]
            orientation = shown["original_orientation"]
            driver = shown["driver"]
            entry = shown["entry"]
            library = resolve.library(shown["library"])
            transport = transport_of(shown)
            out(f"/* {shown['name']}: a {panel['width']}x{panel['height']} {driver} on {bus_name}. */")
            if kind == "i2c":
                # a display on I2C joins the board's bus, which board_glue_i2c makes, so other parts can share it
                out(f"static dgx_bus_protocols_t *display{i}_bus(i2c_master_bus_handle_t i2c)")
                out("{")
                values = {**transport.get("defaults", {}), "i2c_bus": "i2c", "address": format(i2c_address(db["address"]), "#04x")}
                values.update({"hz": db["hz"]} if "hz" in db else {})
                out(f"    return {fill_call(transport['shared'], values)};")
                bus_field = f".i2c_port = I2C_NUM_{port_of(own, 'i2c')}, .on_i2c = display{i}_bus"
            else:
                values = {**transport.get("defaults", {}), **(entry.get("defaults") or {}), **{key: value if key in resolve.NOT_LINES - {"data"} else c_lines(value) for key, value in bus.items()}, "host": f"{(own or '').upper()}_HOST"}
                own_select = "{cs}" in entry["init"][0]["args"]  # the driver of such a chip holds its select itself, so the bus has none
                values.update({"dc": "GPIO_NUM_NC", **{line: c_gpio(db[line]) for line in ("cs", "dc") if line in db and not (own_select and line == "cs")}})
                values.update({"hz": db["hz"]} if "hz" in db else {})  # the speed of a device goes before that of its bus
                values.update({"mode": db["mode"]} if "mode" in db else {})
                values.update({line: c_gpio(db[line]) for line in db if line.startswith("command_")})
                values.setdefault("cs", "GPIO_NUM_NC")
                if "pins" in transport:
                    # an init that takes its lines in a structure: a constant of it beside the function
                    fields = ", ".join(f".{field} = {fill(text, values)}" for field, text in transport["pins"]["fields"].items())
                    out(f"static const {transport['pins']['type']} display{i}_pins = {{{fields}}};")
                    values["pins"] = f"display{i}_pins"
                out(f"static dgx_bus_protocols_t *display{i}_bus(void)")
                out("{")
                out(f"    return {fill_call(bus_step(transport, 'shared' if bus_name in shared else 'init', values), values)};")
                bus_field = f".bus = display{i}_bus"
            out("}")
            out("")
            backlight = c_gpio(shown.get("backlight"))
            lit_low = not shown.get("backlight_on_high", True)  # a driver lights its line by a high level, so one lit by low stays with the glue
            order = "bgr" if shown.get("color_order") == "bgr" else "rgb"
            values = {"bus": "bus", "rst": c_gpio(shown.get("rst")), "busy": c_gpio(shown.get("busy")), "cs": c_gpio(db.get("cs")),
                      "backlight": "GPIO_NUM_NC" if lit_low else backlight, "depth": shown.get("depth_bits", 16),
                      "color": library["values"]["color_order"][order], "width": panel["width"], "height": panel["height"],
                      "external_vcc": "true" if shown.get("external_vcc") else "false", "panel": shown.get("panel_value")}
            out(f"static dgx_screen_t *display{i}_screen(dgx_bus_protocols_t *bus)")
            out("{")
            out(f"    return {fill_call(shown['init'], values)};")
            out("}")
            out("")
            light = backlight if lit_low or any(step.get("line") == "backlight" for step in entry.get("setup", ())) else "GPIO_NUM_NC"
            rows.append(f"    {{.name = \"{shown['name']}\", .glass_w = {panel['width']}, .glass_h = {panel['height']}, .mm_w = {whole_mm(panel.get('mm_w', 0))}, .mm_h = {whole_mm(panel.get('mm_h', 0))}, "
                        f".dir_x = {library['values']['dir_x'][orientation['x']]}, .dir_y = {library['values']['dir_y'][orientation['y']]}, .swap_xy = {'true' if orientation.get('swap', False) else 'false'}, "
                        f".backlight = {light}, .backlight_on = {1 if shown.get('backlight_on_high', True) else 0}, {f'.host = &board_spi_{own}, ' if bus_name in shared else ''}{bus_field}, .screen = display{i}_screen, .orientation = {turned_by(entry)}}},")
        grouped = [f"    {{.name = \"{name}\", .group = true, .left = {place[group['left']]}, .right = {place[group['right']]}}}," for name, group in group_rows]
        table = grouped + rows if first else rows + grouped
        out("static const struct board_display_panel display_panels[] = {")
        for row in table:
            out(row)
        out("};")
        out(f"static struct board_display_started displays_started[{len(table)}];")
        out(f"const struct board_display_table board_display_table = {{.panels = display_panels, .started = displays_started, .count = {len(table)}}};")
        out("")

    # ---- the touch panels, the sound, the buttons: tables src/ starts from ----
    if not is_module:
        entries = []
        for i, touch in enumerate(touches):
            kind = touch["kind"]
            cal = touch["calibration"]
            measured = cal.get("measured", True)
            out(f"/* {touch['name']}: {touch.get('component', kind)} on {touch['bus']}, the calibration of its measured board. */")
            if not measured:
                out("/* The calibration below is a placeholder, not measured on a board: the touch works, only not")
                out(" * straight; board_touch_start says so. Measure the board (dgx_di_calibrate_measure) and put the")
                out(" * numbers in the data. */")
            aims = c_aims(cal)
            takers = (touch["library"], *resolve.library(touch["library"]).get("adapter", {}).get("with", ()))
            own = next((part for name, part in (cal.get("libraries") or {}).items() if name in takers), {})
            out(f"static const dgx_di_aim_t touch{i}_aims[] = {{{', '.join(aims)}}};")
            out(f"static const struct board_touch_calibration touch{i}_calibrated = {{.aims = touch{i}_aims, .count = {len(aims)}, .width = {cal['width']}, .height = {cal['height']}, "
                f".blink_ms = {own.get('blink_ms', 0)}, .gap_ms = {own.get('gap_ms', 0)}, .placeholder = {'false' if measured else 'true'}}};")
            irq = touch.get("irq") if kind == "esp_lcd_touch" else touch.get("int")
            kind_of_bus, own_bus = bus_parts(touch["bus"]) if isinstance(touch.get("bus"), str) else (None, None)
            port = f"I2C_NUM_{port_of(own_bus, 'i2c')}" if kind_of_bus == "i2c" else "-1"
            out(f"static const struct board_touch_panel touch{i}_panel = {{.x_max = {touch['x_max'] + 1}, .y_max = {touch['y_max'] + 1}, .rst = {c_gpio(touch.get('rst'))}, .irq = {c_gpio(irq)}, .i2c_port = {port}, .fingers = {touch.get('fingers', 1)}" + (f", .reports_hz = {touch['reports_hz']}" if touch.get('reports_hz') else '') + "};")
            out(f"static {TOUCH_DEVICES[kind]} touch{i}_device;")
            common = f".panel = &touch{i}_panel, .calibrated = &touch{i}_calibrated, .device = &touch{i}_device"
            if kind == "gt911":
                addresses = [f"{i2c_address(a):#04x}" for a in (touch.get("address_try") or ["0x5d"])]
                out(f"static const uint8_t touch{i}_addresses[] = {{{', '.join(addresses)}}};")
                out(f"static const struct board_touch_gt911 touch{i}_driver = {{{common}, .addresses = touch{i}_addresses, .address_count = {len(addresses)}, .i2c_hz = {touch.get('hz', I2C_HZ_DEFAULT)}}};")
            elif kind == "esp_lcd_touch":
                own = bus_parts(touch["bus"])[1]
                numbered = "false" if touch.get("resistive") else "true"
                out(f"static const struct board_touch_spi touch{i}_driver = {{{common}, .host = {own.upper()}_HOST, .cs = {c_gpio(touch['cs'])}, .hz = {touch.get('hz', touch['entry']['defaults']['hz'])}, "
                    f".numbered = {numbered}, .create = {touch['entry']['init'][0]['call']}}};")
            elif kind == "esp_lcd_touch_i2c":
                out(f"static const struct board_touch_i2c touch{i}_driver = {{{common}, .io = {touch['io']}, .address = {i2c_address(touch['address']):#04x}, "
                    f".hz = {touch.get('hz', I2C_HZ_DEFAULT)}, .create = {touch['entry']['init'][0]['call']}}};")
            else:
                out(f"static const struct board_touch_gsl3680 touch{i}_driver = {{{common}}};")
            out("")
            entries.append(f'{{.name = "{touch["name"]}", .over = "{touch["over"]}", .start = {touch["entry"]["adapter"]["function"]}, .{kind} = &touch{i}_driver}}')
        if touches:
            out(f"static const struct board_touch_entry touch_entries[] = {{{', '.join(entries)}}};")
            out(f"static struct board_touch touches_started[{len(touches)}];")
            out(f"static struct board_touch_slot touch_slots[{len(touches)}];")
            out(f"const struct board_touch_slots board_touch_slots = {{.slots = touch_slots, .count = {len(touches)}}};")
            out(f"const struct board_touch_table board_touch_table = {{.entries = touch_entries, .started = touches_started, .count = {len(touches)}}};")
        else:
            out("const struct board_touch_table board_touch_table = {.count = 0};")
        out("")
        entries = []
        for i, sound in enumerate(sounds):
            rate = sound["sample_rate"]
            pa = c_gpio(sound.get("pa"))
            iown = bus_parts(sound.get("i2s_bus", ""))[1]
            out(f"/* {sound['name']}: {sound['chip'] if sound['kind'] == 'codec' else sound['kind']} at {rate} Hz. */")
            if sound["kind"] == "codec":
                chip = f".chip = BOARD_CODEC_{sound['chip'].upper()}, " if sound["chip"] != "es8311" else ""  # zero is the ES8311, as glue made before has it
                chip += ".no_mclk = true, " if sound.get("clock") == "bclk" else ""
                out(f"static const struct board_sound_es8311 sound{i}_es8311 = {{{chip}.i2s = &board_i2s_{iown}, .i2c_port = I2C_NUM_{port_of(bus_parts(sound['bus'])[1], 'i2c')}, .address = {i2c_address(sound['address']):#04x}, .pa = {pa},")
                out(f"                                                      .pa_voltage = {float(sound.get('pa_voltage', 5.0))}f, .codec_dac_voltage = {float(sound.get('codec_dac_voltage', 3.3))}f, .volume = {sound['volume']}}};")
                data = f".es8311 = &sound{i}_es8311"
            elif sound["kind"] == "i2s":
                data = f".i2s = &board_i2s_{iown}"
                if sound.get("pa") is not None:
                    out(f"static const struct board_sound_i2s_amp sound{i}_amp = {{.pa = {pa}}};")
                    data += f", .amp = &sound{i}_amp"
            else:
                out(f"static const struct board_sound_dac sound{i}_dac = {{.out = {c_gpio(sound.get('out'))}, .pa = {pa}}};")
                data = f".dac = &sound{i}_dac"
            out("")
            volume = f", .mixer_volume = {sound['mixer_volume']}" if "mixer_volume" in sound else ""
            entries.append(f'{{.name = "{sound["name"]}", .rate = {rate}{volume}, .init = {sound["entry"]["adapter"]["function"]}, {data}}}')
        if sounds:
            out(f"static const struct board_sound_entry sound_entries[] = {{{', '.join(entries)}}};")
            out(f"static struct board_sound_stream sound_streams[{len(sounds)}];")
            out(f"const struct board_sound_table board_sound_table = {{.entries = sound_entries, .streams = sound_streams, .count = {len(sounds)}}};")
        else:
            out("const struct board_sound_table board_sound_table = {.count = 0};")
        out("")
        expanders = board["expanders"]
        place = {expander["name"]: i for i, expander in enumerate(expanders)}
        c_through = lambda line: f"{{.expander = {place[line[0]]}, .bit = {line[1]}}}"
        if expanders:
            entries = []
            for i, expander in enumerate(expanders):
                out(f"/* {expander['name']}: a {expander['chip']} on {expander['bus']}. */")
                out(f"static struct board_expander_{expander['kind']} expander{i}_{expander['kind']};")
                entries.append(f'{{.name = "{expander["name"]}", .i2c_port = {port_of(bus_parts(expander["bus"])[1], "i2c")}, .address = {expander["address"]:#04x}, .hz = {expander["hz"]}, '
                               f'.start = {expander["entry"]["adapter"]["function"]}, .{expander["kind"]} = &expander{i}_{expander["kind"]}}}')
            out(f"static const struct board_expander_entry expander_entries[] = {{{', '.join(entries)}}};")
            out(f"static const struct board_expander_calls *expander_calls[{len(expanders)}];")
            out(f"const struct board_expander_table board_expander_table = {{.entries = expander_entries, .calls = expander_calls, .count = {len(expanders)}}};")
            out("")
        for i, button in enumerate(buttons):
            if button["through"]:
                out(f"static const struct board_expander_line button{i}_line = {c_through(button['through'])};")
        if buttons:
            entries = ", ".join(f'{{.name = "{button["name"]}", {f".through = &button{i}_line" if button["through"] else f".pin = {button["pin"]}"}, .active_low = {"true" if button["active_low"] else "false"}'
                                f'{", .ethernet_line = true" if button.get("ethernet_line") else ""}}}' for i, button in enumerate(buttons))
            out(f"static const struct board_button_entry button_entries[] = {{{entries}}};")
            out(f"const struct board_button_table board_button_table = {{.entries = button_entries, .count = {len(buttons)}}};")
        else:
            out("const struct board_button_table board_button_table = {.count = 0};")
        out("")
        encoders = board["encoders"]
        if encoders:
            entries = ", ".join(f'{{.name = "{encoder["name"]}", .first = {encoder["first"]}, .second = {encoder["second"]}, .quarters = {encoder["quarters"]}, .state = &encoder_states[{i}]}}'
                                for i, encoder in enumerate(encoders))
            out(f"static struct board_encoder_state encoder_states[{len(encoders)}];")
            out(f"static const struct board_encoder_entry encoder_entries[] = {{{entries}}};")
            out(f"const struct board_encoder_table board_encoder_table = {{.entries = encoder_entries, .count = {len(encoders)}}};")
            out("")
        radios = board["radios"]
        for radio in radios:
            keeper = "The flash step of the component keeps its firmware at the version of the build" if radio["firmware"] == "program" else \
                f"Its firmware is set by {radio['firmware']}: the component does not change it"
            out(f"/* {radio['name']}: an {radio['chip']} on {radio['transport']}, by {radio['library']}. {keeper}. */")
        if radios:
            entries = ", ".join(f'{{.name = "{radio["name"]}", .update = {"true" if radio["firmware"] == "program" else "false"}, .start = {radio["entry"]["adapter"]["function"]}}}' for radio in radios)
            out("#if CONFIG_BOARD_RADIO")
            out(f"static const struct board_radio_entry radio_entries[] = {{{entries}}};")
            out(f"const struct board_radio_table board_radio_table = {{.entries = radio_entries, .count = {len(radios)}}};")
            out("#else")
            out("const struct board_radio_table board_radio_table = {.count = 0, .off = true};")
            out("#endif")
        else:
            out("const struct board_radio_table board_radio_table = {.count = 0};")
        out("")
        lines = board.get("power_lines") or []
        if lines:
            out(f"/* The lines of supply the chip switches, in the order of the start: {', '.join(line['name'] for line in lines)}. */")
            for i, line in enumerate(lines):
                if line["feeds"]:
                    out(f"static const char *const power_feeds{i}[] = {{{', '.join(chr(34) + part + chr(34) for part in line['feeds'])}}};")
                if line["through"]:
                    out(f"static const struct board_expander_line power_line{i} = {c_through(line['through'])};")
            entries = ", ".join(
                f'{{{f".through = &power_line{i}" if line["through"] else f".gpio = {line["gpio"]}"}, .level = {line["level"]}, .delay_ms = {line["delay_ms"]}, '
                f'.feeds = {f"power_feeds{i}" if line["feeds"] else "NULL"}, .feeds_count = {len(line["feeds"])}}}'
                for i, line in enumerate(lines))
            out(f"static const struct board_power_line power_lines[] = {{{entries}}};")
            out(f"static bool power_on[{len(lines)}];")
            out(f"const struct board_power_table board_power_table = {{.lines = power_lines, .count = {len(lines)}, .on = power_on}};")
            out("")
        resets = board["resets"]
        if resets:
            out("/* The resets on a port expander, each pulsed before the first of its parts starts. */")
            for i, line in enumerate(resets):
                out(f"static const char *const reset_parts{i}[] = {{{', '.join(chr(34) + part + chr(34) for part in line['parts'])}}};")
            entries = ", ".join(f'{{.through = {c_through(line["through"])}, .level = {line["level"]}, .hold_ms = {line["hold_ms"]}, .after_ms = {line["after_ms"]}, '
                                f'.parts = reset_parts{i}, .parts_count = {len(line["parts"])}}}' for i, line in enumerate(resets))
            out(f"static const struct board_reset_line reset_lines[] = {{{entries}}};")
            out(f"static bool resets_done[{len(resets)}];")
            out(f"const struct board_reset_table board_reset_table = {{.lines = reset_lines, .count = {len(resets)}, .done = resets_done}};")
            out("")
        ethernets = board["ethernets"]
        for i, ethernet in enumerate(ethernets):
            lines = ethernet["lines"]
            out(f"/* {ethernet['name']}: an {ethernet['chip']} on {ethernet['bus']}, by {ethernet['library']} on the MAC of the chip. */")
            out(f"static const struct board_ethernet_emac ethernet{i}_emac = {{.phy_address = {ethernet['address']}, .rst = {c_gpio(ethernet['rst'])}, "
                f".mdc = GPIO_NUM_{lines['mdc']}, .mdio = GPIO_NUM_{lines['mdio']}, .tx_en = GPIO_NUM_{lines['txen']}, .txd0 = GPIO_NUM_{lines['txd0']}, "
                f".txd1 = GPIO_NUM_{lines['txd1']}, .rxd0 = GPIO_NUM_{lines['rxd0']}, .rxd1 = GPIO_NUM_{lines['rxd1']}, .crs_dv = GPIO_NUM_{lines['crs_dv']}, "
                f".ref_clk = GPIO_NUM_{lines['ref_clk']}, .clock_out = {'true' if ethernet['clock_out'] else 'false'}, "
                f".reset_us = {ethernet['reset_us']}, .after_reset_ms = {ethernet['after_reset_ms']}}};")
        if ethernets:
            entries = ", ".join(f'{{.name = "{ethernet["name"]}", .start = {ethernet["entry"]["adapter"]["function"]}, .emac = &ethernet{i}_emac}}' for i, ethernet in enumerate(ethernets))
            out(f"static const struct board_ethernet_entry ethernet_entries[] = {{{entries}}};")
            out(f"const struct board_ethernet_table board_ethernet_table = {{.entries = ethernet_entries, .count = {len(ethernets)}}};")
        else:
            out("const struct board_ethernet_table board_ethernet_table = {.count = 0};")
        out("")
        sensors = board["sensors"]
        if sensors:
            out("/* The sensors, by the roles of catalog/roles.json they fill; start NULL: no adapter starts the chip, the sensor is only described. */")
            entries = []
            for i, sensor in enumerate(sensors):
                roles = ", ".join(f'"{role}"' for role in sensor["roles"])
                out(f"static const char *const sensor{i}_roles[] = {{{roles}, NULL}};")
                chip = f'"{quoted(sensor["chip"])}"' if sensor["chip"] else "NULL"
                fields = [f'.name = "{sensor["name"]}"', f".chip = {chip}", f".roles = sensor{i}_roles", f'.start = {sensor["start"] or "NULL"}']
                if "i2c" in sensor:
                    i2c = sensor["i2c"]
                    out(f"static const uint16_t sensor{i}_addresses[] = {{{', '.join(f'{address:#04x}' for address in i2c['addresses'])}}};")
                    out(f"static const struct board_sensor_i2c sensor{i}_i2c = {{.port = {i2c['port']}, .addresses = sensor{i}_addresses, "
                        f".address_count = {len(i2c['addresses'])}, .hz = {i2c['hz']}}};")
                    fields.append(f".i2c = &sensor{i}_i2c")
                if sensor.get("kind"):
                    out(f"static struct board_sensor_{sensor['kind']} sensor{i}_{sensor['kind']};")
                    fields.append(f".{sensor['kind']} = &sensor{i}_{sensor['kind']}")
                entries.append(f"{{{', '.join(fields)}}}")
            entries = ", ".join(entries)
            out(f"static const struct board_sensor_entry sensor_entries[] = {{{entries}}};")
            out(f"static bool sensors_started[{len(sensors)}];")
            out(f"const struct board_sensor_table board_sensor_table = {{.entries = sensor_entries, .started = sensors_started, .count = {len(sensors)}}};")
        else:
            out("const struct board_sensor_table board_sensor_table = {.count = 0};")
        out("")

    # ---- what the board is; what it has not returns false in src/ ----
    if not is_module:
        target = board.get("mcu", {}).get("target", "any")
        out("/* What the board is, for board_info(). */")
        out(f"const struct board_data board_data = {{.name = \"{name}\", .title = \"{quoted(board['title'])}\", .target = \"{target}\"}};")
    return "\n".join(L) + "\n"



VERSION_OF = "BOARDS_VERSION"  # src/board_glue.h: a version as one number


def version_macro(record):
    """What CMakeLists.txt defines to the version of a library in the build, for the #if of the glue."""
    return f"{VERSION_OF}_" + re.sub(r"[^A-Z0-9]", "_", idf_name(record).upper())


def c_version(version):
    return f"{VERSION_OF}({', '.join(version.split('.'))})"


def range_versions(record):
    """The versions of the registry the record describes that the range of its adapter takes, oldest first."""
    known = resolve.range_versions(record)
    spec = (record.get("adapter") or {}).get("version")
    if spec and record["install"][0]["via"] == "registry" and not known:
        raise ValueError(f"{record['owner']}/{record['name']}: no version of the registry it describes is in {spec}")
    return known


def line_of(version):
    """The versions one caret keeps together: a minor in 0.x, a major after."""
    major, minor = (int(part) for part in re.split(r"[~+-]", version)[0].split(".")[:2])
    return (0, minor) if major == 0 else (major,)


def tried_versions(record):
    """The versions CI builds a board with besides the newest, when the range of the adapter spans several lines: the oldest
    of the range and the newest of each older line, which a program that names that line gets."""
    known = range_versions(record)
    newest = {line_of(version): version for version in known}
    if len(newest) < 2:
        return []
    del newest[line_of(known[-1])]
    return sorted({known[0], *newest.values()}, key=resolve.version_key)


def stretches(record):
    """The parts of the range the adapter takes over which the record of a library stays the same, oldest first: the version
    each starts at (None: where the range starts) and the newest version of it the registry has. One part: nothing differs."""
    known = range_versions(record)
    if not known:
        return []
    key = resolve.version_key
    starts = sorted({step["before"] for step in record.get("history") or () if key(known[0]) < key(step["before"]) <= key(known[-1])}, key=key)
    found = []
    for start, end in zip([None, *starts], [*starts, None]):
        inside = [version for version in known if (start is None or key(version) >= key(start)) and (end is None or key(version) < key(end))]
        if inside:
            found.append((start, inside[-1]))
    return found


def needed_by(board):
    """The version of each library from which the devices of a board are there in it, as the ST7701 in DGX 0.11.5: the glue
    stops below it, so CI builds the board with no older one."""
    found = {}
    for device in (board.get("devices") or {}).values():
        since = device.get("library_from")
        if since and (device["library"] not in found or resolve.version_key(since) > resolve.version_key(found[device["library"]])):
            found[device["library"]] = since
    return found


def buildable(board, record, version):
    """A board can be built with this version of a library: it is not older than the board needs, and what it requires of
    another library leaves a version the board needs, as DGX-DI 0.1.5, on DGX 0.10, does not for a glass of DGX 0.11."""
    key = resolve.version_key
    needed = needed_by(board)
    if key(version) < key(needed.get(resolve.library_id(record), "0.0.0")):
        return False
    requires = (record.get("versions") or {}).get(version, {}).get("requires") or {}
    return all(any(resolve.in_range(have, spec) and key(have) >= key(needed[name]) for have in range_versions(resolve.library(name)))
               for name, spec in requires.items() if name in needed)


def used_libraries(board):
    """The libraries the glue of a board calls, each once."""
    found = {}
    for _, record, also in started_devices(board):
        for used in (record, *also):
            found.setdefault(resolve.library_id(used), used)
    return found


def glue_pinned(board, name, version):
    """The glue of a board with one library at an older version, or the reason it cannot be made."""
    try:
        with resolve.pinned({name: version}):
            again = read_board(board["data_file"])
            again.update({key: board[key] for key in ("local",) if key in board})
            return glue_of(again).split("\n"), None
    except (ValueError, KeyError, resolve.Refused) as err:
        # the reason goes into the glue: the path of the data from the root, so the glue is the same in every checkout
        path = pathlib.Path(board["data_file"])
        return None, str(err).replace(str(path), str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name)


def gen_c(board):
    """The glue of a board for every version of its libraries the adapters take: the lines that differ between them under
    #if, and #error below the version a board needs at least."""
    newest = glue_of(board).split("\n")
    if "data_file" not in board:
        return "\n".join(newest)
    guards, varied = [], {}  # varied: the number of a line -> (library, [(start, line)] oldest first)
    for name, record in used_libraries(board).items():
        parts = stretches(record)
        if len(parts) < 2:
            continue
        made = [(start, *glue_pinned(board, name, version)) for start, version in parts[:-1]] + [(parts[-1][0], newest, None)]
        while made[0][1] is None:
            _, _, why = made.pop(0)
            needed = made[0][0]
            label = f"{record['owner']}/{record['name']}"
            if made[0][1] is None:
                continue
            guards += [f"/* {label} before {needed}: {commented(why)} */", f"#if {version_macro(record)} < {c_version(needed)}",
                       f'#error "{board["name"]} needs {label} {needed} or later"', "#endif"]
        broken = [start for start, lines, _ in made if lines is None]
        if broken:
            raise ValueError(f"{board['name']}: the glue cannot be made for {record['name']} from {broken[0]}, but can for older versions")
        for start, lines, _ in made:
            if len(lines) != len(newest):
                raise ValueError(f"{board['name']}: the glue for {record['name']} {start} has other lines than for {parts[-1][1]}: "
                                 "the generator puts only changed lines under #if")
        for at, line in enumerate(newest):
            if any(lines[at] != line for _, lines, _ in made):
                if at in varied:
                    raise ValueError(f"{board['name']}: line {at + 1} of the glue differs by two libraries: {varied[at][0]['name']} and {record['name']}")
                varied[at] = (record, [(start, lines[at]) for start, lines, _ in made])
    out = []
    at = 0
    while at < len(newest):
        if at not in varied:
            out.append(newest[at])
            if newest[at] == '#include "board_glue.h"':
                out += guards
            at += 1
            continue
        record = varied[at][0]
        end = at
        while end + 1 in varied and varied[end + 1][0] is record:
            end += 1
        blocks = [(varied[at][1][part][0], [varied[line][1][part][1] for line in range(at, end + 1)]) for part in range(len(varied[at][1]))]
        merged = []  # newest first, a part that writes what the next newer writes joins it
        for start, block in reversed(blocks):
            if merged and merged[-1][1] == block:
                merged[-1] = (start, block)
            else:
                merged.append((start, block))
        for number, (start, block) in enumerate(merged):
            if number == len(merged) - 1:
                out.append("#else")
            else:
                out.append(f"{'#if' if number == 0 else '#elif'} {version_macro(record)} >= {c_version(start)}")
            out += block
        out.append("#endif")
        at = end + 1
    return "\n".join(out)


def gen_cmake(board):
    """board.cmake: what the glue needs, derived from what the board has."""
    name = board["name"]
    requires = derive_requires(board)
    L = [f"# The glue of {name}, made by tools/boards_gen.py from its data: the components it needs,",
         f"# derived from what the board has (the components of ESP-IDF 5.5 and later; extra_requires",
         f"# in {data_path(board)} adds what the structure cannot say). Do not edit by hand.",
         "# Added after idf_component_register, when the configuration is known: a requirement that",
         "# depends on the board chosen cannot stand in REQUIRES. Optional: a component the rules of the",
         "# manifest did not bring is simply not there, and the glue that needs it is not compiled either.",
         "# PUBLIC: a program draws with DGX and reads DGX-DI through the headers this brings."]
    if requires:
        L.append(f"idf_component_optional_requires(PUBLIC {' '.join(requires)})")
    else:
        L.append("# nothing beside the component itself")
    for radio in board.get("radios") or ():
        L += [f"# The radio beside the chip, for the flash step of the component: the target of its chip, the kind of its bus, who",
              f"# sets its firmware (program: the component keeps it at the version of the build) and the board of the catalog",
              f"# this hardware is, the root of what the board extends.",
              f"set(BOARD_RADIO_TARGET {radio_target(radio)})",
              f"set(BOARD_RADIO_TRANSPORT {radio['transport']})",
              f"set(BOARD_RADIO_FIRMWARE {radio['firmware']})",
              f"set(BOARD_RADIO_HARDWARE {hardware_of(board)})"]
    return "\n".join(L) + "\n"


def radio_target(radio):
    """The ESP-IDF target of the chip of a radio: the firmware of the radio is built for it."""
    try:
        resolve.load("mcu", radio["chip"])
    except resolve.Refused:
        raise ValueError(f"{radio['name']}: {radio['chip']} is no chip of catalog/mcu, so no firmware can be built for it") from None
    return radio["chip"]


def hardware_of(board):
    """The board of the catalog a board is, following what it extends to the root: a board of the program on a board of the
    catalog is that board."""
    doc = json.loads(board["data_file"].read_text()) if "data_file" in board else {"name": board["name"]}
    while doc.get("extends"):
        doc = resolve.load("boards", doc["extends"])
    return doc["name"]


def gen_display_cmake(board):
    """display.cmake: the primary display as shown, for the CMake of a program."""
    primary = primary_shown(board)
    L = [f"# The primary display of {board['name']} as shown, made by tools/boards_gen.py from {data_path(board)}:",
         "# do not edit by hand. project_include.cmake of the component includes it when the board is chosen."]
    if primary:
        width, height, mm_w, mm_h = primary
        L += [f"set(BOARD_PIXELS {width} {height})", f"set(BOARD_MM {whole_mm(mm_w)} {whole_mm(mm_h)}) # 0 0 when the data has no size"]
    else:
        L.append("# no pixel display: BOARD_PIXELS and BOARD_MM stay empty")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------------------------
# what names them all: boards.cmake, Kconfig, the dependencies of the manifest, the table
# ---------------------------------------------------------------------------------------------

def gen_boards_cmake(boards, modules):
    L = ["# The boards and the modules the component has glue for, made by tools/boards_gen.py --all",
         "# from catalog/: CMakeLists.txt compiles the chosen board's glue (CONFIG_BOARD_<BOARD>)",
         "# and every module turned on (CONFIG_BOARD_MODULE_<MODULE>). Do not edit by hand.",
         f"set(BOARDS_LIST {' '.join(b['name'] for b in boards)})",
         f"set(BOARDS_MODULES {' '.join(m['name'] for m in modules)})"]
    adapters = [record for record in resolve.all_libraries(tuple(resolve.ROOTS)).values() if record.get("adapter", {}).keys() & {"headers", "public", "sources"}]
    L.append(f"set(BOARDS_ADAPTER_DIRS {' '.join(adapter_dir(record) for record in adapters)})")
    L.append(f"set(BOARDS_ADAPTER_INCLUDES {' '.join(adapter_dir(record) + '/include' for record in adapters if 'public' in record['adapter'])})")
    sources = [f"{symbol}={adapter_dir(record)}/{source}" for record in adapters for symbol, files in record["adapter"].get("sources", {}).items() for source in files]
    L.append(f"set(BOARDS_ADAPTER_SOURCES {' '.join(sources)})")
    # the computer: the stand-ins of the libraries of sensors, with the public headers of their adapters
    host = [record for record in adapters if "host" in record["adapter"]]
    L.append(f"set(BOARDS_HOST_INCLUDES {' '.join(f'{adapter_dir(record)}/include {adapter_dir(record)}/host' for record in host)})")
    L.append(f"set(BOARDS_HOST_SOURCES {' '.join(f'{adapter_dir(record)}/host/{source}' for record in host for source in record['adapter']['host'])})")
    versioned = [f"{idf_name(record)}={version_macro(record)}" for record in resolve.all_libraries(tuple(resolve.ROOTS)).values() if len(stretches(record)) > 1]
    L.append(f"set(BOARDS_LIBRARY_VERSIONS {' '.join(versioned)})")
    return "\n".join(L) + "\n"


def menu_text(board):
    """What the menu shows for a board: its title and what it has, in a line."""
    parts = []
    display = board.get("display")
    if is_pixel(display):
        w, h, _, _ = shown(display)
        parts.append(f"{w}x{h} {display['driver'].upper()}")
    elif is_character(display):
        parts.append(f"{display['geometry']} {display['driver'].upper()}")
    parts += [touch["chip"].upper() + " touch" for touch in board["touches"]]
    parts += [{"codec": f"{sound.get('chip', '').upper()} sound", "i2s": "I2S amplifier sound"}.get(sound["kind"], "DAC sound") for sound in board["sounds"]]
    return f"{board['title']}: {', '.join(parts)}" if parts else board["title"]


def kconfig_help(text, indent="        "):
    """A help text wrapped to the width of a Kconfig."""
    words = text.split()
    lines, line = [], ""
    for word in words:
        if len(line) + len(word) + 1 > 72:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}" if line else word
    if line:
        lines.append(line)
    return "\n".join(indent + l for l in lines)


def kconfig_board(board, also=()):
    """The entry of a board in the choice; also, the symbols a board of a program selects besides."""
    L = [f"config {choice_symbol(board)}", f"    bool \"{quoted(menu_text(board))}\"", f"    depends on IDF_TARGET_{board['mcu']['target'].upper()}"]
    selects = [symbol for shown in board.get("displays") or [] if is_pixel(shown) for symbol in transport_of(shown)["select"] + display_select(shown)]
    for group in (board.get("display_groups") or {}).values():
        selects += resolve.library(board["display"]["library"])["groups"][group["how"]]["select"]
    L.extend(f"    select {symbol}" for symbol in dict.fromkeys([*selects, *also]))
    L.extend(["    help", kconfig_help(sentence(board["description"])), ""])
    return L


BY_PROGRAM = "_BY_PROGRAM"  # the bool a board of a program selects for a hidden symbol: each symbol has one definition


def possible_features():
    """Every hidden symbol a board can raise: the symbol of the adapter of each library, those its chips name, a group of
    displays."""
    found = {"BOARD_DISPLAY_GROUP"}
    for record in resolve.all_libraries(tuple(resolve.ROOTS)).values():
        adapter = record.get("adapter") or {}
        if "symbol" in adapter:
            found.add(adapter["symbol"])
        for chip in (record.get("chips") or {}).values():
            found.update((chip.get("adapter") or {}).get("symbols", ()))
    return found


def radio_symbols():
    """The hidden symbols of the libraries that start a radio beside the chip: they are raised only when the program turns
    the radio on by BOARD_RADIO, as esp_hosted starts itself before app_main once it is in the build."""
    found = set()
    for record in resolve.all_libraries(tuple(resolve.ROOTS)).values():
        for chip, entry in (record.get("chips") or {}).items():
            try:
                classes = resolve.load("devices", chip).get("class") or ()
            except resolve.Refused:
                continue
            if entry.get("adapter") and "radio" in classes:
                found.add(record["adapter"]["symbol"])
                found.update(entry["adapter"].get("symbols", ()))
    return found


def gen_local_kconfig(boards):
    """Kconfig.projbuild of the component local-boards: which board of the program, when the choice of jef-sure/boards is
    "A board of this program". Its boards raise the hidden symbols of the component by selecting their *_BY_PROGRAM,
    so no symbol is defined twice."""
    L = ["# The boards of this program, made by tools/board_select.py from boards/: do not edit by hand.",
         "# jef-sure/boards offers \"A board of this program\" in its choice; this choice says which, and its boards",
         "# raise the hidden symbols of jef-sure/boards by selecting their *_BY_PROGRAM.",
         "choice BOARD_PROGRAM_SELECT", "    prompt \"Board of this program\"", "    depends on BOARD_SELECT_PROGRAM", ""]
    for board in boards:
        L.extend(kconfig_board(board, [f"{feature}{BY_PROGRAM}" for feature in sorted(features_of(board))]))
    L.extend(["endchoice", ""])
    for board in boards:
        L.extend([f"config BOARD_{board['name'].upper()}", "    int", f"    default 1 if {choice_symbol(board)}", "    default 0", ""])
    return "\n".join(L)


def read_local(local):
    """The boards of a program. A board of the catalog cannot be one of them: they would meet in the choice."""
    boards = []
    for path in sorted(local.glob("boards/*/board.json")):
        board = read_board(path)
        if board["name"] != path.parent.name:
            raise ValueError(f'{path}: the board names itself "{board["name"]}", its directory is "{path.parent.name}"')
        if (ROOT / "catalog" / "boards" / board["name"]).exists():
            raise ValueError(f'{path}: the catalog has a board "{board["name"]}", give yours another name')
        board["local"] = True
        boards.append(board)
    return boards


def write_local(local):
    """Everything generated of the component local-boards: its boards stay in its own directory, not in the catalog."""
    boards = read_local(local)
    texts = {local / "Kconfig.projbuild": gen_local_kconfig(boards), local / "CMakeLists.txt": LOCAL_CMAKE}
    for board in boards:
        texts[local / "boards" / board["name"] / f"{board['name']}.c"] = gen_c(board)
        texts[local / "boards" / board["name"] / "board.cmake"] = gen_cmake(board)
        texts[local / "boards" / board["name"] / "display.cmake"] = gen_display_cmake(board)
    for path, text in texts.items():
        path.write_text(text)


def gen_kconfig(boards, modules):
    L = []
    out = L.append
    out("# The Kconfig of the boards, made by tools/boards_gen.py --all from catalog/: do not edit")
    out("# by hand. One choice of the board, one option a module, and beside them the hidden symbols")
    out("# the rules of idf_component.yml look at, so that the parts a board needs others than this")
    out("# component come only with the board that needs them (the model of esp-bsp's bsp_selector).")
    out("menu \"Boards\"")
    out("")
    out("choice BOARD_SELECT")
    out("    prompt \"Board the program runs on\"")
    out("    default BOARD_SELECT_NONE")
    out("    help")
    out(kconfig_help("One board of catalog/boards/, or none (the program sets its hardware up itself). "
                     "The board's own sdkconfig.defaults carries the line that chooses it here "
                     "(CONFIG_BOARD_SELECT_<BOARD>=y, tools/board_select.py puts the file into the "
                     "project); what the choice takes with it, the drivers of DGX its panel needs, comes "
                     "as selects, and the parts others than DGX (a touch driver, a codec) by the rules of "
                     "idf_component.yml on the symbols below."))
    out("")
    out("config BOARD_SELECT_NONE")
    out("    bool \"None: the program sets its hardware up itself\"")
    out("")
    for board in boards:
        L.extend(kconfig_board(board))
    out("config BOARD_SELECT_PROGRAM")
    out("    bool \"A board of this program, in components/local-boards\"")
    out("    help")
    out(kconfig_help("A board described in the program, which tools/board_select.py or the editor writes into "
                     "components/local-boards/: its own choice, Board of this program, says which."))
    out("")
    out("config BOARD_SELECT_HOST")
    out("    bool \"The computer: a window of SDL2 as large as the board it shows\"")
    out("    depends on IDF_TARGET_LINUX")
    out("    help")
    out(kconfig_help("The linux target of ESP-IDF: the program runs on the computer, src/board_host.c gives boards.h over "
                     "SDL2. The display is a window of DGX as large as the display of the board shown, its touch the mouse "
                     "as DGX-DI reads it; the sound goes to the speakers of the computer. tools/board_select.py host --as "
                     "<board> writes the size of the board shown."))
    out("")
    out("endchoice")
    out("")
    out("if BOARD_SELECT_HOST")
    out("config BOARD_HOST_SHOWS")
    out("    string \"The board the window shows\"")
    for symbol, prompt, value in (("WIDTH", "Its width in pixels, as shown", 320), ("HEIGHT", "Its height in pixels, as shown", 240),
                                  ("MM_W", "Its width in millimetres, 0 when the data has no size", 0), ("MM_H", "Its height in millimetres, 0 when the data has no size", 0),
                                  ("DIR_X", "The direction of x on its glass at start: 1, or -1 the other way", 1),
                                  ("DIR_Y", "The direction of y on its glass at start: 1, or -1 the other way", 1),
                                  ("SWAP", "1 when x and y are exchanged on its glass at start", 0),
                                  ("TURN", "Its glass turned clockwise in the window as the board is held, degrees", 0),
                                  ("BUS_HZ", "The clock of the bus of its display, 0 for the window's 40 MHz", 0),
                                  ("BUS_LINES", "The data lines of that bus: 1 for SPI, 4 for QSPI, 0 for 1", 0),
                                  ("COLOR_BITS", "Its depth of color, 16 or 18", 16),
                                  ("TOUCH", "1 when it has a touch, which the mouse over the window is; 0 for none", 1)):
        out(f"config BOARD_HOST_{symbol}")
        out(f"    int \"{prompt}\"")
        out(f"    default {value}")
    out("config BOARD_HOST_BUTTONS")
    out("    string \"The names of its buttons, by commas\"")
    out("endif")
    out("")
    if modules:
        # the kinds of bus the boards open to a module: a module on I2C is offered only with a board that has one
        kinds = sorted({kind for module in modules for kind in bus_kinds(module)})
        for kind in kinds:
            having = [choice_symbol(board) for board in boards if kind in (board.get("buses") or {})]
            out(f"config {bus_symbol(kind)}")
            out("    bool")
            if having:
                out(f"    default y if {' || '.join(having)}")
            out("")
        out("# A module is not a board of its own: it is on whichever board the choice above picked, and")
        out("# its glue comes in beside the board's (its sdkconfig.defaults turns it on, read after the board's).")
        for module in modules:
            out(f"config {module_symbol(module)}")
            out(f"    bool \"{quoted(menu_text(module))}\"")
            out("    depends on " + " && ".join(["!BOARD_SELECT_NONE", *(bus_symbol(kind) for kind in bus_kinds(module))]))
            out("    help")
            out(kconfig_help(sentence(module["description"])))
            out("")
    radios = sorted(radio_symbols())
    with_radio = [choice_symbol(board) for board in boards if board.get("radios")] + [symbol + BY_PROGRAM for symbol in radios]
    if with_radio:
        out("config BOARD_RADIO")
        out("    bool \"The radio beside the chip, for Wi-Fi and Bluetooth\"")
        out(f"    depends on {' || '.join(with_radio)}")
        out("    help")
        out(kconfig_help("On: the library of the radio (esp_hosted for the ESP32-C6 of an ESP32-P4 board) comes into the "
                         "build, board_radio_start() starts it, and the flash step keeps its firmware. Off: none of it is "
                         "built, which saves some 180 KB of flash and more once Wi-Fi is used, and board_radio_start() "
                         "returns false. esp_hosted starts itself before app_main once it is in the build, so it comes "
                         "only when asked for."))
        out("")
    out("config BOARD_SOUND_TASK_STACK")
    out("    int \"Stack of the task of the sound, bytes\"")
    out("    default 3072")
    out("    range 2048 65536")
    out("    help")
    out(kconfig_help("The task board_sound_start runs calls the source of the program on this stack: a source that logs, formats floats or keeps a buffer of its own needs more."))
    out("")
    out("# Hidden symbols the rules of idf_component.yml and CMakeLists.txt look at: the board chosen,")
    out("# as a number (a number is easier for a rule to compare).")
    for board in boards:
        out(f"config BOARD_{board['name'].upper()}")
        out("    int")
        out(f"    default 1 if {choice_symbol(board)}")
        out("    default 0")
        out("")
    # The display as the program sees it at start, after the orientation it starts with: for a tool that draws for the
    # board, as the builder of dgx-ui does, which reads them from the sdkconfig of the board. 0 for a board with none.
    shown_of = {choice_symbol(board): (primary_shown(board), primary_depth(board)) for board in boards if primary_shown(board)}
    for field, at, host in (("WIDTH", 0, "BOARD_HOST_WIDTH"), ("HEIGHT", 1, "BOARD_HOST_HEIGHT"), ("COLOR_BITS", None, "BOARD_HOST_COLOR_BITS")):
        out(f"config BOARD_DISPLAY_{field}")
        out("    int")
        for symbol, (size, depth) in shown_of.items():
            if size:
                out(f"    default {depth if at is None else size[at]} if {symbol}")
        out(f"    default {host} if BOARD_SELECT_HOST")
        out("    default 0")
        out("")
    out("# What the chosen board and the modules have, as the rules need it: a graphics display")
    out("# brings DGX, a touch brings DGX-DI and its driver, sound with an ES8311 brings esp_codec_dev,")
    out("# a character display brings hd44780. Derived from the data, so the data of a board and the")
    out("# rules cannot drift apart. The computer has a graphics display, its window a screen of DGX, and a")
    out("# touch, the mouse over it as DGX-DI reads it, when the board it shows has one.")
    all_features = {}
    for board in boards:
        for feature in features_of(board):
            all_features.setdefault(feature, []).append(choice_symbol(board))
    for module in modules:
        for feature in features_of(module):
            all_features.setdefault(feature, []).append(module_symbol(module))
    for feature, condition in HOST_FEATURES.items():
        all_features.setdefault(feature, []).append(condition)
    for symbol, _, _, _ in feature_deps():
        all_features.setdefault(symbol, [])
    all_features.setdefault("BOARD_DISPLAY_GROUP", [])  # #if in the adapter of DGX: defined, 0, on a board with no group
    for feature in possible_features():
        all_features.setdefault(feature, [])
    out("# A board of the program (components/local-boards) raises a symbol by selecting its *_BY_PROGRAM.")
    for feature in sorted(all_features):
        out(f"config {feature}")
        out("    int")
        condition = " || ".join([*all_features[feature], feature + BY_PROGRAM])
        out(f"    default 1 if ({condition}) && BOARD_RADIO" if feature in radios else f"    default 1 if {condition}")
        out("    default 0")
        out("")
        out(f"config {feature}{BY_PROGRAM}")
        out("    bool")
        out("")
    out("endmenu")
    return "\n".join(L) + "\n"


def gen_manifest_block(boards):
    L = [MANIFEST_BEGIN,
         "  # What a board needs beside this component comes only with the board that needs it: the",
         "  # rules look at the symbols the Kconfig of the boards defines beside the choice (the model of",
         "  # esp-bsp's bsp_selector). Made by tools/boards_gen.py --all from the data: do not edit here."]
    for symbol, component, lines, conditions in feature_deps():
        L.append(f"  {component}:")
        L.extend(f"    {line}" for line in lines)
        L.append("    matches:")
        L.append(f"      - if: \"$CONFIG{{{symbol}}} == 1\"")
        if conditions:
            L.append("    rules:")
            L.extend(f"      - if: \"{condition}\"" for condition in conditions)
    L.append(MANIFEST_END)
    return "\n".join(L)


def gen_workflow_boards(boards, idfs=()):
    """The lines of the matrix of the workflow between its markers: every board, and the versions of ESP-IDF of the matrix
    the chip of a board is not in, which it leaves out."""
    L = [WORKFLOW_BEGIN, f"        board: [{', '.join(board['name'] for board in boards)}]"]
    out = [(board["name"], idf) for board in boards for idf in idfs if not idf_takes(board, idf)]
    if out:
        L.append("        exclude:")
        L.extend(f"          - {{board: {name}, idf: {idf}}}" for name, idf in out)
    L.append(WORKFLOW_END)
    return "\n".join(L)


def workflow_idfs(text):
    """The versions of ESP-IDF the matrix of the workflow builds with, its idf line after the boards: release-v5.5, v6.1."""
    found = re.search(r"^ {8}idf: \[([^\]]*)\]", text[text.find(WORKFLOW_END):], re.M)
    return [idf.strip() for idf in found[1].split(",")] if found else []


def idf_takes(board, idf):
    """Whether a version of ESP-IDF, a branch or a tag as release-v5.5 or v6.1, has the chip of the board, by the first
    version the catalog gives it, preview or not. A chip with no versions in the catalog is taken."""
    platform = (board["mcu"].get("facts") or {}).get("platforms", {}).get("esp_idf") or {}
    first = platform.get("since") or platform.get("preview")
    if first is None or first == "initial":
        return True
    return tuple(map(int, first.split(".")[:2])) <= tuple(map(int, re.search(r"(\d+)\.(\d+)", idf).groups()))


def gen_workflow_window(boards):
    """The entries of the matrix of the job that builds each board with the older versions its libraries take."""
    entries = [f'          - {{board: {board["name"]}, library: {record["owner"]}/{record["name"]}, version: "{version}"}}'
               for board in boards for record in used_libraries(board).values() for version in tried_versions(record)
               if buildable(board, record, version)]
    return "\n".join([WINDOW_BEGIN, *entries, WINDOW_END])


def replace_between(text, begin, end, block, what):
    """The text with what lies between the marker lines begin and end replaced by block (which carries both markers)."""
    start = text.find(begin)
    stop = text.find(end)
    if start < 0 or stop < 0 or stop < start:
        raise ValueError(f"{what}: the markers {begin!r} and {end!r} are not there, in that order")
    stop += len(end)
    return text[:start] + block + text[stop:]


PARTS = {"en": ("display", "touch", "sound", "button"), "ru": ("дисплей", "тач", "звук", "кнопка")}
BUS_NAMES = {"dsi": "MIPI-DSI", "rgb": "RGB", "qspi": "QSPI", "spi": "SPI", "p8": "i80", "i2c": "I2C"}


def tried(board, lang):
    """The parts of the table a unit of this board showed: named in covers of an entry of level hardware it earned
    itself. A pending entry says the part started and was not judged."""
    names = ([d["name"] for d in board.get("displays") or []], [t["name"] for t in board["touches"]],
             [s["name"] for s in board["sounds"]], [b["name"] for b in board["buttons"]])
    entries = [e for e in (board.get("checked") or {}).values() if e["level"] == "hardware" and "on_board" not in e]
    seen, started = [], []
    for word, parts in zip(PARTS[lang], names):
        results = {e.get("result", "confirmed") for e in entries for part in parts if f"devices.{part}" in e.get("covers", ())}
        if "confirmed" in results:
            seen.append(word)
        elif "pending" in results:
            started.append(word)
    cell = ", ".join(seen)
    if started:
        cell += ("; " if cell else "") + {"en": "only started: ", "ru": "только запуск: "}[lang] + ", ".join(started)
    return cell or "—"


NOT_STARTED = {"en": "not started yet", "ru": "пока не запускается"}


def kept_display(board, lang):
    """A graphics display of the board the glue does not start, as the table names one: what it is, and that it waits."""
    for name in board["kept"]:
        device = board["devices"][name]
        panel = (device.get("config") or {}).get("panel")
        if "display" in device["classes"] and panel and device.get("chip"):
            bus = bus_parts(next(iter(device.get("on") or {}), "none"))[0]
            size = f", {panel['mm_w']}x{panel['mm_h']} mm" if panel.get("mm_w") else ""
            return f"{panel['width']}x{panel['height']} {device['chip'].upper()}, {BUS_NAMES.get(bus, bus)}{size} ({NOT_STARTED[lang]})"
    return None


def gen_table(boards, lang="en"):
    """The table of the boards for the README, between its markers."""
    head = {"en": ("board", "chip", *PARTS["en"], "tried on the board"), "ru": ("плата", "чип", *PARTS["ru"], "проверено на плате")}[lang]
    none = {"en": "none", "ru": "нет"}[lang]
    L = [TABLE_BEGIN, "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for board in boards:
        display = board.get("display")
        if is_pixel(display):
            w, h, mm_w, mm_h = shown(display)
            bus = bus_parts(display["bus"]["bus"])[0]
            bus_name = BUS_NAMES[bus]
            disp = f"{w}x{h} {display['driver'].upper()}, {bus_name}" + (f", {mm_w}x{mm_h} mm" if mm_w else "")
        elif is_character(display):
            disp = f"{display['geometry']} {display['driver'].upper()}"
        else:
            disp = kept_display(board, lang) or none
        cells = []
        for touch in board["touches"]:
            t = touch["chip"].upper()
            if touch.get("resistive"):
                t += {"en": " (resistive)", "ru": " (резистивный)"}[lang]
            if touch["firmware"].get("set") == "program":
                t += {"en": " (firmware embedded by the program)", "ru": " (прошивку встраивает программа)"}[lang]
            if not touch["calibration"].get("measured", True):
                t += {"en": "; calibration a placeholder", "ru": "; калибровка-заглушка"}[lang]
            cells.append(t)
        cells += [f"{board['devices'][name]['chip'].upper()} ({NOT_STARTED[lang]})" for name in board["kept"] if "touch" in board["devices"][name]["classes"]
                  and board["devices"][name].get("chip")]
        t = ", ".join(cells) or none
        s = ", ".join({"codec": sound.get("chip", "").upper(), "i2s": {"en": "I2S amplifier", "ru": "усилитель I2S"}[lang]}.get(sound["kind"], f"DAC, GPIO{sound.get('out')}") for sound in board["sounds"]) or none
        b = {"en": "yes", "ru": "да"}[lang] if board["buttons"] else none
        L.append(f"| {board['title']} | {board['mcu']['target'].upper().replace('ESP32', 'ESP32-').rstrip('-')} | {disp} | {t} | {s} | {b} | {tried(board, lang)} |")
    L.append(TABLE_END)
    return "\n".join(L)


ALONE_REFUSED = {"touch", "audio", "button"}  # read_board refuses these in a module set up on its own


MODULE_KINDS = {"character"}  # the kinds of adapter the glue of a module starts; a sensor of a module goes on a board of a program


def has_glue(module_file):
    """A module the component sets up with --module: a chip of it has an adapter of a kind the glue of a module starts. A panel
    takes its wires from a project, and so does a module with a part the glue of a module does not start, or a part with no
    bus: a project wires it."""
    data = json.loads(module_file.read_text())
    if any(ALONE_REFUSED & set(device["classes"]) or not device.get("on") for device in resolve.resolve(data)["devices"].values()):
        return False
    devices = data["devices"].values()
    return any(entry.get("adapter", {}).get("kind") in MODULE_KINDS for device in devices for entry in resolve.libraries_of(device.get("chip")).values())


def data_path(board):
    """Where the data of a board or a module lies, for the comments of what is generated."""
    if board.get("local"):
        return f"{resolve.LOCAL_BOARDS}/boards/{board['name']}/board.json"
    return f"catalog/modules/{board['name']}/module.json" if board.get("module") else f"catalog/boards/{board['name']}/board.json"


def read_all(data_dir):
    """Every board and module of the data, boards first, in the order of their directories."""
    boards, modules = [], []
    for board_file in sorted(data_dir.glob("boards/*/board.json")) + sorted(data_dir.glob("modules/*/module.json")):
        if board_file.name == "module.json" and not has_glue(board_file):
            continue  # a module of the catalog only: nothing in it the component sets up yet
        board = read_board(board_file)
        if board["name"] != board_file.parent.name:
            raise ValueError(f'{board_file}: the board names itself "{board["name"]}", its directory is "{board_file.parent.name}"')
        (modules if board.get("module") else boards).append(board)
    return boards, modules


def gen_catalog_index(root):
    """The files of the catalog, for the page of the editor to fetch: a server gives no listing to rely on."""
    catalog = root / "catalog"
    return resolve.dump(sorted(path.relative_to(catalog).as_posix() for path in catalog.rglob("*.json") if path.name != CATALOG_INDEX)) + "\n"


def gen_roles_header():
    """include/boards_roles.h: a constant for each role of a sensor, so that a role misspelt in a program fails its build."""
    roles = {}
    for role in sensor_roles():
        constant = f"BOARD_ROLE_{role.upper().replace('.', '_')}"
        if constant in roles:
            raise ValueError(f"catalog/roles.json: {roles[constant]} and {role} make the same constant {constant}")
        roles[constant] = role
    width = max(map(len, roles))
    return "\n".join(["#pragma once", "",
                      "/* The roles of the sensors, as catalog/roles.json names them, for board_sensor_find and board_sensor_start of boards.h.",
                      "   Made by tools/boards_gen.py --all from that file: do not edit here. */",
                      *(f'#define {constant:<{width}} "{role}"' for constant, role in roles.items())]) + "\n"


def generated_texts(root, boards, modules):
    """Every file --all writes, path -> text, the files with markers made from their current text."""
    texts = {}
    for board in boards + modules:
        texts[root / "boards" / board["name"] / f"{board['name']}.c"] = gen_c(board)
        texts[root / "boards" / board["name"] / "board.cmake"] = gen_cmake(board)
    for board in boards:
        texts[root / "boards" / board["name"] / "display.cmake"] = gen_display_cmake(board)
    texts[root / "boards" / "boards.cmake"] = gen_boards_cmake(boards, modules)
    texts[root / "catalog" / CATALOG_INDEX] = gen_catalog_index(root)
    texts[root / ROLES_HEADER] = gen_roles_header()
    texts[root / "Kconfig"] = gen_kconfig(boards, modules)
    manifest = root / "idf_component.yml"
    texts[manifest] = replace_between(manifest.read_text(), MANIFEST_BEGIN, MANIFEST_END, gen_manifest_block(boards), str(manifest))
    workflow = root / WORKFLOW
    if workflow.exists():
        text = workflow.read_text()
        text = replace_between(text, WORKFLOW_BEGIN, WORKFLOW_END, gen_workflow_boards(boards, workflow_idfs(text)), str(WORKFLOW))
        texts[workflow] = replace_between(text, WINDOW_BEGIN, WINDOW_END, gen_workflow_window(boards), str(WORKFLOW))
    for readme, lang in (("README.md", "en"), ("README.ru.md", "ru")):
        path = root / readme
        if path.exists() and TABLE_BEGIN in path.read_text():
            texts[path] = replace_between(path.read_text(), TABLE_BEGIN, TABLE_END, gen_table(boards, lang), readme)
    return texts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=pathlib.Path, help="directory of a single board's data (default: this repository's catalog/boards)")
    parser.add_argument("--out", type=pathlib.Path, help="output directory of a single board's glue (default: this repository's boards/)")
    parser.add_argument("--all", action="store_true", help="every board and module, and Kconfig, boards.cmake, the manifest's dependencies, the README tables")
    parser.add_argument("board", nargs="?", help="the board's directory name in catalog/boards/")
    args = parser.parse_args()
    if not args.all and not args.board:
        parser.error("a board, or --all")
    if args.all and (args.data or args.out):
        parser.error("--all regenerates this repository's own files: no --data or --out with it")
    args.data = args.data or ROOT / "catalog" / "boards"
    args.out = args.out or ROOT / "boards"
    if args.all:
        boards, modules = read_all(ROOT / "catalog")
        for path, text in generated_texts(ROOT, boards, modules).items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_text() != text:
                path.write_text(text)
                print(f"{path.relative_to(ROOT)}: written")
        for board in boards:
            for note in board.get("kept_notes") or ():
                print(f"{board['name']}: {note}")
        print(f"{len(boards)} boards, {len(modules)} modules")
        return 0
    board_path = args.data / args.board / "board.json"
    if not board_path.exists():
        print(f"{board_path}: no such board", file=sys.stderr)
        return 1
    board = read_board(board_path)
    glue_dir = args.out / board["name"]
    glue_dir.mkdir(parents=True, exist_ok=True)
    (glue_dir / f"{board['name']}.c").write_text(gen_c(board))
    (glue_dir / "board.cmake").write_text(gen_cmake(board))
    (glue_dir / "display.cmake").write_text(gen_display_cmake(board))
    print(f"{glue_dir}: the glue of {board['name']} generated (Kconfig and the lists: --all)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
