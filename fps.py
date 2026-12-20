"""Medição de FPS usando o PresentMon (programa gratuito e oficial da Intel/GameTechDev).

O Windows não informa o FPS de um jogo para outros programas. O PresentMon lê isso
direto do sistema gráfico. Ele é opcional: sem ele, o Sentinela FPS continua vigiando
CPU, RAM, disco e temperatura, só não mede FPS.

Como ativar: baixe o PresentMon (versão "console", arquivo PresentMon-x.x.x-x64.exe) em
https://github.com/GameTechDev/PresentMon/releases e coloque na mesma pasta do Sentinela FPS.
"""
import glob
import os
import subprocess
import sys
import threading
import time
from collections import deque

SEM_JANELA = 0x08000000 if sys.platform == "win32" else 0
COLUNAS_TEMPO = ("MsBetweenPresents", "msBetweenPresents", "FrameTime", "MsBetweenAppStart")


def pasta_do_programa():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


class MedidorFPS:
    def __init__(self):
        achados = sorted(glob.glob(os.path.join(pasta_do_programa(), "PresentMon*.exe")))
        self.exe = achados[-1] if achados else None
        self.proc = None
        self.pid = None
        self.erro = None
        self._quadros = deque(maxlen=3000)
        self._lock = threading.Lock()

    @property
    def disponivel(self):
        return self.exe is not None

    def iniciar(self, pid):
        if not self.exe or self.pid == pid:
            return
        self.parar()
        self.pid = pid
        cmd = [self.exe, "--process_id", str(pid), "--output_stdout",
               "--stop_existing_session", "--session_name", "SentinelaFPS",
               "--terminate_on_proc_exit"]
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         text=True, bufsize=1, creationflags=SEM_JANELA)
        except OSError as e:
            self.erro = str(e)
            self.proc = None
            return
        threading.Thread(target=self._ler, args=(self.proc,), daemon=True).start()

    def _ler(self, proc):
        indice = None
        try:
            for linha in proc.stdout:
                partes = linha.strip().split(",")
                if indice is None:
                    for col in COLUNAS_TEMPO:
                        if col in partes:
                            indice = partes.index(col)
                            break
                    continue
                if len(partes) <= indice:
                    continue
                try:
                    ms = float(partes[indice])
                except ValueError:
                    continue
                if 0 < ms < 1000:
                    with self._lock:
                        self._quadros.append((time.monotonic(), ms))
        except (OSError, ValueError):
            pass

    def fps(self):
        return self.detalhes()[0]

    def detalhes(self):
        """Retorna (fps médio dos últimos 2 s, "1% low" dos últimos 10 s, travadinhas em 2 s).

        "1% low" é o FPS dos piores quadros: mostra as quedas que a média esconde.
        Travadinha é um quadro que demorou muito mais que os outros (engasgo)."""
        if self.proc is None:
            return None, None, 0
        agora = time.monotonic()
        with self._lock:
            quadros = list(self._quadros)
        rec2 = [ms for t, ms in quadros if agora - t <= 2.0]
        if len(rec2) < 5:
            return None, None, 0
        fps = 1000.0 / (sum(rec2) / len(rec2))
        rec10 = sorted(ms for t, ms in quadros if agora - t <= 10.0)
        pior = rec10[min(len(rec10) - 1, int(len(rec10) * 0.99))]
        mediana = sorted(rec2)[len(rec2) // 2]
        travadas = sum(1 for ms in rec2 if ms > max(3 * mediana, 40.0))
        return fps, 1000.0 / pior, travadas

    def parar(self):
        if self.proc is not None:
            try:
                self.proc.terminate()
            except OSError:
                pass
        self.proc = None
        self.pid = None
        with self._lock:
            self._quadros.clear()
