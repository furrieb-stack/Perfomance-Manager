from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path


class LayoutMode(Enum):
    FULL = "full"
    COMPACT = "compact"


class TempUnit(Enum):
    CELSIUS = "C"
    FAHRENHEIT = "F"


class AlignMode(Enum):
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


@dataclass
class Config:
    refresh_rate: float = 1.0
    layout: LayoutMode = LayoutMode.FULL
    temp_unit: TempUnit = TempUnit.CELSIUS
    align: AlignMode = AlignMode.CENTER
    _path: Path = field(default_factory=lambda: Path.home() / ".perfman_cfg.json")

    def save(self):
        data = {
            "refresh_rate": self.refresh_rate,
            "layout": self.layout.value,
            "temp_unit": self.temp_unit.value,
            "align": self.align.value,
        }
        try:
            self._path.write_text(json.dumps(data, indent=2))
        except Exception:
            pass

    @classmethod
    def load(cls) -> "Config":
        cfg = cls()
        try:
            if cfg._path.exists():
                data = json.loads(cfg._path.read_text())
                cfg.refresh_rate = data.get("refresh_rate", 1.0)
                cfg.layout = LayoutMode(data.get("layout", "full"))
                cfg.temp_unit = TempUnit(data.get("temp_unit", "C"))
                cfg.align = AlignMode(data.get("align", "center"))
        except Exception:
            pass
        return cfg
