<div align="center">

# ⚡ PERFORMANCE MANAGER

```
 ██████╗ ██████╗ ███████╗ █████╗ ███╗   ██╗███████╗███████╗████████╗██╗   ██╗██╗
 ██╔══██╗██╔══██╗██╔════╝██╔══██╗████╗  ██║██╔════╝██╔════╝╚══██╔══╝██║   ██║██║
 ██████╔╝██████╔╝█████╗  ███████║██╔██╗ ██║█████╗  ███████╗   ██║   ██║   ██║██║
 ██╔═══╝ ██╔══██╗██╔══╝  ██╔══██║██║╚██╗██║██╔══╝  ╚══════╝   ██║   ██║   ██║██║
 ██║     ██║  ██║███████╗██║  ██║██║ ╚████║███████╗███████╗   ██║   ╚██████╔╝██║
 ╚═╝     ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝╚══════╝   ╚═╝    ╚═════╝ ╚═╝
```

### Interactive PC performance monitor for your terminal

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://microsoft.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**Real-time** monitoring · **FPS tracking** · **NVIDIA + AMD GPU** · **Persistent settings**

<br>

> 🖤 **Made by .furrieb**

</div>

---

## 🎯 Features

| Module | What it shows |
|--------|---------------|
| 🔴 **CPU** | Total/per-core usage, frequency, temperature, cores/threads |
| 🟢 **GPU** | Load, VRAM, temperature, core/mem clock, fan speed |
| 🟡 **RAM** | Usage, swap, available |
| 🔵 **Disks** | Partitions, FS, used/free, % |
| 🟣 **Network** | Up/down speed, traffic, connections |
| ⚡ **FPS** | Real-time UI render FPS |

---

## 🖥️ GPU Support

| Vendor | Method | Data |
|--------|--------|------|
| NVIDIA | `GPUtil` | Name, load, VRAM, temperature |
| AMD | `pyadl` (ADL SDK) | Name, load, temperature, clocks, fan |
| AMD / Any | WMI + Perf Counters | Name, VRAM, load (fallback) |

Data from different backends is **merged** — if pyadl can't read sensors, load is pulled from Windows GPU Performance Counters.

---

## 🚀 Installation

```bash
git clone https://github.com/your-repo/Perfomance-Manager.git
cd Perfomance-Manager
pip install -r requirements.txt
```

### Dependencies

```
psutil    → CPU, RAM, Disk, Network
rich      → TUI rendering
GPUtil    → NVIDIA GPU
pyadl     → AMD GPU (ADL)
```

---

## ▶️ Usage

```bash
python main.py
```

---

## 🎮 Controls

| Key | Action |
|-----|--------|
| `↑` / `↓` | Navigate menu |
| `Enter` | Select |
| `0` — `6` | Quick jump |
| `←` / `→` | Change setting |
| `Esc` / `q` | Back / Exit |

---

## ⚙️ Settings

Saved to `~/.perfman_cfg.json`

| Setting | Values | Default |
|---------|--------|---------|
| Refresh Rate | `0.25s`, `0.5s`, `1.0s`, `2.0s` | `1.0s` |
| Layout Mode | `FULL`, `COMPACT` | `FULL` |
| Temperature Unit | `°C`, `°F` | `°C` |
| Display Alignment | `LEFT`, `CENTER`, `RIGHT` | `CENTER` |

---

## 📂 Project Structure

```
Perfomance-Manager/
├── main.py              ← Entry point
├── requirements.txt     ← Dependencies
└── core/
    ├── __init__.py
    ├── config.py        ← Settings + save/load
    ├── monitor.py       ← System data collection
    ├── ui.py            ← Rich TUI rendering
    └── app.py           ← Main loop + input handling
```

---

## 🎨 Previews

```
┌──────────────────────────────────────────────────┐
│             PERFORMANCE MANAGER                  │
│            Made by .furrieb                      │
│                                                  │
│    > [1] System Overview                         │
│      [2] CPU Monitor                             │
│      [3] GPU Monitor                             │
│      [4] RAM Monitor                             │
│      [5] Disk & Network                          │
│      [6] Settings                                │
│      [0] Exit                                    │
│                                                  │
│  Up/Down Navigate | Enter Select | 0-6 Quick     │
└──────────────────────────────────────────────────┘
```

```
┌─────────── CPU ───────────┐  ┌─────────── GPU ───────────┐
│ AMD Ryzen 5 5600X         │  │ AMD Radeon RX 6600        │
│ Cores: 6 | Threads: 12    │  │ Temp: 45°C                │
│ Freq: 3700 / 4600 MHz     │  │                           │
│ Temp: 52°C                │  │ Load: ████░░░░░░ 42.3%    │
│                           │  │ VRAM: ██░░░░░░░░ 28.0%    │
│ Total: ██████░░░░ 62.5%   │  └───────────────────────────┘
│ Per Core:                 │
│  C0: ████░░ 40%           │  ┌─── RAM ───┐ ┌─ Disks ─┐
│  C1: ██████ 75%           │  │ 67.2%     │ │ C: 45%  │
│  C2: ██░░░░ 20%           │  │ Swap: 0%  │ │ D: 72%  │
└───────────────────────────┘  └───────────┘ └─────────┘
```

---

<div align="center">

### 🔥 Performance Manager — because `htop` is boring

**Made by .furrieb** 🖤

</div>
