"""Sentinela FPS: vigia o desempenho enquanto você joga, explica o que está atrapalhando e resolve.

Para abrir: dê dois cliques em iniciar.bat (ou rode: python main.py).
"""
import ctypes
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import scrolledtext, ttk

import idioma
from acoes import eh_admin
from config import ARQ_LOG, PASTA_DADOS, carregar_config, salvar_config
from idioma import IDIOMAS, tr
from monitor import Monitor

NOME_APP = "Sentinela FPS"
WINDOWS = sys.platform == "win32"
FUNDO, CARTAO, TEXTO, SUAVE, VERDE, AMARELO, VERMELHO, AZUL = (
    "#14161c", "#1e2129", "#e8eaf0", "#9aa1b1", "#4ade80", "#facc15", "#f87171", "#60a5fa")

if WINDOWS:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (OSError, AttributeError):
        pass


# ====================================================================== avisos na tela
class Aviso(tk.Toplevel):
    """Caixinha no canto da tela que NÃO rouba o foco do jogo."""
    abertos = []

    def __init__(self, raiz, titulo, mensagem, cor=AZUL, botoes=None, duracao_ms=10000, ao_expirar=None):
        super().__init__(raiz)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg=cor)
        self._ao_expirar = ao_expirar
        corpo = tk.Frame(self, bg=CARTAO, padx=14, pady=12)
        corpo.pack(fill="both", expand=True, padx=(4, 0))
        tk.Label(corpo, text=titulo, bg=CARTAO, fg=TEXTO, font=("Segoe UI", 11, "bold"),
                 anchor="w", justify="left").pack(fill="x")
        tk.Label(corpo, text=mensagem, bg=CARTAO, fg=SUAVE, font=("Segoe UI", 9),
                 wraplength=360, anchor="w", justify="left").pack(fill="x", pady=(4, 0))
        if botoes:
            linha = tk.Frame(corpo, bg=CARTAO)
            linha.pack(fill="x", pady=(10, 0))
            for texto, acao, destaque in botoes:
                def clique(a=acao):
                    self.fechar()
                    a()
                tk.Button(linha, text=texto, command=clique, relief="flat", cursor="hand2",
                          bg=cor if destaque else "#2b2f3a", fg="#0b0b0b" if destaque else TEXTO,
                          activebackground=cor, font=("Segoe UI", 9, "bold"),
                          padx=12, pady=4).pack(side="left", padx=(0, 8))
        else:
            for w in (self, corpo):
                w.bind("<Button-1>", lambda e: self.fechar())
        Aviso.abertos.append(self)
        self.update_idletasks()
        self._posicionar_todos()
        self._sem_foco()
        self._timer = self.after(duracao_ms, self._expirou) if duracao_ms else None

    def _sem_foco(self):
        if not WINDOWS:
            return
        try:
            u = ctypes.windll.user32
            hwnd = u.GetParent(self.winfo_id())
            estilo = u.GetWindowLongW(hwnd, -20)
            # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
            u.SetWindowLongW(hwnd, -20, estilo | 0x08000000 | 0x00000080 | 0x00000008)
        except (OSError, AttributeError):
            pass

    @classmethod
    def _posicionar_todos(cls):
        y = None
        for av in reversed(cls.abertos):
            av.update_idletasks()
            largura, altura = 400, av.winfo_reqheight()
            sw, sh = av.winfo_screenwidth(), av.winfo_screenheight()
            if y is None:
                y = sh - 60
            y -= altura + 10
            av.geometry(f"{largura}x{altura}+{sw - largura - 20}+{max(10, y)}")

    def _expirou(self):
        self.fechar()
        if self._ao_expirar:
            self._ao_expirar()

    def fechar(self):
        if self._timer:
            try:
                self.after_cancel(self._timer)
            except (ValueError, tk.TclError):
                pass
        if self in Aviso.abertos:
            Aviso.abertos.remove(self)
        self.destroy()
        Aviso._posicionar_todos()


# ====================================================================== janela principal
class App:
    def __init__(self, raiz):
        self.raiz = raiz
        self.cfg = carregar_config()
        idioma.definir(self.cfg.idioma)
        self.fila = queue.Queue()
        self.pendentes = []
        self.obrigatorios = []      # avisos que precisam ser vistos (só aparecem fora do jogo)
        self.aviso_obrigatorio = None
        self.em_jogo = False
        self.linhas_log = []
        self.ultimo_status = None
        os.makedirs(PASTA_DADOS, exist_ok=True)

        raiz.title(NOME_APP)
        raiz.configure(bg=FUNDO)
        raiz.geometry("600x840")
        raiz.minsize(520, 600)
        self._estilo()
        self.conteudo = None
        self._montar()

        self.monitor = Monitor(self.cfg, self.fila)
        self.monitor.start()
        raiz.after(200, self._processar_fila)
        raiz.protocol("WM_DELETE_WINDOW", self._sair)

    # ------------------------------------------------------------ visual
    def _estilo(self):
        s = ttk.Style()
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", background=FUNDO, foreground=TEXTO, font=("Segoe UI", 10))
        s.configure("Cartao.TFrame", background=CARTAO)
        s.configure("Cartao.TLabel", background=CARTAO, foreground=TEXTO)
        s.configure("Suave.TLabel", background=CARTAO, foreground=SUAVE, font=("Segoe UI", 9))
        s.configure("Valor.TLabel", background=CARTAO, foreground=TEXTO, font=("Segoe UI", 15, "bold"))
        s.configure("Titulo.TLabel", background=FUNDO, foreground=TEXTO, font=("Segoe UI", 18, "bold"))
        s.configure("Sub.TLabel", background=FUNDO, foreground=SUAVE)
        s.configure("Cartao.TRadiobutton", background=CARTAO, foreground=TEXTO)
        s.configure("Cartao.TCheckbutton", background=CARTAO, foreground=TEXTO)
        s.map("Cartao.TRadiobutton", background=[("active", CARTAO)])
        s.map("Cartao.TCheckbutton", background=[("active", CARTAO)])
        s.configure("TButton", padding=6)
        s.configure("TCombobox", fieldbackground=CARTAO, background=CARTAO, foreground=TEXTO,
                    arrowcolor=TEXTO)
        s.map("TCombobox", fieldbackground=[("readonly", CARTAO)], foreground=[("readonly", TEXTO)],
              selectbackground=[("readonly", CARTAO)], selectforeground=[("readonly", TEXTO)])
        self.raiz.option_add("*TCombobox*Listbox.background", CARTAO)
        self.raiz.option_add("*TCombobox*Listbox.foreground", TEXTO)

    def _cartao(self, pai, titulo):
        f = ttk.Frame(pai, style="Cartao.TFrame", padding=12)
        f.pack(fill="x", padx=14, pady=6)
        ttk.Label(f, text=titulo, style="Cartao.TLabel", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        return f

    def _montar(self):
        """Monta a janela. É chamado de novo quando o idioma muda."""
        if self.conteudo is not None:
            self.conteudo.destroy()
        self.conteudo = ttk.Frame(self.raiz)
        self.conteudo.pack(fill="both", expand=True)
        pai = self.conteudo

        topo = ttk.Frame(pai)
        topo.pack(fill="x", padx=14, pady=(14, 4))
        ttk.Label(topo, text="🛡️ " + NOME_APP, style="Titulo.TLabel").pack(side="left", anchor="w")
        self.var_idioma = tk.StringVar(value=IDIOMAS[idioma.atual()])
        caixa = ttk.Combobox(topo, textvariable=self.var_idioma, values=list(IDIOMAS.values()),
                             state="readonly", width=11)
        caixa.pack(side="right")
        caixa.bind("<<ComboboxSelected>>", self._mudou_idioma)
        ttk.Label(topo, text="🌐", style="Sub.TLabel").pack(side="right", padx=(0, 4))
        self.lbl_estado = ttk.Label(pai, text=tr("Iniciando..."), style="Sub.TLabel")
        self.lbl_estado.pack(anchor="w", padx=14)

        # números ao vivo
        c = self._cartao(pai, tr("Agora"))
        grade = ttk.Frame(c, style="Cartao.TFrame")
        grade.pack(fill="x", pady=(6, 0))
        self.valores = {}
        for i, (chave, nome) in enumerate([("fps", "FPS"), ("cpu", "CPU"), ("ram", "RAM"),
                                           ("gpu", tr("Placa de vídeo")), ("gpu_temp", tr("Temp. placa")),
                                           ("cpu_temp", tr("Temp. CPU"))]):
            cel = ttk.Frame(grade, style="Cartao.TFrame")
            cel.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 28), pady=4)
            ttk.Label(cel, text=nome, style="Suave.TLabel").pack(anchor="w")
            v = ttk.Label(cel, text="—", style="Valor.TLabel")
            v.pack(anchor="w")
            self.valores[chave] = v

        # as duas opções principais
        c = self._cartao(pai, tr("Quando eu achar um problema"))
        self.var_auto = tk.BooleanVar(value=self.cfg.automatico)
        ttk.Radiobutton(c, text=tr("Pedir minha autorização antes de resolver"), value=False,
                        variable=self.var_auto, style="Cartao.TRadiobutton",
                        command=self._mudou_opcoes).pack(anchor="w", pady=(6, 0))
        ttk.Radiobutton(c, text=tr("Resolver sozinho, automaticamente"), value=True,
                        variable=self.var_auto, style="Cartao.TRadiobutton",
                        command=self._mudou_opcoes).pack(anchor="w")
        self.var_avisos = tk.BooleanVar(value=self.cfg.avisos)
        ttk.Checkbutton(c, text=tr("Mostrar avisos na tela"), variable=self.var_avisos,
                        style="Cartao.TCheckbutton", command=self._mudou_opcoes).pack(anchor="w", pady=(8, 0))
        self.lbl_dica = ttk.Label(c, text="", style="Suave.TLabel", wraplength=540)
        self.lbl_dica.pack(anchor="w", pady=(4, 0))
        self.btn_pendentes = ttk.Button(c, text="", command=self._resolver_pendentes)
        self._atualizar_dica()

        # listas
        c = self._cartao(pai, tr("Listas (opcional)"))
        ttk.Label(c, text=tr("Programas que eu posso fechar durante o jogo (ex.: chrome.exe, onedrive.exe)"),
                  style="Suave.TLabel").pack(anchor="w", pady=(6, 0))
        self.ent_fechar = ttk.Entry(c)
        self.ent_fechar.insert(0, ", ".join(self.cfg.pode_fechar))
        self.ent_fechar.pack(fill="x")
        ttk.Label(c, text=tr("Jogos ou programas que não foram detectados sozinhos (ex.: meujogo.exe)"),
                  style="Suave.TLabel").pack(anchor="w", pady=(6, 0))
        self.ent_jogos = ttk.Entry(c)
        self.ent_jogos.insert(0, ", ".join(self.cfg.jogos))
        self.ent_jogos.pack(fill="x")
        ttk.Button(c, text=tr("Salvar listas"), command=self._salvar_listas).pack(anchor="e", pady=(8, 0))

        # botões
        linha = ttk.Frame(pai)
        linha.pack(fill="x", padx=14, pady=4)
        self.btn_analise = ttk.Button(linha, text="🔍 " + tr("Analisar meu PC"), command=self._analisar)
        self.btn_analise.pack(side="left")
        if WINDOWS and not eh_admin():
            ttk.Button(linha, text=tr("Abrir como administrador"),
                       command=self._reabrir_admin).pack(side="left", padx=8)

        # histórico
        self.txt = scrolledtext.ScrolledText(pai, height=12, bg=CARTAO, fg=TEXTO,
                                             insertbackground=TEXTO, relief="flat",
                                             font=("Segoe UI", 9), wrap="word", padx=10, pady=8)
        self.txt.pack(fill="both", expand=True, padx=14, pady=(6, 14))
        if self.linhas_log:
            self.txt.insert("end", "".join(self.linhas_log))
            self.txt.see("end")
        self.txt.configure(state="disabled")
        if self.ultimo_status:
            self._ev_status(self.ultimo_status)

    # ------------------------------------------------------------ opções
    def _mudou_idioma(self, _evento=None):
        codigo = next(k for k, v in IDIOMAS.items() if v == self.var_idioma.get())
        if codigo == idioma.atual():
            return
        idioma.definir(codigo)
        self.cfg.idioma = codigo
        salvar_config(self.cfg)
        self._montar()

    def _mudou_opcoes(self):
        self.cfg.automatico = self.var_auto.get()
        self.cfg.avisos = self.var_avisos.get()
        salvar_config(self.cfg)
        self._atualizar_dica()

    def _atualizar_dica(self):
        if self.cfg.automatico and not self.cfg.avisos:
            dica = tr("Modo silencioso: eu resolvo tudo sozinho sem te interromper. Tudo fica "
                      "anotado no histórico.")
        elif self.cfg.automatico:
            dica = tr("Eu resolvo sozinho e mostro um aviso rápido dizendo o que fiz.")
        elif self.cfg.avisos:
            dica = tr("Eu mostro o problema e a causa, e só resolvo se você clicar em \"Resolver\".")
        else:
            dica = tr("Sem avisos e sem modo automático: os problemas ficam guardados aqui, e você "
                      "resolve pelo botão abaixo.")
        self.lbl_dica.configure(text=dica)
        self._atualizar_pendentes()

    def _atualizar_pendentes(self):
        if self.pendentes:
            self.btn_pendentes.configure(
                text=tr("Resolver o que está pendente ({n})", n=len(self.pendentes)))
            self.btn_pendentes.pack(anchor="w", pady=(8, 0))
        else:
            self.btn_pendentes.pack_forget()

    def _salvar_listas(self):
        separar = lambda s: [x.strip().lower() for x in s.replace(";", ",").split(",") if x.strip()]
        self.cfg.pode_fechar = separar(self.ent_fechar.get())
        self.cfg.jogos = separar(self.ent_jogos.get())
        salvar_config(self.cfg)
        self._log("💾 " + tr("Listas salvas."))

    # ------------------------------------------------------------ histórico
    def _log(self, texto):
        linha = f"[{time.strftime('%H:%M:%S')}] {texto}\n"
        self.linhas_log = (self.linhas_log + [linha])[-500:]
        self.txt.configure(state="normal")
        self.txt.insert("end", linha)
        self.txt.see("end")
        self.txt.configure(state="disabled")
        try:
            with open(ARQ_LOG, "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d ") + linha)
        except OSError:
            pass

    # ------------------------------------------------------------ eventos do monitor
    def _processar_fila(self):
        try:
            while True:
                ev = self.fila.get_nowait()
                getattr(self, "_ev_" + ev[0])(*ev[1:])
        except queue.Empty:
            pass
        self.raiz.after(200, self._processar_fila)

    def _ev_log(self, texto):
        self._log(texto)

    def _ev_status(self, s):
        self.ultimo_status = s
        fmt = lambda v, suf="": "—" if v is None else f"{v:.0f}{suf}"
        self.valores["cpu"].configure(text=fmt(s["cpu"], "%"))
        self.valores["ram"].configure(text=fmt(s["ram"], "%"))
        self.valores["gpu"].configure(text=fmt(s["gpu"], "%"))
        self.valores["gpu_temp"].configure(text=fmt(s["gpu_temp"], " °C"))
        self.valores["cpu_temp"].configure(text=fmt(s["cpu_temp"], " °C"))
        fps = fmt(s["fps"])
        if s["fps"] is not None and s["fps_normal"]:
            fps += "  " + tr("(normal {n:.0f})", n=s["fps_normal"])
        self.valores["fps"].configure(text=fps)
        if s["jogo"]:
            self.lbl_estado.configure(text="🎮 " + tr("Vigiando: {jogo}", jogo=s["jogo"]),
                                      foreground=VERDE)
        else:
            self.lbl_estado.configure(text=tr("Esperando um jogo abrir..."), foreground=SUAVE)
        self.em_jogo = bool(s["jogo"])
        self._mostrar_obrigatorio()

    def _ev_info(self, prob):
        self._log(f"ℹ️ {prob.titulo}: {prob.mensagem}")
        if self.cfg.avisos:
            Aviso(self.raiz, prob.titulo, prob.mensagem, cor=AMARELO, duracao_ms=15000)

    def _ev_resolvido(self, prob, resultados):
        self._log(f"⚠️ {prob.titulo}: {prob.mensagem}")
        for r in resultados:
            self._log("   ✅ " + r)
        if self.cfg.avisos:
            Aviso(self.raiz, "✅ " + prob.titulo, prob.mensagem + "\n\n" + tr("O que eu fiz:") + "\n" +
                  "\n".join("• " + r for r in resultados), cor=VERDE, duracao_ms=12000)

    def _ev_perguntar(self, prob):
        self._log(f"⚠️ {prob.titulo}: {prob.mensagem}")
        self._log("   " + tr("Posso:") + " " + "; ".join(a.descricao for a in prob.acoes))
        if self.cfg.avisos:
            Aviso(self.raiz, "⚠️ " + prob.titulo,
                  prob.mensagem + "\n\n" + tr("Posso:") + "\n" +
                  "\n".join("• " + a.descricao for a in prob.acoes),
                  cor=AMARELO, duracao_ms=30000,
                  botoes=[(tr("Resolver"), lambda: self._resolver(prob), True),
                          (tr("Agora não"), lambda: self._log("   " + tr("Ok, deixei como está.")), False)],
                  ao_expirar=lambda: self._adicionar_pendente(prob))
        else:
            self._adicionar_pendente(prob)

    def _ev_aprendizado(self, msg, obrigatorio=False):
        self._log(("❗ " if obrigatorio else "📚 ") + msg)
        if obrigatorio:
            self.obrigatorios.append(msg)
            self._mostrar_obrigatorio()
        elif self.cfg.avisos and not self.em_jogo:
            Aviso(self.raiz, "📚 " + tr("Analisei sua partida"), msg, cor=AZUL, duracao_ms=20000)

    def _mostrar_obrigatorio(self):
        """Aviso obrigatório: aparece mesmo com avisos desligados, mas nunca durante um jogo.
        Fica na tela até você clicar em "Entendi"."""
        aberto = self.aviso_obrigatorio
        if self.em_jogo:
            if aberto is not None:              # um jogo abriu: some e volta depois
                self.aviso_obrigatorio = None
                aberto.fechar()
            return
        if aberto is not None or not self.obrigatorios:
            return
        msg = self.obrigatorios[0]

        def entendi():
            if self.obrigatorios and self.obrigatorios[0] == msg:
                self.obrigatorios.pop(0)
            self.aviso_obrigatorio = None
            self.raiz.after(300, self._mostrar_obrigatorio)
        self.aviso_obrigatorio = Aviso(self.raiz, "❗ " + tr("Importante sobre seu PC"), msg,
                                       cor=VERMELHO, duracao_ms=None,
                                       botoes=[(tr("Entendi"), entendi, True)])

    def _ev_feito(self, prob, resultados):
        for r in resultados:
            self._log("   ✅ " + r)
        if self.cfg.avisos:
            Aviso(self.raiz, "✅ " + tr("Pronto"), "\n".join("• " + r for r in resultados), cor=VERDE)

    # ------------------------------------------------------------ resolver
    def _resolver(self, prob):
        self._log("   " + tr("Resolvendo: {titulo}...", titulo=prob.titulo))
        threading.Thread(target=lambda: self.fila.put(("feito", prob, self.monitor.executar(prob))),
                         daemon=True).start()

    def _adicionar_pendente(self, prob):
        if prob not in self.pendentes:
            self.pendentes.append(prob)
        self._atualizar_pendentes()

    def _resolver_pendentes(self):
        lista, self.pendentes = self.pendentes, []
        self._atualizar_pendentes()
        for prob in lista:
            self._resolver(prob)

    # ------------------------------------------------------------ análise
    def _analisar(self):
        self.btn_analise.configure(state="disabled", text=tr("Analisando..."))

        def tarefa():
            from analise import analisar_pc
            try:
                linhas = analisar_pc(getattr(self.monitor, "coletor", None))
            except Exception as e:
                linhas = [tr("Não consegui terminar a análise: {erro}", erro=e)]
            self.fila.put(("analise", linhas))
        threading.Thread(target=tarefa, daemon=True).start()

    def _ev_analise(self, linhas):
        self.btn_analise.configure(state="normal", text="🔍 " + tr("Analisar meu PC"))
        self._log("🔍 " + tr("Análise do PC:") + "\n" + "\n".join(linhas))

    # ------------------------------------------------------------ admin / sair
    def _reabrir_admin(self):
        if getattr(sys, "frozen", False):
            exe, params = sys.executable, ""
        else:
            exe, params = sys.executable, f'"{os.path.abspath(__file__)}"'
        r = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
        if r > 32:
            self._sair()

    def _sair(self):
        self.monitor.parar()
        self.monitor.join(timeout=6)
        try:
            self.monitor.acoes.restaurar()
        except Exception:
            pass
        self.raiz.destroy()


def main():
    raiz = tk.Tk()
    App(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
