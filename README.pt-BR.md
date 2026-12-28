<div align="center">

# FreeDock

**Liberte o seu MiraBox N4.**
Driver e editor visual de código aberto para o MiraBox N4 StreamDock, no Windows 11 e no Linux.
Substitui o app do fabricante: sem conta, sem nuvem, sem telemetria.

[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-5b8cff.svg)](LICENSE)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0ea5e9)
![Linux](https://img.shields.io/badge/Linux-X11%20%7C%20Wayland-22c55e)
![Python](https://img.shields.io/badge/python-3.11%2B-facc15)

[English](README.md) · **Português** · [Español](README.es.md)

<img src="docs/img/editor.png" alt="Editor do FreeDock com a réplica ao vivo do N4" width="900">

</div>

---

## Por quê

O N4 é um ótimo hardware com um app frustrante: roda só em Windows e macOS, vem com um perfil
padrão em chinês, enfia os plugins dentro de um navegador e precisa de uns 30 processos rodando só
para mostrar ícones. O FreeDock conversa com o deck direto por USB HID. É um app só, pequeno, que
dá o mesmo controle no Linux e traz o que o app oficial nunca teve.

## Recursos

| | |
|---|---|
| 🖥️ **Editor visual ao vivo** | Uma réplica clicável do N4 que espelha as telas reais quadro a quadro. Arraste teclas para trocar de lugar, use o clique direito para copiar e colar, escolha entre mais de 1.500 ícones ou use suas próprias imagens. |
| ✨ **Animações** | Efeito de tecla afundando e ondulação ao soltar, transição de página que varre o deck, animação de inicialização e protetor de tela "aurora" com relógio. |
| 📊 **Widgets ao vivo** | Relógio, data, clima, CPU/GPU/RAM, rede, volume, estado do microfone, Pomodoro, cronômetro, status do OBS. |
| 🏎️ **Assetto Corsa** | Marcha, voltas (roxo = melhor volta), posição, combustível, balanço de freio e temperatura dos pneus, direto da memória compartilhada. **Shift lights** na fileira de cima. As teclas disparam os *seus* binds, lidos do `controls.ini`. |
| ✈️ **Flight Simulator 2020/2024** | Página de piloto automático: os knobs ajustam HDG, ALT, VS e BARO, e a faixa mostra os valores ao vivo. Trem, flaps, luzes e freios acendem conforme o simulador. Usa o SimConnect direto, sem SDK nem add-on pago. |
| 🎨 **Personalize tudo** | Cada tecla, widget e página: 16 paletas prontas, 6 temas globais de 1 clique, seletor gráfico de degradê, seletor de ícones com categorias/favoritos/busca em português, qualquer fonte instalada, imagens e **GIFs animados**, e **18 animações** com galeria ao vivo (pulso, brilho, neon, quicar, glitch, equalizador, reflexo, arco-íris...). Guia: [docs/CUSTOMIZE.md](docs/CUSTOMIZE.md). |
| 🔄 **Atualização automática** | Verifica novas versões no GitHub ao iniciar, baixa e instala automaticamente (AppImage no Linux e `.zip` no Windows) com validação SHA-256, seleção de canal (Estável ou Nightly) e botão para forçar atualização manual em *Configurações → Atualizações*. |
| 🚚 **Euro Truck e American Truck Simulator** | Velocidade com o limite, marcha, combustível e autonomia, entrega, rota, tempo até o descanso, piloto automático e retarder nos knobs. Motor, faróis, giroflex e alerta acendem junto com o caminhão. As teclas disparam os *seus* binds do `controls.sii`. Telemetria pelo plugin comunitário [scs-sdk-plugin](https://github.com/RenCloud/scs-sdk-plugin). |
| 🚗 **BeamNG.drive** | Velocidade, marcha com barra de giro, combustível, temperatura do motor, turbo, ESC e faróis pelo OutGauge que já vem no BeamNG. Ignição, freio de mão, recuperar, câmeras e câmera lenta usam os seus binds. |
| 🛻 **Motor Town, AC EVO e outros** | Motor Town: velocidade com o limite da via, marcha, combustível, piloto automático e dinheiro pela telemetria UDP do próprio jogo, setas na fita de LED. Assetto Corsa EVO: marcha, velocidade, giro, combustível e luzes de troca pela memória compartilhada. Páginas que abrem sozinhas para Street Legal Racing Redline, New Star GP, Need for Speed Heat e City Car Driving 2.0, com as teclas de cada jogo. |
| 🤖 **Assistentes de IA** | Abra o Claude Code, o Codex ou o OpenCode com uma tecla. As teclas mostram quando cada um está **trabalhando, terminou ou espera por você** (a faixa anuncia e as luzes piscam), e o uso do plano em 5 horas e na semana. Um clique conecta os ganchos; qualquer script também pode avisar o deck (`freedock notify` ou HTTP em 127.0.0.1). |
| 🌈 **Luzes RGB** | Momentos do jogo e um flash quando uma IA termina na fita LED Ambibox/SyncLight, shift lights em teclados Razer Chroma (na fita também, se quiser). Desenhado por cima do ambilight do [Ambibox LED](https://github.com/agentkyo/ambibox-led-ambilight). |
| 🔊 **Mesa de som** | Uma página **Sons & DJ**: toque numa tecla e seus amigos ouvem o som **pelo seu microfone** (Discord, jogos); segure e só você ouve, no fone. Cole um **link do YouTube** (com início/fim) ou escolha qualquer arquivo de áudio para criar uma tecla de meme. Knobs de volume do sistema, volume do mic, mudo e volume dos sons. Vem com 8 sons originais. [Como configurar →](docs/SOUNDBOARD.md) |
| 🧭 **Você nunca se perde** | Em qualquer página, **segure uma tecla por 1,2 s** para abrir o menu de páginas. Toque na página que quer, ou gire qualquer knob e aperte para escolher. **Deslizar na faixa** sempre troca de página, e o nome da página aparece na faixa para você saber onde está. |
| 🔁 **Páginas automáticas** | Abriu o Assetto Corsa ou o MSFS, o deck pula para a página dele. Fechou, ele volta. Funciona com qualquer `.exe`. |
| ⌨️ **Ações** | Atalhos (gravados apertando as teclas), digitar texto, abrir sites ou arquivos, abrir programas, comandos, mídia, volume, microfone, rolagem, multiações com intervalo, webhooks, OBS. |
| 🎛️ **Todos os controles** | 10 teclas (toque e segurar), 4 zonas touch, 4 knobs (esquerda, direita, apertar) e o deslizar na faixa. Cada zona da faixa funciona como o display do knob logo abaixo. |
| 📥 **Importação** | Traz suas páginas do app oficial StreamDock. Os perfis são JSON legível e fácil de compartilhar. |
| 🌍 **3 idiomas** | English, Português (Brasil), Español. |
| 🐧 **Linux de verdade** | Regra udev, teclado virtual uinput (X11 *e* Wayland), volume pelo PipeWire, serviço systemd de usuário e PKGBUILD para Arch/CachyOS. |

## As páginas que já vêm prontas

| Dia a dia | Windows | Assetto Corsa |
|---|---|---|
| ![Dia a dia](docs/img/pages/daily.png) | ![Windows](docs/img/pages/windows.png) | ![Assetto Corsa](docs/img/pages/assetto.png) |

| Flight Sim · Piloto automático | Flight Sim · Voo |
|---|---|
| ![MSFS piloto automático](docs/img/pages/msfs.png) | ![MSFS voo](docs/img/pages/msfs2.png) |

| Assistentes de IA | Euro Truck | BeamNG.drive |
|---|---|---|
| ![Assistentes de IA](docs/img/pages/ai.png) | ![Euro Truck](docs/img/pages/ets2.png) | ![BeamNG.drive](docs/img/pages/beamng.png) |

| Sons & DJ |
|---|
| ![Sons & DJ](docs/img/pages/sounds.png) |

<sub>Prévias geradas com `freedock preview --demo`, que alimenta dados simulados dos jogos. O app mostra os textos no seu idioma.</sub>

## Instalação

> Feche antes o app oficial StreamDock (ícone da bandeja → Sair). Dois programas não conseguem controlar as telas ao mesmo tempo.

### Windows 10 / 11

**Exe pronto:** baixe o [FreeDock-windows-x64.zip](https://github.com/agentkyo/freedock/releases/download/nightly/FreeDock-windows-x64.zip) (gerado a cada atualização), descompacte onde quiser e rode o `FreeDock.exe`. Ou instale pelo Python:

```powershell
irm https://raw.githubusercontent.com/agentkyo/freedock/main/packaging/windows/install.ps1 | iex
```

Instala em `%LOCALAPPDATA%\FreeDock` e roda pelo `pythonw.exe` assinado do python.org, então
funciona até com o **Controle Inteligente de Aplicativos** (Smart App Control) ligado. Ative
*Configurações → Iniciar com o computador* para deixá-lo na bandeja.

**`FreeDock.exe` independente** (sem Python no PC de destino): rode
`python packaging\windows\build_exe.py` num clone com `pip install pyinstaller`. O exe não tem
assinatura digital, então o Windows o bloqueia enquanto o Smart App Control estiver ligado.

### Linux (qualquer distro)

**AppImage universal (recomendado):** baixe o [FreeDock-linux-x86_64.AppImage](https://github.com/agentkyo/freedock/releases/download/nightly/FreeDock-linux-x86_64.AppImage), marque como executável e configure as permissões USB uma única vez:

```bash
chmod +x FreeDock-linux-x86_64.AppImage
./FreeDock-linux-x86_64.AppImage setup-linux
./FreeDock-linux-x86_64.AppImage
```

O `setup-linux` instala a regra udev, o ícone e o atalho no menu de aplicativos — e o próprio AppImage se atualiza automaticamente pelo GitHub Releases.

**Ou pelo instalador em código-fonte:**

```bash
git clone https://github.com/agentkyo/freedock && cd freedock
./packaging/linux/install.sh
```

O instalador coloca a regra udev (pede `sudo` uma vez), um atalho no menu e, se você quiser, o
início automático. Depois, desconecte e reconecte o N4.

### Arch / CachyOS / EndeavourOS

```bash
cd packaging/arch && makepkg -si
```

### Pelo código-fonte (desenvolvedores)

```bash
pip install -e ".[dev]"
freedock            # editor
pytest              # testes
```

## Linha de comando

```text
freedock                       abre o editor (fica na bandeja)
freedock run                   sem janela, por exemplo como serviço
freedock list                  lista os N4 conectados
freedock events                mostra cada tecla / knob / toque recebido
freedock preview --out pasta   renderiza todas as páginas em PNG
freedock import-streamdock     importa páginas do app oficial
freedock reset-profile         faz backup e restaura as páginas padrão
freedock sound add <link|arq>  adiciona um som (--name, --start 1:23, --end 1:30)
freedock sound list / remove   lista ou exclui sons
--demo                         dados simulados de Assetto Corsa / MSFS (em qualquer comando)
```

O perfil fica em `%APPDATA%\FreeDock\profile.json` ou em `~/.config/freedock/profile.json`.

## Notas sobre os jogos

**Assetto Corsa.** A telemetria não precisa de nada extra. As teclas usam os seus binds de
`Documentos/Assetto Corsa/cfg/controls.ini`, incluindo os extras do Content Manager e do CSP
(pisca-alerta, limpador, mapa de motor). Os auxílios do próprio AC (ABS, TC…) levam Ctrl implícito,
e o FreeDock cuida disso. Se um comando estiver só num botão do volante, o editor mostra *"sem
tecla no teclado"*. Dê a ele uma tecla livre nos controles do AC e o deck passa a usá-la.

**Flight Simulator 2020/2024.** O FreeDock carrega o `SimConnect.dll` do SDK do MSFS, da pasta do
plugin MSFS da Logitech ou de um caminho que você define em *Configurações → Integrações*.
Qualquer SimVar e qualquer evento K: pode ir em qualquer tecla, knob ou zona.

## Problemas comuns

- **O N4 fica conectando e desconectando (aquele som do Windows a cada poucos segundos).** É
  energia ou cabo. O link USB 3 do N4 falha, e o modo USB 2 não aguenta alimentar as telas e o hub
  interno. Use o cabo original, ligado direto numa porta traseira da placa-mãe, ou alimente o N4
  pela entrada de energia dele.
- **As telas mostram o logo de fábrica.** Outro programa, geralmente o app oficial, está segurando
  o deck. Feche-o.
- **Linux: "No MiraBox N4 found".** Falta a regra udev. Reconecte o N4 depois de instalá-la.
- **Linux: os atalhos não fazem nada.** O `/dev/uinput` também precisa da regra (`sudo modprobe uinput`).

## Como funciona

O N4 fala um protocolo HID simples, o "CRT": relatórios de 1024 bytes, imagens JPEG giradas 180° e
um heartbeat. Está todo documentado em **[docs/PROTOCOL.md](docs/PROTOCOL.md)** (em inglês). O
engine desenha cada tecla com QPainter a 30 fps e só reenvia uma tecla quando a imagem dela muda de
verdade.

## Próximos passos

- [ ] Teclas com GIF animado
- [ ] Fundo de tela inteira (`BGPIC`) no N4
- [ ] Capa do que está tocando (sessão de mídia do Windows / MPRIS)
- [ ] Entidades do Home Assistant
- [ ] Outros decks da mesma família (N3, N4 Pro, Ajazz AKP05)

## Contribuindo

Issues e PRs são bem-vindos, principalmente testes em outras variantes do N4: rode `freedock
events` e cole a saída. As traduções ficam em `tools/gen_locales.py`.

## Licença

[MIT](LICENSE) © agentkyo. Ícones: Lucide (ISC). Fontes: Inter e JetBrains Mono (OFL). Veja [THIRD_PARTY.md](THIRD_PARTY.md).
O FreeDock não tem vínculo com a MiraBox / HotSpot.
