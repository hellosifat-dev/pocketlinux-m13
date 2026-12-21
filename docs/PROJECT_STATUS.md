# Project Status — PocketLinux M13

**Last updated:** 2026-12-21  
**Current phase:** Phase 4 — Ubuntu 24.04 server running natively (Android removed)

---

## Summary

| Category | Status |
|---|---|
| Device backups | ✅ All partitions except super/userdata, SHA-256 verified (kept privately, never in this repo) |
| Boot image | ✅ Stock Samsung kernel + PocketLinux initramfs (`initramfs-v2/`), built with `scripts/make-bootimg.py` |
| Rescue system | ✅ USB RNDIS 172.16.43.1, dropbear SSH (key only) + telnet on the cable |
| Root filesystem | ✅ Ubuntu 24.04 arm64 on userdata (`/dev/mmcblk0p38`), built with `rootfs/build-rootfs.sh` |
| SSH | ✅ OpenSSH, key only, no root login; USB cable and Wi-Fi |
| Wi-Fi | ✅ Samsung SCSC driver from the stock kernel, wpa_supplicant@wlan0, DHCP |
| Wi-Fi setup hotspot | ✅ `pocket-wifi`: hostapd on `swlan0` (AP and station at once), dnsmasq, a page at 10.42.0.1; starts after 2 min without a saved network, stops once connected. Tested end to end |
| Button menu | ✅ `screen-button`: Power held opens it (tab Menu, drawn by `phone-screen/menu.py`); Wi-Fi with a password typed by the buttons, flashlight, motion sensor, light, restart, power off |
| Sensor hub | ✅ firmware `sensorhub/shub_nacho_m13.bin` is built into the kernel; `echo 1 > /sys/class/sensors/ssp_sensor/fs_ready` starts it (`pocket-hw boot`). Sensors: LIS2DLC12 accelerometer, MMC5633 compass; no light, proximity or gyro sensor in this model. Enable writes answer with an odd length, so judge by the `enable` mask |
| Speaker | ✅ needs `/vendor/firmware` (calliope, abox_tplg) and `/vendor/etc/mixer_paths.xml` from the stock vendor partition (`scripts/super-extract.py`); the card registers at boot when they exist. `pocket-mixer media-speaker`, then play 48 kHz 16 bit stereo to `hw:0,100` (calliope_0 → DSP mixer → RDMA3 → SMA1303 amp). Writing to RDMA3 directly fails with an I/O error |
| Flashlight, vibration | ✅ `/sys/class/camera/flash/rear_flash`, `/sys/class/timed_output/vibrator/enable` (`pocket-hw`) |
