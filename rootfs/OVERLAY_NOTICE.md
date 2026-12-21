# rootfs/overlay

Files copied onto the Ubuntu root file system by `build-rootfs.sh`, so the Galaxy M13 behaves like
the [Poco M3 server](https://github.com/hellosifat-dev/poco-m3-linux-server): the name Pocket Linux,
the `pocket` greeting, compressed swap in memory, the Wi-Fi watch and a charge limit.

`usr/local/bin/pocket`, `usr/local/lib/pocket/brand.py`, `usr/local/sbin/zram-swap`,
`usr/local/sbin/wifi-watch` and their units come from that project, which is GPL-2.0-only; they keep
that license. The rest of this repository is MIT.

Differences from the Poco M3:

- `charge-limit` uses Samsung's own `batt_full_capacity` (charging stops at 80 %), no kernel module.
- The firewall is legacy iptables (`pocket-firewall`), because the stock Samsung kernel has no nf_tables.
- The USB cable network is 172.16.43.x, so both phones can be connected to one computer.
