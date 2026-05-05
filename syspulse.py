#!/usr/bin/env python3
"""
syspulse — Real-time system monitoring dashboard in your terminal.

Usage:
    syspulse          Full dashboard (live)
    syspulse cpu      CPU usage per core
    syspulse mem      Memory details
    syspulse disk     Disk usage & I/O
    syspulse net      Network traffic
    syspulse proc     Top processes
    syspulse ports    Open ports & processes
    syspulse docker   Docker container status
    syspulse export   Export report to file
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime

import psutil
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.layout import Layout
from rich.text import Text
from rich.progress_bar import ProgressBar
from rich.columns import Columns
from rich import box

console = Console()

# ─── Helpers ────────────────────────────────────────────────────────────────

def bar_chart(label, value, total, width=30, color="green"):
    """Return a Rich Text bar chart."""
    pct = value / total if total > 0 else 0
    filled = int(pct * width)
    bar = "█" * filled + "░" * (width - filled)
    pct_str = f"{pct * 100:.1f}%"
    val_str = f"{value:.1f}/{total:.1f}" if total < 1024 else f"{value/1024:.1f}/{total/1024:.1f}"
    return Text(f" {label:12s} {bar} {pct_str:>7s}  ({val_str})", style=color)


def color_for_pct(pct):
    if pct < 50:
        return "green"
    elif pct < 80:
        return "yellow"
    return "red"


def bytes_to_human(n):
    """Convert bytes to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


# ─── CPU ────────────────────────────────────────────────────────────────────

def cpu_panel():
    table = Table(title="CPU Usage", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("Core", style="cyan", width=8)
    table.add_column("Usage", width=40)
    table.add_column("%", justify="right", width=8)

    percents = psutil.cpu_percent(percpu=True)
    for i, pct in enumerate(percents):
        color = color_for_pct(pct)
        filled = int(pct / 100 * 30)
        bar = "█" * filled + "░" * (30 - filled)
        table.add_row(f"Core {i}", f"[{color}]{bar}[/{color}]", f"{pct:.1f}%")

    overall = sum(percents) / len(percents)
    table.add_row("─" * 8, "─" * 30, "─" * 8)
    color = color_for_pct(overall)
    table.add_row("[bold]Overall[/bold]", f"[bold {color}]{'█' * int(overall/100*30)}{'░' * (30 - int(overall/100*30))}[/bold {color}]", f"[bold]{overall:.1f}%[/bold]")

    freq = psutil.cpu_freq()
    freq_str = f" @ {freq.current:.0f}MHz" if freq else ""
    table.caption = f"CPU Count: {psutil.cpu_count()} | Freq{freq_str}"
    return table


# ─── Memory ─────────────────────────────────────────────────────────────────

def mem_panel():
    table = Table(title="Memory Usage", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("Type", style="cyan", width=12)
    table.add_column("Bar", width=40)
    table.add_column("Used", justify="right", width=12)
    table.add_column("Total", justify="right", width=12)
    table.add_column("%", justify="right", width=8)

    # RAM
    mem = psutil.virtual_memory()
    color = color_for_pct(mem.percent)
    filled = int(mem.percent / 100 * 30)
    bar = "█" * filled + "░" * (30 - filled)
    table.add_row("RAM", f"[{color}]{bar}[/{color}]",
                   bytes_to_human(mem.used), bytes_to_human(mem.total),
                   f"{mem.percent:.1f}%")

    # Swap
    swap = psutil.swap_memory()
    color = color_for_pct(swap.percent)
    filled = int(swap.percent / 100 * 30)
    bar = "█" * filled + "░" * (30 - filled)
    table.add_row("Swap", f"[{color}]{bar}[/{color}]",
                   bytes_to_human(swap.used), bytes_to_human(swap.total),
                   f"{swap.percent:.1f}%")

    table.add_section()
    table.add_row("Available", "", bytes_to_human(mem.available), "", "")
    table.add_row("Buffers", "", bytes_to_human(mem.buffers if hasattr(mem, 'buffers') else 0), "", "")
    table.add_row("Cached", "", bytes_to_human(mem.cached if hasattr(mem, 'cached') else 0), "", "")

    return table


# ─── Disk ───────────────────────────────────────────────────────────────────

def disk_panel():
    table = Table(title="Disk Usage & I/O", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("Mount", style="cyan", width=18)
    table.add_column("Bar", width=30)
    table.add_column("Used", justify="right", width=10)
    table.add_column("Total", justify="right", width=10)
    table.add_column("%", justify="right", width=7)
    table.add_column("FS", style="dim", width=8)

    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            color = color_for_pct(usage.percent)
            filled = int(usage.percent / 100 * 25)
            bar = "█" * filled + "░" * (25 - filled)
            table.add_row(
                part.mountpoint[:18],
                f"[{color}]{bar}[/{color}]",
                bytes_to_human(usage.used),
                bytes_to_human(usage.total),
                f"{usage.percent:.1f}%",
                part.fstype or "",
            )
        except PermissionError:
            pass

    # I/O counters
    try:
        io = psutil.disk_io_counters()
        if io:
            table.add_section()
            table.add_row("[bold]I/O Total[/bold]", "", "", "", "", "")
            table.add_row("  Read", "", bytes_to_human(io.read_bytes), "", "", "")
            table.add_row("  Write", "", bytes_to_human(io.write_bytes), "", "", "")
    except Exception:
        pass

    return table


# ─── Network ────────────────────────────────────────────────────────────────

def net_panel():
    table = Table(title="Network Traffic", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("Interface", style="cyan", width=16)
    table.add_column("Sent", justify="right", width=14)
    table.add_column("Recv", justify="right", width=14)
    table.add_column("Speed ↑", justify="right", width=14)
    table.add_column("Speed ↓", justify="right", width=14)

    counters = psutil.net_io_counters(pernic=True)
    prev = {}
    for name, c in counters.items():
        prev[name] = (c.bytes_sent, c.bytes_recv, time.time())

    # First snapshot
    time.sleep(1.0)

    counters2 = psutil.net_io_counters(pernic=True)
    for name, c in counters2.items():
        if name in prev:
            old_sent, old_recv, old_t = prev[name]
            dt = time.time() - old_t if old_t else 1
            up_speed = (c.bytes_sent - old_sent) / dt
            down_speed = (c.bytes_recv - old_recv) / dt
        else:
            up_speed = 0
            down_speed = 0

        table.add_row(
            name[:16],
            bytes_to_human(c.bytes_sent),
            bytes_to_human(c.bytes_recv),
            f"{bytes_to_human(up_speed)}/s",
            f"{bytes_to_human(down_speed)}/s",
        )

    return table


# ─── Processes ──────────────────────────────────────────────────────────────

def proc_panel(top_n=10):
    table = Table(title=f"Top {top_n} Processes", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("PID", style="cyan", width=8)
    table.add_column("Name", width=20)
    table.add_column("CPU%", justify="right", width=8)
    table.add_column("MEM%", justify="right", width=8)
    table.add_column("RSS", justify="right", width=12)
    table.add_column("Status", width=8)

    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "memory_info", "status"]):
        try:
            info = p.info
            procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    procs.sort(key=lambda x: x["cpu_percent"] or 0, reverse=True)

    for p in procs[:top_n]:
        cpu_pct = p["cpu_percent"] or 0
        mem_pct = p["memory_percent"] or 0
        rss = p["memory_info"].rss if p["memory_info"] else 0
        status = p["status"] or ""
        color = color_for_pct(cpu_pct)
        table.add_row(
            str(p["pid"]),
            (p["name"] or "")[:20],
            f"[{color}]{cpu_pct:.1f}%[/{color}]",
            f"{mem_pct:.1f}%",
            bytes_to_human(rss),
            status,
        )

    return table


# ─── Ports ──────────────────────────────────────────────────────────────────

def ports_panel():
    table = Table(title="Open Ports & Connections", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("Proto", style="cyan", width=6)
    table.add_column("Local Address", width=24)
    table.add_column("Remote Address", width=24)
    table.add_column("State", width=16)
    table.add_column("PID", width=8)
    table.add_column("Process", width=16)

    connections = psutil.net_connections(kind="inet")
    listening = [c for c in connections if c.status == "LISTEN"]
    listening.sort(key=lambda c: c.laddr.port if c.laddr else 0)

    for conn in listening[:30]:
        addr = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "N/A"
        pid = str(conn.pid) if conn.pid else "-"
        pname = ""
        if conn.pid:
            try:
                pname = psutil.Process(conn.pid).name()[:16]
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pname = "?"

        table.add_row(
            "TCP",
            addr,
            "*:*",
            "LISTEN",
            pid,
            pname,
        )

    return table


# ─── Docker ─────────────────────────────────────────────────────────────────

def docker_panel():
    table = Table(title="Docker Containers", box=box.ROUNDED, title_style="bold magenta")
    table.add_column("Name", style="cyan", width=22)
    table.add_column("Image", width=24)
    table.add_column("Status", width=12)
    table.add_column("State", width=10)
    table.add_column("CPU%", justify="right", width=8)
    table.add_column("MEM", justify="right", width=10)

    try:
        result = subprocess.run(
            ["docker", "ps", "-a", "--format", "{{.Names}}|{{.Image}}|{{.Status}}|{{.State}}"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            return Panel("Docker not available or not running", style="yellow")

        containers = []
        for line in result.stdout.strip().split("\n"):
            if line:
                parts = line.split("|")
                if len(parts) == 4:
                    containers.append(parts)

        if not containers:
            return Panel("No containers found", style="yellow")

        for name, image, status, state in containers:
            state_color = "green" if state == "running" else "red"
            # Try to get stats for running containers
            cpu_str = "-"
            mem_str = "-"
            if state == "running":
                try:
                    stats = subprocess.run(
                        ["docker", "stats", name, "--no-stream", "--format",
                         "{{.CPUPerc}}|{{.MemUsage}}"],
                        capture_output=True, text=True, timeout=5,
                    )
                    if stats.returncode == 0 and stats.stdout.strip():
                        s = stats.stdout.strip().split("|")
                        if len(s) == 2:
                            cpu_str = s[0].replace("%", "")
                            mem_str = s[1].split("/")[0].strip()
                except Exception:
                    pass

            table.add_row(
                name[:22],
                image[:24],
                status[:12],
                f"[{state_color}]{state}[/{state_color}]",
                cpu_str,
                mem_str,
            )

        return table

    except FileNotFoundError:
        return Panel("Docker is not installed", style="yellow")
    except subprocess.TimeoutExpired:
        return Panel("Docker command timed out", style="yellow")


# ─── Full Dashboard ─────────────────────────────────────────────────────────

def dashboard():
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body"),
    )
    layout["body"].split_row(
        Layout(name="left"),
        Layout(name="right"),
    )
    layout["left"].split_column(
        Layout(name="cpu"),
        Layout(name="mem"),
    )
    layout["right"].split_column(
        Layout(name="disk"),
        Layout(name="net"),
    )

    def generate():
        header = Panel(
            Text(f"  syspulse — System Dashboard  |  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  hostname: {os.uname().nodename}", justify="center"),
            style="bold magenta on black",
        )
        layout["header"].update(header)
        layout["cpu"].update(Panel(cpu_panel(), border_style="blue"))
        layout["mem"].update(Panel(mem_panel(), border_style="blue"))
        layout["disk"].update(Panel(disk_panel(), border_style="blue"))
        layout["net"].update(Panel(net_panel(), border_style="blue"))
        return layout

    with Live(generate(), console=console, refresh_per_second=1) as live:
        while True:
            time.sleep(1)
            live.update(generate())


# ─── Export ─────────────────────────────────────────────────────────────────

def export_report(fmt="json", output=None):
    report = {
        "timestamp": datetime.now().isoformat(),
        "hostname": os.uname().nodename,
        "platform": sys.platform,
        "cpu": {
            "count": psutil.cpu_count(),
            "percent_per_core": psutil.cpu_percent(percpu=True),
            "percent_overall": psutil.cpu_percent(),
            "freq": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
        },
        "memory": {
            "total": psutil.virtual_memory().total,
            "available": psutil.virtual_memory().available,
            "used": psutil.virtual_memory().used,
            "percent": psutil.virtual_memory().percent,
            "swap_total": psutil.swap_memory().total,
            "swap_used": psutil.swap_memory().used,
            "swap_percent": psutil.swap_memory().percent,
        },
        "disks": [],
        "network": {},
        "top_processes": [],
    }

    for part in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(part.mountpoint)
            report["disks"].append({
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total": u.total,
                "used": u.used,
                "percent": u.percent,
            })
        except PermissionError:
            pass

    net = psutil.net_io_counters()
    report["network"] = {
        "bytes_sent": net.bytes_sent,
        "bytes_recv": net.bytes_recv,
    }

    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = p.info
            report["top_processes"].append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    report["top_processes"].sort(key=lambda x: x["cpu_percent"] or 0, reverse=True)
    report["top_processes"] = report["top_processes"][:20]

    if fmt == "json":
        if not output:
            output = f"syspulse-report-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        with open(output, "w") as f:
            json.dump(report, f, indent=2)
        console.print(f"[green]✓ Report exported to {output}[/green]")
    else:
        console.print("[red]Only JSON format is supported currently.[/red]")


# ─── CLI ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="syspulse",
        description="💜 Real-time system monitoring dashboard in your terminal",
    )
    parser.add_argument("command", nargs="?", default=None,
                        choices=["cpu", "mem", "disk", "net", "proc", "ports", "docker", "export"],
                        help="Command to run")
    parser.add_argument("--top", type=int, default=10, help="Number of top processes to show")
    parser.add_argument("--format", dest="format", default="json", help="Export format (json)")
    parser.add_argument("--output", default=None, help="Output file for export")

    args = parser.parse_args()

    if args.command is None:
        console.print("[bold magenta]💜 syspulse — Starting dashboard... (Ctrl+C to exit)[/bold magenta]")
        try:
            dashboard()
        except KeyboardInterrupt:
            console.print("\n[dim]Goodbye! 👋[/dim]")
    elif args.command == "cpu":
        console.print(cpu_panel())
    elif args.command == "mem":
        console.print(mem_panel())
    elif args.command == "disk":
        console.print(disk_panel())
    elif args.command == "net":
        console.print(net_panel())
    elif args.command == "proc":
        console.print(proc_panel(top_n=args.top))
    elif args.command == "ports":
        console.print(ports_panel())
    elif args.command == "docker":
        console.print(docker_panel())
    elif args.command == "export":
        export_report(fmt=args.format, output=args.output)


if __name__ == "__main__":
    main()
