# Third Party Notices — PocketLinux M13

## Linux Kernel

**License:** GPL-2.0-only  
**Source:** https://kernel.org  
**Samsung downstream:** https://github.com/physwizz/M135FU-U-s8  
**Samsung OSRC:** https://opensource.samsung.com  

The Linux kernel is used under the terms of the GNU General Public License
version 2.0. Source code is provided per GPL requirements.

## BusyBox

**License:** GPL-2.0-only  
**Source:** https://busybox.net  
**Version:** 1.36.1  

## Samsung Downstream Kernel Drivers

The Samsung-specific drivers (SCSC WiFi/BT, sec_touchscreen, ABox audio,
exynos-drm/DSI, SM5714 charger/fuel gauge) are distributed by Samsung under
GPL-2.0. Source available from Samsung Open Source Release Center.

## Device Tree Sources

The M13 device tree was extracted from the existing Samsung firmware running
on the device and is derived from Samsung's GPL-licensed kernel sources.

## pmbootstrap

**License:** GPL-3.0-only  
**Source:** https://gitlab.postmarketos.org/postmarketOS/pmbootstrap

## avbtool (Android Verified Boot)

**License:** MIT  
**Source:** https://android.googlesource.com/platform/external/avb

---

For complete license texts, see the LICENSES/ directory.
Consult each upstream project for their full licensing terms.

## Phone screen (rootfs/overlay/usr/local/lib/phone-screen/)

**License:** GPL-2.0-only  
Start animation, status pages and console font generator, shared with the Poco M3 Linux server
project by the same author. `fbterm.py` uses [pyte](https://github.com/selectel/pyte) (LGPL-3.0),
installed from Ubuntu's `python3-pyte` package.

## Fonts

JetBrains Mono and Inter, SIL Open Font License 1.1, installed from Ubuntu's `fonts-jetbrains-mono`
and `fonts-inter` packages; not stored in this repository.
