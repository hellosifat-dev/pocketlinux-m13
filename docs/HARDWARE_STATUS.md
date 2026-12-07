# Hardware Compatibility — PocketLinux M13

**Device:** Samsung Galaxy M13 SM-M135FU  
**SoC:** Samsung Exynos 850 / Exynos3830  
**Last updated:** 2026-12-07

## Status Legend

| Symbol | Meaning |
|---|---|
| ✅ | Verified working |
| 🔄 | In progress / partial |
| ❌ | Not working |
| ⏳ | Untested |
| 🚫 | Blocked (dependency) |

---

## Core Hardware

| Component | Hardware | Driver | Mainline? | Status | Notes |
|---|---|---|---|---|---|
| **CPU** | 8× Cortex-A55 | Generic ARM64 | ✅ | ✅ | Fully supported |
| **RAM** | 6 GB LPDDR4X | Generic | ✅ | ✅ | No issues |
| **eMMC** | Synopsys DW MMC | dw_mmc | ✅ | ⏳ | Should work |
| **Boot** | Native ARM64 kernel | — | — | 🔄 | Build complete, not tested |

## Display & Input

| Component | Hardware | Driver | Mainline? | Status | Notes |
|---|---|---|---|---|---|
| **Display** | BOE_4B6230 (DSI LCD) | exynos-dsim + panel-drv | 🔄 WIP | ⏳ | BOE panel ID 0x4B6230; Samsung downstream driver works |
| **GPU** | Mali-G52 MP1 | panfrost (mainline) / mali blob | ✅ panfrost | ⏳ | Mali disabled in validation build; panfrost for mainline |
| **Touchscreen** | sec_touchscreen | sec_ts (Samsung) | ❌ not mainline | ⏳ | Samsung Universal TSP; downstream kernel has driver |

## Connectivity

| Component | Hardware | Driver | Mainline? | Status | Notes |
|---|---|---|---|---|---|
| **USB** | Synopsys DWC3 | dwc3 | ✅ | ⏳ | USB gadget (RNDIS/CDC) planned for Phase 4 |
| **Wi-Fi** | Samsung SCSC (Shannon) | scsc_wlan | ❌ not mainline | ⏳ | Proprietary GPL driver; works in downstream kernel |
| **Bluetooth** | Samsung SCSC (Shannon) | scsc_bt | ❌ not mainline | ⏳ | Same chip as Wi-Fi |
| **Cellular** | Samsung Shannon modem | CPIF (proprietary) | ❌ | 🚫 | Requires Android HAL; blocked without Halium |
| **NFC** | PN547 | pn544/pn547 | ✅ | ⏳ | Standard NXP driver |

## Power & System

| Component | Hardware | Driver | Mainline? | Status | Notes |
|---|---|---|---|---|---|
| **Charger** | SM5714 | sm5714-charger | 🔄 partial | ⏳ | Some SM5714 upstream; downstream complete |
| **PMIC** | S2MPU12 | s2mpu12-regulator | 🔄 partial | ⏳ | |
| **Battery gauge** | SM5714 fuel gauge | sm5714-fuelgauge | 🔄 partial | ⏳ | |
| **Thermal** | TMU (Exynos) | exynos_tmu | ✅ | ⏳ | |

## Audio & Camera

| Component | Hardware | Driver | Mainline? | Status | Notes |
|---|---|---|---|---|---|
| **Audio** | Samsung ABox | Samsung ABox driver | ❌ not mainline | 🚫 | Requires Halium for audio |
| **Camera** | Samsung ISPP (5-camera system) | Exynos IS (proprietary) | ❌ | 🚫 | No path without Android HAL |

## P0 Hardware Goals (SSH-First Phase)

| Goal | Required Hardware | Status |
|---|---|---|
| Native kernel boot | CPU, RAM, eMMC | 🔄 Build ready, test pending |
| Serial/kernel log | UART (ttySAC0) | ⏳ Should work from init |
| USB networking | DWC3 + g_ether | ⏳ Config in kernel, needs test |
| SSH | USB networking | 🚫 Depends on USB networking |

---

## Notes

**Wi-Fi (SCSC/Shannon):** The Samsung LSI SCSC driver is GPL but not in mainline. It works in the Samsung downstream kernel. For mainline builds, it must be carried out-of-tree. The M13 uses `scsc_wifibt@119C0000`.

**Cellular modem:** The Shannon modem is entirely proprietary. Without Halium (Android HAL container), there is no path to voice calls or mobile data in native Linux. This is a P3 (future) goal.

**GPU:** panfrost supports Mali-G52 (Bifrost architecture) in mainline. For the Samsung downstream kernel, the proprietary Mali blob is included but disabled in the current validation build due to Clang 18 incompatibility. Enable with Android Clang r383902b.

**Audio (ABox):** Samsung's ABox audio subsystem is a massively complex proprietary audio DSP framework not present in mainline. Initial operation will be silent. Future options: Halium HAL bridge, or porting ABox to mainline (significant effort).
