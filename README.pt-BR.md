# 🛡️ Sentinela FPS

🇺🇸 [Read in English](README.md)

**Vigia o desempenho do seu PC enquanto você joga, descobre o que está atrapalhando e resolve, sem você precisar sair do jogo.**

Outros programas mostram números (FPS, temperatura, RAM) e deixam você adivinhar o problema. O Sentinela FPS **aprende como cada jogo roda normalmente no seu PC**. Quando algo foge do normal, ele **explica a causa em português** e corrige.

```
⚠️ O FPS caiu
Seu FPS em Cyberpunk caiu de ~92 para 55 (−40%).
O que encontrei:
• O Windows Update está trabalhando em segundo plano (12% da CPU, 25 MB/s do disco).
✅ Pausei o Windows Update. Ele volta sozinho quando você fechar o jogo.
```

```
📚 Analisei sua partida
Nas partes mais pesadas de Cyberpunk (multidão, explosões), seu FPS ficou em ~48,
com quedas rápidas até ~31. O que mais segurou o FPS ali foi o processador (82% do tempo).
Reduza distância de visão e quantidade de pessoas. Baixar gráficos da placa quase não ajuda aqui.
```

```
⚠️ Placa de vídeo quente
Sua placa de vídeo está a 83 °C, 13 °C acima do normal dela neste jogo.
O que encontrei:
• Google Chrome está usando 18% da placa de vídeo (provavelmente um vídeo ou aba pesada aberta).
```

## O que ele faz

- **Detecta o jogo sozinho** quando ele abre (tela cheia ou uso alto da placa de vídeo).
- **Aprende o normal de cada jogo**: FPS e temperatura médios no *seu* PC.
- **Procura a causa** quando o FPS cai, a placa esquenta, a CPU lota, o disco trava ou a RAM enche: Windows Update, antivírus, navegador, OneDrive, launchers etc.
- **Resolve com segurança**:
  - baixa a prioridade do que está em segundo plano (CPU e disco);
  - libera a RAM parada de outros programas;
  - pausa o Windows Update durante o jogo;
  - sai do modo "Economia de energia" enquanto você joga;
  - fecha programas, **só os que você autorizou** na lista.
- **Analisa as partes pesadas do jogo** (multidão, explosões, muita coisa na tela): mostra o FPS nesses momentos, conta as travadinhas e diz **o que limitou**: placa de vídeo, processador, RAM ou disco. A dica muda conforme o caso: se o processador está no limite, baixar sombras quase não ajuda, e ele te diz isso.
- **Não confunde área pesada com problema**: se o FPS cai porque a cena é pesada e nenhum programa está atrapalhando, ele explica em vez de dar alarme falso.
- **Desfaz tudo quando o jogo fecha.**
- **Fica mais esperto com o tempo.** No fim de cada partida, ele compara com as anteriores:
  - se o jogo ficou mais lento por culpa de algum programa, ele aprende um "remédio" e, na próxima partida, já resolve **antes** de você começar;
  - se o jogo ficou mais lento e não há causa que ele consiga resolver (atualização do jogo, do driver, calor), ele observa **3 partidas** e então dá um **aviso obrigatório** e atualiza o normal do jogo. Esse aviso aparece mesmo com os avisos desligados, mas **nunca durante o jogo**: ele espera você sair.

## Duas opções na tela

1. **Pedir minha autorização** ou **resolver sozinho, automaticamente**.
2. **Mostrar avisos na tela**: ligado ou desligado. Com o modo automático e os avisos desligados, ele trabalha em silêncio e anota tudo no histórico.

Os avisos aparecem pequenos no canto da tela e **não tiram o foco do jogo**.

Disponível em **English** e **Português** (troque quando quiser no menu 🌐). O padrão é inglês.

## Segurança

- **Nunca mexe no processo do jogo** nem em anticheat (Vanguard, EasyAntiCheat, BattlEye, FACEIT...).
- Não mexe em partes do Windows, no antivírus, no Discord nem no OBS.
- Fecha programas pedindo com educação (como clicar no X), e só os da sua lista.
- Tudo é desfeito quando o jogo fecha ou quando você fecha o Sentinela FPS.

## O próprio Sentinela FPS pesa?

Quase nada. Sem jogo aberto, ele só olha qual janela está na frente a cada 3 segundos. Durante o jogo, faz uma leitura completa a cada 2 segundos e roda com **prioridade baixa**: se o PC apertar, o jogo sempre vem primeiro.

## Baixar e usar

1. Entre em **[Releases](https://github.com/SamuPcSOS/SentinelaFPS/releases)** e baixe o **`SentinelaFPS.exe`**.
2. Dê dois cliques. Pronto, não precisa instalar nada.
3. O Windows pode mostrar **"O Windows protegeu o computador"**. Isso acontece com todo programa novo que não tem assinatura digital (que é paga). Clique em **Mais informações → Executar assim mesmo**. O código está todo aqui, aberto, para quem quiser conferir.

Recomendado: clique em **"Abrir como administrador"** ("Run as administrator" em inglês) dentro do programa. Sem isso, ele não consegue pausar o Windows Update nem medir FPS.

Ele precisa estar **aberto, mas não na tela**: pode minimizar e jogar normalmente.

### Rodar pelo código (para programadores)

Instale o [Python 3.10 ou mais novo](https://www.python.org/downloads/) (marque "Add Python to PATH"), baixe o código em **Code → Download ZIP**, extraia e dê dois cliques no **`iniciar.bat`**.

### Extras opcionais

| Para | Faça |
|---|---|
| **Medir FPS, travadinhas e partes pesadas** | Baixe o PresentMon (arquivo `PresentMon-x.x.x-x64.exe`) em [github.com/GameTechDev/PresentMon/releases](https://github.com/GameTechDev/PresentMon/releases) e coloque na mesma pasta do `SentinelaFPS.exe`. |
| **Temperatura em placas AMD/Intel e da CPU** | Instale e deixe aberto o [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor). Placas NVIDIA já funcionam sem ele. |

Sem os extras, o Sentinela FPS continua vigiando CPU, RAM, disco e uso da placa de vídeo.

## Limitações (sendo honesto)

- Só funciona no **Windows 10/11**.
- Não resolve problema de hardware: calor por poeira, pasta térmica velha ou peça fraca. Nesses casos, ele **avisa e explica**.
- Em **tela cheia exclusiva**, alguns jogos escondem os avisos. Use "tela cheia sem bordas" ou o modo automático.
- Jogos online podem ter quedas por causa da internet, que o Sentinela FPS não mede.

## Onde ficam os dados

Em `%APPDATA%\SentinelaFPS`: configurações, o "normal" de cada jogo e o histórico. Nada sai do seu PC.

## Apoie o projeto ❤️

Sou estudante e criei o Sentinela FPS sem ter nem um PC próprio. Com o seu apoio, consigo comprar meu PC e criar ainda mais projetos como este.

Você pode transferir de qualquer banco para a minha chave Pix (Itaú):

`fac98fe7-8eeb-4c77-b272-daf82250155e`

Toda ajuda conta, até uma ⭐ no repositório!

## Licença

MIT. Veja o arquivo [LICENSE](LICENSE).
