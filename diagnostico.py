"""O "cérebro" do Sentinela FPS.

1. Durante o jogo: compara o momento atual com o normal daquele jogo, procura a causa
   de qualquer problema (programa em segundo plano, Windows Update, calor...) e monta
   as ações que resolvem.
2. No fim de cada partida: compara a partida com as anteriores. Se o jogo ficou mais
   lento, tenta descobrir por quê. Se for algo que ele consegue resolver, aprende um
   "remédio" e aplica logo no começo da próxima partida. Se não conseguir resolver,
   avisa e, depois de confirmar em mais partidas, atualiza o normal do jogo.

Os textos ficam em português no código e são traduzidos por idioma.tr().
"""
from __future__ import annotations

import statistics
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Callable

import psutil

from coleta import Amostra, Processo
from config import ARQ_NORMAL, carregar_json, salvar_json
from conhecidos import PROTEGIDOS, SERVICOS_UPDATE, categoria, nome_amigavel
from idioma import juntar, tr

GRUPO_UPDATE = "windows update"
SUSTENTAR = 3            # quantas leituras seguidas (≈ 6 s) antes de alertar
SUSTENTAR_FPS = 4
ESPERA_ALERTA_S = 300    # não repete o mesmo aviso antes de 5 min
MIN_AMOSTRAS_REF = 60    # ≈ 2 min de jogo para aprender o normal na 1ª vez
MIN_MINUTOS_PARTIDA = 3
PARTIDAS_CONFIRMAR = 3   # partidas lentas sem causa antes do aviso obrigatório


@dataclass
class Acao:
    descricao: str
    executar: Callable[[], str]
    grupo: str = ""
    tipo: str = ""


@dataclass
class Problema:
    chave: str
    titulo: str
    mensagem: str
    acoes: list = field(default_factory=list)


@dataclass
class Grupo:
    """Todos os processos de um mesmo programa somados (o Chrome abre dezenas)."""
    nome: str
    pids: list = field(default_factory=list)
    cpu: float = 0.0
    gpu: float = 0.0
    disco: float = 0.0
    ram_mb: float = 0.0
    categoria: str | None = None
    protegido: bool = False

    @property
    def amigavel(self):
        if self.nome == GRUPO_UPDATE:
            return tr("o Windows Update")
        return nome_amigavel(self.nome)


def gargalo_txt(g):
    return {
        "gpu": tr("a placa de vídeo"),
        "cpu": tr("o processador"),
        "ram": tr("a memória RAM"),
        "disco": tr("o disco (carregando partes do mapa)"),
    }[g]


def gargalo_dica(g):
    return {
        "gpu": tr("Para ganhar FPS nessas partes, baixe a resolução ou as sombras, ou ative DLSS/FSR."),
        "cpu": tr("Para ganhar FPS nessas partes, reduza distância de visão e quantidade de "
                  "pessoas/multidão. Baixar gráficos da placa quase não ajuda aqui."),
        "ram": tr("Feche outros programas antes de jogar. Mais RAM resolveria de vez."),
        "disco": tr("Instalar o jogo num SSD acabaria com essas travadas."),
    }[g]


def gargalo(a: Amostra, jogo: Processo):
    """O que está segurando o FPS neste momento."""
    if a.gpu_uso is not None and a.gpu_uso >= 95:
        return "gpu"
    if (a.cpu_nucleo_max or 0) >= 95 or a.cpu_total >= 90:
        return "cpu"
    if a.ram_pct >= 92:
        return "ram"
    if jogo.disco_mb_s >= 40:
        return "disco"
    return None


def _mb_texto(mb):
    return f"{mb / 1024:.1f} GB" if mb >= 1024 else f"{mb:.0f} MB"


def _maiuscula(txt):
    return txt[:1].upper() + txt[1:]


# ====================================================================== memória por jogo
class Memoria:
    """Guarda o normal de cada jogo, o histórico de partidas e os remédios aprendidos."""

    def __init__(self, caminho=ARQ_NORMAL):
        self.caminho = caminho
        self.dados = carregar_json(caminho, {})
        if not isinstance(self.dados, dict):
            self.dados = {}

    def jogo(self, nome):
        d = self.dados.setdefault(nome, {})
        d.setdefault("ref", {})
        d.setdefault("sessoes", [])
        d.setdefault("remedios", [])
        d.setdefault("quedas_seguidas", 0)
        d.setdefault("calor_seguido", 0)
        return d

    def salvar(self):
        try:
            salvar_json(self.caminho, self.dados)
        except OSError:
            pass


# ====================================================================== diagnóstico
class Diagnosticador:
    def __init__(self, memoria: Memoria, acoes, cfg_atual: Callable):
        self.mem = memoria
        self.acoes = acoes
        self.cfg = cfg_atual
        self._wu_pids = set()
        self._wu_t = 0.0
        self.nova_sessao(None)

    # ------------------------------------------------------------ sessão
    def nova_sessao(self, jogo_nome):
        self.jogo_nome = jogo_nome
        self.cont = defaultdict(int)
        self.ultimo_alerta = {}
        self.ja_feito = set()           # (grupo, tipo) já resolvidos nesta partida
        self.inicio = time.time()
        self.s_fps, self.s_temp, self.s_cpu_fundo, self.s_ram_livre = [], [], [], []
        self.s_culpados = Counter()
        self.mencionados = {}           # culpado -> quando foi citado num aviso
        self.s_quadros = []             # (fps, gargalo) de cada leitura com o jogo na frente
        self.s_1low = []
        self.s_travadas = 0
        self.vivo = {}                  # normal aprendido nesta partida (1ª vez no jogo)

    def _ref(self, chave):
        d = self.mem.jogo(self.jogo_nome)
        if d["ref"].get(chave):
            return d["ref"][chave]
        v = self.vivo.get(chave)
        if v and v[1] >= MIN_AMOSTRAS_REF:
            return v[0]
        return None

    def _aprender_vivo(self, chave, valor):
        media, n = self.vivo.get(chave, (valor, 0))
        n += 1
        media += (valor - media) / n
        self.vivo[chave] = (media, n)

    # ------------------------------------------------------------ agrupamento
    def _pids_update(self):
        if time.time() - self._wu_t > 30:
            self._wu_t = time.time()
            s = set()
            for svc in SERVICOS_UPDATE:
                try:
                    pid = psutil.win_service_get(svc).pid()
                    if pid:
                        s.add(pid)
                except Exception:
                    pass
            self._wu_pids = s
        return self._wu_pids

    def agrupar(self, a: Amostra, jogo: Processo | None):
        wu = self._pids_update()
        grupos = {}
        for p in a.processos.values():
            if jogo and (p.pid == jogo.pid or p.nome == jogo.nome):
                continue
            cat = categoria(p.nome)
            if p.pid in wu or cat == "windows update":
                nome, cat = GRUPO_UPDATE, "windows update"
            else:
                nome = p.nome
            g = grupos.get(nome)
            if g is None:
                protegido = (nome in PROTEGIDOS or cat == "antivírus" or nome == "svchost.exe")
                g = grupos[nome] = Grupo(nome, categoria=cat, protegido=protegido)
            g.pids.append(p.pid)
            g.cpu += p.cpu
            g.gpu += p.gpu
            g.disco += p.disco_mb_s
            g.ram_mb += p.ram_mb
        return grupos

    # ------------------------------------------------------------ ações
    def _acao_update(self, g: Grupo):
        def executar():
            msg = self.acoes.pausar_windows_update()
            self.acoes.baixar_prioridade(g.pids, tr("o Windows Update"), forte=False)
            return msg
        return Acao(tr("Pausar o Windows Update até o jogo fechar"), executar, g.nome, "update")

    def _acoes_para(self, g: Grupo, motivos: set):
        cfg = self.cfg()
        lista = []
        if g.nome == GRUPO_UPDATE:
            if (g.nome, "update") not in self.ja_feito:
                lista.append(self._acao_update(g))
            return lista
        if g.protegido:
            return lista
        pids, amig = list(g.pids), g.amigavel
        if g.nome in cfg.pode_fechar:
            if (g.nome, "fechar") not in self.ja_feito:
                lista.append(Acao(tr("Fechar {prog}", prog=amig),
                                  lambda: self.acoes.fechar(pids, amig), g.nome, "fechar"))
            return lista
        if motivos & {"cpu", "disco", "gpu"} and (g.nome, "prioridade") not in self.ja_feito:
            forte = g.categoria in ("indexação", "nuvem", "launcher")
            lista.append(Acao(tr("Baixar a prioridade de {prog}", prog=amig),
                              lambda: self.acoes.baixar_prioridade(pids, amig, forte=forte),
                              g.nome, "prioridade"))
        if "ram" in motivos and (g.nome, "ram") not in self.ja_feito:
            lista.append(Acao(tr("Liberar a RAM parada de {prog}", prog=amig),
                              lambda: self.acoes.liberar_ram(pids, amig), g.nome, "ram"))
        return lista

    # ------------------------------------------------------------ causas
    def causas(self, grupos: dict, foco: set):
        """Procura quem está atrapalhando. Retorna lista de (texto, ações, grupo)."""
        achadas = []
        for g in grupos.values():
            if g.nome == GRUPO_UPDATE:
                if g.cpu >= 3 or g.disco >= 3:
                    partes = []
                    if g.cpu >= 3:
                        partes.append(tr("{n:.0f}% da CPU", n=g.cpu))
                    if g.disco >= 3:
                        partes.append(tr("{n:.0f} MB/s do disco", n=g.disco))
                    txt = tr("o Windows Update está trabalhando em segundo plano ({detalhes})",
                             detalhes=", ".join(partes))
                    achadas.append((g.cpu + g.disco * 2, txt, self._acoes_para(g, set()), g.nome))
                continue
            if g.categoria == "antivírus":
                if g.cpu >= 8 or g.disco >= 10:
                    txt = tr("o antivírus está fazendo uma verificação ({n:.0f}% da CPU). "
                             "Não mexo nele por segurança; ela termina sozinha", n=g.cpu)
                    achadas.append((g.cpu + g.disco, txt, [], g.nome))
                continue
            if g.protegido:
                continue
            motivos, partes = set(), []
            if "cpu" in foco and g.cpu >= 8:
                motivos.add("cpu")
                partes.append(tr("usando {n:.0f}% da CPU", n=g.cpu))
            if "gpu" in foco and g.gpu >= 8:
                motivos.add("gpu")
                partes.append(tr("usando {n:.0f}% da placa de vídeo", n=g.gpu))
            if "disco" in foco and g.disco >= 15:
                motivos.add("disco")
                partes.append(tr("lendo/gravando {n:.0f} MB/s no disco", n=g.disco))
            if "ram" in foco and g.ram_mb >= 400:
                motivos.add("ram")
                partes.append(tr("ocupando {n} de RAM", n=_mb_texto(g.ram_mb)))
            if not partes:
                continue
            txt = tr("{prog} está {detalhes}", prog=g.amigavel, detalhes=", ".join(partes))
            if "gpu" in motivos and g.categoria == "navegador":
                txt += tr(" (provavelmente um vídeo ou aba pesada aberta)")
            acoes = self._acoes_para(g, motivos)
            if not acoes and "gpu" in motivos and g.nome not in self.cfg().pode_fechar:
                txt += tr(". Feche a aba/vídeo, ou coloque o programa na lista \"pode fechar\"")
            impacto = g.cpu + g.gpu + g.disco * 2 + g.ram_mb / 200
            achadas.append((impacto, txt, acoes, g.nome))
        achadas.sort(key=lambda x: -x[0])
        return [(t, ac, n) for _, t, ac, n in achadas[:4]]

    # ------------------------------------------------------------ montagem
    def _pode_alertar(self, chave):
        return time.time() - self.ultimo_alerta.get(chave, 0) >= ESPERA_ALERTA_S

    def _montar(self, chave, titulo, abertura, causas, sem_causa=None):
        for _, _, nome in causas:
            self.mencionados[nome] = time.time()
        linhas = [abertura]
        acoes = []
        if causas:
            linhas.append(tr("O que encontrei:"))
            for txt, ac, nome in causas:
                linhas.append(f"• {_maiuscula(txt)}.")
                acoes.extend(ac)
                self.s_culpados[nome] += 1
        elif sem_causa:
            linhas.append(sem_causa)
        self.ultimo_alerta[chave] = time.time()
        return Problema(chave, titulo, "\n".join(linhas), acoes)

    def marcar_feito(self, acao: Acao):
        if acao.grupo and acao.tipo:
            self.ja_feito.add((acao.grupo, acao.tipo))

    # ------------------------------------------------------------ início da partida
    def inicio_sessao(self, a: Amostra, jogo: Processo):
        from acoes import PLANO_ECONOMIA, plano_de_energia_atual
        self.nova_sessao(jogo.nome)
        probs = []
        d = self.mem.jogo(jogo.nome)
        amig = nome_amigavel(jogo.nome)

        # Remédios aprendidos em partidas anteriores
        if d["remedios"]:
            grupos = self.agrupar(a, jogo)
            acoes, nomes = [], []
            for nome in d["remedios"]:
                g = grupos.get(nome)
                if not g:
                    continue
                ac = self._acoes_para(g, {"cpu", "disco"})
                if ac:
                    acoes.extend(ac)
                    nomes.append(g.amigavel)
            if acoes:
                probs.append(Problema(
                    "remedios", tr("Preparando o PC para {jogo}", jogo=amig),
                    tr("Nas últimas partidas de {jogo}, {progs} atrapalhou. "
                       "Vou cuidar disso antes de você começar.", jogo=amig, progs=juntar(nomes)),
                    acoes))

        if plano_de_energia_atual() == PLANO_ECONOMIA:
            probs.append(Problema(
                "energia", tr("Modo economia de energia"),
                tr("Seu PC está no plano \"Economia de energia\", que segura o desempenho."),
                [Acao(tr("Usar \"Alto desempenho\" enquanto você joga"),
                      self.acoes.plano_alto_desempenho, "energia", "energia")]))

        if a.na_tomada is False:
            probs.append(Problema(
                "bateria", tr("Notebook fora da tomada"),
                tr("Na bateria, o notebook reduz bastante a velocidade da placa de vídeo e da CPU. "
                   "Ligue na tomada para jogar melhor.")))
        return probs

    # ------------------------------------------------------------ durante a partida
    def analisar(self, a: Amostra, jogo: Processo):
        em_foco = a.frente_pid == jogo.pid
        ref_fps = self._ref("fps")
        ref_temp = self._ref("gpu_temp")

        cond = {
            "cpu": a.cpu_total >= 90,
            "ram": a.ram_pct >= 90 or a.ram_livre_mb < 700,
            "temp_gpu": a.gpu_temp is not None and (
                a.gpu_temp >= 87 or (ref_temp is not None and a.gpu_temp >= ref_temp + 10)),
            "temp_cpu": a.cpu_temp is not None and a.cpu_temp >= 95,
            "fps": bool(em_foco and a.fps and ref_fps and a.fps < 0.75 * ref_fps),
            "travadas": em_foco and a.travadas >= 2,
        }
        grupos = self.agrupar(a, jogo)
        cond["disco"] = any(g.disco >= 15 and not g.protegido for g in grupos.values()) or \
            any(g.nome == GRUPO_UPDATE and g.disco >= 5 for g in grupos.values())

        for k, v in cond.items():
            self.cont[k] = self.cont[k] + 1 if v else 0

        # estatísticas da partida (só quando o jogo está na frente)
        if em_foco:
            if a.fps:
                self.s_fps.append(a.fps)
                self.s_quadros.append((a.fps, gargalo(a, jogo)))
            if a.fps_1low:
                self.s_1low.append(a.fps_1low)
            self.s_travadas += a.travadas
            if a.gpu_temp is not None:
                self.s_temp.append(a.gpu_temp)
            self.s_cpu_fundo.append(max(0.0, a.cpu_total - jogo.cpu))
            self.s_ram_livre.append(a.ram_livre_mb)
            if not any(cond.values()):
                if a.fps:
                    self._aprender_vivo("fps", a.fps)
                if a.gpu_temp is not None:
                    self._aprender_vivo("gpu_temp", a.gpu_temp)

        probs = []
        amig = nome_amigavel(jogo.nome)
        agora = time.time()
        # não repete o mesmo culpado em outro aviso por 5 min
        novos = lambda cs: [c for c in cs
                            if agora - self.mencionados.get(c[2], 0) >= ESPERA_ALERTA_S]
        # Enquanto o FPS está caindo, os outros avisos esperam para virar um aviso só.
        esperando_fps = cond["fps"] and self._pode_alertar("fps")

        if self.cont["fps"] >= SUSTENTAR_FPS and self._pode_alertar("fps"):
            queda = (1 - a.fps / ref_fps) * 100
            causas = self.causas(grupos, {"cpu", "disco", "gpu", "ram"} if cond["ram"]
                                 else {"cpu", "disco", "gpu"})
            extra = []
            if "térmica" in a.gpu_limitacoes:
                extra.append(tr("a placa de vídeo está reduzindo a velocidade por causa do calor"))
            if cond["ram"]:
                extra.append(tr("a RAM está quase cheia ({n:.0f}%)", n=a.ram_pct))
            if causas or extra:
                abertura = tr("Seu FPS em {jogo} caiu de ~{ref:.0f} para {fps:.0f} (−{queda:.0f}%).",
                              jogo=amig, ref=ref_fps, fps=a.fps, queda=queda)
                if extra:
                    abertura += " " + tr("Também notei que {coisas}.", coisas=juntar(extra))
                probs.append(self._montar("fps", tr("O FPS caiu"), abertura, causas))
                for k in ("cpu", "disco", "ram", "travadas"):
                    if cond[k]:
                        self.ultimo_alerta[k] = time.time()
            elif queda >= 30:
                # Nenhum programa atrapalhando: é uma área pesada do próprio jogo.
                g = gargalo(a, jogo)
                msg = tr("Seu FPS caiu de ~{ref:.0f} para {fps:.0f}, mas nenhum programa está "
                         "atrapalhando: parece uma área pesada do jogo (multidão, explosões, "
                         "muita coisa na tela).", ref=ref_fps, fps=a.fps)
                if g:
                    msg += " " + tr("Quem está no limite agora é {quem}.", quem=gargalo_txt(g))
                    msg += " " + gargalo_dica(g)
                self.ultimo_alerta["fps"] = time.time() + 15 * 60   # no máx. 1x a cada 20 min
                probs.append(Problema("area_pesada", tr("Área pesada do jogo"), msg))
            else:
                self.ultimo_alerta["fps"] = time.time()   # queda leve sem causa: só observa

        if self.cont["travadas"] >= SUSTENTAR and self._pode_alertar("travadas") and not esperando_fps:
            causas = novos(self.causas(grupos, {"disco", "cpu", "ram"} if cond["ram"]
                                       else {"disco", "cpu"}))
            if causas:
                if a.fps:
                    abertura = tr("O jogo está dando engasgos rápidos ({n} em 2 segundos), mesmo "
                                  "com FPS médio de {fps:.0f}.", n=a.travadas, fps=a.fps)
                else:
                    abertura = tr("O jogo está dando engasgos rápidos.")
                probs.append(self._montar("travadas", tr("Travadinhas"), abertura, causas))
            else:
                self.ultimo_alerta["travadas"] = time.time()   # anota para o resumo da partida

        if self.cont["temp_gpu"] >= SUSTENTAR and self._pode_alertar("temp_gpu"):
            if ref_temp is not None and a.gpu_temp >= ref_temp + 10:
                abertura = tr("Sua placa de vídeo está a {t:.0f} °C, {d:.0f} °C acima do normal "
                              "dela em {jogo}.", t=a.gpu_temp, d=a.gpu_temp - ref_temp, jogo=amig)
            else:
                abertura = tr("Sua placa de vídeo está a {t:.0f} °C, bem quente.", t=a.gpu_temp)
            if "térmica" in a.gpu_limitacoes:
                abertura += " " + tr("Ela já está reduzindo a velocidade para não esquentar mais.")
            causas = novos(self.causas(grupos, {"gpu"}))
            probs.append(self._montar(
                "temp_gpu", tr("Placa de vídeo quente"), abertura, causas,
                tr("Não achei nenhum programa extra usando a placa. A causa provável é poeira, "
                   "ventilação bloqueada ou pasta térmica velha. Isso eu não consigo resolver "
                   "sozinho: vale limpar o PC e deixar o ar circular.")))

        if self.cont["cpu"] >= SUSTENTAR and self._pode_alertar("cpu") and not esperando_fps:
            causas = novos(self.causas(grupos, {"cpu"}))
            if causas:
                probs.append(self._montar(
                    "cpu", tr("CPU no limite"),
                    tr("Sua CPU está em {n:.0f}%, o que pode causar travadas.", n=a.cpu_total),
                    causas))
            else:
                self.ultimo_alerta["cpu"] = time.time()   # é o próprio jogo: nada a fazer

        if self.cont["disco"] >= SUSTENTAR and self._pode_alertar("disco") and not esperando_fps:
            causas = novos(self.causas(grupos, {"disco"}))
            if causas:
                probs.append(self._montar(
                    "disco", tr("Disco ocupado"),
                    tr("Tem programa usando muito o disco, o que costuma causar travadinhas "
                       "e carregamentos lentos."), causas))

        if self.cont["ram"] >= SUSTENTAR and self._pode_alertar("ram") and not esperando_fps:
            causas = novos(self.causas(grupos, {"ram"}))
            probs.append(self._montar(
                "ram", tr("RAM quase cheia"),
                tr("Sua RAM está {n:.0f}% cheia (sobram {livre}). Quando acaba, o Windows usa o "
                   "disco e o jogo engasga.", n=a.ram_pct, livre=_mb_texto(a.ram_livre_mb)),
                causas,
                tr("Quem está usando a RAM é o próprio jogo. Fechar outros programas antes de "
                   "jogar ajuda.")))

        if self.cont["temp_cpu"] >= SUSTENTAR and self._pode_alertar("temp_cpu"):
            probs.append(self._montar(
                "temp_cpu", tr("Processador quente"),
                tr("Seu processador está a {t:.0f} °C. Acima de ~95 °C ele perde velocidade para "
                   "se proteger.", t=a.cpu_temp),
                novos(self.causas(grupos, {"cpu"})),
                tr("Costuma ser poeira, cooler fraco ou pasta térmica velha.")))
        return probs

    # ------------------------------------------------------------ fim da partida
    def fim_sessao(self):
        """Compara a partida com as anteriores e atualiza o que o Sentinela sabe do jogo.

        Retorna lista de (mensagem, obrigatório). Os obrigatórios aparecem mesmo com os
        avisos desligados, mas só quando nenhum jogo está aberto."""
        if not self.jogo_nome:
            return []
        minutos = (time.time() - self.inicio) / 60
        nome = self.jogo_nome
        amig = nome_amigavel(nome)
        if minutos < MIN_MINUTOS_PARTIDA:
            return []
        d = self.mem.jogo(nome)
        ref = d["ref"]
        med = lambda xs: statistics.median(xs) if len(xs) >= 30 else None
        s = {
            "data": time.strftime("%Y-%m-%d %H:%M"),
            "minutos": round(minutos, 1),
            "fps": med(self.s_fps),
            "gpu_temp": med(self.s_temp),
            "cpu_fundo": med(self.s_cpu_fundo),
            "ram_livre": med(self.s_ram_livre),
            "culpados": dict(self.s_culpados),
        }
        msgs = []
        anteriores = d["sessoes"][-5:]

        # ---------- FPS
        if s["fps"]:
            if not ref.get("fps"):
                ref["fps"] = round(s["fps"], 1)
                msgs.append((tr("Aprendi como {jogo} roda no seu PC: ~{fps:.0f} FPS. A partir de "
                                "agora eu comparo cada partida com isso.", jogo=amig, fps=s["fps"]),
                             False))
            else:
                razao = s["fps"] / ref["fps"]
                if razao < 0.85:
                    queda = (1 - razao) * 100
                    novos = [n for n, c in self.s_culpados.items()
                             if c >= 2 and n not in d["remedios"] and n not in PROTEGIDOS
                             and categoria(n) != "antivírus" and n != "svchost.exe"]
                    suspeitos = []
                    if s["gpu_temp"] and ref.get("gpu_temp") and s["gpu_temp"] >= ref["gpu_temp"] + 8:
                        suspeitos.append(tr("a placa de vídeo esquentou mais que o normal"))
                    rams = [x["ram_livre"] for x in anteriores if x.get("ram_livre")]
                    if s["ram_livre"] and rams and s["ram_livre"] < 0.6 * statistics.mean(rams):
                        suspeitos.append(tr("sobrou bem menos RAM livre que nas outras partidas"))
                    cpus = [x["cpu_fundo"] for x in anteriores if x.get("cpu_fundo") is not None]
                    if s["cpu_fundo"] is not None and cpus and s["cpu_fundo"] > statistics.mean(cpus) + 10:
                        suspeitos.append(tr("programas em segundo plano usaram mais CPU que o normal"))

                    if novos:
                        d["remedios"] = (d["remedios"] + novos)[-8:]
                        d["quedas_seguidas"] = 0
                        quem = juntar([tr("o Windows Update") if n == GRUPO_UPDATE
                                       else nome_amigavel(n) for n in novos])
                        msgs.append((tr("{jogo} rodou {queda:.0f}% mais lento que o normal. Descobri "
                                        "que {quem} atrapalhou várias vezes. Da próxima vez que você "
                                        "abrir o jogo, já cuido disso logo no começo.",
                                        jogo=amig, queda=queda, quem=quem), False))
                    else:
                        d["quedas_seguidas"] += 1
                        pistas = (" " + tr("Pistas: {lista}.", lista="; ".join(suspeitos))
                                  if suspeitos else "")
                        n = d["quedas_seguidas"]
                        if n >= PARTIDAS_CONFIRMAR:
                            antes = ref["fps"]
                            ultimas = [x["fps"] for x in anteriores[-(PARTIDAS_CONFIRMAR - 1):]
                                       if x.get("fps")] + [s["fps"]]
                            ref["fps"] = round(statistics.mean(ultimas), 1)
                            d["quedas_seguidas"] = 0
                            msgs.append((
                                tr("{jogo} ficou mais lento em {n} partidas seguidas (~{antes:.0f} → "
                                   "~{agora:.0f} FPS) e não achei nada que eu consiga resolver. Pode "
                                   "ser atualização do jogo, do driver de vídeo ou do Windows.",
                                   jogo=amig, n=n, antes=antes, agora=ref["fps"])
                                + pistas + " " +
                                tr("Atualizei o normal deste jogo para não ficar dando alarme falso. "
                                   "Vale conferir se saiu atualização do driver da placa de vídeo."),
                                True))
                        else:
                            falta = PARTIDAS_CONFIRMAR - n
                            observar = (tr("Vou observar mais 1 partida; se continuar assim, te aviso "
                                           "e atualizo o normal.") if falta == 1 else
                                        tr("Vou observar mais {n} partidas; se continuar assim, te "
                                           "aviso e atualizo o normal.", n=falta))
                            msgs.append((
                                tr("{jogo} rodou {queda:.0f}% mais lento que o normal e ainda não "
                                   "achei a causa.", jogo=amig, queda=queda) + pistas + " " + observar,
                                False))
                elif razao > 1.10:
                    ref["fps"] = round(s["fps"], 1)
                    d["quedas_seguidas"] = 0
                    msgs.append((tr("{jogo} está rodando melhor que antes (~{fps:.0f} FPS). "
                                    "Atualizei o normal.", jogo=amig, fps=s["fps"]), False))
                else:
                    d["quedas_seguidas"] = 0
                    ref["fps"] = round(ref["fps"] * 0.8 + s["fps"] * 0.2, 1)

        # ---------- temperatura da placa
        if s["gpu_temp"]:
            if not ref.get("gpu_temp"):
                ref["gpu_temp"] = round(s["gpu_temp"], 1)
            elif s["gpu_temp"] >= ref["gpu_temp"] + 8:
                d["calor_seguido"] += 1
                if d["calor_seguido"] >= PARTIDAS_CONFIRMAR:
                    antes = ref["gpu_temp"]
                    ref["gpu_temp"] = round(s["gpu_temp"], 1)
                    d["calor_seguido"] = 0
                    msgs.append((
                        tr("Há {n} partidas sua placa de vídeo esquenta mais em {jogo} ({t:.0f} °C, "
                           "antes eram {antes:.0f} °C) e não achei programa nenhum causando isso. "
                           "Isso eu não consigo resolver: costuma ser poeira, ventilação ou pasta "
                           "térmica. Atualizei o normal, mas vale limpar o PC.",
                           n=PARTIDAS_CONFIRMAR, jogo=amig, t=s["gpu_temp"], antes=antes), True))
                else:
                    msgs.append((
                        tr("Sua placa de vídeo ficou em média {t:.0f} °C em {jogo}, {d:.0f} °C acima "
                           "do normal. Se repetir, pode ser poeira ou ventilação.",
                           t=s["gpu_temp"], jogo=amig, d=s["gpu_temp"] - ref["gpu_temp"]), False))
            else:
                d["calor_seguido"] = 0
                ref["gpu_temp"] = round(ref["gpu_temp"] * 0.8 + s["gpu_temp"] * 0.2, 1)

        # ---------- áreas pesadas (os 20% piores momentos da partida)
        if len(self.s_quadros) >= 60:
            pesadas = sorted(self.s_quadros, key=lambda q: q[0])[:len(self.s_quadros) // 5]
            fps_pesado = statistics.median(f for f, _ in pesadas)
            low = statistics.median(self.s_1low) if len(self.s_1low) >= 30 else None
            s["fps_pesado"] = round(fps_pesado, 1)
            s["travadas"] = self.s_travadas
            texto = tr("Nas partes mais pesadas de {jogo} (multidão, explosões, muita coisa na "
                       "tela), seu FPS ficou em ~{fps:.0f}", jogo=amig, fps=fps_pesado)
            if low and low < fps_pesado:
                texto += tr(", com quedas rápidas até ~{n:.0f}", n=low)
            texto += "."
            # só vale a pena falar se as partes pesadas forem bem diferentes do resto
            relevante = bool(s["fps"] and fps_pesado < 0.9 * s["fps"])
            cont_g = Counter(g for _, g in pesadas if g)
            if cont_g:
                principal, qtd = cont_g.most_common(1)[0]
                if qtd / len(pesadas) >= 0.5:
                    texto += " " + tr("O que mais segurou o FPS ali foi {quem} ({pct:.0f}% do tempo).",
                                      quem=gargalo_txt(principal), pct=qtd / len(pesadas) * 100)
                    texto += " " + gargalo_dica(principal)
            ref_p = ref.get("fps_pesado")
            if ref_p and fps_pesado < 0.85 * ref_p:
                texto += " " + tr("Antes, nessas partes, você tinha ~{n:.0f} FPS.", n=ref_p)
                relevante = True
            ref["fps_pesado"] = round(fps_pesado if not ref_p else ref_p * 0.7 + fps_pesado * 0.3, 1)
            por_hora = self.s_travadas / max(minutos / 60, 0.1)
            if self.s_travadas >= 10 and por_hora >= 30:
                texto += " " + tr("Também contei {n} travadinhas (engasgos rápidos) na partida.",
                                  n=self.s_travadas)
                if cont_g.get("disco"):
                    texto += " " + tr("Várias aconteceram enquanto o jogo carregava o mapa do disco.")
                relevante = True
            if relevante:
                msgs.append((texto, False))

        d["sessoes"] = (d["sessoes"] + [s])[-15:]
        self.mem.salvar()
        return msgs
