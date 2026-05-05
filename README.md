# syspulse

💜 **Real-time system monitoring dashboard in your terminal** — CPU, RAM, Disk, Network, Docker & more.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS-lightgrey.svg)

## Features

- 🖥️ **Full Dashboard** — Real-time CPU, RAM, Disk & Network in a single live view
- ⚡ **CPU** — Per-core usage with colorful bar charts
- 🧠 **Memory** — Detailed RAM & swap breakdown
- 💾 **Disk** — Mount points, usage bars & I/O counters
- 🌐 **Network** — Per-interface traffic with live speed calculation
- 📊 **Processes** — Top resource-consuming processes (`--top N`)
- 🔌 **Ports** — Listening TCP ports with process names
- 🐳 **Docker** — Container status with CPU/RAM stats
- 📤 **Export** — JSON system reports for scripting & automation

## Installation

```bash
pip install git+https://github.com/zehedisodef1-oss/syspulse.git
```

Or clone and install locally:

```bash
git clone https://github.com/zehedisodef1-oss/syspulse.git
cd syspulse
pip install .
```

### Dependencies

- [psutil](https://github.com/giampaolo/psutil) — System & process utilities
- [Rich](https://github.com/Textualize/rich) — Beautiful terminal formatting

## Usage

```bash
# Full live dashboard (auto-refreshes every second)
syspulse

# Individual modules
syspulse cpu          # CPU usage per core
syspulse mem          # Memory (RAM + Swap) details
syspulse disk         # Disk usage & I/O
syspulse net          # Network traffic with live speed
syspulse proc         # Top 10 processes by CPU
syspulse proc --top 20   # Top 20 processes
syspulse ports        # Open/listening ports
syspulse docker       # Docker container status

# Export system report
syspulse export                       # JSON report with timestamp filename
syspulse export --output report.json  # Custom filename
syspulse export --format json         # Explicit format
```

## Screenshots

### Full Dashboard
```
┌───────────────────── syspulse — System Dashboard ─────────────────────┐
│  2026-05-05 18:30:00  |  hostname: myserver                           │
├─────────────────────────────┬──────────────────────────────────────────┤
│  CPU Usage                  │  Disk Usage & I/O                        │
│  Core 0  ████████████░░░ 40.5%  │  /     ████████░░░░░░ 62.3%  ext4    │
│  Core 1  ██████░░░░░░░░ 20.1%  │  /home ██░░░░░░░░░░░ 15.0%  ext4    │
│  Core 2  ██████████████ 50.2%  │                                          │
│  Overall ████████░░░░░░ 36.9%  │                                          │
├─────────────────────────────┼──────────────────────────────────────────┤
│  Memory Usage               │  Network Traffic                         │
│  RAM   ████████░░░░░░ 60.2%  │  eth0  ↑ 1.2 GB  ↓ 3.4 GB              │
│  Swap  ██░░░░░░░░░░░ 12.0%  │  wlan0 ↑ 450 MB ↓ 1.1 GB               │
└─────────────────────────────┴──────────────────────────────────────────┘
```

## Why syspulse?

- **Zero config** — Works out of the box, no setup required
- **Beautiful** — Rich-powered colorful terminal UI
- **Fast** — Minimal overhead, instant feedback
- **Scriptable** — Export JSON reports for automation
- **Docker-aware** — Container stats alongside system metrics

## Requirements

- Python 3.8+
- Linux or macOS
- Docker (optional — for container monitoring)

## License

MIT License — see [LICENSE](LICENSE) for details.

---

💜 Made with [Rich](https://github.com/Textualize/rich) & [psutil](https://github.com/giampaolo/psutil)
