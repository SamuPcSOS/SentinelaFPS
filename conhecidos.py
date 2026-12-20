"""Lista de programas conhecidos: o que cada um é e se o Sentinela pode mexer nele."""

CATEGORIAS = {
    "windows update": {
        "tiworker.exe", "trustedinstaller.exe", "mousocoreworker.exe",
        "usocoreworker.exe", "wuauclt.exe", "waasmedicagent.exe",
        "sihclient.exe", "musnotification.exe", "musnotificationux.exe",
        "compattelrunner.exe", "msiexec.exe",
    },
    "antivírus": {
        "msmpeng.exe", "nissrv.exe", "mpcmdrun.exe", "mpdefendercoreservice.exe",
        "avastsvc.exe", "avgsvc.exe", "mcshield.exe", "bdservicehost.exe",
        "ekrn.exe", "avp.exe", "nortonsecurity.exe",
    },
    "navegador": {
        "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "opera_gx.exe",
        "brave.exe", "vivaldi.exe", "msedgewebview2.exe",
    },
    "launcher": {
        "steamwebhelper.exe", "steam.exe", "epicgameslauncher.exe",
        "epicwebhelper.exe", "battle.net.exe", "eadesktop.exe",
        "eabackgroundservice.exe", "ubisoftconnect.exe", "upc.exe",
        "galaxyclient.exe", "xboxpcapp.exe", "gamingservices.exe",
    },
    "nuvem": {
        "onedrive.exe", "googledrivefs.exe", "dropbox.exe", "megasync.exe",
        "icloudservices.exe",
    },
    "indexação": {
        "searchindexer.exe", "searchprotocolhost.exe", "searchfilterhost.exe",
    },
}

NOMES_AMIGAVEIS = {
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "msedgewebview2.exe": "Edge WebView (usado por vários apps)",
    "firefox.exe": "Firefox",
    "opera.exe": "Opera",
    "opera_gx.exe": "Opera GX",
    "brave.exe": "Brave",
    "tiworker.exe": "Windows Update (instalando)",
    "trustedinstaller.exe": "Windows Update (instalando)",
    "mousocoreworker.exe": "Windows Update",
    "usocoreworker.exe": "Windows Update",
    "msmpeng.exe": "Antivírus do Windows (Defender)",
    "searchindexer.exe": "Indexação de pesquisa do Windows",
    "searchprotocolhost.exe": "Indexação de pesquisa do Windows",
    "onedrive.exe": "OneDrive",
    "googledrivefs.exe": "Google Drive",
    "steamwebhelper.exe": "Steam (navegador interno)",
    "steam.exe": "Steam",
    "epicgameslauncher.exe": "Epic Games Launcher",
    "battle.net.exe": "Battle.net",
    "eadesktop.exe": "EA App",
    "discord.exe": "Discord",
    "spotify.exe": "Spotify",
    "svchost.exe": "Serviço do Windows",
}

# Nunca mexer: partes do Windows, anticheat, voz/stream durante o jogo.
PROTEGIDOS = {
    "system", "registry", "secure system", "memory compression", "idle",
    "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe",
    "lsass.exe", "lsaiso.exe", "dwm.exe", "audiodg.exe", "explorer.exe",
    "fontdrvhost.exe", "conhost.exe", "sihost.exe", "ctfmon.exe",
    "startmenuexperiencehost.exe", "shellexperiencehost.exe",
    "runtimebroker.exe", "taskhostw.exe", "dllhost.exe", "wudfhost.exe",
    "nvcontainer.exe", "nvdisplay.container.exe", "amdrsserv.exe",
    "atiesrxx.exe", "atieclxx.exe", "igfxem.exe",
    # anticheat (mexer neles pode dar ban ou derrubar o jogo)
    "easyanticheat.exe", "easyanticheat_eos.exe", "beservice.exe",
    "bedaisy.exe", "vgc.exe", "vgtray.exe", "faceitservice.exe",
    "faceit.exe", "esportal.exe", "gameguard.exe", "xigncode.exe",
    "riotclientservices.exe", "riot client.exe",
    # voz, stream e gravação: o jogador quer que continuem funcionando
    "discord.exe", "obs64.exe", "obs32.exe", "streamlabs obs.exe",
    "teamspeak.exe", "ts3client_win64.exe", "nvidia share.exe",
    "nvidia overlay.exe", "gamebar.exe", "gamebarftserver.exe",
    "python.exe", "pythonw.exe", "sentinelafps.exe",
}

# Programas que ficam em tela cheia mas não são jogos.
NAO_JOGOS = CATEGORIAS["navegador"] | {
    "explorer.exe", "applicationframehost.exe", "vlc.exe", "mpc-hc64.exe",
    "mpc-be64.exe", "wmplayer.exe", "video.ui.exe", "microsoft.media.player.exe",
    "potplayermini64.exe", "obs64.exe", "discord.exe", "powerpnt.exe",
    "winword.exe", "excel.exe", "acrord32.exe", "acrobat.exe", "code.exe",
    "photoshop.exe", "premiere pro.exe", "afterfx.exe", "resolve.exe",
    "spotify.exe", "netflix.exe", "searchhost.exe", "lockapp.exe",
    "textinputhost.exe", "steam.exe", "steamwebhelper.exe",
    "epicgameslauncher.exe", "battle.net.exe", "eadesktop.exe",
}

# Serviços do Windows ligados a atualização (rodam dentro de svchost.exe).
SERVICOS_UPDATE = ("wuauserv", "UsoSvc", "DoSvc")


def categoria(nome: str) -> str | None:
    for cat, nomes in CATEGORIAS.items():
        if nome in nomes:
            return cat
    return None


def nome_amigavel(nome: str) -> str:
    from idioma import tr
    if nome in NOMES_AMIGAVEIS:
        return tr(NOMES_AMIGAVEIS[nome])
    base = nome[:-4] if nome.endswith(".exe") else nome
    return base[:1].upper() + base[1:]
