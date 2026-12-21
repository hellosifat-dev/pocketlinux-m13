#!/usr/bin/python3
"""The pages of the phone's screen: pages.py Home, Apps, Monitor, Network, Logs or Help."""
import collections
import glob
import json
import math
import os
import platform
import pwd
import re
import shutil
import subprocess
import sys
import time

RED, GREEN, ORANGE, BLUE, CYAN, TEXT, DIM, YELLOW, WHITE = 31, 32, 33, 34, 36, 37, 90, 93, 97
PAGE = sys.argv[1]
PANE = os.environ.get("TMUX_PANE", "")
LIGHT = "/sys/class/backlight/panel/brightness"
STEP = 3
NEWS = ("sshd", "sudo", "dockerd", "charge-limit", "wifi-watch", "wpa_supplicant", "unattended-upgrade")     # for Home
SERVICES = {"SSH": "ssh", "Docker": "docker", "Firewall": "pocket-firewall", "Wi-Fi": "wpa_supplicant@wlan0", "Updates": "unattended-upgrades"}
WIDTH = 63
SDCARD = "/media/sdcard"
SETUP = "/run/pocket-setup/info"     # written by pocket-wifi while its setup hotspot is on
blocks = " ▁▂▃▄▅▆▇█"


def read(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def run(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def paint(text, color):
    return f"\033[{color}m{text}\033[0m"


def plain(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


def pad(text, width):
    return text + " " * max(0, width - len(plain(text)))


def bar(part, width, color):
    full = round(max(0, min(1, part)) * width)
    return paint("━" * full, color) + paint("━" * (width - full), DIM)


def level(part):
    return GREEN if part < 0.6 else YELLOW if part < 0.85 else RED


def graph(values, width, color, top=None):
    values = list(values)[-width:]
    top = top or max(values, default=0) or 1
    text = "".join(blocks[max(1, min(8, round(v / top * 8)))] for v in values)
    return paint("▁" * (width - len(text)), DIM) + paint(text, color)


def speed(value):
    for unit in ("B", "kB", "MB"):
        if value < 1000 or unit == "MB":
            return f"{value:.0f} {unit}/s" if unit == "B" or value >= 10 else f"{value:.1f} {unit}/s"
        value /= 1000


def duration(seconds):
    days, rest = divmod(int(seconds), 86400)
    hours, minutes = rest // 3600, rest % 3600 // 60
    return f"{days}d {hours}h {minutes}m" if days else f"{hours}h {minutes}m"


SECTION = [0]


def heading(title, width):
    SECTION[0] += 1
    head = f"{SECTION[0]:02d} / {title.upper()}"
    return (paint("──", ORANGE) + " " + paint(head[:5], DIM) + paint(head[5:], WHITE) + " "
            + paint("─" * max(0, width - len(head) - 4), DIM))


def box(title, lines, last=False):
    """A section as in the start animation: a rust dash, a number and the title, a thin rule, the lines."""
    return [heading(title, WIDTH), *lines] + ([] if last else [""])


def pair(left, right, width=30, gap=3):
    """Two sections side by side: each is (title, lines)."""
    heads = pad(heading(left[0], width), width) + " " * gap + heading(right[0], width)
    rows = max(len(left[1]), len(right[1]))
    lines = [pad(a, width) + " " * gap + b for a, b in zip(left[1] + [""] * rows, right[1] + [""] * rows)][:rows]
    return [heads, *lines, ""]


class Load:
    """Load and traffic since the last call, with their past."""

    def __init__(self):
        self.cpu, self.down, self.up = (collections.deque(maxlen=60) for _ in range(3))
        self.cores, self.rates = [0] * 9, (0, 0)
        self.old = self.sample()

    @staticmethod
    def sample():
        cpu = []
        for line in read("/proc/stat").splitlines():
            if line.startswith("cpu"):
                v = [int(x) for x in line.split()[1:9]]
                cpu.append((sum(v), v[3] + v[4]))
        net = (0, 0)
        for line in read("/proc/net/dev").splitlines():
            name, _, rest = line.partition(":")
            if name.strip() == "wlan0":
                v = rest.split()
                net = int(v[0]), int(v[8])
        return cpu, net, time.monotonic()

    def update(self):
        new = self.sample()
        self.cores = [1 - (b[1] - a[1]) / max(1, b[0] - a[0]) for a, b in zip(self.old[0], new[0])]
        self.rates = [max(0, b - a) / max(0.1, new[2] - self.old[2]) for a, b in zip(self.old[1], new[1])]
        self.old = new
        for past, value in zip((self.cpu, self.down, self.up), (self.cores[0], *self.rates)):
            past.append(value)


class Facts:
    """Values that change rarely or cost more to read."""

    def __init__(self):
        self.next = self.news_next = 0
        self.system, self.base = (re.search(r'PRETTY_NAME="(.*)"', read(f"{x}/os-release"))[1] for x in ("/etc", "/usr/lib"))
        self.power = "/sys/class/power_supply/battery"

    def update(self):
        if time.monotonic() < self.next:
            return
        self.next = time.monotonic() + 10
        found = re.search(r"inet (\S+?)/", run("ip", "-4", "addr", "show", "wlan0"))
        self.address = found[1] if found else "none"
        found = re.search(r"signal: (-?\d+)", run("iw", "dev", "wlan0", "link"))
        self.signal = int(found[1]) if found else None
        self.containers = [c.split("\t") for c in run("docker", "ps", "-a", "--format",
                           "{{.Names}}\t{{.State}}\t{{.Status}}\t{{.Image}}\t{{.Ports}}").splitlines()]
        self.failed = len(run("systemctl", "--failed", "--no-legend", "--plain").splitlines())
        self.services = list(zip(SERVICES, run("systemctl", "is-active", *SERVICES.values()).splitlines()))
        self.sessions = [x.split()[-1].rsplit(":", 1)[0].strip("[]").removeprefix("::ffff:") for x in
                         run("ss", "-Htn", "state", "established", "sport", "=", ":22").splitlines()]
        try:
            self.setup = json.loads(read(SETUP)) if os.path.exists(SETUP) else None
        except ValueError:
            self.setup = None

    @property
    def percent(self):
        return int(read(f"{self.power}/capacity", "0"))

    @property
    def charging(self):
        return read(f"{self.power}/status") == "Charging"


def meter(name, part, text, color=None):
    return f"{name:<8}" + bar(part, 30, color or level(part)) + "  " + text


def memory():
    m = {k: int(v.split()[0]) for k, v in (x.split(":") for x in read("/proc/meminfo").splitlines())}
    used, swap = m["MemTotal"] - m["MemAvailable"], m["SwapTotal"] - m["SwapFree"]
    return (meter("Memory", used / m["MemTotal"], f"{used / 1048576:.1f} of {m['MemTotal'] / 1048576:.1f} GB"),
            meter("Swap", swap / max(1, m["SwapTotal"]), f"{swap / 1048576:.1f} of {m['SwapTotal'] / 1048576:.1f} GB"))


def disk():
    d = shutil.disk_usage("/")
    return meter("Disk", d.used / d.total, f"{d.free / 1e9:.0f} GB free")


def sdcard():
    """The memory card, when one is in."""
    if not os.path.ismount(SDCARD):
        return []
    d = shutil.disk_usage(SDCARD)
    return [meter("SD card", d.used / d.total, f"{d.free / 1e9:.0f} of {d.total / 1e9:.0f} GB free")]


def battery(facts):
    level_now = facts.percent
    return meter("Battery", level_now / 100, f"{level_now}% {'charging' if facts.charging else 'on hold'}",
                 GREEN if level_now > 20 else RED)


def heat():
    return int(read("/sys/class/thermal/thermal_zone0/temp", "0")) // 1000


def running():
    return duration(float(read("/proc/uptime", "0").split()[0]))


def traffic(load):
    return [f"↓ {speed(load.rates[0]):<11}" + graph(load.down, 45, CYAN),
            f"↑ {speed(load.rates[1]):<11}" + graph(load.up, 45, ORANGE)]


def dot(state):
    return paint("●", GREEN if state == "running" else RED)


def top_bar(facts):
    """Time, Wi-Fi and battery at the top of every tab."""
    if facts.setup:
        wifi = "#[fg=brightyellow]Wi-Fi setup"
    elif facts.signal is None:
        wifi = "#[fg=brightred]no Wi-Fi"
    else:
        good = 1 + sum(facts.signal > x for x in (-75, -65, -55))
        wifi = "#[fg=brightwhite]" + "▂▄▆█"[:good] + "#[fg=brightblack]" + "▂▄▆█"[good:]
    run("tmux", "-L", "phone", "set", "-g", "@left", time.strftime("#[fg=brightwhite,bold]%H:%M#[default]  %a %d %b"),
        ";", "set", "-g", "@right", f"{wifi}  #[fg=brightwhite]{facts.percent}%{' +' if facts.charging else ''}")


def setup_box(facts):
    """How to give the server a new Wi-Fi network: join its own hotspot, by hand or with the code."""
    s = facts.setup
    theme = read(os.path.expanduser("~/.config/phone-screen-theme"), "cognova")
    code = run("qrencode", "-t", "UTF8i" if theme == "sampan" else "UTF8", "-m", "1", s["qr"]).splitlines()
    first = "No saved Wi-Fi in reach. Join" if facts.signal is None else "To choose another network, join"
    rows = [paint(f"{first} this server's own Wi-Fi", WHITE), paint("with a phone, then choose a network:", WHITE), "",
            paint(f"{'Name':<10}", ORANGE) + paint(s["name"], CYAN),
            paint(f"{'Password':<10}", ORANGE) + paint(s["password"], CYAN),
            paint(f"{'Page':<10}", ORANGE) + paint(f"http://{s['address']}", CYAN) + paint("  (most phones open it)", DIM), ""]
    rows += [paint("Or scan this with the phone's camera:", DIM), ""] + [" " * 12 + line for line in code]
    return box("Wi-Fi setup", rows)


def home(load, facts, art):
    def fact(name, value, colour=WHITE):
        return paint(f"{name:<8}", ORANGE) + (value if "\033" in value else paint(value, colour))

    health = paint("● all services run", GREEN) if not facts.failed else paint(f"● {facts.failed} failed", RED)
    side = [paint(a, WHITE) + paint(b, ORANGE) for a, b in zip(*art["name"])]
    side += [paint(a, DIM) + paint(b, ORANGE) for a, b in zip(*art.get("tag", [[""], [""]]))]
    side += ["", fact("System", facts.system), fact("Host", platform.node() + paint(" · ", DIM) + paint(facts.address, CYAN)),
             fact("Up", running() + paint(" · ", DIM) + paint(f"{len(facts.sessions)} on SSH", YELLOW)), fact("Health", health)]
    picture = ["".join(paint(c, ORANGE if sail else WHITE) for c, sail in zip(*row)) for row in zip(art["logo"], art["sail"])]
    picture = [" " * 16] + picture + [" " * 16] * (len(side) - len(picture) - 1)
    out = [""] + [a + "   " + b for a, b in zip(picture, side)] + [""]
    if facts.setup:
        out += [paint("● Wi-Fi setup on: ", YELLOW) + paint(f"join {facts.setup['name']}", WHITE) + paint(" (tab Network)", DIM), ""]

    def small(name, part, text, color, warn=True):
        return paint(f"{name:<8}", DIM) + bar(part, 9, RED if warn and part > 0.85 else color) + " " + paint(text, WHITE)

    m = {k: int(v.split()[0]) for k, v in (x.split(":") for x in read("/proc/meminfo").splitlines())}
    used, d, percent = m["MemTotal"] - m["MemAvailable"], shutil.disk_usage("/"), facts.percent
    system = [small("CPU", load.cores[0], f"{load.cores[0] * 100:.0f}% {heat()}°C", CYAN),
              small("Memory", used / m["MemTotal"], f"{used / 1048576:.1f}/{m['MemTotal'] / 1048576:.1f} GB", BLUE),
              small("Disk", d.used / d.total, f"{d.free / 1e9:.0f} GB free", YELLOW),
              small("Battery", percent / 100, f"{percent}%", GREEN if percent > 20 else RED, warn=False)]
    if os.path.ismount(SDCARD):
        card = shutil.disk_usage(SDCARD)
        system.insert(3, small("SD card", card.used / card.total, f"{card.free / 1e9:.0f} GB free", YELLOW))
    signal = f"{facts.signal} dBm" if facts.signal is not None else "none"
    network = [f"↓ {speed(load.rates[0]):<9}" + graph(load.down, 17, CYAN),
               f"↑ {speed(load.rates[1]):<9}" + graph(load.up, 17, ORANGE),
               paint(f"{'Wi-Fi':<8}", DIM) + paint(signal, GREEN if (facts.signal or -99) > -65 else YELLOW),
               paint(f"{'Charge':<8}", DIM) + paint("charging" if facts.charging else "on hold", WHITE)]
    out += pair(("System", system), ("Network", network))
    out += box("Services", ["  ".join(f"{dot('running' if state == 'active' else state)} {name}" for name, state in facts.services)])
    rows = [f"{dot(state)} {name[:24]:<26}{status[:30]}" for name, state, status, *_ in facts.containers[:3]]
    if len(facts.containers) > 3:
        rows[2] = paint(f"and {len(facts.containers) - 2} more in the tab Apps", DIM)
    out += box("Apps", rows or [paint("No apps yet. They go into /srv/apps", DIM)])
    if time.monotonic() >= facts.news_next:
        facts.news_next, facts.news = time.monotonic() + 15, messages(3, short=True) or [paint("Nothing new", DIM)]
    return out + box("Latest", (facts.news + [""] * 3)[:3], last=True)


def apps(load, facts, art):
    out = [""]
    if not facts.containers:
        out += box("Apps", ["No Docker apps yet.", "", "Put each app into a folder in " + paint("/srv/apps", BLUE) + " and run",
                            paint("docker compose up -d", GREEN) + " there."])
    use = dict(x.split("\t", 1) for x in run("docker", "stats", "--no-stream", "--format",
               "{{.Name}}\t{{.CPUPerc}} CPU, {{.MemUsage}}").splitlines()) if facts.containers else {}
    for name, state, status, image, ports in facts.containers[:12]:
        ports = " ".join(sorted(set(re.findall(r":(\d+)->", ports)), key=int))
        out += box(name[:40], [f"{dot(state)} {status}", paint("Image   ", DIM) + image[:48],
                               paint("Ports   ", DIM) + (ports or "only inside"),
                               paint("Uses    ", DIM) + use.get(name, "nothing").split(" / ")[0]])
    return out


def programs(old={}):
    """The busiest programs since the last call."""
    now, new, result = time.monotonic(), {}, []
    for path in glob.glob("/proc/[0-9]*/stat"):
        text = read(path)
        if not text:
            continue
        name, rest = text[text.index("(") + 1:text.rindex(")")], text[text.rindex(")") + 2:].split()
        pid, ticks = path.split("/")[2], int(rest[11]) + int(rest[12])
        new[pid] = ticks
        if pid in old:
            result.append(((ticks - old[pid]) / (now - old["time"]), int(rest[21]) / 256, name))
    old.clear()
    old.update(new, time=now)
    return sorted(result, reverse=True)


def sensors():
    """The motion sensor, when it is on (pocket-hw sensors on, or the menu of the buttons)."""
    if not int(read("/sys/class/sensors/ssp_sensor/enable", "0") or 0) & 2:
        return []
    try:
        x, y, z = (int(v) / 4096 for v in read("/sys/class/sensors/accelerometer_sensor/raw_data", "0,0,0").split(",")[:3])
    except ValueError:
        return []
    tilt = math.degrees(math.atan2(math.hypot(x, z), y))
    side = "upright" if tilt < 20 else "lying flat" if tilt > 70 else "leaning"
    return box("Motion sensor", [f"{'Position':<10}{side}, {tilt:.0f}° from upright",
                                 f"{'Gravity':<10}x {x:+.2f}  y {y:+.2f}  z {z:+.2f} g"])


def monitor(load, facts, art):
    out = [""] + box("Processor", [meter("CPU", load.cores[0], f"{load.cores[0] * 100:3.0f}%  {heat()} °C"),
                                   f"{'History':<8}" + graph(load.cpu, 51, BLUE, 1), ""]
                     + [meter(f"Core {i}", x, f"{x * 100:3.0f}%") for i, x in enumerate(load.cores[1:])])
    out += box("Storage", [*memory(), disk(), *sdcard(), battery(facts)])
    out += sensors()
    rows = [f"{name[:34]:<36}{cpu:5.1f}%  {size:6.0f} MB" for cpu, size, name in programs()[:22]]
    return out + box("Busiest programs", [paint(f"{'Name':<36}{'CPU':>6}  {'Memory':>9}", ORANGE)] + rows)


def network(load, facts, art):
    signal = facts.signal
    words = "no connection" if signal is None else f"{signal} dBm, " + ("very good" if signal > -55 else "good" if signal > -67 else "weak")
    router = re.search(r"via (\S+)", run("ip", "route", "show", "default"))
    out = [""] + (setup_box(facts) if facts.setup else [])
    out += box("Wi-Fi", [f"{'Signal':<10}{words}", f"{'Address':<10}{facts.address}", f"{'Router':<10}{router[1] if router else 'none'}",
                         f"{'Name':<10}{platform.node()}.local"])
    total = [f"{x / 1e9:.1f} GB" for x in load.old[1]]
    out += box("Traffic", traffic(load) + ["", paint(f"Since the start: {total[0]} received, {total[1]} sent", DIM)])
    known = {"22": "SSH", "80": "web", "443": "web", "53": "names", "5355": "names"}
    ports = {}
    for line in run("ss", "-Hltn").splitlines():
        host, _, port = line.split()[3].rpartition(":")
        if not host.startswith(("127.", "[::1]")):
            ports[port] = known.get(port, "")
    out += box("Programs that listen", [f"{dot('running')} {p:<7}{n}" for p, n in sorted(ports.items(), key=lambda x: int(x[0]))[:12]]
               + [paint("The firewall decides which of them are reachable.", DIM)])
    return out + box("Logged in over SSH", [f"{dot('running')} {x}" for x in facts.sessions[:8]] or [paint("Nobody", DIM)])


def messages(room, short=False):
    """The newest messages, one or two lines each, without the routine of every login."""
    out = []
    routine = re.compile(r"pam_unix|Received disconnect|Disconnected from|TTY=|PWD=|Deactivated successfully"
                         r"|Check the Wi-Fi connection|Activating via systemd|Successfully activated"
                         r"|chan info: invalid frequency"
                         # routine of the Samsung drivers, logged as warnings or worse
                         r"|APM IPC|sec_bat_thermal_check|Invalid Temp Check Type|failed to report .online|sense_on|scsc_wlbtd|mfc_|MFC\]|callbacks suppressed|brt_tbl|already ON state")
    # only this start (-b): searching the files of all starts takes seconds
    source = [x for name in NEWS for x in ("-t", name)] if short else []
    for line in reversed(run("journalctl", "-b", "-n", "60" if short else "600", *source, "-o", "json", "--output-fields=MESSAGE,SYSLOG_IDENTIFIER,PRIORITY").splitlines()):
        entry = json.loads(line)
        message, level_now = entry.get("MESSAGE") or "", int(entry.get("PRIORITY", 6))
        if not isinstance(message, str) or routine.search(message):
            continue
        # the Samsung drivers report their routine at length; keep only their warnings and errors
        if entry.get("SYSLOG_IDENTIFIER") == "kernel" and level_now > 4:
            continue
        message = re.sub(r'^time="\S+" level=\w+ msg="((?:[^"\\]|\\.)*)".*', r"\1", message)
        message = re.sub(r"^Accepted publickey for (\S+) from (\S+) port.*", r"\1 logged in from \2", message)
        message = re.sub(r" ssh2: .*", "", re.sub(r"\033\[[0-9;]*m|[^\S ]|[\x00-\x1f]", " ", message))
        when = time.strftime("%H:%M:%S", time.localtime(int(entry["__REALTIME_TIMESTAMP"]) / 1e6))
        color = RED if level_now <= 3 else YELLOW if level_now == 4 else TEXT
        rows = [paint(when, DIM) + " " + paint(f"{entry.get('SYSLOG_IDENTIFIER', '')[:12]:<13}", BLUE) + paint(message[:37], color)]
        if message[37:] and not short:
            rows.append(" " * 22 + paint(message[37:73] + ("…" if message[73:] else ""), color))
        if len(out) + len(rows) > room:
            break
        out = rows + out
    return out


def logs(load, facts, art):
    return [""] + box("Logs", messages(os.get_terminal_size().lines - 4))


def help_page(load, facts, art):
    def rows(items):
        for key, text in items:
            yield paint(f"{key:<26}", GREEN) + text

    about = [f"{facts.system}, based on {facts.base}", paint("Free software, GPL-2.0", DIM)]
    return [""] + box("About", about) + box("Buttons of the phone", rows((("Volume", "next or previous tab"), ("Power", "light on or off"),
                                                                              ("Power, held", "menu: Wi-Fi, flashlight, sensor ...")))) \
        + box("From a computer, over SSH", rows((("phone-screen", "type here, on this screen"), ("phone-screen run CMD", "run a command here"),
                                                 ("phone-screen tab Logs", "show a tab"), ("phone-screen light 40", "brightness in percent"),
                                                 ("phone-screen theme NAME", "cognova, sampan (light) or ubuntu")))) \
        + box("Wi-Fi", rows((("pocket-wifi", "saved networks"), ("pocket-wifi add NAME PASS", "save a network"),
                             ("pocket-wifi setup", "own hotspot, also by itself"), ("pocket-hw", "flashlight, vibration, sensor")))) \
        + box("Where things are", rows((("pocket", "logo and state of the server"), ("/srv/apps", "a folder for each app"), ("docker compose up -d", "start an app"),
                                        ("docker compose logs -f", "what an app says"), ("journalctl -f", "what the system says"))))


def main():
    try:
        art = json.loads(read("/run/phone-screen/art.json"))
    except ValueError:
        art = {"logo": [" " * 16] * 8, "sail": [[0] * 16] * 8, "name": [["", "CogNova"], ["", "."]], "tag": [["A pocket home for everything you "], ["build."]]}
    page = {"Home": home, "Apps": apps, "Monitor": monitor, "Network": network, "Logs": logs, "Help": help_page}[PAGE]
    load, facts, height = Load(), Facts(), 0
    sys.stdout.write("\033[?25l\033[2J")
    while True:
        time.sleep(STEP if load.cpu else 0.5)
        if read(LIGHT, "1") == "0":     # nobody can see it
            continue
        shown = run("tmux", "-L", "phone", "display", "-p", "-t", PANE, "#{window_active}") != "0"
        if shown or PAGE == "Home":
            facts.update()
            load.update()
        if PAGE == "Home":
            top_bar(facts)
        if not shown:
            continue
        SECTION[0] = 0
        out = page(load, facts, art)
        if PAGE == "Home" and len(out) != height:     # the shell gets the rest
            height = len(out)
            run("tmux", "-L", "phone", "resize-pane", "-t", PANE, "-y", str(height))
        sys.stdout.write("\033[H" + "\r\n".join(f"\033[K  {line}" for line in out[:os.get_terminal_size().lines]) + "\033[J")
        sys.stdout.flush()


main()
