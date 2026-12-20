"""Idiomas / Languages.

Os textos ficam escritos em português no código e passam por tr(). Aqui ficam as traduções
para inglês. Para adicionar um idioma novo, crie um dicionário como o EN e registre em IDIOMAS.

Texts are written in Portuguese in the code and go through tr(). The English translations
live here. To add a new language, create a dictionary like EN and register it in IDIOMAS.
"""

IDIOMAS = {"en": "English", "pt": "Português"}
_atual = "en"


def definir(codigo):
    global _atual
    _atual = codigo if codigo in IDIOMAS else "en"


def atual():
    return _atual


def tr(texto, **valores):
    if _atual == "en":
        texto = EN.get(texto, texto)
    return texto.format(**valores) if valores else texto


def juntar(itens):
    """["a", "b", "c"] -> "a, b e c" (ou "a, b and c")."""
    itens = list(itens)
    if len(itens) <= 1:
        return "".join(itens)
    e = " and " if _atual == "en" else " e "
    return ", ".join(itens[:-1]) + e + itens[-1]


EN = {
    # ---------------------------------------------------------------- ações
    "O Windows não deixou mudar a prioridade de {prog} (tente abrir o Sentinela FPS como administrador).":
        "Windows didn't allow changing the priority of {prog} (try running Sentinela FPS as administrator).",
    "Liberei {n:.0f} MB de RAM que {prog} estava segurando parado.":
        "Freed {n:.0f} MB of RAM that {prog} was holding without using.",
    "{prog} não fechou (talvez esteja pedindo para salvar algo).":
        "{prog} didn't close (it may be asking to save something).",
    "O Windows Update já estava parado ou não deixou pausar.":
        "Windows Update was already stopped or couldn't be paused.",
    "O Windows não deixou mudar o plano de energia.":
        "Windows didn't allow changing the power plan.",
    "Baixei a prioridade de {prog}. Ele continua funcionando, mas o jogo vem primeiro.":
        "Lowered the priority of {prog}. It keeps working, but your game comes first.",
    "Só funciona no Windows.": "Only works on Windows.",
    "Tentei liberar a RAM de {prog}, mas o Windows quase não soltou memória.":
        "Tried to free {prog}'s RAM, but Windows released almost nothing.",
    "Fechei {prog}.": "Closed {prog}.",
    "Fechei parte de {prog}; o resto não quis fechar.":
        "Closed part of {prog}; the rest wouldn't close.",
    "Para pausar o Windows Update de vez, abra o Sentinela FPS como administrador. Por enquanto, só baixei a prioridade dele.":
        "To fully pause Windows Update, run Sentinela FPS as administrator. For now, I only lowered its priority.",
    "Pausei o Windows Update. Ele volta sozinho quando você fechar o jogo.":
        "Paused Windows Update. It comes back on its own when you close the game.",
    "Não consegui ler o plano de energia.": "Couldn't read the power plan.",
    "Alto desempenho": "High performance",
    "Equilibrado": "Balanced",
    "Economia de energia": "Power saver",
    "personalizado": "custom",
    "Mudei o plano de energia para \"{plano}\" enquanto você joga.":
        "Switched the power plan to \"{plano}\" while you play.",
    "Devolvi a prioridade normal de {n} processo(s).": "Restored normal priority for {n} process(es).",
    "Liguei o Windows Update de novo.": "Turned Windows Update back on.",
    "Voltei o plano de energia ao que era antes.": "Restored your previous power plan.",

    # ---------------------------------------------------------------- análise do PC
    "O que eu consigo vigiar neste PC:": "What I can monitor on this PC:",
    "Agora, com o PC parado, {n:.0f}% da RAM já está em uso.":
        "Right now, with the PC idle, {n:.0f}% of RAM is already in use.",
    "RAM: {n:.0f} GB. Para jogos atuais, 16 GB é o ideal; esse é provavelmente o upgrade que mais ajudaria.":
        "RAM: {n:.0f} GB. For modern games, 16 GB is ideal; this is probably the upgrade that would help most.",
    "RAM: {n:.0f} GB. Dá para a maioria dos jogos; 16 GB seria o ideal.":
        "RAM: {n:.0f} GB. Enough for most games; 16 GB would be ideal.",
    "RAM: {n:.0f} GB.": "RAM: {n:.0f} GB.",
    "Plano de energia em \"Economia\". Eu troco sozinho durante os jogos, e volto depois.":
        "Power plan is set to \"Power saver\". I switch it during games and switch it back afterwards.",
    "{n} programas abrem junto com o Windows: {lista}. Desative os que não usa em Gerenciador de Tarefas > Aplicativos de inicialização.":
        "{n} programs start with Windows: {lista}. Disable the ones you don't use in Task Manager > Startup apps.",
    "{n} programas abrem junto com o Windows.": "{n} programs start with Windows.",
    "O PC está ligado sem reiniciar há {n:.0f} dias. Reiniciar de vez em quando limpa a memória e termina atualizações pendentes.":
        "Your PC hasn't restarted in {n:.0f} days. Restarting now and then clears memory and finishes pending updates.",
    "Programas mais pesados abertos agora:": "Heaviest programs open right now:",
    "{prog}: {ram:.0f} MB de RAM, {cpu:.0f}% de CPU": "{prog}: {ram:.0f} MB of RAM, {cpu:.0f}% CPU",
    "Uso da placa de vídeo por programa": "Graphics card usage per program",
    "(coloque o PresentMon na pasta, veja o README)": "(put PresentMon in the folder, see the README)",
    "Administrador": "Administrator",
    "(sem isso não consigo pausar o Windows Update nem medir FPS)":
        "(without it I can't pause Windows Update or measure FPS)",
    "Disco do sistema com só {n:.0f} GB livres. Pouco espaço deixa o Windows lento e atrapalha a memória virtual.":
        "System drive has only {n:.0f} GB free. Low space slows Windows down and hurts virtual memory.",
    "Disco do sistema: {n:.0f} GB livres.": "System drive: {n:.0f} GB free.",
    "Seu PC usa HD (disco mecânico). Trocar por um SSD é o upgrade que mais acelera carregamentos e o Windows em geral.":
        "Your PC uses a hard disk (HDD). Switching to an SSD is the upgrade that speeds up loading and Windows the most.",
    "Você tem SSD.": "You have an SSD.",
    "Plano de energia: {nome}.": "Power plan: {nome}.",
    "Temperatura da placa ({nome})": "Graphics card temperature ({nome})",
    "Temperaturas pelo LibreHardwareMonitor": "Temperatures via LibreHardwareMonitor",
    "Temperatura da placa (instale/abra o LibreHardwareMonitor, veja o README)":
        "Graphics card temperature (install/open LibreHardwareMonitor, see the README)",

    # ---------------------------------------------------------------- diagnóstico
    "o Windows Update": "Windows Update",
    "a placa de vídeo": "the graphics card",
    "o processador": "the CPU",
    "a memória RAM": "RAM",
    "o disco (carregando partes do mapa)": "the disk (loading parts of the map)",
    "Para ganhar FPS nessas partes, baixe a resolução ou as sombras, ou ative DLSS/FSR.":
        "To gain FPS in these parts, lower resolution or shadows, or turn on DLSS/FSR.",
    "Para ganhar FPS nessas partes, reduza distância de visão e quantidade de pessoas/multidão. Baixar gráficos da placa quase não ajuda aqui.":
        "To gain FPS in these parts, lower view distance and crowd/NPC density. Lowering graphics settings barely helps here.",
    "Feche outros programas antes de jogar. Mais RAM resolveria de vez.":
        "Close other programs before playing. More RAM would fix it for good.",
    "Instalar o jogo num SSD acabaria com essas travadas.":
        "Installing the game on an SSD would get rid of these stutters.",
    "Pausar o Windows Update até o jogo fechar": "Pause Windows Update until the game closes",
    "Fechar {prog}": "Close {prog}",
    "Baixar a prioridade de {prog}": "Lower the priority of {prog}",
    "Liberar a RAM parada de {prog}": "Free the idle RAM held by {prog}",
    "{n:.0f}% da CPU": "{n:.0f}% CPU",
    "{n:.0f} MB/s do disco": "{n:.0f} MB/s of disk",
    "o Windows Update está trabalhando em segundo plano ({detalhes})":
        "Windows Update is working in the background ({detalhes})",
    "o antivírus está fazendo uma verificação ({n:.0f}% da CPU). Não mexo nele por segurança; ela termina sozinha":
        "the antivirus is running a scan ({n:.0f}% CPU). I don't touch it for safety; it will finish on its own",
    "usando {n:.0f}% da CPU": "using {n:.0f}% of the CPU",
    "usando {n:.0f}% da placa de vídeo": "using {n:.0f}% of the graphics card",
    "lendo/gravando {n:.0f} MB/s no disco": "reading/writing {n:.0f} MB/s on the disk",
    "ocupando {n} de RAM": "taking {n} of RAM",
    "{prog} está {detalhes}": "{prog} is {detalhes}",
    " (provavelmente um vídeo ou aba pesada aberta)": " (probably a video or heavy tab open)",
    ". Feche a aba/vídeo, ou coloque o programa na lista \"pode fechar\"":
        ". Close the tab/video, or add the program to the \"can close\" list",
    "O que encontrei:": "What I found:",
    "Preparando o PC para {jogo}": "Getting your PC ready for {jogo}",
    "Nas últimas partidas de {jogo}, {progs} atrapalhou. Vou cuidar disso antes de você começar.":
        "In your last {jogo} sessions, {progs} got in the way. I'll take care of it before you start.",
    "Modo economia de energia": "Power saver mode",
    "Seu PC está no plano \"Economia de energia\", que segura o desempenho.":
        "Your PC is on the \"Power saver\" plan, which holds performance back.",
    "Usar \"Alto desempenho\" enquanto você joga": "Use \"High performance\" while you play",
    "Notebook fora da tomada": "Laptop unplugged",
    "Na bateria, o notebook reduz bastante a velocidade da placa de vídeo e da CPU. Ligue na tomada para jogar melhor.":
        "On battery, laptops slow the graphics card and CPU down a lot. Plug it in for better performance.",
    "a placa de vídeo está reduzindo a velocidade por causa do calor":
        "the graphics card is slowing itself down because of heat",
    "a RAM está quase cheia ({n:.0f}%)": "RAM is almost full ({n:.0f}%)",
    "Seu FPS em {jogo} caiu de ~{ref:.0f} para {fps:.0f} (−{queda:.0f}%).":
        "Your FPS in {jogo} dropped from ~{ref:.0f} to {fps:.0f} (−{queda:.0f}%).",
    "Também notei que {coisas}.": "I also noticed that {coisas}.",
    "O FPS caiu": "FPS dropped",
    "Seu FPS caiu de ~{ref:.0f} para {fps:.0f}, mas nenhum programa está atrapalhando: parece uma área pesada do jogo (multidão, explosões, muita coisa na tela).":
        "Your FPS dropped from ~{ref:.0f} to {fps:.0f}, but no program is getting in the way: this looks like a heavy area of the game (crowds, explosions, lots on screen).",
    "Quem está no limite agora é {quem}.": "What's maxed out right now is {quem}.",
    "Área pesada do jogo": "Heavy area of the game",
    "O jogo está dando engasgos rápidos ({n} em 2 segundos), mesmo com FPS médio de {fps:.0f}.":
        "The game is stuttering ({n} in 2 seconds), even with an average of {fps:.0f} FPS.",
    "O jogo está dando engasgos rápidos.": "The game is stuttering.",
    "Travadinhas": "Stutters",
    "Sua placa de vídeo está a {t:.0f} °C, {d:.0f} °C acima do normal dela em {jogo}.":
        "Your graphics card is at {t:.0f} °C, {d:.0f} °C above its normal in {jogo}.",
    "Sua placa de vídeo está a {t:.0f} °C, bem quente.": "Your graphics card is at {t:.0f} °C, quite hot.",
    "Ela já está reduzindo a velocidade para não esquentar mais.":
        "It's already slowing itself down to avoid heating up more.",
    "Placa de vídeo quente": "Graphics card running hot",
    "Não achei nenhum programa extra usando a placa. A causa provável é poeira, ventilação bloqueada ou pasta térmica velha. Isso eu não consigo resolver sozinho: vale limpar o PC e deixar o ar circular.":
        "I didn't find any other program using the card. The likely cause is dust, blocked airflow or old thermal paste. I can't fix that myself: it's worth cleaning your PC and letting air flow.",
    "CPU no limite": "CPU maxed out",
    "Sua CPU está em {n:.0f}%, o que pode causar travadas.": "Your CPU is at {n:.0f}%, which can cause stutters.",
    "Disco ocupado": "Disk busy",
    "Tem programa usando muito o disco, o que costuma causar travadinhas e carregamentos lentos.":
        "A program is using the disk heavily, which usually causes stutters and slow loading.",
    "RAM quase cheia": "RAM almost full",
    "Sua RAM está {n:.0f}% cheia (sobram {livre}). Quando acaba, o Windows usa o disco e o jogo engasga.":
        "Your RAM is {n:.0f}% full ({livre} left). When it runs out, Windows uses the disk and the game stutters.",
    "Quem está usando a RAM é o próprio jogo. Fechar outros programas antes de jogar ajuda.":
        "The game itself is using the RAM. Closing other programs before playing helps.",
    "Processador quente": "Processor running hot",
    "Seu processador está a {t:.0f} °C. Acima de ~95 °C ele perde velocidade para se proteger.":
        "Your processor is at {t:.0f} °C. Above ~95 °C it slows down to protect itself.",
    "Costuma ser poeira, cooler fraco ou pasta térmica velha.":
        "This is usually dust, a weak cooler or old thermal paste.",

    # ---------------------------------------------------------------- fim da partida
    "Aprendi como {jogo} roda no seu PC: ~{fps:.0f} FPS. A partir de agora eu comparo cada partida com isso.":
        "I learned how {jogo} runs on your PC: ~{fps:.0f} FPS. From now on I'll compare every session to that.",
    "a placa de vídeo esquentou mais que o normal": "the graphics card ran hotter than normal",
    "sobrou bem menos RAM livre que nas outras partidas": "there was much less free RAM than in other sessions",
    "programas em segundo plano usaram mais CPU que o normal": "background programs used more CPU than normal",
    "{jogo} rodou {queda:.0f}% mais lento que o normal. Descobri que {quem} atrapalhou várias vezes. Da próxima vez que você abrir o jogo, já cuido disso logo no começo.":
        "{jogo} ran {queda:.0f}% slower than normal. I found that {quem} got in the way several times. Next time you open the game, I'll handle it right at the start.",
    "Pistas: {lista}.": "Clues: {lista}.",
    "{jogo} ficou mais lento em {n} partidas seguidas (~{antes:.0f} → ~{agora:.0f} FPS) e não achei nada que eu consiga resolver. Pode ser atualização do jogo, do driver de vídeo ou do Windows.":
        "{jogo} was slower for {n} sessions in a row (~{antes:.0f} → ~{agora:.0f} FPS) and I found nothing I can fix. It may be a game, graphics driver or Windows update.",
    "Atualizei o normal deste jogo para não ficar dando alarme falso. Vale conferir se saiu atualização do driver da placa de vídeo.":
        "I updated this game's normal so I don't keep raising false alarms. It's worth checking for a new graphics driver.",
    "{jogo} rodou {queda:.0f}% mais lento que o normal e ainda não achei a causa.":
        "{jogo} ran {queda:.0f}% slower than normal and I haven't found the cause yet.",
    "Vou observar mais 1 partida; se continuar assim, te aviso e atualizo o normal.":
        "I'll watch 1 more session; if it stays like this, I'll let you know and update the normal.",
    "Vou observar mais {n} partidas; se continuar assim, te aviso e atualizo o normal.":
        "I'll watch {n} more sessions; if it stays like this, I'll let you know and update the normal.",
    "{jogo} está rodando melhor que antes (~{fps:.0f} FPS). Atualizei o normal.":
        "{jogo} is running better than before (~{fps:.0f} FPS). Updated the normal.",
    "Há {n} partidas sua placa de vídeo esquenta mais em {jogo} ({t:.0f} °C, antes eram {antes:.0f} °C) e não achei programa nenhum causando isso. Isso eu não consigo resolver: costuma ser poeira, ventilação ou pasta térmica. Atualizei o normal, mas vale limpar o PC.":
        "For {n} sessions your graphics card has run hotter in {jogo} ({t:.0f} °C, it used to be {antes:.0f} °C) and no program is causing it. I can't fix that: it's usually dust, airflow or thermal paste. I updated the normal, but it's worth cleaning your PC.",
    "Sua placa de vídeo ficou em média {t:.0f} °C em {jogo}, {d:.0f} °C acima do normal. Se repetir, pode ser poeira ou ventilação.":
        "Your graphics card averaged {t:.0f} °C in {jogo}, {d:.0f} °C above normal. If it happens again, it may be dust or airflow.",
    "Nas partes mais pesadas de {jogo} (multidão, explosões, muita coisa na tela), seu FPS ficou em ~{fps:.0f}":
        "In the heaviest parts of {jogo} (crowds, explosions, lots on screen), your FPS was ~{fps:.0f}",
    ", com quedas rápidas até ~{n:.0f}": ", with quick dips down to ~{n:.0f}",
    "O que mais segurou o FPS ali foi {quem} ({pct:.0f}% do tempo).":
        "What held your FPS back the most there was {quem} ({pct:.0f}% of the time).",
    "Antes, nessas partes, você tinha ~{n:.0f} FPS.": "Before, you had ~{n:.0f} FPS in these parts.",
    "Também contei {n} travadinhas (engasgos rápidos) na partida.":
        "I also counted {n} stutters during the session.",
    "Várias aconteceram enquanto o jogo carregava o mapa do disco.":
        "Several happened while the game was loading the map from disk.",

    # ---------------------------------------------------------------- interface
    "Agora": "Now",
    "Quando eu achar um problema": "When I find a problem",
    "Listas (opcional)": "Lists (optional)",
    "Iniciando...": "Starting...",
    "Placa de vídeo": "Graphics card",
    "Temp. placa": "GPU temp",
    "Temp. CPU": "CPU temp",
    "Pedir minha autorização antes de resolver": "Ask for my permission before fixing",
    "Resolver sozinho, automaticamente": "Fix it automatically",
    "Mostrar avisos na tela": "Show notifications on screen",
    "Modo silencioso: eu resolvo tudo sozinho sem te interromper. Tudo fica anotado no histórico.":
        "Silent mode: I fix everything on my own without interrupting you. Everything is logged in the history.",
    "Eu resolvo sozinho e mostro um aviso rápido dizendo o que fiz.":
        "I fix things on my own and show a quick notification saying what I did.",
    "Eu mostro o problema e a causa, e só resolvo se você clicar em \"Resolver\".":
        "I show the problem and its cause, and only fix it if you click \"Fix\".",
    "Sem avisos e sem modo automático: os problemas ficam guardados aqui, e você resolve pelo botão abaixo.":
        "No notifications and no automatic mode: problems are kept here, and you fix them with the button below.",
    "Resolver o que está pendente ({n})": "Fix pending problems ({n})",
    "Programas que eu posso fechar durante o jogo (ex.: chrome.exe, onedrive.exe)":
        "Programs I'm allowed to close during games (e.g. chrome.exe, onedrive.exe)",
    "Jogos ou programas que não foram detectados sozinhos (ex.: meujogo.exe)":
        "Games or programs that weren't detected automatically (e.g. mygame.exe)",
    "Salvar listas": "Save lists",
    "Listas salvas.": "Lists saved.",
    "Analisar meu PC": "Analyze my PC",
    "Analisando...": "Analyzing...",
    "Análise do PC:": "PC analysis:",
    "Não consegui terminar a análise: {erro}": "Couldn't finish the analysis: {erro}",
    "Abrir como administrador": "Run as administrator",
    "(normal {n:.0f})": "(normal {n:.0f})",
    "Vigiando: {jogo}": "Watching: {jogo}",
    "Esperando um jogo abrir...": "Waiting for a game to open...",
    "Posso:": "I can:",
    "O que eu fiz:": "What I did:",
    "Resolver": "Fix",
    "Agora não": "Not now",
    "Ok, deixei como está.": "Ok, left it as is.",
    "Resolvendo: {titulo}...": "Fixing: {titulo}...",
    "Pronto": "Done",
    "Analisei sua partida": "Session analysis",
    "Importante sobre seu PC": "Important about your PC",
    "Entendi": "Got it",

    # ---------------------------------------------------------------- monitor
    "Pronto. Esperando um jogo abrir...": "Ready. Waiting for a game to open...",
    "Placa de vídeo NVIDIA encontrada: {nome}.": "NVIDIA graphics card found: {nome}.",
    "PresentMon não encontrado: vou vigiar tudo, menos o FPS (veja o README).":
        "PresentMon not found: I'll monitor everything except FPS (see the README).",
    "Jogo detectado: {jogo}. Estou de olho.": "Game detected: {jogo}. I'm keeping an eye on it.",
    "{jogo} fechou depois de {min:.0f} min. Problemas encontrados: {p}, resolvidos: {r}.":
        "{jogo} closed after {min:.0f} min. Problems found: {p}, fixed: {r}.",
    "O jogo já fechou, então não precisei fazer nada.": "The game has already closed, so nothing needed doing.",
    "Falhou: {acao} ({erro})": "Failed: {acao} ({erro})",
    "Erro interno (o Sentinela FPS continua rodando):": "Internal error (Sentinela FPS keeps running):",

    # ---------------------------------------------------------------- nomes de programas
    "Edge WebView (usado por vários apps)": "Edge WebView (used by many apps)",
    "Windows Update (instalando)": "Windows Update (installing)",
    "Antivírus do Windows (Defender)": "Windows antivirus (Defender)",
    "Indexação de pesquisa do Windows": "Windows Search indexing",
    "Steam (navegador interno)": "Steam (built-in browser)",
    "Serviço do Windows": "Windows service",
}
