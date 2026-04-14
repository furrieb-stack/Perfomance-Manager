import psutil
import subprocess
import time
import platform
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CPUInfo:
    name: str = ""
    cores: int = 0
    threads: int = 0
    freq_current: float = 0.0
    freq_max: float = 0.0
    percent_total: float = 0.0
    percent_per_core: list[float] = field(default_factory=list)
    temp: Optional[float] = None


@dataclass
class GPUInfo:
    name: str = ""
    load: float = 0.0
    memory_total: float = 0.0
    memory_used: float = 0.0
    memory_free: float = 0.0
    temp: Optional[float] = None
    core_clock: float = 0.0
    mem_clock: float = 0.0
    fan_speed: int = 0


@dataclass
class RAMInfo:
    total: float = 0.0
    available: float = 0.0
    used: float = 0.0
    percent: float = 0.0
    swap_total: float = 0.0
    swap_used: float = 0.0
    swap_percent: float = 0.0


@dataclass
class DiskInfo:
    device: str = ""
    mountpoint: str = ""
    fstype: str = ""
    total: float = 0.0
    used: float = 0.0
    free: float = 0.0
    percent: float = 0.0


@dataclass
class NetworkInfo:
    bytes_sent: float = 0.0
    bytes_recv: float = 0.0
    packets_sent: int = 0
    packets_recv: int = 0
    connections: int = 0
    speed_up: float = 0.0
    speed_down: float = 0.0


@dataclass
class SystemSnapshot:
    cpu: CPUInfo = field(default_factory=CPUInfo)
    gpu: Optional[GPUInfo] = None
    ram: RAMInfo = field(default_factory=RAMInfo)
    disks: list[DiskInfo] = field(default_factory=list)
    network: NetworkInfo = field(default_factory=NetworkInfo)
    uptime: float = 0.0
    os_name: str = ""
    fps: float = 0.0


class SystemMonitor:
    def __init__(self):
        self._prev_net = psutil.net_io_counters()
        self._prev_time = time.time()
        self._frame_times: list[float] = []
        self._last_tick = time.time()
        self._cpu_percent_initialized = False
        self._gpu_backend: Optional[str] = None
        self._gpu_name_cache: Optional[str] = None
        self._detect_gpu_backend()

    def _detect_gpu_backend(self):
        try:
            import GPUtil
            if GPUtil.getGPUs():
                self._gpu_backend = "nvidia"
                return
        except Exception:
            pass
        try:
            from pyadl import ADLManager
            devices = ADLManager.getInstance().getDevices()
            if devices:
                self._gpu_backend = "amd_adl"
                return
        except Exception:
            pass
        name = self._wmi_gpu_name()
        if name:
            self._gpu_backend = "wmi"
            self._gpu_name_cache = name

    def _init_cpu_percent(self):
        if not self._cpu_percent_initialized:
            psutil.cpu_percent(interval=None)
            self._cpu_percent_initialized = True

    def _get_cpu(self, temp_unit: str = "C") -> CPUInfo:
        self._init_cpu_percent()
        cpu_freq = psutil.cpu_freq()
        per_core = psutil.cpu_percent(percpu=True)
        temp = None
        try:
            temps = psutil.sensors_temperatures()
            for _, entries in temps.items():
                for entry in entries:
                    label = getattr(entry, "label", "") or ""
                    if any(k in label.lower() for k in ("core", "cpu", "package", "tctl", "die")):
                        temp = entry.current
                        break
                if temp is not None:
                    break
                if entries:
                    temp = entries[0].current
        except Exception:
            pass
        if temp is not None and temp_unit == "F":
            temp = temp * 9.0 / 5.0 + 32.0
        return CPUInfo(
            name=platform.processor() or "Unknown CPU",
            cores=psutil.cpu_count(logical=False) or 0,
            threads=psutil.cpu_count(logical=True) or 0,
            freq_current=cpu_freq.current if cpu_freq else 0.0,
            freq_max=cpu_freq.max if cpu_freq and cpu_freq.max else 0.0,
            percent_total=psutil.cpu_percent(interval=None),
            percent_per_core=per_core,
            temp=temp,
        )

    def _wmi_gpu_name(self) -> Optional[str]:
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 'Get-CimInstance Win32_VideoController | Select-Object -First 1 -ExpandProperty Name'],
                capture_output=True, text=True, timeout=5,
            )
            name = r.stdout.strip()
            if name:
                return name
        except Exception:
            pass
        return None

    def _wmi_gpu_info(self, temp_unit: str = "C") -> Optional[GPUInfo]:
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 'Get-CimInstance Win32_VideoController | Select-Object -First 1 | '
                 'ConvertTo-Json'],
                capture_output=True, text=True, timeout=5,
            )
            if r.returncode != 0:
                return None
            import json
            d = json.loads(r.stdout)
            name = d.get('Name', '') or self._gpu_name_cache or 'Unknown GPU'
            mem_total = 0.0
            mem_used = 0.0
            try:
                adapted = int(d.get('AdapterRAM', 0))
                mem_total = adapted / (1024 ** 2)
            except (TypeError, ValueError):
                pass
            load = 0.0
            try:
                load = float(d.get('LoadPercentage', 0) or 0)
            except (TypeError, ValueError):
                pass
            temp = None
            temp = self._wmi_gpu_temp()
            if temp is not None and temp_unit == "F":
                temp = temp * 9.0 / 5.0 + 32.0
            mem_free = max(mem_total - mem_used, 0.0)
            return GPUInfo(
                name=name, load=load,
                memory_total=mem_total, memory_used=mem_used,
                memory_free=mem_free, temp=temp,
            )
        except Exception:
            return None

    def _wmi_gpu_temp(self) -> Optional[float]:
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 'Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_ATAPISmartData '
                 '| Select-Object -First 1'],
                capture_output=True, text=True, timeout=3,
            )
        except Exception:
            pass
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 'Get-CimInstance -Namespace root/OpenHardwareMonitor '
                 '-ClassName Sensor | Where-Object { $_.SensorType -eq "Temperature" -and '
                 ' $_.Name -match "GPU" } | Select-Object -First 1 -ExpandProperty Value'],
                capture_output=True, text=True, timeout=3,
            )
            if r.returncode == 0 and r.stdout.strip():
                return float(r.stdout.strip())
        except Exception:
            pass
        return None

    def _wmi_gpu_load(self) -> float:
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 'Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine '
                 '| Where-Object { $_.Name -match "engtype_3D" } | '
                 'Measure-Object -Property UtilizationPercentage -Maximum '
                 '| Select-Object -ExpandProperty Maximum'],
                capture_output=True, text=True, timeout=5,
            )
            if r.returncode == 0 and r.stdout.strip():
                return float(r.stdout.strip())
        except Exception:
            pass
        return 0.0

    def _get_gpu_nvidia(self, temp_unit: str = "C") -> Optional[GPUInfo]:
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                g = gpus[0]
                temp = g.temperature
                if temp is not None and temp_unit == "F":
                    temp = temp * 9.0 / 5.0 + 32.0
                return GPUInfo(
                    name=g.name,
                    load=g.load * 100.0,
                    memory_total=g.memoryTotal,
                    memory_used=g.memoryUsed,
                    memory_free=g.memoryFree,
                    temp=temp,
                )
        except Exception:
            pass
        return None

    def _get_gpu_amd_adl(self, temp_unit: str = "C") -> Optional[GPUInfo]:
        try:
            from pyadl import ADLManager
            devices = ADLManager.getInstance().getDevices()
            if not devices:
                return None
            d = devices[0]
            name = d.adapterName.decode() if isinstance(d.adapterName, bytes) else str(d.adapterName)
            temp = None
            try:
                temp = d.getCurrentTemperature()
            except Exception:
                pass
            load = 0.0
            try:
                load = d.getCurrentUsage()
            except Exception:
                pass
            core_clock = 0.0
            try:
                core_clock = d.getCurrentEngineClock()
            except Exception:
                pass
            mem_clock = 0.0
            try:
                mem_clock = d.getCurrentMemoryClock()
            except Exception:
                pass
            fan_speed = 0
            try:
                fan_speed = d.getCurrentFanSpeed()
            except Exception:
                pass
            if temp is not None and temp_unit == "F":
                temp = temp * 9.0 / 5.0 + 32.0
            return GPUInfo(
                name=name, load=load,
                memory_total=0.0, memory_used=0.0, memory_free=0.0,
                temp=temp, core_clock=core_clock, mem_clock=mem_clock, fan_speed=fan_speed,
            )
        except Exception:
            return None

    def _get_gpu(self, temp_unit: str = "C") -> Optional[GPUInfo]:
        nvidia = self._get_gpu_nvidia(temp_unit) if self._gpu_backend in ("nvidia", None) else None
        if nvidia and nvidia.load > 0:
            return nvidia
        amd = self._get_gpu_amd_adl(temp_unit) if self._gpu_backend in ("amd_adl", None) else None
        wmi = self._wmi_gpu_info(temp_unit) if self._gpu_backend in ("wmi", None) else None
        if not wmi and self._gpu_backend != "nvidia":
            wmi = self._wmi_gpu_info(temp_unit)
        if wmi:
            wmi_load = self._wmi_gpu_load()
            if wmi_load > 0:
                wmi.load = wmi_load
        best = None
        if nvidia:
            best = nvidia
        elif amd and wmi:
            best = GPUInfo(
                name=amd.name or wmi.name,
                load=wmi.load if wmi.load > 0 else amd.load,
                memory_total=wmi.memory_total if wmi.memory_total > 0 else amd.memory_total,
                memory_used=wmi.memory_used if wmi.memory_used > 0 else amd.memory_used,
                memory_free=wmi.memory_free if wmi.memory_free > 0 else amd.memory_free,
                temp=amd.temp if amd.temp is not None else wmi.temp,
                core_clock=amd.core_clock,
                mem_clock=amd.mem_clock,
                fan_speed=amd.fan_speed,
            )
        elif amd:
            best = amd
        elif wmi:
            best = wmi
        return best

    def _get_ram(self) -> RAMInfo:
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        return RAMInfo(
            total=mem.total / (1024 ** 3),
            available=mem.available / (1024 ** 3),
            used=mem.used / (1024 ** 3),
            percent=mem.percent,
            swap_total=swap.total / (1024 ** 3),
            swap_used=swap.used / (1024 ** 3),
            swap_percent=swap.percent,
        )

    def _get_disks(self) -> list[DiskInfo]:
        disks = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append(DiskInfo(
                    device=part.device,
                    mountpoint=part.mountpoint,
                    fstype=part.fstype,
                    total=usage.total / (1024 ** 3),
                    used=usage.used / (1024 ** 3),
                    free=usage.free / (1024 ** 3),
                    percent=usage.percent,
                ))
            except Exception:
                continue
        return disks

    def _get_network(self) -> NetworkInfo:
        net = psutil.net_io_counters()
        conns = 0
        try:
            conns = len(psutil.net_connections(kind="inet"))
        except Exception:
            pass
        now = time.time()
        dt = now - self._prev_time if self._prev_time else 1.0
        speed_up = (net.bytes_sent - self._prev_net.bytes_sent) / dt / (1024 ** 2) if dt > 0 else 0.0
        speed_down = (net.bytes_recv - self._prev_net.bytes_recv) / dt / (1024 ** 2) if dt > 0 else 0.0
        self._prev_net = net
        self._prev_time = now
        return NetworkInfo(
            bytes_sent=net.bytes_sent / (1024 ** 2),
            bytes_recv=net.bytes_recv / (1024 ** 2),
            packets_sent=net.packets_sent,
            packets_recv=net.packets_recv,
            connections=conns,
            speed_up=max(speed_up, 0.0),
            speed_down=max(speed_down, 0.0),
        )

    def _get_uptime(self) -> float:
        return time.time() - psutil.boot_time()

    def _track_fps(self) -> float:
        now = time.time()
        dt = now - self._last_tick
        self._last_tick = now
        if dt > 0:
            self._frame_times.append(dt)
        if len(self._frame_times) > 60:
            self._frame_times = self._frame_times[-60:]
        if not self._frame_times:
            return 0.0
        avg = sum(self._frame_times) / len(self._frame_times)
        return 1.0 / avg if avg > 0 else 0.0

    def snapshot(self, temp_unit: str = "C") -> SystemSnapshot:
        fps = self._track_fps()
        return SystemSnapshot(
            cpu=self._get_cpu(temp_unit),
            gpu=self._get_gpu(temp_unit),
            ram=self._get_ram(),
            disks=self._get_disks(),
            network=self._get_network(),
            uptime=self._get_uptime(),
            os_name=f"{platform.system()} {platform.release()} {platform.version()}",
            fps=fps,
        )
