import time
import msvcrt
from enum import Enum, auto
from rich.live import Live
from rich.console import Console
from core.config import Config, LayoutMode, TempUnit, AlignMode
from core.monitor import SystemMonitor
from core.ui import Renderer


class State(Enum):
    MENU = auto()
    OVERVIEW = auto()
    CPU = auto()
    GPU = auto()
    RAM = auto()
    DISK_NET = auto()
    SETTINGS = auto()


_MENU = [State.OVERVIEW, State.CPU, State.GPU, State.RAM, State.DISK_NET, State.SETTINGS, None]
_SET_KEYS = ["refresh_rate", "layout", "temp_unit", "align", "save", "back"]
_RATES = [0.25, 0.5, 1.0, 2.0]
_LAYOUTS = list(LayoutMode)
_TEMPS = list(TempUnit)
_ALIGNS = list(AlignMode)


class App:
    def __init__(self):
        self.cfg = Config.load()
        self.mon = SystemMonitor()
        self.ui = Renderer(self.cfg)
        self.con = Console()
        self.state = State.MENU
        self.mi = 0
        self.si = 0
        self._run = True

    def _key(self) -> str:
        if not msvcrt.kbhit():
            return ""
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            ch = msvcrt.getwch()
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(ch, "")
        if ch == "\r":
            return "enter"
        if ch == "\x1b":
            return "esc"
        if ch == "q":
            return "esc"
        return ch.lower()

    def _menu(self, k: str):
        n = len(_MENU)
        if k == "up":
            self.mi = (self.mi - 1) % n
        elif k == "down":
            self.mi = (self.mi + 1) % n
        elif k == "enter":
            c = _MENU[self.mi]
            if c is None:
                self._run = False
            else:
                self.state = c
        elif k.isdigit():
            idx = 6 if k == "0" else int(k) - 1
            if 0 <= idx < n:
                c = _MENU[idx]
                if c is None:
                    self._run = False
                else:
                    self.state = c

    def _settings(self, k: str):
        n = len(_SET_KEYS)
        if k in ("up", "down"):
            self.si = (self.si + (1 if k == "down" else -1)) % n
        elif k in ("left", "right"):
            d = 1 if k == "right" else -1
            opt = _SET_KEYS[self.si]
            if opt == "refresh_rate":
                i = _RATES.index(self.cfg.refresh_rate) if self.cfg.refresh_rate in _RATES else 2
                self.cfg.refresh_rate = _RATES[(i + d) % len(_RATES)]
            elif opt == "layout":
                i = _LAYOUTS.index(self.cfg.layout)
                self.cfg.layout = _LAYOUTS[(i + d) % len(_LAYOUTS)]
            elif opt == "temp_unit":
                i = _TEMPS.index(self.cfg.temp_unit)
                self.cfg.temp_unit = _TEMPS[(i + d) % len(_TEMPS)]
            elif opt == "align":
                i = _ALIGNS.index(self.cfg.align)
                self.cfg.align = _ALIGNS[(i + d) % len(_ALIGNS)]
        elif k == "enter":
            opt = _SET_KEYS[self.si]
            if opt == "save":
                self.cfg.save()
            elif opt == "back":
                self.state = State.MENU

    def _view(self, k: str):
        if k == "esc":
            self.state = State.MENU
            self.mi = 0

    def _input(self, k: str):
        if self.state == State.MENU:
            self._menu(k)
        elif self.state == State.SETTINGS:
            self._settings(k)
        else:
            self._view(k)

    def _render(self):
        if self.state == State.MENU:
            return self.ui.render_menu(self.mi)
        if self.state == State.SETTINGS:
            return self.ui.render_settings(self.cfg, self.si)
        snap = self.mon.snapshot(self.cfg.temp_unit.value)
        return {
            State.OVERVIEW: self.ui.render_overview,
            State.CPU: self.ui.render_cpu,
            State.GPU: self.ui.render_gpu,
            State.RAM: self.ui.render_ram,
            State.DISK_NET: self.ui.render_disk_net,
        }[self.state](snap)

    def run(self):
        with Live(console=self.con, screen=True) as live:
            live.update(self._render())
            last = time.time()
            while self._run:
                k = self._key()
                if k:
                    self._input(k)
                    if not self._run:
                        break
                    live.update(self._render())
                    last = time.time()
                    continue
                if self.state not in (State.MENU, State.SETTINGS):
                    now = time.time()
                    if now - last >= self.cfg.refresh_rate:
                        live.update(self._render())
                        last = now
                time.sleep(0.03)
