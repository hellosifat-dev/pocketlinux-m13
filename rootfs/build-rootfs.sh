#!/bin/bash
# Usage: build-rootfs.sh OUT.img SIZE_MB PUBKEY [VENDOR_WIFI_DIR] [VENDOR_DIR]
# Builds an Ubuntu 24.04 arm64 root filesystem (ext4 image). Run as root on an x86 host with
# debootstrap and qemu-user-static. Nothing personal is stored in this script.
set -e
OUT=$1; SIZE=$2; KEY=$3; WIFI=$4; VENDOR=$5
W=${WORKDIR:-/root/m13-build/rootfs-work}
rm -rf "$W"; mkdir -p "$W"
debootstrap --arch=arm64 --variant=minbase --components=main,universe --include=systemd,systemd-sysv,systemd-resolved,udev,dbus,openssh-server,iproute2,iputils-ping,netbase,ca-certificates,sudo,nano,curl,wpasupplicant,iw,iptables,fail2ban,unattended-upgrades,kmod,less,procps,e2fsprogs,tzdata,locales,htop,chrony,rfkill,net-tools,usbutils,pciutils,wireless-regdb,cloud-guest-utils,docker.io,docker-compose-v2,auditd,git,tmux,python3-pyte,python3-pil,fonts-inter,fonts-jetbrains-mono,hostapd,dnsmasq-base,qrencode,alsa-utils \
  noble "$W" http://ports.ubuntu.com/ubuntu-ports
echo server-m13 > "$W/etc/hostname"
printf '127.0.0.1 localhost\n127.0.1.1 server-m13\n' > "$W/etc/hosts"
# No root line: the initramfs mounts userdata, and the stock kernel lacks CONFIG_FHANDLE, so a
# device unit for it could make systemd wait.
printf '# root (/dev/mmcblk0p38) is mounted by the PocketLinux initramfs\n' > "$W/etc/fstab"
printf '# memory card formatted ext4 with the label pocket-sd (others are mounted by udev)\nLABEL=pocket-sd /media/sdcard ext4 noatime,nofail,x-systemd.device-timeout=5s 0 2\n' >> "$W/etc/fstab"
install -d -o 1000 -g 1000 "$W/srv/apps"; ln -sfn /media/sdcard "$W/srv/sdcard"
# Samsung TEEGRIS threads block forever without Android; never panic on hung tasks.
mkdir -p "$W/etc/sysctl.d"
printf 'kernel.hung_task_panic = 0\nkernel.hung_task_timeout_secs = 0\n' > "$W/etc/sysctl.d/90-pocket-hungtask.conf"
echo '# sources live in /etc/apt/sources.list.d/ubuntu.sources' > "$W/etc/apt/sources.list"
cat > "$W/etc/apt/sources.list.d/ubuntu.sources" <<'S'
Types: deb
URIs: http://ports.ubuntu.com/ubuntu-ports
Suites: noble noble-updates noble-security
Components: main universe
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
S
# network: USB cable (static, serves DHCP to the PC) and Wi-Fi when it exists.
# 172.16.43.x, so it does not clash with the Poco M3 server (172.16.42.x) on the same computer.
# A fixed Wi-Fi address belongs in a phone-only file, e.g. /etc/systemd/network/19-wlan-home.network,
# whose [Match] names the home network too (Name=wlan0 and SSID=...): elsewhere the server must use DHCP.
mkdir -p "$W/etc/systemd/network"
cat > "$W/etc/systemd/network/10-usb0.network" <<'S'
[Match]
Name=usb0 rndis0
[Network]
Address=172.16.43.1/24
DHCPServer=yes
MulticastDNS=yes
[DHCPServer]
PoolOffset=2
PoolSize=1
EmitDNS=no
S
cat > "$W/etc/systemd/network/20-wlan.network" <<'S'
[Match]
Name=wlan0
[Network]
DHCP=yes
MulticastDNS=yes
[DHCPv4]
ClientIdentifier=mac
SendRelease=no
S
# files shared with the Poco M3 server: name, greeting, zram swap, Wi-Fi watch, charge limit
(cd "$(dirname "$0")/overlay" && find . -type f) | while read -r f; do
  install -D -m644 "$(dirname "$0")/overlay/$f" "$W/$f"; done
chmod 755 "$W"/usr/local/bin/pocket "$W"/usr/local/bin/pocket-update "$W"/usr/local/sbin/pocket-sdcard "$W"/usr/local/bin/phone-screen "$W"/usr/local/sbin/screen-button "$W"/usr/local/lib/phone-screen/{fbterm,font,pages,splash,menu}.py "$W"/usr/local/sbin/{zram-swap,wifi-watch,charge-limit,pocket-wifi,pocket-hw,pocket-mixer} "$W/etc/update-motd.d/00-pocket"
chmod -x "$W"/etc/update-motd.d/{00-header,10-help-text,50-motd-news,60-unminimize} 2>/dev/null || true
ln -sf /usr/local/lib/pocket/os-release "$W/etc/os-release"
# Wi-Fi credentials are never part of the image. On the phone, put them in
# /etc/wpa_supplicant/wpa_supplicant-wlan0.conf (wpa_passphrase output, add scan_ssid=1 for a hidden
# network, chmod 600); wpa_supplicant@wlan0 picks it up.
# Firewall: the stock Samsung kernel has no nf_tables, so use legacy iptables.
mkdir -p "$W/usr/local/sbin"
cat > "$W/usr/local/sbin/pocket-firewall" <<'S'
#!/bin/sh
# SSH on the USB cable and Wi-Fi, DHCP for the PC on the cable, ping; everything else in is dropped.
set -e
for T in iptables-legacy ip6tables-legacy; do
  $T -F INPUT; $T -P INPUT ACCEPT
  $T -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  $T -A INPUT -i lo -j ACCEPT
  $T -A INPUT -p tcp --dport 22 -j ACCEPT
done
iptables-legacy -A INPUT -p icmp -j ACCEPT
# name lookups on the LAN: mDNS (server-m13.local) and LLMNR (plain server-m13)
for T in iptables-legacy ip6tables-legacy; do
  # the Samsung kernels have no multiport match
  $T -A INPUT -p udp --dport 5353 -j ACCEPT
  $T -A INPUT -p udp --dport 5355 -j ACCEPT
  $T -A INPUT -p tcp --dport 5355 -j ACCEPT
done
iptables-legacy -A INPUT -i rndis0 -p udp --dport 67 -j ACCEPT
iptables-legacy -A INPUT -p udp --sport 67 --dport 68 -j ACCEPT
# the Wi-Fi setup hotspot (pocket-wifi): DHCP, names and its page, only on its own interface
iptables-legacy -A INPUT -i swlan0 -p udp --dport 67 -j ACCEPT
iptables-legacy -A INPUT -i swlan0 -p udp --dport 53 -j ACCEPT
iptables-legacy -A INPUT -i swlan0 -p tcp --dport 53 -j ACCEPT
iptables-legacy -A INPUT -i swlan0 -p tcp --dport 80 -j ACCEPT
ip6tables-legacy -A INPUT -p ipv6-icmp -j ACCEPT
ip6tables-legacy -A INPUT -p udp --sport 547 --dport 546 -j ACCEPT
iptables-legacy -P INPUT DROP; ip6tables-legacy -P INPUT DROP
iptables-legacy -P FORWARD DROP; ip6tables-legacy -P FORWARD DROP
S
chmod 755 "$W/usr/local/sbin/pocket-firewall"
cat > "$W/etc/systemd/system/pocket-firewall.service" <<'S'
[Unit]
Description=PocketLinux firewall (legacy iptables)
Before=network-pre.target ssh.service
Wants=network-pre.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/pocket-firewall
[Install]
WantedBy=multi-user.target
S
mkdir -p "$W/etc/fail2ban/jail.d"
cat > "$W/etc/fail2ban/jail.d/zz-pocket.local" <<'S'
[DEFAULT]
# the stock Samsung kernel has no nf_tables
banaction = iptables-multiport[iptables=iptables-legacy]
banaction_allports = iptables-allports[iptables=iptables-legacy]
S
# Wi-Fi driver firmware lives where the Samsung driver looks for it
if [ -n "$WIFI" ]; then mkdir -p "$W/vendor/etc"; cp -r "$WIFI" "$W/vendor/etc/wifi"; fi
# audio firmware and mixer_paths.xml from the phone's own vendor partition (scripts/super-extract.py):
# with them the sound card registers and pocket-hw beep plays on the speaker
if [ -n "$VENDOR" ]; then mkdir -p "$W/vendor/etc"; cp -r "$VENDOR/firmware" "$W/vendor/"; cp "$VENDOR/etc/mixer_paths.xml" "$W/vendor/etc/"; fi
# grow the file system to the whole partition on first start
cat > "$W/etc/systemd/system/pocket-grow.service" <<'S'
[Unit]
Description=Grow root file system to the partition
ConditionPathExists=!/var/lib/pocket-grown
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'resize2fs /dev/mmcblk0p38 && touch /var/lib/pocket-grown'
[Install]
WantedBy=multi-user.target
S
# headless server: systemd-logind would power off on a short press of the phone's Power key
mkdir -p "$W/etc/systemd/logind.conf.d"
cat > "$W/etc/systemd/logind.conf.d/90-pocket.conf" <<'S'
[Login]
HandlePowerKey=ignore
HandlePowerKeyLongPress=ignore
HandleSuspendKey=ignore
HandleLidSwitch=ignore
S
cat > "$W/etc/ssh/sshd_config.d/10-pocket.conf" <<'S'
PasswordAuthentication no
PermitRootLogin no
S
chroot "$W" /bin/bash -e <<'C'
export DEBIAN_FRONTEND=noninteractive
locale-gen en_US.UTF-8 >/dev/null; update-locale LANG=en_US.UTF-8
ln -sf /usr/share/zoneinfo/Asia/Dhaka /etc/localtime
useradd -m -s /bin/bash -G sudo,adm,dialout sifat
echo 'sifat ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/90-sifat; chmod 440 /etc/sudoers.d/90-sifat
systemctl enable systemd-networkd systemd-resolved ssh pocket-grow chrony pocket-firewall fail2ban wpa_supplicant@wlan0 zram-swap wifi-watch.timer charge-limit
systemctl disable wpa_supplicant.service nftables.service 2>/dev/null || true
systemctl mask systemd-networkd-wait-online.service getty@tty1.service
ln -sf /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
# Docker: this kernel has no nf_tables, only legacy iptables
update-alternatives --set iptables /usr/sbin/iptables-legacy >/dev/null
update-alternatives --set ip6tables /usr/sbin/ip6tables-legacy >/dev/null
usermod -aG docker sifat
C
install -d -m700 -o 1000 -g 1000 "$W/home/sifat/.ssh" 2>/dev/null || { mkdir -p "$W/home/sifat/.ssh"; chmod 700 "$W/home/sifat/.ssh"; chown 1000:1000 "$W/home/sifat/.ssh"; }
install -m600 -o 1000 -g 1000 "$KEY" "$W/home/sifat/.ssh/authorized_keys"
rm -f "$W"/etc/ssh/ssh_host_*   # unique host keys are generated on first start
cat > "$W/etc/systemd/system/pocket-hostkeys.service" <<'S'
[Unit]
Description=Create SSH host keys
Before=ssh.service
ConditionPathExists=!/etc/ssh/ssh_host_ed25519_key
[Service]
Type=oneshot
ExecStart=/usr/bin/ssh-keygen -A
[Install]
WantedBy=multi-user.target ssh.service
S
# the initramfs counts boots and falls back to rescue after 2 that never got here
cat > "$W/etc/systemd/system/pocket-bootok.service" <<'S'
[Unit]
Description=PocketLinux: mark this boot as good
After=ssh.service systemd-networkd.service
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'mkdir -p /var/lib/pocket && echo 0 > /var/lib/pocket/bootcount'
[Install]
WantedBy=multi-user.target
S
# test a kernel safely: write the test image to the boot partition and put the known good one in
# /var/lib/pocket/boot-once.img; early in the next boot it goes back, so the test kernel runs only once
cat > "$W/etc/systemd/system/pocket-bootonce.service" <<'S'
[Unit]
Description=PocketLinux: put the saved boot image back (test kernels boot only once)
DefaultDependencies=no
After=local-fs.target
Before=sysinit.target
ConditionPathExists=/var/lib/pocket/boot-once.img
[Service]
Type=oneshot
ExecStart=/bin/sh -c "dd if=/var/lib/pocket/boot-once.img of=/dev/mmcblk0p18 bs=1M conv=fsync status=none && mv /var/lib/pocket/boot-once.img /var/lib/pocket/boot-once.done && sync"
[Install]
WantedBy=sysinit.target
S
chroot "$W" systemctl enable pocket-hostkeys pocket-bootok pocket-bootonce boot-splash phone-screen screen-button
chroot "$W" systemctl mask systemd-backlight@backlight:panel.service auditd.service hostapd.service
chroot "$W" systemctl enable pocket-audit-off pocket-hw
rm -rf "$W/var/cache/apt/archives/"*.deb "$W/var/lib/apt/lists/"*
rm -f "$OUT"; truncate -s ${SIZE}M "$OUT"
mkfs.ext4 -q -L pocket-root -d "$W" "$OUT"
e2fsck -fn "$OUT" | tail -1
ls -la "$OUT"
