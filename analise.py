"""Análise geral do PC (o "review" feito quando você clica em "Analisar meu PC")."""
import os
import subprocess
import sys
import time

import psutil

from acoes import PLANO_ALTO, PLANO_ECONOMIA, PLANO_EQUILIBRADO, eh_admin, plano_de_energia_atual
from conhecidos import PROTEGIDOS, nome_amigavel
from fps import MedidorFPS
from idioma import tr

WINDOWS = sys.platform == "win32"
SEM_JANELA = 0x08000000 if WINDOWS else 0
GB = 1024 ** 3


def _programas_na_inicializacao():
    if not WINDOWS:
        return []
    import winreg
    nomes = []
    chaves = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run"),
    ]
    for raiz, caminho in chaves:
        try:
            with winreg.OpenKey(raiz, caminho) as k:
                i = 0
                while True:
                    try:
                        nomes.append(winreg.EnumValue(k, i)[0])
                        i += 1
                    except OSError:
                        break
        except OSError:
            pass
    pasta = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup")
    try:
        nomes += [os.path.splitext(f)[0] for f in os.listdir(pasta) if not f.endswith(".ini")]
    except OSError:
        pass
    return nomes


def _tipo_do_disco():
    if not WINDOWS:
        return None
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-PhysicalDisk | Select-Object -ExpandProperty MediaType) -join ','"],
            capture_output=True, text=True, timeout=20, creationflags=SEM_JANELA)
        tipos = [t.strip() for t in r.stdout.split(",") if t.strip()]
        return tipos or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def analisar_pc(coletor=None):
    """Retorna uma lista de linhas de texto com o resultado."""
    L = []
    ok, aviso = "✅", "⚠️"

    vm = psutil.virtual_memory()
    total = vm.total / GB
    if total < 7.5:
        L.append(aviso + " " + tr("RAM: {n:.0f} GB. Para jogos atuais, 16 GB é o ideal; esse é "
                                  "provavelmente o upgrade que mais ajudaria.", n=total))
    elif total < 15:
        L.append(ok + " " + tr("RAM: {n:.0f} GB. Dá para a maioria dos jogos; 16 GB seria o ideal.",
                               n=total))
    else:
        L.append(ok + " " + tr("RAM: {n:.0f} GB.", n=total))
    L.append("   " + tr("Agora, com o PC parado, {n:.0f}% da RAM já está em uso.", n=vm.percent))

    unidade = (os.environ.get("SystemDrive") or "C:") + "\\" if WINDOWS else "/"
    try:
        d = psutil.disk_usage(unidade)
        livre = d.free / GB
        if livre < 20 or d.percent > 90:
            L.append(aviso + " " + tr("Disco do sistema com só {n:.0f} GB livres. Pouco espaço deixa "
                                      "o Windows lento e atrapalha a memória virtual.", n=livre))
        else:
            L.append(ok + " " + tr("Disco do sistema: {n:.0f} GB livres.", n=livre))
    except OSError:
        pass

    tipos = _tipo_do_disco()
    if tipos:
        if any(t.upper() == "HDD" for t in tipos) and not any(t.upper() == "SSD" for t in tipos):
            L.append(aviso + " " + tr("Seu PC usa HD (disco mecânico). Trocar por um SSD é o upgrade "
                                      "que mais acelera carregamentos e o Windows em geral."))
        elif any(t.upper() == "SSD" for t in tipos):
            L.append(ok + " " + tr("Você tem SSD."))

    plano = plano_de_energia_atual()
    nomes_plano = {PLANO_ECONOMIA: tr("Economia de energia"), PLANO_EQUILIBRADO: tr("Equilibrado"),
                   PLANO_ALTO: tr("Alto desempenho")}
    if plano == PLANO_ECONOMIA:
        L.append(aviso + " " + tr("Plano de energia em \"Economia\". Eu troco sozinho durante os "
                                  "jogos, e volto depois."))
    elif plano:
        L.append(ok + " " + tr("Plano de energia: {nome}.",
                               nome=nomes_plano.get(plano, tr("personalizado"))))

    inicio = _programas_na_inicializacao()
    if len(inicio) > 8:
        lista = ", ".join(inicio[:10]) + ("..." if len(inicio) > 10 else "")
        L.append(aviso + " " + tr("{n} programas abrem junto com o Windows: {lista}. Desative os que "
                                  "não usa em Gerenciador de Tarefas > Aplicativos de inicialização.",
                                  n=len(inicio), lista=lista))
    elif inicio:
        L.append(ok + " " + tr("{n} programas abrem junto com o Windows.", n=len(inicio)))

    ligado_h = (time.time() - psutil.boot_time()) / 3600
    if ligado_h > 24 * 5:
        L.append(aviso + " " + tr("O PC está ligado sem reiniciar há {n:.0f} dias. Reiniciar de vez "
                                  "em quando limpa a memória e termina atualizações pendentes.",
                                  n=ligado_h / 24))

    # quem está pesado agora
    psutil.cpu_percent(None)
    procs = list(psutil.process_iter(["name"]))
    for p in procs:
        try:
            p.cpu_percent(None)
        except psutil.Error:
            pass
    time.sleep(1.5)
    n = psutil.cpu_count() or 1
    grupos = {}
    for p in procs:
        nome = (p.info.get("name") or "").lower()
        if not nome or nome in PROTEGIDOS or nome == "svchost.exe":
            continue
        try:
            cpu = p.cpu_percent(None) / n
            ram = p.memory_info().rss / (1024 * 1024)
        except psutil.Error:
            continue
        g = grupos.setdefault(nome, [0.0, 0.0])
        g[0] += cpu
        g[1] += ram
    pesados = sorted(grupos.items(), key=lambda x: -(x[1][1] + x[1][0] * 50))[:5]
    pesados = [(nome, c, r) for nome, (c, r) in pesados if r >= 300 or c >= 5]
    if pesados:
        L.append(aviso + " " + tr("Programas mais pesados abertos agora:"))
        for nome, c, r in pesados:
            L.append("   • " + tr("{prog}: {ram:.0f} MB de RAM, {cpu:.0f}% de CPU",
                                  prog=nome_amigavel(nome), ram=r, cpu=c))

    # o que o Sentinela FPS consegue vigiar
    L.append("")
    L.append(tr("O que eu consigo vigiar neste PC:"))
    if coletor is not None:
        L.append(f"   {'✅' if coletor.gpu_pdh.ok else '❌'} " + tr("Uso da placa de vídeo por programa"))
        if coletor.nvidia.ok:
            L.append("   ✅ " + tr("Temperatura da placa ({nome})", nome=coletor.nvidia.nome))
        elif coletor.lhm.w is not None:
            L.append("   ✅ " + tr("Temperaturas pelo LibreHardwareMonitor"))
        else:
            L.append("   ❌ " + tr("Temperatura da placa (instale/abra o LibreHardwareMonitor, veja o README)"))
    tem_fps = MedidorFPS().disponivel
    L.append(("   ✅ FPS" if tem_fps else
              "   ❌ FPS " + tr("(coloque o PresentMon na pasta, veja o README)")))
    L.append(("   ✅ " + tr("Administrador")) if eh_admin() else
             ("   ⚠️ " + tr("Administrador") + " " +
              tr("(sem isso não consigo pausar o Windows Update nem medir FPS)")))
    return L
