"""Ações que o Sentinela pode fazer para resolver problemas.

Todas são seguras e desfeitas quando o jogo fecha:
- baixar a prioridade de programas em segundo plano (CPU e disco);
- liberar a RAM parada de programas em segundo plano (vai para a memória virtual);
- pausar o Windows Update (precisa de administrador);
- trocar o plano de energia "Economia" por "Alto desempenho";
- fechar programas, mas SÓ os que você colocou na lista "pode fechar".

O processo do jogo nunca é tocado, para não acionar anticheat.
"""
import ctypes
import re
import subprocess
import sys
import threading
import time

import psutil

from conhecidos import SERVICOS_UPDATE
from idioma import tr

WINDOWS = sys.platform == "win32"
SEM_JANELA = 0x08000000 if WINDOWS else 0
MB = 1024 * 1024

PLANO_ECONOMIA = "a1841308-3541-4fab-bc81-f71556f20b4a"
PLANO_EQUILIBRADO = "381b4222-f694-41f0-9685-ff5bb260df2e"
PLANO_ALTO = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

if WINDOWS:
    from ctypes import wintypes
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.K32EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _u32 = ctypes.WinDLL("user32", use_last_error=True)
    _ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    _u32.EnumWindows.argtypes = [_ENUM, wintypes.LPARAM]
    _u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _u32.IsWindowVisible.argtypes = [wintypes.HWND]
    _u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def eh_admin():
    if not WINDOWS:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def _rodar(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                              creationflags=SEM_JANELA)
    except (OSError, subprocess.TimeoutExpired):
        return None


def plano_de_energia_atual():
    r = _rodar(["powercfg", "/getactivescheme"])
    if not r or r.returncode != 0:
        return None
    m = re.search(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", r.stdout)
    return m.group(0).lower() if m else None


class Acoes:
    def __init__(self):
        self._lock = threading.Lock()
        self._prioridades = {}        # pid -> (create_time, nice antigo, ionice antigo)
        self._servicos_parados = []
        self._plano_original = None

    # ------------------------------------------------------------ prioridade
    def baixar_prioridade(self, pids, nome, forte=False):
        alvo = psutil.IDLE_PRIORITY_CLASS if forte else psutil.BELOW_NORMAL_PRIORITY_CLASS
        io_alvo = getattr(psutil, "IOPRIO_VERYLOW" if forte else "IOPRIO_LOW", None)
        ok = 0
        with self._lock:
            for pid in pids:
                try:
                    p = psutil.Process(pid)
                    if pid not in self._prioridades:
                        try:
                            io_antigo = p.ionice()
                        except (psutil.Error, AttributeError):
                            io_antigo = None
                        self._prioridades[pid] = (p.create_time(), p.nice(), io_antigo)
                    p.nice(alvo)
                    if io_alvo is not None:
                        try:
                            p.ionice(io_alvo)
                        except (psutil.Error, ValueError, AttributeError):
                            pass
                    ok += 1
                except psutil.Error:
                    pass
        if ok:
            return tr("Baixei a prioridade de {prog}. Ele continua funcionando, mas o jogo vem primeiro.",
                      prog=nome)
        return tr("O Windows não deixou mudar a prioridade de {prog} (tente abrir o Sentinela FPS "
                  "como administrador).", prog=nome)

    # ------------------------------------------------------------ RAM
    def liberar_ram(self, pids, nome):
        if not WINDOWS:
            return tr("Só funciona no Windows.")
        antes = depois = 0
        for pid in pids:
            try:
                antes += psutil.Process(pid).memory_info().rss
            except psutil.Error:
                continue
            h = _k32.OpenProcess(0x1000 | 0x0100, False, pid)   # QUERY_LIMITED | SET_QUOTA
            if h:
                _k32.K32EmptyWorkingSet(h)
                _k32.CloseHandle(h)
            try:
                depois += psutil.Process(pid).memory_info().rss
            except psutil.Error:
                pass
        liberado = max(0, antes - depois) / MB
        if liberado < 50:
            return tr("Tentei liberar a RAM de {prog}, mas o Windows quase não soltou memória.",
                      prog=nome)
        return tr("Liberei {n:.0f} MB de RAM que {prog} estava segurando parado.",
                  n=liberado, prog=nome)

    # ------------------------------------------------------------ fechar
    def fechar(self, pids, nome):
        """Fecha pedindo com educação (como clicar no X). Só é chamado para a lista 'pode fechar'."""
        if not WINDOWS:
            return tr("Só funciona no Windows.")
        alvo = set(pids)
        janelas = []

        def _cb(hwnd, _):
            pid = wintypes.DWORD()
            _u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in alvo and _u32.IsWindowVisible(hwnd):
                janelas.append(hwnd)
            return True

        _u32.EnumWindows(_ENUM(_cb), 0)
        if janelas:
            for hwnd in janelas:
                _u32.PostMessageW(hwnd, 0x0010, 0, 0)    # WM_CLOSE
        else:
            for pid in pids:                              # programa sem janela (bandeja)
                try:
                    psutil.Process(pid).terminate()
                except psutil.Error:
                    pass
        time.sleep(4)
        vivos = [p for p in pids if psutil.pid_exists(p)]
        if not vivos:
            return tr("Fechei {prog}.", prog=nome)
        if len(vivos) < len(pids):
            return tr("Fechei parte de {prog}; o resto não quis fechar.", prog=nome)
        return tr("{prog} não fechou (talvez esteja pedindo para salvar algo).", prog=nome)

    # ------------------------------------------------------------ Windows Update
    def pausar_windows_update(self):
        if not eh_admin():
            return tr("Para pausar o Windows Update de vez, abra o Sentinela FPS como administrador. "
                      "Por enquanto, só baixei a prioridade dele.")
        parados = []
        for svc in SERVICOS_UPDATE:
            r = _rodar(["sc", "stop", svc])
            if r and r.returncode == 0:
                parados.append(svc)
        with self._lock:
            for svc in parados:
                if svc not in self._servicos_parados:
                    self._servicos_parados.append(svc)
        if parados:
            return tr("Pausei o Windows Update. Ele volta sozinho quando você fechar o jogo.")
        return tr("O Windows Update já estava parado ou não deixou pausar.")

    # ------------------------------------------------------------ energia
    def plano_alto_desempenho(self):
        atual = plano_de_energia_atual()
        if atual is None:
            return tr("Não consegui ler o plano de energia.")
        for plano, nome in ((PLANO_ALTO, tr("Alto desempenho")), (PLANO_EQUILIBRADO, tr("Equilibrado"))):
            r = _rodar(["powercfg", "/setactive", plano])
            if r and r.returncode == 0:
                with self._lock:
                    if self._plano_original is None:
                        self._plano_original = atual
                return tr("Mudei o plano de energia para \"{plano}\" enquanto você joga.", plano=nome)
        return tr("O Windows não deixou mudar o plano de energia.")

    # ------------------------------------------------------------ desfazer tudo
    def restaurar(self):
        msgs = []
        with self._lock:
            voltaram = 0
            for pid, (criado, nice, io) in self._prioridades.items():
                try:
                    p = psutil.Process(pid)
                    if abs(p.create_time() - criado) > 1:
                        continue          # é outro programa que reaproveitou o número
                    p.nice(nice)
                    if io is not None:
                        try:
                            p.ionice(io)
                        except (psutil.Error, ValueError, AttributeError):
                            pass
                    voltaram += 1
                except psutil.Error:
                    pass
            if voltaram:
                msgs.append(tr("Devolvi a prioridade normal de {n} processo(s).", n=voltaram))
            self._prioridades.clear()

            for svc in self._servicos_parados:
                _rodar(["sc", "start", svc])
            if self._servicos_parados:
                msgs.append(tr("Liguei o Windows Update de novo."))
            self._servicos_parados.clear()

            if self._plano_original:
                r = _rodar(["powercfg", "/setactive", self._plano_original])
                if r and r.returncode == 0:
                    msgs.append(tr("Voltei o plano de energia ao que era antes."))
            self._plano_original = None
        return msgs
