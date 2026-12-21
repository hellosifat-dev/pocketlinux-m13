<p align="center">
  <img src="docs/images/hero.png" alt="Pocket Linux on a Samsung Galaxy M13: start animation, home screen and monitor" width="100%">
</p>

<h1 align="center">Pocket Linux for the Galaxy M13</h1>

<p align="center">
  <b>A Samsung Galaxy M13 turned into a small Ubuntu server.</b><br>
  Android is gone: Ubuntu 24.04 runs directly on the phone, with Docker, SSH over Wi-Fi or USB,<br>
  and a live status screen on the phone itself.
</p>

<p align="center">
  <img alt="Ubuntu 24.04" src="https://img.shields.io/badge/Ubuntu-24.04_LTS-cc4828?style=flat-square&logo=ubuntu&logoColor=white">
  <img alt="Kernel 4.19" src="https://img.shields.io/badge/kernel-4.19_Samsung-262521?style=flat-square&logo=linux&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-works-6fb98a?style=flat-square&logo=docker&logoColor=white">
  <img alt="Device" src="https://img.shields.io/badge/device-SM--M135FU-7fa6d6?style=flat-square&logo=samsung&logoColor=white">
</p>

> [!WARNING]
> **This erases the phone** and needs an unlocked bootloader. It was built for one SM-M135FU on
> firmware M135FUXXS5DXD6 and has not been tried on any other model. A wrong step can leave the
> phone stuck in Download Mode. Read [docs/RECOVERY_GUIDE.md](docs/RECOVERY_GUIDE.md) first. No warranty.

## What it looks like

| Start animation | Home | Monitor | Help |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/start-animation.png" width="200"> | <img src="docs/images/screen-home.png" width="200"> | <img src="docs/images/screen-monitor.png" width="200"> | <img src="docs/images/screen-help.png" width="200"> |
| Plays while the server starts | Health, services, apps, latest events | Every core, memory, storage, busiest programs | Buttons and commands |

The phone's own boot picture is replaced too (<a href="docs/images/boot-logo.jpg">boot logo</a>).
On the phone, **Power** switches the screen light and **Volume** changes the tab. From a computer,
`phone-screen` opens the same terminal over SSH, and anything typed there shows on the phone.

## What works

Tested on one phone on 2026-12-21, after a full reinstall.

| Item | State |
|---|---|
| Start without touching the phone, restart from Linux | ✅ SSH answers about 40 s after power-on; 8 restarts in a row without a fault |
| Wi-Fi (WPA2), fixed address, name `server-m13` on the LAN | ✅ about 80 Mbit/s |
| Wi-Fi that reconnects by itself | ✅ back within 3 minutes after the link is cut |
| New Wi-Fi away from home, without a cable | ✅ with no saved network in reach, the phone opens its own hotspot after 2 minutes; join it with a phone and choose a network on the page that opens |
| Network over the USB cable | ✅ about 200 Mbit/s, works when Wi-Fi is down |
| Docker and Docker Compose, apps that come back after a restart | ✅ |
| Firewall (only SSH and name lookups open), fail2ban, key-only SSH | ✅ |
| Security updates by themselves, `sudo pocket-update` for everything | ✅ |
| Full load on all 8 cores | ✅ 2.0 GHz, levels off around 80 °C, no throttling in 90 s |
| 5 GB of memory in use, compressed swap (zram) | ✅ |
| microSD card, mounted at `/srv/sdcard` | ✅ ext4, FAT32, exFAT, NTFS (read only) |
| Charging stops at 80 % to spare the battery | ✅ |
| Screen: start animation, status terminal, buttons | ✅ |
| Menu on the phone's buttons: Wi-Fi with a password typed by the buttons, flashlight, sensor, light, restart | ✅ hold Power |
| Motion sensor (accelerometer) and compass, through Samsung's sensor hub | ✅ tilt on the tab Monitor |
| Speaker | ⏳ the sound card and the amp start and play `pocket-hw beep` (needs the phone's own audio firmware); not yet checked by ear |
| Flashlight, vibration | ⏳ `pocket-hw torch on`, `pocket-hw vibrate`: the drivers take it; not yet seen or felt |
| Touch, camera, microphone, mobile network, Bluetooth, GPU | ❌ not used or not working |
| Running for weeks | ⏳ not tested yet |

6 GB of memory (5.5 GB usable), 128 GB storage with about 100 GB free for apps.

## How it works

```text
power on ─▶ Samsung bootloader ─▶ boot partition: own 4.19 kernel + small initramfs
                                         │
                                         ▼
                         userdata partition: Ubuntu 24.04 (ext4)
                                         │
              systemd ─▶ SSH · Docker · firewall · Wi-Fi · status screen
```

- **Kernel:** Samsung's 4.19 source for the M13, built with clang 18 from the stock config plus what
  Docker needs. Test kernels boot only once, then the known good one comes back by itself.
- **Initramfs:** mounts Ubuntu, counts failed starts and falls back to a rescue system with SSH over
  USB after two of them.
- **Screen:** this kernel has no Linux console, so a small program draws a terminal straight onto
  the framebuffer. Samsung's display driver needs an unblank and a pan for every picture.
- **Wi-Fi anywhere:** the Samsung chip can run a hotspot next to its normal connection. With no saved
  network in reach, `pocket-wifi` starts one (hostapd, dnsmasq) whose page lists the networks around;
  most phones open that page by themselves. The phone screen shows the hotspot's name, password and a
  QR code. Once the server is connected again, the hotspot turns off.
- **Buttons:** Power held opens a menu on the screen: Volume moves, Power chooses. Wi-Fi works there
  too: choose a network and type its password with the buttons, one key at a time.
- **Sensors and speaker:** the sensor hub's firmware is inside the kernel and starts once told that
  the file systems are ready, as Android would. The speaker needs Samsung's audio firmware and
  mixer settings, copied from the phone's own vendor partition (never part of this repository).
- **Samsung parts stay:** the bootloader refuses to start when the Android partitions are wiped, so
  they are kept (they never run). Only `boot` and `userdata` belong to Linux.

The details, and everything learned on the way, are in [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).

## Daily use

```sh
ssh sifat@server-m13          # or over the cable: ssh sifat@172.16.43.1
sudo pocket-update            # update Ubuntu and the running containers
phone-screen tab Monitor      # show a tab on the phone
phone-screen light 40         # screen brightness in percent, 0 switches it off
pocket-wifi                   # saved Wi-Fi networks; pocket-wifi add NAME PASSWORD saves one
pocket-wifi setup             # the setup hotspot by hand (name, password and QR code: tab Network)
pocket-hw                     # flashlight, vibration, speaker, motion sensor (pocket-hw beep)
cd /srv/apps/myapp && docker compose up -d
```

## Repository

| Folder | Content |
|---|---|
| `rootfs/` | `build-rootfs.sh` builds the Ubuntu image; `overlay/` holds the files added to it |
| `rootfs/overlay/usr/local/lib/phone-screen/` | Start animation, status pages, framebuffer terminal |
| `scripts/` | Kernel build, boot logos, helpers |
| `kernel/configs/` | Stock kernel configuration |
| `docs/` | Status, recovery, hardware notes, pictures |

Not in this repository: partition backups, firmware, Wi-Fi keys, SSH keys or anything that
identifies a phone. Everyone builds their own image.

## Thanks

- [physwizz/M135FU-U-s8](https://github.com/physwizz/M135FU-U-s8) for the M13 kernel source
- [samloader-rs](https://github.com/topjohnwu/samloader-rs) for downloading and flashing official firmware
- [pyte](https://github.com/selectel/pyte) for the terminal emulation behind the screen
- [JetBrains Mono](https://www.jetbrains.com/lp/mono/) and [Inter](https://rsms.me/inter/) fonts
  (SIL Open Font License), installed from Ubuntu's packages
- The screen and start animation come from the sister project for the Poco M3

## License

Project scripts: [MIT](LICENSE). The phone screen files (`rootfs/overlay/usr/local/lib/phone-screen/`)
are shared with the Poco M3 project and are GPL-2.0-only. The Linux kernel and BusyBox are
GPL-2.0-only. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Not affiliated with Samsung, Google or Canonical.
