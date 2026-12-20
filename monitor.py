"""Laço principal que roda em segundo plano: coleta, detecta o jogo, diagnostica e age.

Ele nunca mexe na tela diretamente; manda eventos para a interface por uma fila.
"""
import os
import threading
import time
import traceback

import psutil

from acoes import Acoes
from coleta import Coletor
from conhecidos import NAO_JOGOS, PROTEGIDOS, nome_amigavel
from diagnostico import Diagnosticador, Memoria
from fps import MedidorFPS
from idioma import tr


class Monitor(threading.Thread):
    def __init__(self, cfg, fila):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.fila = fila
        self._parar = threading.Event()
        self.acoes = Acoes()
        self.memoria = Memoria()
        self.diag = Diagnosticador(self.memoria, self.acoes, lambda: self.cfg)
        self.fps = MedidorFPS()
        self.sessao = None
        self._candidato, self._cont = None, 0

    @staticmethod
    def _prioridade_baixa():
        """O Sentinela roda com prioridade baixa: nunca disputa CPU com o jogo."""
        try:
            psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        except (psutil.Error, AttributeError):
            pass

    # ------------------------------------------------------------ comunicação
    def log(self, texto):
        self.fila.put(("log", texto))

    def parar(self):
        self._parar.set()

    # ------------------------------------------------------------ laço
    def run(self):
        self._prioridade_baixa()
        self.coletor = Coletor()   # criado aqui porque o WMI precisa ser da mesma thread
        if self.coletor.nvidia.ok:
            self.log(tr("Placa de vídeo NVIDIA encontrada: {nome}.", nome=self.coletor.nvidia.nome))
        if not self.fps.disponivel:
            self.log(tr("PresentMon não encontrado: vou vigiar tudo, menos o FPS (veja o README)."))
        self.log(tr("Pronto. Esperando um jogo abrir..."))
        while not self._parar.wait(self.cfg.intervalo_s if self.sessao else 3.0):
            try:
                self._passo()
            except Exception:
                self.log(tr("Erro interno (o Sentinela FPS continua rodando):") + "\n"
                         + traceback.format_exc(limit=3))
        if self.sessao:
            self._fim_sessao()

    def _passo(self):
        a = self.coletor.coletar(completo=self.sessao is not None)

        if self.sessao and not psutil.pid_exists(self.sessao["pid"]):
            self._fim_sessao()

        if not self.sessao:
            pid = self._parece_jogo(a)
            if pid and pid == self._candidato:
                self._cont += 1
            else:
                self._candidato, self._cont = pid, 1 if pid else 0
            if pid and self._cont >= 3:
                a = self.coletor.coletar(completo=True)   # leitura completa para preparar o PC
                if pid in a.processos:
                    self._inicio_sessao(a, a.processos[pid])

        jogo = a.processos.get(self.sessao["pid"]) if self.sessao else None
        if jogo:
            a.fps, a.fps_1low, a.travadas = self.fps.detalhes()
            for prob in self.diag.analisar(a, jogo):
                self._tratar(prob)

        self.fila.put(("status", {
            "jogo": nome_amigavel(jogo.nome) if jogo else None,
            "cpu": a.cpu_total, "ram": a.ram_pct, "gpu": a.gpu_uso,
            "gpu_temp": a.gpu_temp, "cpu_temp": a.cpu_temp, "fps": a.fps,
            "fps_normal": self.diag._ref("fps") if jogo else None,
        }))

    # ------------------------------------------------------------ jogo
    def _parece_jogo(self, a):
        pid = a.frente_pid
        if not pid or pid == os.getpid():
            return None
        p = a.processos.get(pid)
        if not p:
            return None
        if p.nome in self.cfg.jogos:
            return pid
        if p.nome in NAO_JOGOS or p.nome in PROTEGIDOS:
            return None
        if a.frente_tela_cheia and (p.gpu >= 15 or p.cpu >= 5):
            return pid
        if p.gpu >= 50:          # jogo em janela usando muito a placa
            return pid
        return None

    def _inicio_sessao(self, a, jogo):
        self.sessao = {"pid": jogo.pid, "nome": jogo.nome, "inicio": time.time(),
                       "problemas": 0, "resolvidos": 0}
        amig = nome_amigavel(jogo.nome)
        self.log("🎮 " + tr("Jogo detectado: {jogo}. Estou de olho.", jogo=amig))
        self.fps.iniciar(jogo.pid)
        for prob in self.diag.inicio_sessao(a, jogo):
            self._tratar(prob)

    def _fim_sessao(self):
        s = self.sessao
        self.sessao = None
        self.fps.parar()
        amig = nome_amigavel(s["nome"])
        minutos = (time.time() - s["inicio"]) / 60
        for msg in self.acoes.restaurar():
            self.log("↩️ " + msg)
        self.log("🏁 " + tr("{jogo} fechou depois de {min:.0f} min. Problemas encontrados: {p}, "
                           "resolvidos: {r}.", jogo=amig, min=minutos, p=s["problemas"],
                           r=s["resolvidos"]))
        for msg, obrigatorio in self.diag.fim_sessao():
            self.fila.put(("aprendizado", msg, obrigatorio))
        self.diag.nova_sessao(None)

    # ------------------------------------------------------------ problemas
    def _tratar(self, prob):
        if self.sessao:
            self.sessao["problemas"] += 1
        if not prob.acoes:
            self.fila.put(("info", prob))
        elif self.cfg.automatico:
            resultados = self.executar(prob)
            self.fila.put(("resolvido", prob, resultados))
        else:
            self.fila.put(("perguntar", prob))

    def executar(self, prob):
        """Roda as ações de um problema. Pode ser chamado pela interface (botão Resolver)."""
        if not self.sessao and prob.chave != "energia":
            return [tr("O jogo já fechou, então não precisei fazer nada.")]
        resultados = []
        for acao in prob.acoes:
            try:
                resultados.append(acao.executar())
                self.diag.marcar_feito(acao)
            except Exception as e:
                resultados.append(tr("Falhou: {acao} ({erro})", acao=acao.descricao, erro=e))
        if self.sessao and resultados:
            self.sessao["resolvidos"] += 1
        return resultados
