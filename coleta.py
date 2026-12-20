"""Coleta de dados do PC: CPU, RAM, disco, placa de vídeo, temperaturas e janela em foco.

Fontes usadas:
- psutil: CPU, RAM e disco por programa.
- Contadores do Windows (PDH, "GPU Engine"): uso da placa de vídeo por programa.
  Funciona com NVIDIA, AMD e Intel.
- NVML (pynvml): temperatura e motivo de perda de velocidade em placas NVIDIA.
- LibreHardwareMonitor (opcional): temperatura de CPU e de placas AMD/Intel.
"""
from __future__ import annotations

import ctypes
import os
import sys
import time
from dataclasses import dataclass, field

import psutil

WINDOWS = sys.platform == "win32"
N_CPUS = psutil.cpu_count() or 1
MB = 1024 * 1024

if WINDOWS:
    from ctypes import wintypes


@dataclass
class Processo:
    pid: int
    nome: str              # sempre em minúsculas, ex.: "chrome.exe"
    cpu: float = 0.0       # % da CPU inteira (0-100)
    ram_mb: float = 0.0
    disco_mb_s: float = 0.0
    gpu: float = 0.0       # % da placa de vídeo (0-100)


@dataclass
class Amostra:
    t: float
    cpu_total: float
    ram_pct: float
    ram_livre_mb: float
    processos: dict = field(default_factory=dict)   # pid -> Processo
    gpu_uso: float | None = None
    gpu_temp: float | None = None
    gpu_limitacoes: list = field(default_factory=list)   # "térmica", "energia"
    cpu_temp: float | None = None
    na_tomada: bool | None = None                        # None = PC de mesa
    frente_pid: int | None = None
    frente_tela_cheia: bool = False
    fps: float | None = None
    fps_1low: float | None = None
    travadas: int = 0
    cpu_nucleo_max: float | None = None    # núcleo mais ocupado (jogos travam num núcleo só)


# ---------------------------------------------------------------- GPU por programa (PDH)
if WINDOWS:
    class _Valor(ctypes.Union):
        _fields_ = [("l", ctypes.c_long), ("d", ctypes.c_double),
                    ("ll", ctypes.c_longlong), ("p", ctypes.c_void_p)]

    class _Fmt(ctypes.Structure):
        _fields_ = [("status", wintypes.DWORD), ("v", _Valor)]

    class _Item(ctypes.Structure):
        _fields_ = [("nome", ctypes.c_wchar_p), ("valor", _Fmt)]

    class _RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    class _MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                    ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]


class GpuPorProcesso:
    """Lê o contador "GPU Engine" do Windows, o mesmo que o Gerenciador de Tarefas usa."""
    PDH_FMT_DOUBLE = 0x00000200
    PDH_FMT_NOCAP100 = 0x00008000
    PDH_MORE_DATA = 0x800007D2

    def __init__(self):
        self.ok = False
        if not WINDOWS:
            return
        try:
            pdh = ctypes.WinDLL("pdh")
            H = wintypes.HANDLE
            pdh.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(H)]
            pdh.PdhOpenQueryW.restype = wintypes.DWORD
            pdh.PdhAddEnglishCounterW.argtypes = [H, wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(H)]
            pdh.PdhAddEnglishCounterW.restype = wintypes.DWORD
            pdh.PdhCollectQueryData.argtypes = [H]
            pdh.PdhCollectQueryData.restype = wintypes.DWORD
            pdh.PdhGetFormattedCounterArrayW.argtypes = [
                H, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
            pdh.PdhGetFormattedCounterArrayW.restype = wintypes.DWORD
            self.pdh = pdh
            self.q, self.c = H(), H()
            if pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.q)) != 0:
                return
            if pdh.PdhAddEnglishCounterW(self.q, r"\GPU Engine(*)\Utilization Percentage",
                                         0, ctypes.byref(self.c)) != 0:
                return
            pdh.PdhCollectQueryData(self.q)
            self.ok = True
        except (OSError, AttributeError):
            self.ok = False

    def ler(self):
        """Retorna (uso_total, {pid: uso})."""
        if not self.ok:
            return None, {}
        try:
            if self.pdh.PdhCollectQueryData(self.q) != 0:
                return None, {}
            flags = self.PDH_FMT_DOUBLE | self.PDH_FMT_NOCAP100
            tam, qtd = wintypes.DWORD(0), wintypes.DWORD(0)
            r = self.pdh.PdhGetFormattedCounterArrayW(self.c, flags, ctypes.byref(tam),
                                                      ctypes.byref(qtd), None)
            if r != self.PDH_MORE_DATA or tam.value == 0:
                return None, {}
            buf = ctypes.create_string_buffer(tam.value)
            r = self.pdh.PdhGetFormattedCounterArrayW(self.c, flags, ctypes.byref(tam),
                                                      ctypes.byref(qtd), buf)
            if r != 0:
                return None, {}
            itens = ctypes.cast(buf, ctypes.POINTER(_Item * qtd.value)).contents
            soma = {}   # (pid, tipo de motor) -> %
            for it in itens:
                if it.valor.status not in (0, 1):
                    continue
                nome = it.nome or ""
                # formato: pid_1234_luid_0x..._phys_0_eng_0_engtype_3D
                partes = nome.split("_")
                if len(partes) < 2 or partes[0] != "pid":
                    continue
                try:
                    pid = int(partes[1])
                except ValueError:
                    continue
                tipo = nome.rsplit("engtype_", 1)[-1]
                soma[(pid, tipo)] = soma.get((pid, tipo), 0.0) + it.valor.v.d
            por_pid, por_tipo = {}, {}
            for (pid, tipo), v in soma.items():
                por_pid[pid] = max(por_pid.get(pid, 0.0), v)
                por_tipo[tipo] = por_tipo.get(tipo, 0.0) + v
            total = min(100.0, max(por_tipo.values(), default=0.0))
            return total, {p: min(100.0, v) for p, v in por_pid.items()}
        except (OSError, ValueError):
            return None, {}


# ---------------------------------------------------------------- NVIDIA
class Nvidia:
    def __init__(self):
        self.h = None
        self.nome = None
        try:
            import pynvml
            pynvml.nvmlInit()
            self.nv = pynvml
            self.h = pynvml.nvmlDeviceGetHandleByIndex(0)
            nome = pynvml.nvmlDeviceGetName(self.h)
            self.nome = nome.decode() if isinstance(nome, bytes) else nome
        except Exception:
            self.h = None

    @property
    def ok(self):
        return self.h is not None

    def ler(self):
        """Retorna (temperatura, uso, limitações)."""
        if not self.ok:
            return None, None, []
        temp = uso = None
        lim = []
        try:
            temp = float(self.nv.nvmlDeviceGetTemperature(self.h, 0))
        except Exception:
            pass
        try:
            uso = float(self.nv.nvmlDeviceGetUtilizationRates(self.h).gpu)
        except Exception:
            pass
        try:
            fn = (getattr(self.nv, "nvmlDeviceGetCurrentClocksEventReasons", None)
                  or getattr(self.nv, "nvmlDeviceGetCurrentClocksThrottleReasons"))
            r = fn(self.h)
            if r & 0x20 or r & 0x40:          # SW/HW thermal slowdown
                lim.append("térmica")
            if r & 0x80 or r & 0x08:          # power brake / HW slowdown
                lim.append("energia")
        except Exception:
            pass
        return temp, uso, lim


# ---------------------------------------------------------------- LibreHardwareMonitor (opcional)
class LibreHM:
    """Lê temperaturas do LibreHardwareMonitor se ele estiver aberto."""

    def __init__(self):
        self.w = None
        self._tentativa = 0.0
        self._cache = (None, None)
        self._t_cache = 0.0

    def _conectar(self):
        if self.w is not None or time.time() - self._tentativa < 60:
            return
        self._tentativa = time.time()
        try:
            try:
                import pythoncom
                pythoncom.CoInitialize()
            except ImportError:
                pass
            import wmi
            self.w = wmi.WMI(namespace=r"root\LibreHardwareMonitor")
        except Exception:
            self.w = None

    def ler(self):
        """Retorna (temp_cpu, temp_gpu)."""
        if not WINDOWS:
            return None, None
        if time.time() - self._t_cache < 5:
            return self._cache
        self._t_cache = time.time()
        self._conectar()
        if self.w is None:
            return None, None
        cpu = gpu = None
        try:
            for s in self.w.Sensor(SensorType="Temperature"):
                nome = (s.Name or "").lower()
                if cpu is None and ("cpu package" in nome or "tctl" in nome or "tdie" in nome):
                    cpu = float(s.Value)
                elif gpu is None and nome == "gpu core":
                    gpu = float(s.Value)
        except Exception:
            self.w = None
        self._cache = (cpu, gpu)
        return self._cache


# ---------------------------------------------------------------- Janela em foco
if WINDOWS:
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(_RECT)]
    _user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    _user32.MonitorFromWindow.restype = ctypes.c_void_p
    _user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MONITORINFO)]


def janela_em_foco():
    """Retorna (pid, está_em_tela_cheia) da janela que está na frente."""
    if not WINDOWS:
        return None, False
    try:
        hwnd = _user32.GetForegroundWindow()
        if not hwnd:
            return None, False
        cls = ctypes.create_unicode_buffer(64)
        _user32.GetClassNameW(hwnd, cls, 64)
        if cls.value in ("WorkerW", "Progman", "Shell_TrayWnd"):
            return None, False
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        r = _RECT()
        _user32.GetWindowRect(hwnd, ctypes.byref(r))
        mon = _user32.MonitorFromWindow(hwnd, 2)
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if not _user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            return pid.value, False
        m = mi.rcMonitor
        cheia = r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom
        return pid.value, cheia
    except OSError:
        return None, False


# ---------------------------------------------------------------- Coletor
def _cpu_ram(p):
    """CPU e RAM de um processo. Jogos com anticheat às vezes bloqueiam a leitura:
    nesse caso devolve 0, mas o processo continua na lista (senão o jogo some)."""
    try:
        cpu = p.cpu_percent(None) / N_CPUS
    except psutil.AccessDenied:
        cpu = 0.0
    try:
        ram = p.memory_info().rss / MB
    except psutil.AccessDenied:
        ram = 0.0
    return cpu, ram


class Coletor:
    def __init__(self):
        self.gpu_pdh = GpuPorProcesso()
        self.nvidia = Nvidia()
        self.lhm = LibreHM()
        self._io = {}
        self._t_ant = None
        self._frente_cache = {}
        psutil.cpu_percent(None)

    def _so_janela_da_frente(self, a, gpu_pid):
        """Modo leve (sem jogo aberto): só olha o programa que está na frente."""
        pid = a.frente_pid
        if not pid:
            return
        try:
            p = self._frente_cache.get(pid) or psutil.Process(pid)
            self._frente_cache = {pid: p}
            cpu, ram = _cpu_ram(p)
            a.processos[pid] = Processo(pid, p.name().lower(), cpu, ram, 0.0, gpu_pid.get(pid, 0.0))
        except psutil.Error:
            self._frente_cache = {}

    def coletar(self, completo=True) -> Amostra:
        """completo=False é o modo leve, usado enquanto nenhum jogo está aberto."""
        agora = time.time()
        dt = (agora - self._t_ant) if self._t_ant else None
        self._t_ant = agora

        vm = psutil.virtual_memory()
        a = Amostra(t=agora, cpu_total=psutil.cpu_percent(None),
                    ram_pct=vm.percent, ram_livre_mb=vm.available / MB)
        nucleos = psutil.cpu_percent(None, percpu=True)
        a.cpu_nucleo_max = max(nucleos) if nucleos else None
        a.frente_pid, a.frente_tela_cheia = janela_em_foco()

        gpu_total, gpu_pid = self.gpu_pdh.ler()
        if not completo:
            self._so_janela_da_frente(a, gpu_pid)
            self._io = {}
            self._sensores(a, gpu_total)
            return a

        meu_pid = os.getpid()
        novos_io = {}
        for p in psutil.process_iter(["name"]):
            pid = p.pid
            if pid in (0, meu_pid):
                continue
            nome = (p.info.get("name") or "").lower()
            try:
                cpu, ram = _cpu_ram(p)
            except (psutil.NoSuchProcess, psutil.ZombieProcess):
                continue
            disco = 0.0
            try:
                io = p.io_counters()
                total = io.read_bytes + io.write_bytes
                anterior = self._io.get(pid)
                if anterior is not None and dt:
                    disco = max(0.0, (total - anterior) / dt / MB)
                novos_io[pid] = total
            except (psutil.Error, AttributeError, NotImplementedError):
                pass
            a.processos[pid] = Processo(pid, nome, cpu, ram, disco, gpu_pid.get(pid, 0.0))
        self._io = novos_io
        self._sensores(a, gpu_total)
        return a

    def _sensores(self, a, gpu_total):
        temp_nv, uso_nv, lim = self.nvidia.ler()
        temp_cpu, temp_gpu_lhm = self.lhm.ler()
        a.gpu_temp = temp_nv if temp_nv is not None else temp_gpu_lhm
        a.gpu_uso = uso_nv if uso_nv is not None else gpu_total
        a.gpu_limitacoes = lim
        a.cpu_temp = temp_cpu

        try:
            bat = psutil.sensors_battery()
            a.na_tomada = None if bat is None else bool(bat.power_plugged)
        except (AttributeError, RuntimeError):
            a.na_tomada = None
