"""Makes the terminal pages for help pictures of plain commands and what they print, written out here from made-up
examples, so no test machine is needed. Each page goes in tools/screenshots/terminal/ and looks like the ones
terminal_page.py makes from a real terminal check, so help_shots.d names it as "terminal/<name>.html" in the same way.
26 December 2026 (DASH-833).

  python3 tools/screenshots/terminal_scenes.py

Only made-up names and the documentation addresses are used: the user sam, the computers starboard-pi and
home-server, 192.168.1.20 and 192.168.1.21, and example set-up codes.

A line is plain text with these marks:
  "$ cmd"            a command at the prompt (the folder is ~ unless the line starts "$[~/starboard] cmd")
  "{#id" and "}#"    start and end a group, outlined with a "$#id" mark
  "{dim|text}"       a colour for part of a line: dim, acc, accb (bold), ok, warn, err, white (bold)
"""

import html
import os
import re

from terminal_page import PAGE

HERE = os.path.dirname(os.path.abspath(__file__))
STYLE = {"dim": "color:#7d86a8", "acc": "color:#5fd7ff", "accb": "color:#5fd7ff;font-weight:700", "ok": "color:#7ee2a8",
         "warn": "color:#ffd866", "err": "color:#ff7b7b", "white": "color:#fff;font-weight:700",
         "user": "color:#8ae234;font-weight:700", "path": "color:#729fcf;font-weight:700"}
CODE = "k7Qm-3fXa-W9pd"  # a made-up set-up code
WIDTH = 80


def segs(text):
    out = []
    for m in re.finditer(r"\{(\w+)\|(.*?)\}|([^{]+|\{)", text):
        if m.group(1):
            out.append((STYLE[m.group(1)], m.group(2)))
        else:
            out.append(("", m.group(3)))
    return out


def line_html(text, who):
    if text.startswith("$"):
        m = re.match(r"\$(?:\[([^\]]+)\])? ?(.*)", text)
        folder, cmd = m.group(1) or "~", m.group(2)
        if who.startswith("PS "):
            parts = [("", who + " "), ("color:#fff", cmd)]
        elif who.endswith("%"):
            parts = [("", who + " "), ("color:#fff", cmd)]
        else:
            parts = [(STYLE["user"], who), ("", ":"), (STYLE["path"], folder), ("", "$ "), ("color:#fff", cmd)]
    else:
        parts = segs(text)
    plain = "".join(t for _, t in parts)
    if not plain.strip():
        return '<div class="l"></div>'
    lead = len(plain) - len(plain.lstrip(" "))
    body, left = "", lead
    for style, t in parts:
        take = min(left, len(t))
        left -= take
        t = t[take:]
        if t:
            body += f'<span style="{style}">{html.escape(t)}</span>'
    return f'<div class="l">{" " * lead}<span class="t">{body}</span></div>'


def write(name, lines, who="sam@home-server"):
    out = []
    for text in lines:
        if text.startswith("{#"):
            out.append(f'<div id="{text[2:]}" style="display:inline-block;margin:8px 0;padding:2px 0">')
        elif text == "}#":
            out.append("</div>")
        else:
            out.append(line_html(text, who))
    path = os.path.join(HERE, "terminal", name + ".html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(PAGE.format(title=html.escape(name), lines="".join(out)))


def tui(title, step, pct, body, right="Enter: recommended"):
    """A screen of the installer, in the same frame as the Run first screens."""
    head = f"  {{white|Starboard}}{{dim| | }}{{accb|{title}}}"
    plain = len(f"  Starboard | {title}") + len(step) + 2
    bar = int(72 * pct / 100)
    foot = "  {accb|b} Back   {accb|?} Help   {accb|f} Feedback   {accb|q} Stop"
    gap = WIDTH - len("  b Back   ? Help   f Feedback   q Stop") - len(right) - 2
    return ([f"{{dim|┌{'─' * (WIDTH - 2)}┐}}",
             f"{{dim|│}}{head}{' ' * (WIDTH - 2 - plain)}{{dim|{step}}}  {{dim|│}}",
             f"{{dim|└{'─' * (WIDTH - 2)}┘}}",
             f"  {{acc|{'█' * bar}}}{{dim|{'░' * (72 - bar)}}}  {{dim|{pct:3d}%}}", ""] + body +
            ["", "", f"{{dim|{'─' * WIDTH}}}", foot + " " * gap + f"{{dim|{right}}}"])


def card(title, rows, width=74):
    top = f"╭─ {title} " + "─" * (width - len(title) - 5) + "╮"
    out = [f"  {{acc|{top}}}"]
    for k, v in rows:
        out.append(f"  {{acc|│}} {{dim|{k:<17}}}{v:<{width - 20}}{{acc|│}}")
    out.append(f"  {{acc|╰{'─' * (width - 2)}╯}}")
    return out


def question(q, answers, prompt="1"):
    out = [f"  {q}"]
    for n, (a, note) in enumerate(answers, 1):
        mark = "  {accb|●}  " if n == 1 else "     "
        out.append(f"{mark}{{accb|{n}}}  {a}" + (f"  {{dim|{note}}}" if note else ""))
    out.append(f"  {{accb|›}} Your choice [{prompt}]:")
    return out


SCENES = {}


def scene(name, who="sam@home-server"):
    def add(f):
        SCENES[name] = (f, who)
        return f
    return add


OPEN = [("On this computer", "http://localhost:8095"), ("On other devices", "http://192.168.1.20:8095"),
        ("Set-up code", CODE), ("Ask again", "./install.sh"), ("Update", "./update.sh")]
RUN_FIRST = "https://raw.githubusercontent.com/TheMightyTRex/starboard/main/run-first.sh"

# Install Linux
scene("linux-sign-in")(lambda: ["Debian GNU/Linux 13 home-server tty1", "", "home-server login: sam", "Password:",
    "Linux home-server 6.12.48-amd64 #1 SMP PREEMPT_DYNAMIC Debian 6.12.48-1 x86_64", "",
    "The programs included with the Debian GNU/Linux system are free software.", "", "{#prompt", "$ ", "}#"])
scene("linux-update")(lambda: ["{#cmd", "$ sudo apt update && sudo apt upgrade", "}#", "[sudo] password for sam:",
    "Hit:1 http://deb.debian.org/debian trixie InRelease", "Get:2 http://deb.debian.org/debian trixie-updates InRelease [47.3 kB]",
    "Get:3 http://security.debian.org/debian-security trixie-security InRelease [43.4 kB]", "Fetched 90.7 kB in 1s (88.4 kB/s)",
    "12 packages can be upgraded. Run 'apt list --upgradable' to see them.", "Upgrading:",
    "  base-files  libc-bin  libc6  linux-image-amd64  openssh-server  tzdata", "",
    "Summary:", "  Upgrading: 12, Installing: 0, Removing: 0, Not Upgrading: 0", "  Download size: 98.6 MB",
    "{#ask", "Do you want to continue? [Y/n]", "}#"])
scene("linux-address")(lambda: ["{#cmd", "$ hostname -I", "{white|192.168.1.20}", "}#", "$ "])

# Install Docker
scene("docker-script")(lambda: ["{#cmd", "$ curl -fsSL https://get.docker.com | sh", "}#",
    "# Executing docker install script, commit: 7d96bd3c5235ab2121bcb855dd7b3f3f37128ed4",
    "+ sudo -E sh -c apt-get -qq update >/dev/null", "[sudo] password for sam:",
    "+ sudo -E sh -c DEBIAN_FRONTEND=noninteractive apt-get -y -qq install docker-ce docker-ce-cli containerd.io",
    "  docker-compose-plugin >/dev/null", "+ sudo -E sh -c docker version", "Client: Docker Engine - Community",
    " Version:           28.5.2", "Server: Docker Engine - Community", " Engine:", "  Version:          28.5.2",
    "", "================================================================================", "",
    "To run Docker as a non-privileged user, consider setting up the", "Docker daemon in rootless mode for your user:"])
scene("docker-group")(lambda: ["{#cmd", "$ sudo usermod -aG docker $USER", "}#", "[sudo] password for sam:", "$ exit",
    "logout", "", "home-server login: sam", "Password:", "$ groups", "sam cdrom floppy sudo audio video users docker", "$ "])
scene("docker-check")(lambda: ["$ docker compose version", "{#ok", "Docker Compose version v2.40.3", "}#", "$ "])

# Install Starboard from the ready-made image
scene("image-download")(lambda: ["{#cmds", "$ mkdir ~/starboard", "$ cd ~/starboard",
    "$[~/starboard] curl -fsSLO https://raw.githubusercontent.com/TheMightyTRex/starboard/main/compose.image.yaml",
    "$[~/starboard] mkdir -p data", "}#", "$[~/starboard] ls", "compose.image.yaml  {path|data}", "$[~/starboard] "])
scene("image-ids")(lambda: ["{#ids", "$[~/starboard] id -u", "1000", "$[~/starboard] id -g", "1000", "}#", "$[~/starboard] "])
scene("image-start")(lambda: ["$[~/starboard] docker compose -f compose.image.yaml up -d",
    "[+] Running 2/2", " {ok|✔} Network starboard_default  {ok|Created}", " {ok|✔} Container starboard        {ok|Started}",
    "$[~/starboard] docker logs starboard",
    "{#code", f"[starboard] No password yet. Open the dashboard and enter this set-up code: {CODE}", "}#", "$[~/starboard] "])

# Install Starboard with the installer
scene("installer-download")(lambda: ["$ sudo apt install git", "[sudo] password for sam:",
    "git is already the newest version (1:2.47.3-0+deb13u1).", "$ cd ~", "{#clone",
    "$ git clone https://github.com/TheMightyTRex/starboard.git", "Cloning into 'starboard'...",
    "Receiving objects: 100% (18342/18342), 21.40 MiB | 9.80 MiB/s, done.", "Resolving deltas: 100% (12051/12051), done.", "}#",
    "$ cd starboard", "{#run", "$[~/starboard] ./install.sh", "}#"])
scene("installer-check")(lambda: tui("Check", "step 1 of 4", 25, [
    "  Checking what this computer already has. This changes nothing.", "", "{#found",
    "  {ok|✔} Docker", "  {ok|✔} Docker Compose", "  {ok|✔} Docker running", "  {ok|✔} Your user allowed to use Docker", "}#", "",
    "  Everything Starboard needs is here.", "", "  {accb|›} Press Enter to carry on"], "Enter: carry on"))
scene("installer-network")(lambda: tui("Home network", "step 2 of 4", 50, [
    "  Yes: anyone on your home network can open the sign-in page, and needs your", "  Starboard password to go further. Nothing outside your home network can",
    "  reach it.", "", "{#q"] + question("Can phones and other computers on your home network open Starboard?",
    [("Yes, with your password {ok|(recommended)}", ""), ("No, only this computer", "")]) + ["}#"]))
scene("installer-docker")(lambda: tui("Docker", "step 3 of 4", 75, [
    "  Starboard can list your apps' containers and, when you choose Update,", "  download the new version and restart the app. For that it needs the",
    "  Docker socket.", "", "{#q"] + question("Give Starboard access to Docker?",
    [("Yes {ok|(recommended)}", "Full control of Docker, and so of this computer."), ("No", "")]) + ["}#"]))
scene("installer-done")(lambda: tui("Done", "step 4 of 4", 100, [
    "  {ok|✔} Starboard is running.", "", "{#open"] + card("Open Starboard", OPEN) + ["}#", "",
    "  What Starboard can access, and how to change it: Settings, About and", "  updates."], "Enter: close"))

# Connect with SSH, prepare a Raspberry Pi, Windows and Mac
SSH = ["The authenticity of host 'starboard-pi.local (192.168.1.21)' can't be established.",
       "ED25519 key fingerprint is SHA256:Xb3m0Jq8yR2kL7pWv1nT5cZ9sD4fG6hE0aU2iO8lK3M.",
       "This key is not known by any other names."]
scene("ssh-command", "sam@laptop")(lambda: ["{#cmd", "$ ssh sam@starboard-pi.local", "}#"] + SSH +
    ["Are you sure you want to continue connecting (yes/no/[fingerprint])?"])
scene("ssh-trust", "sam@laptop")(lambda: ["$ ssh sam@starboard-pi.local"] + SSH +
    ["{#yes", "Are you sure you want to continue connecting (yes/no/[fingerprint])? yes", "}#",
     "Warning: Permanently added 'starboard-pi.local' (ED25519) to the list of known hosts."])
scene("ssh-password", "sam@laptop")(lambda: ["$ ssh sam@starboard-pi.local", "{#pw", "sam@starboard-pi.local's password:", "}#",
    "Linux starboard-pi 6.12.47+rpt-rpi-2712 #1 SMP PREEMPT Debian 1:6.12.47-1+rpt1 aarch64", "",
    "Last login: Fri Dec 25 18:02:11 2026 from 192.168.1.20", "{#in", "{user|sam@starboard-pi}:{path|~} $ ", "}#"])
scene("pi-first-start", "sam@starboard-pi")(lambda: ["Debian GNU/Linux 13 starboard-pi tty1", "", "{#login",
    "starboard-pi login: sam", "Password:", "}#", "Linux starboard-pi 6.12.47+rpt-rpi-2712 #1 SMP PREEMPT aarch64", "", "$ "])
scene("pi-model", "sam@starboard-pi")(lambda: ["{#model", "$ cat /proc/device-tree/model; echo", "Raspberry Pi 5 Model B Rev 1.0",
    "$ uname -m", "aarch64", "}#", "$ "])
scene("pi-online", "sam@starboard-pi")(lambda: ["$ ping -c 3 debian.org", "PING debian.org (151.101.2.132) 56(84) bytes of data.",
    "64 bytes from 151.101.2.132: icmp_seq=1 ttl=57 time=12.4 ms", "64 bytes from 151.101.2.132: icmp_seq=2 ttl=57 time=12.1 ms",
    "64 bytes from 151.101.2.132: icmp_seq=3 ttl=57 time=12.6 ms", "", "--- debian.org ping statistics ---",
    "{#ok", "3 packets transmitted, 3 received, 0% packet loss, time 2003ms", "}#", "$ "])
scene("windows-ssh", "PS C:\\Users\\Sam>")(lambda: ["Windows PowerShell", "", "{#cmd", "$ ssh sam@starboard-pi.local", "}#",
    "sam@starboard-pi.local's password:", "Linux starboard-pi 6.12.47+rpt-rpi-2712 #1 SMP PREEMPT aarch64", "",
    "{user|sam@starboard-pi}:{path|~} $ "])
scene("mac-ssh", "sam@Sams-MacBook ~ %")(lambda: ["Last login: Sat Dec 26 09:14:02 on ttys000", "{#cmd", "$ ssh sam@starboard-pi.local", "}#",
    "sam@starboard-pi.local's password:", "Linux starboard-pi 6.12.47+rpt-rpi-2712 #1 SMP PREEMPT aarch64", "",
    "{user|sam@starboard-pi}:{path|~} $ "])
scene("linux-check")(lambda: ["{#os", "$ grep PRETTY /etc/os-release", 'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"', "}#",
    "$ uname -m", "x86_64", "$ "])

# Connect to the internet
scene("net-ping")(lambda: ["$ ping -c 3 debian.org", "PING debian.org (151.101.2.132) 56(84) bytes of data.",
    "64 bytes from 151.101.2.132: icmp_seq=1 ttl=57 time=12.4 ms", "64 bytes from 151.101.2.132: icmp_seq=2 ttl=57 time=12.1 ms",
    "64 bytes from 151.101.2.132: icmp_seq=3 ttl=57 time=12.6 ms", "", "--- debian.org ping statistics ---",
    "{#ok", "3 packets transmitted, 3 received, 0% packet loss, time 2003ms", "}#", "$ "])
scene("net-wifi-list")(lambda: ["$ nmcli device wifi list", "{#list",
    "IN-USE  BSSID              SSID         MODE   CHAN  RATE        SIGNAL  BARS  SECURITY",
    "        02:00:5E:10:00:01  My network   Infra  36    270 Mbit/s  82      ▂▄▆█  WPA2",
    "        02:00:5E:10:00:02  Next door    Infra  6     130 Mbit/s  41      ▂▄__  WPA2", "}#", "$ "])
scene("net-wifi-connect")(lambda: ['$ nmcli --ask device wifi connect "My network"', "Password:",
    "{#ok", "Device 'wlan0' successfully activated with 'b1f2c3d4-0000-4000-8000-000000000001'.", "}#", "$ "])

# Find the set-up code, reset a forgotten password
scene("code-file")(lambda: ["$ cd ~/starboard", "{#code", "$[~/starboard] cat data/setup-token; echo", f"{{white|{CODE}}}", "}#",
    "$[~/starboard] "])
scene("code-log")(lambda: ["$ docker logs starboard",
    "{#code", f"[starboard] No password yet. Open the dashboard and enter this set-up code: {CODE}", "}#", "$ "])
scene("reset-script")(lambda: ["$ cd ~/starboard", "{#run", "$[~/starboard] ./reset-password.sh",
    f"Open Starboard, enter this set-up code and choose a new password: {CODE}", "}#", "$[~/starboard] "])
scene("reset-image")(lambda: ["$ cd ~/starboard", "{#cmds", "$[~/starboard] touch data/reset-password",
    "$[~/starboard] docker restart starboard", "starboard", "}#", "$[~/starboard] docker logs starboard",
    "{#code", f"[starboard] No password yet. Open the dashboard and enter this set-up code: {CODE}", "}#", "$[~/starboard] "])

# Remove Starboard
scene("remove-installer")(lambda: ["$ cd ~/starboard", "{#down", "$[~/starboard] docker compose down", "[+] Running 2/2",
    " {ok|✔} Container starboard        {ok|Removed}", " {ok|✔} Network starboard_default  {ok|Removed}", "}#", "$[~/starboard] "])
scene("remove-native")(lambda: ["{#cmd", "$ systemctl --user disable --now starboard",
    "Removed '/home/sam/.config/systemd/user/default.target.wants/starboard.service'.", "}#", "$ "])
scene("remove-smart")(lambda: ["$ cd ~/starboard", "{#cmd", "$[~/starboard] sudo deploy/install-smart.sh --remove",
    "[sudo] password for sam:", "Removed the Disk health timer. The reports already saved stay in their folder.", "}#", "$[~/starboard] "])

# Reverse proxy
NANO = "{dim|  GNU nano 8.4}"
scene("proxy-env")(lambda: [f"{NANO}                     /home/sam/starboard/.env", "", "STARBOARD_PORT=8095",
    "STARBOARD_ALLOW_DOCKER=1", "{#lines", "STARBOARD_TRUST_PROXY=1", "STARBOARD_ALLOWED_HOSTS=starboard.example.com",
    "STARBOARD_PROXY_ADDRESSES=192.168.1.21", "}#", "", "", "{dim|^G Help    ^O Write Out    ^W Where Is    ^K Cut    ^X Exit}"])
scene("proxy-restart")(lambda: ["{#cmd", "$[~/starboard] docker compose up -d", "[+] Running 1/1",
    " {ok|✔} Container starboard  {ok|Started}", "}#", "$[~/starboard] "])
scene("proxy-caddy")(lambda: [f"{NANO}                     /etc/caddy/Caddyfile", "", "{#site", "starboard.example.com {",
    "    reverse_proxy 127.0.0.1:8095", "}", "}#", "", "", "{dim|^G Help    ^O Write Out    ^W Where Is    ^K Cut    ^X Exit}"])

# Starboard does not open
scene("open-ps")(lambda: ["$ cd ~/starboard", "$[~/starboard] docker compose ps",
    "NAME        IMAGE       COMMAND              SERVICE     CREATED       STATUS                 PORTS", "{#row",
    "starboard   starboard   \"python3 -m star…\"   starboard   2 hours ago   Up 2 hours (healthy)   0.0.0.0:8095->8095/tcp", "}#",
    "$[~/starboard] "])
scene("open-firewall")(lambda: ["$ sudo ufw status", "[sudo] password for sam:", "Status: active", "",
    "To                         Action      From", "--                         ------      ----", "22/tcp                     ALLOW       Anywhere",
    "{#allow", "$ sudo ufw allow 8095/tcp", "Rule added", "Rule added (v6)", "}#", "$ "])
scene("open-logs")(lambda: ["$[~/starboard] docker compose logs starboard", "{#log",
    "starboard  | Traceback (most recent call last):", "starboard  |   File \"/app/starboard/__main__.py\", line 4, in <module>",
    "starboard  | OSError: [Errno 98] Address already in use", "}#", "$[~/starboard] "])

# Back up the whole server
scene("backup-folders")(lambda: ["{#cmds", "$ sudo mkdir -p /srv/starboard-jobs/requests /srv/backups", "[sudo] password for sam:",
    '$ sudo chown "$USER" /srv/starboard-jobs/requests', "}#", "$ ls -l /srv/starboard-jobs",
    "drwxr-xr-x 2 sam root 4096 Dec 26 10:12 {path|requests}", "$ "])
scene("backup-path-unit")(lambda: ["{#cmd", "$ sudo systemctl enable --now starboard-backup.path",
    "Created symlink '/etc/systemd/system/paths.target.wants/starboard-backup.path' → '/etc/systemd/system/starboard-backup.path'.", "}#",
    "$ systemctl status starboard-backup.path --no-pager", "{ok|●} starboard-backup.path - Starts a backup when Starboard asks for one",
    "     Loaded: loaded (/etc/systemd/system/starboard-backup.path; enabled; preset: enabled)",
    "     Active: {ok|active (waiting)} since Sat 2026-12-26 10:14:03 GMT; 5s ago", "$ "])

# Start on Debian, Linux Mint, Raspberry Pi OS and Ubuntu Server
scene("start-debian")(lambda: ["{#cmd", f"$ wget -qO- {RUN_FIRST} | bash", "}#"])
scene("start-mint", "sam@home-server")(lambda: ["{#cmd", f"$ curl -fsSL {RUN_FIRST} | bash", "}#"])
scene("start-pi", "sam@starboard-pi")(lambda: ["{#cmd", f"$ curl -fsSL {RUN_FIRST} | bash", "}#"])
scene("start-ubuntu")(lambda: ["{#cmd", f"$ curl -fsSL {RUN_FIRST} | bash", "}#"])

# What you need
scene("need-free")(lambda: ["{#mem", "$ free -h", "               total        used        free      shared  buff/cache   available",
    "Mem:           7.6Gi       1.9Gi       3.1Gi        52Mi       2.9Gi       5.7Gi", "}#",
    "Swap:          2.0Gi          0B       2.0Gi", "{#disk", "$ df -h /srv/media",
    "Filesystem      Size  Used Avail Use% Mounted on", "/dev/sdb1       3.6T  1.2T  2.3T  35% /srv/media", "}#", "$ "])


def main():
    os.makedirs(os.path.join(HERE, "terminal"), exist_ok=True)
    for name, (make, who) in SCENES.items():
        write(name, make(), who)
    print(f"Written {len(SCENES)} pages in tools/screenshots/terminal/")


if __name__ == "__main__":
    main()
