from rich.align import Align
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.layout import Layout
from rich.console import Group
from rich import box
from core.config import Config, LayoutMode, AlignMode
from core.monitor import SystemSnapshot


WATERMARK = "[bold magenta]Made by .furrieb[/]"


class Renderer:
    def __init__(self, config: Config):
        self.cfg = config

    @staticmethod
    def _bar(percent: float, width: int = 20) -> Text:
        filled = min(int(percent / 100.0 * width), width)
        color = "green" if percent < 50 else ("yellow" if percent < 80 else "red")
        return Text("█" * filled + "░" * (width - filled), style=color)

    @staticmethod
    def _uptime(seconds: float) -> str:
        h, remainder = divmod(int(seconds), 3600)
        m, s = divmod(remainder, 60)
        return f"{h}h {m}m {s}s"

    def render_menu(self, selected: int) -> Panel:
        title = Text("PERFORMANCE MANAGER", style="bold cyan", justify="center")
        wm = Text("Made by .furrieb", style="bold magenta", justify="center")
        options = [
            ("1", "System Overview"),
            ("2", "CPU Monitor"),
            ("3", "GPU Monitor"),
            ("4", "RAM Monitor"),
            ("5", "Disk & Network"),
            ("6", "Settings"),
            ("0", "Exit"),
        ]
        table = Table(show_header=False, box=None, padding=(0, 2), expand=True)
        table.add_column(justify="center")
        for i, (key, label) in enumerate(options):
            if i == selected:
                row = Text(f"  > [{key}] {label}  ", style="bold white on blue")
            else:
                row = Text(f"    [{key}] {label}", style="dim")
            table.add_row(row)
        nav = Text("Up/Down Navigate | Enter Select | 0-6 Quick", style="dim", justify="center")
        return Panel(
            Group(Text(), Align.center(title), Align.center(wm), Text(), table, Text(), Align.center(nav), Text()),
            border_style="cyan", padding=(0, 2),
        )

    def _header(self, snap: SystemSnapshot) -> Text:
        fc = "green" if snap.fps > 30 else ("yellow" if snap.fps > 10 else "red")
        return Text.from_markup(
            f"  OS: [bold]{snap.os_name}[/] | Uptime: [bold]{self._uptime(snap.uptime)}[/] | FPS: [{fc}]{snap.fps:.0f}[/{fc}]"
        )

    def _cpu_panel(self, snap: SystemSnapshot, compact: bool = False) -> Panel:
        c = snap.cpu
        r = []
        r.append(Text(f" {c.name}", style="bold"))
        r.append(Text(f" Cores: {c.cores} | Threads: {c.threads}"))
        r.append(Text(f" Freq: {c.freq_current:.0f} / {c.freq_max:.0f} MHz"))
        if c.temp is not None:
            r.append(Text(f" Temp: {c.temp:.0f}°{self.cfg.temp_unit.value}"))
        r.append(Text())
        r.append(Text(" Total: ") + self._bar(c.percent_total) + Text(f" {c.percent_total:.1f}%", style="bold"))
        if not compact:
            r.append(Text())
            r.append(Text(" Per Core:", style="bold"))
            for i, p in enumerate(c.percent_per_core):
                r.append(Text(f"  C{i:<2}: ") + self._bar(p, 15) + Text(f" {p:.0f}%"))
        return Panel(Group(*r), title="[bold red]CPU[/]", border_style="red", padding=(0, 1))

    def _gpu_panel(self, snap: SystemSnapshot, compact: bool = False) -> Panel:
        g = snap.gpu
        if g is None:
            return Panel(Align.center(Text("GPU not detected", style="dim")), title="[bold green]GPU[/]", border_style="green", padding=(0, 1))
        r = []
        r.append(Text(f" {g.name}", style="bold"))
        if g.temp is not None:
            r.append(Text(f" Temp: {g.temp:.0f}°{self.cfg.temp_unit.value}"))
        if g.core_clock > 0:
            r.append(Text(f" Core Clock: {g.core_clock:.0f} MHz"))
        if g.mem_clock > 0:
            r.append(Text(f" Mem Clock:  {g.mem_clock:.0f} MHz"))
        if g.fan_speed > 0:
            r.append(Text(f" Fan Speed:  {g.fan_speed}%"))
        r.append(Text())
        r.append(Text(" Load: ") + self._bar(g.load) + Text(f" {g.load:.1f}%", style="bold"))
        if g.memory_total > 0:
            vp = (g.memory_used / g.memory_total * 100.0) if g.memory_total > 0 else 0.0
            r.append(Text(" VRAM: ") + self._bar(vp) + Text(f" {g.memory_used:.0f}/{g.memory_total:.0f} MB", style="bold"))
            if not compact:
                r.append(Text(f"\n Free: {g.memory_free:.0f} MB", style="dim"))
        else:
            r.append(Text(" VRAM: N/A (use WMI fallback)", style="dim"))
        return Panel(Group(*r), title="[bold green]GPU[/]", border_style="green", padding=(0, 1))

    def _ram_panel(self, snap: SystemSnapshot, compact: bool = False) -> Panel:
        m = snap.ram
        r = []
        r.append(Text(" RAM:  ") + self._bar(m.percent) + Text(f" {m.used:.1f}/{m.total:.1f} GB ({m.percent:.0f}%)", style="bold"))
        if not compact:
            r.append(Text(f" Available: {m.available:.1f} GB", style="dim"))
        r.append(Text())
        if m.swap_total > 0:
            r.append(Text(" Swap: ") + self._bar(m.swap_percent, 15) + Text(f" {m.swap_used:.1f}/{m.swap_total:.1f} GB ({m.swap_percent:.0f}%)", style="bold"))
        else:
            r.append(Text(" Swap: N/A", style="dim"))
        return Panel(Group(*r), title="[bold yellow]RAM[/]", border_style="yellow", padding=(0, 1))

    def _disk_panel(self, snap: SystemSnapshot, compact: bool = False) -> Panel:
        t = Table(box=box.SIMPLE, show_header=True, expand=True, padding=0, header_style="bold")
        t.add_column("Drive")
        t.add_column("Mount")
        if not compact:
            t.add_column("FS")
        t.add_column("Used/Total", justify="right")
        t.add_column("Use%", justify="right")
        for d in snap.disks:
            s = "red" if d.percent > 90 else ("yellow" if d.percent > 70 else "green")
            row = [d.device, d.mountpoint]
            if not compact:
                row.append(d.fstype)
            row += [f"{d.used:.1f}/{d.total:.1f}G", Text(f"{d.percent}%", style=s)]
            t.add_row(*row)
        return Panel(t, title="[bold blue]Disks[/]", border_style="blue", padding=(0, 1))

    def _net_panel(self, snap: SystemSnapshot) -> Panel:
        n = snap.network
        r = []
        r.append(Text(f" Up:   {n.speed_up:.2f} MB/s", style="bold green"))
        r.append(Text(f" Down: {n.speed_down:.2f} MB/s", style="bold cyan"))
        r.append(Text())
        r.append(Text(f" Total Sent: {n.bytes_sent:.1f} MB", style="dim"))
        r.append(Text(f" Total Recv: {n.bytes_recv:.1f} MB", style="dim"))
        r.append(Text(f" Connections: {n.connections}", style="dim"))
        return Panel(Group(*r), title="[bold magenta]Network[/]", border_style="magenta", padding=(0, 1))

    def render_overview(self, snap: SystemSnapshot):
        hdr = Align.center(self._header(snap))
        ftr = Align.center(Text("Esc - Back to Menu", style="dim"))
        if self.cfg.layout == LayoutMode.FULL:
            return self._overview_full(snap, hdr, ftr)
        return self._overview_compact(snap, hdr, ftr)

    def _overview_full(self, snap: SystemSnapshot, hdr, ftr) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="hdr", size=2),
            Layout(name="row1"),
            Layout(name="row2"),
            Layout(name="ftr", size=1),
        )
        layout["hdr"].update(hdr)
        layout["ftr"].update(ftr)
        layout["row1"].split_row(
            Layout(self._cpu_panel(snap, compact=True), name="cpu"),
            Layout(self._gpu_panel(snap, compact=True), name="gpu"),
        )
        layout["row2"].split_row(
            Layout(self._ram_panel(snap), name="ram"),
            Layout(self._disk_panel(snap, compact=True), name="disk"),
            Layout(self._net_panel(snap), name="net"),
        )
        return layout

    def _overview_compact(self, snap: SystemSnapshot, hdr, ftr) -> Group:
        r = []
        c = snap.cpu
        r.append(Text(" CPU:  ") + self._bar(c.percent_total, 30) + Text(f" {c.percent_total:.0f}%  {c.freq_current:.0f}MHz", style="bold"))
        if c.temp is not None:
            r.append(Text(f"       Temp: {c.temp:.0f}°{self.cfg.temp_unit.value}", style="dim"))
        g = snap.gpu
        if g:
            vp = (g.memory_used / g.memory_total * 100.0) if g.memory_total > 0 else 0.0
            r.append(Text(" GPU:  ") + self._bar(g.load, 30) + Text(f" {g.load:.0f}%", style="bold"))
            if g.temp is not None:
                r.append(Text(f"       Temp: {g.temp:.0f}°{self.cfg.temp_unit.value}", style="dim"))
            if g.core_clock > 0:
                r.append(Text(f"       Core: {g.core_clock:.0f} MHz | Mem: {g.mem_clock:.0f} MHz", style="dim"))
            if g.memory_total > 0:
                r.append(Text(" VRAM: ") + self._bar(vp, 30) + Text(f" {vp:.0f}%", style="bold"))
        else:
            r.append(Text(" GPU:  not detected", style="dim"))
        m = snap.ram
        r.append(Text(" RAM:  ") + self._bar(m.percent, 30) + Text(f" {m.used:.1f}/{m.total:.1f} GB", style="bold"))
        n = snap.network
        r.append(Text(f" NET:  Up {n.speed_up:.1f} MB/s | Down {n.speed_down:.1f} MB/s", style="bold"))
        for d in snap.disks:
            s = "red" if d.percent > 90 else ("yellow" if d.percent > 70 else "green")
            r.append(Text(f" {d.mountpoint} ") + self._bar(d.percent, 20) + Text(f" {d.percent}%", style=s))
        return Group(hdr, Panel(Group(*r), title=WATERMARK, border_style="cyan", padding=(1, 2)), ftr)

    def render_cpu(self, snap: SystemSnapshot) -> Group:
        return Group(Align.center(self._header(snap)), self._cpu_panel(snap), Align.center(Text("Esc - Back", style="dim")))

    def render_gpu(self, snap: SystemSnapshot) -> Group:
        return Group(Align.center(self._header(snap)), self._gpu_panel(snap), Align.center(Text("Esc - Back", style="dim")))

    def render_ram(self, snap: SystemSnapshot) -> Group:
        return Group(Align.center(self._header(snap)), self._ram_panel(snap), Align.center(Text("Esc - Back", style="dim")))

    def render_disk_net(self, snap: SystemSnapshot) -> Group:
        layout = Layout()
        layout.split_column(
            Layout(self._disk_panel(snap), name="disk"),
            Layout(self._net_panel(snap), name="net"),
        )
        return Group(Align.center(self._header(snap)), layout, Align.center(Text("Esc - Back", style="dim")))

    def render_settings(self, config: Config, selected: int) -> Panel:
        opts = [
            ("Refresh Rate", f"{config.refresh_rate}s"),
            ("Layout Mode", config.layout.value.upper()),
            ("Temperature Unit", f"°{config.temp_unit.value}"),
            ("Display Alignment", config.align.value.upper()),
            ("Save Settings", ""),
            ("Back", ""),
        ]
        table = Table(show_header=False, box=None, padding=(0, 2), expand=True)
        table.add_column(justify="center")
        for i, (name, val) in enumerate(opts):
            txt = f"  {name}" + (f": {val}" if val else "")
            if i == selected:
                row = Text(f" >{txt}", style="bold white on blue")
            else:
                row = Text(f"  {txt}")
            table.add_row(row)
        nav = Text("Left/Right Change | Enter Select | Esc Back", style="dim", justify="center")
        return Panel(
            Group(Text(), Align.center(Text("SETTINGS", style="bold cyan")), Align.center(Text.from_markup(WATERMARK)), Text(), table, Text(), Align.center(nav), Text()),
            border_style="cyan", padding=(0, 2),
        )
