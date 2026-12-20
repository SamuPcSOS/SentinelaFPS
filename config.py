"""Configurações do usuário e arquivos de dados (ficam em %APPDATA%\\SentinelaFPS)."""
import json
import os
from dataclasses import asdict, dataclass, field

PASTA_DADOS = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "SentinelaFPS")
ARQ_CONFIG = os.path.join(PASTA_DADOS, "config.json")
ARQ_NORMAL = os.path.join(PASTA_DADOS, "normal_dos_jogos.json")
ARQ_LOG = os.path.join(PASTA_DADOS, "historico.log")


@dataclass
class Config:
    idioma: str = "en"            # "en" = English (padrão), "pt" = Português
    automatico: bool = False      # False = pede autorização antes de otimizar
    avisos: bool = True           # mostrar avisos na tela
    pode_fechar: list = field(default_factory=list)   # ex.: ["chrome.exe"]
    jogos: list = field(default_factory=list)         # jogos que não foram detectados sozinhos
    intervalo_s: float = 2.0


def carregar_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def salvar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def carregar_config() -> Config:
    cfg = Config()
    dados = carregar_json(ARQ_CONFIG, {})
    if isinstance(dados, dict):
        for chave, valor in dados.items():
            if hasattr(cfg, chave):
                setattr(cfg, chave, valor)
    cfg.pode_fechar = [n.strip().lower() for n in cfg.pode_fechar if n.strip()]
    cfg.jogos = [n.strip().lower() for n in cfg.jogos if n.strip()]
    return cfg


def salvar_config(cfg: Config):
    salvar_json(ARQ_CONFIG, asdict(cfg))
