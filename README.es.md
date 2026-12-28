<div align="center">

# FreeDock

**Libera tu MiraBox N4.**
Driver y editor visual de código abierto para el MiraBox N4 StreamDock, en Windows 11 y Linux.
Reemplaza la app del fabricante: sin cuenta, sin nube, sin telemetría.

[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-5b8cff.svg)](LICENSE)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0ea5e9)
![Linux](https://img.shields.io/badge/Linux-X11%20%7C%20Wayland-22c55e)
![Python](https://img.shields.io/badge/python-3.11%2B-facc15)

[English](README.md) · [Português](README.pt-BR.md) · **Español**

<img src="docs/img/editor.png" alt="Editor de FreeDock con la réplica en vivo del N4" width="900">

</div>

---

## Por qué

El N4 es un gran hardware con una app frustrante: solo funciona en Windows y macOS, trae un
perfil por defecto en chino, mete los plugins dentro de un navegador y necesita unos 30 procesos
corriendo solo para mostrar iconos. FreeDock habla con el deck directamente por USB HID. Es una
sola app pequeña, da el mismo control en Linux y añade lo que la app oficial nunca tuvo.

## Funciones

| | |
|---|---|
| 🖥️ **Editor visual en vivo** | Una réplica clicable del N4 que refleja las pantallas reales cuadro a cuadro. Arrastra teclas para intercambiarlas, usa el clic derecho para copiar y pegar, elige entre más de 1.500 iconos o usa tus propias imágenes. |
| ✨ **Animaciones** | Efecto de tecla hundida y onda al soltar, transición de página que recorre el deck, animación de arranque y salvapantallas "aurora" con reloj. |
| 📊 **Widgets en vivo** | Reloj, fecha, clima, CPU/GPU/RAM, red, volumen, estado del micrófono, Pomodoro, cronómetro, estado de OBS. |
| 🏎️ **Assetto Corsa** | Marcha, vueltas (morado = mejor vuelta), posición, combustible, reparto de freno y temperatura de neumáticos, desde la memoria compartida. **Luces de cambio** en la fila superior. Las teclas disparan *tus propios* controles, leídos de `controls.ini`. |
| ✈️ **Flight Simulator 2020/2024** | Página de piloto automático: las perillas ajustan HDG, ALT, VS y BARO, y la barra muestra los valores en vivo. Tren, flaps, luces y frenos se iluminan según el simulador. Usa SimConnect directamente, sin SDK ni complementos de pago. |
| 🎨 **Personaliza todo** | Cada tecla, widget y página: colores, degradados, cualquier fuente instalada, tamaño de texto e icono, esquinas, bordes, imágenes y **GIFs animados**, y 14 animaciones (pulso, resplandor, destello, arcoíris, flotar, girar, latido, ola, escáner...). Un **tema** global define los valores por defecto, cada página puede tener su estilo y cualquier tecla puede ser distinta. Los valores que cambian hacen fundido, deslizan o hacen zoom. Guía: [docs/CUSTOMIZE.md](docs/CUSTOMIZE.md). |
| 🚚 **Euro Truck y American Truck Simulator** | Velocidad con el límite, marcha, combustible y autonomía, entrega, ruta, tiempo hasta el descanso, crucero y retardador en los knobs. Motor, luces, rotativo y emergencia se encienden con el camión. Las teclas usan *tus* controles de `controls.sii`. Telemetría con el plugin comunitario [scs-sdk-plugin](https://github.com/RenCloud/scs-sdk-plugin). |
| 🚗 **BeamNG.drive** | Velocidad, marcha con barra de revoluciones, combustible, temperatura del motor, turbo, ESC y luces con el OutGauge integrado de BeamNG. Encendido, freno de mano, recuperar, cámaras y cámara lenta usan tus propios controles. |
| 🛻 **Motor Town, AC EVO y más** | Motor Town: velocidad con el límite de la vía, marcha, combustible, control de crucero y dinero con la telemetría UDP del propio juego, intermitentes en la tira LED. Assetto Corsa EVO: marcha, velocidad, revoluciones, combustible y luces de cambio por su memoria compartida. Páginas que se abren solas para Street Legal Racing Redline, New Star GP, Need for Speed Heat y City Car Driving 2.0, con las teclas de cada juego. |
| 🤖 **Asistentes de IA** | Abre Claude Code, Codex u OpenCode con una tecla. Las teclas muestran si cada uno está **trabajando, terminó o te espera** (la franja lo anuncia y las luces parpadean), y el uso del plan en 5 horas y en la semana. Un clic conecta los hooks; cualquier script también puede avisar al deck (`freedock notify` o HTTP en 127.0.0.1). |
| 🌈 **Luces RGB** | Momentos del juego y un destello cuando una IA termina en la tira LED Ambibox/SyncLight, luces de cambio en teclados Razer Chroma (en la tira también, si quieres). Dibujado sobre el ambilight de [Ambibox LED](https://github.com/agentkyo/ambibox-led-ambilight). |
| 🔊 **Mesa de sonido** | Una página **Sonidos y DJ**: toca una tecla y tus amigos oyen el sonido **por tu micrófono** (Discord, juegos); mantenla y solo tú lo oyes en los auriculares. Pega un **enlace de YouTube** (con inicio/fin) o elige cualquier archivo de audio para crear una tecla de meme. Perillas de volumen del sistema, del mic, silencio y volumen de los sonidos. Incluye 8 sonidos originales. [Configuración →](docs/SOUNDBOARD.md) |
| 🧭 **Nunca te pierdes** | En cualquier página, **mantén pulsada una tecla 1,2 s** para abrir el menú de páginas. Toca la página que quieras, o gira cualquier perilla y púlsala para elegir. **Deslizar la barra** siempre cambia de página, y el nombre de la página aparece en la barra para que sepas dónde estás. |
| 🔁 **Páginas automáticas** | Abres Assetto Corsa o MSFS y el deck salta a su página. Al cerrarlo, vuelve. Funciona con cualquier `.exe`. |
| ⌨️ **Acciones** | Atajos (se graban pulsándolos), escribir texto, abrir webs o archivos, abrir programas, comandos, multimedia, volumen, micrófono, desplazamiento, multiacciones con pausas, webhooks, OBS. |
| 🎛️ **Todos los controles** | 10 teclas (toque y mantener), 4 zonas táctiles, 4 perillas (izquierda, derecha, pulsar) y el deslizamiento en la barra. Cada zona de la barra funciona como la pantalla de la perilla de abajo. |
| 📥 **Importación** | Trae tus páginas de la app oficial StreamDock. Los perfiles son JSON legible y fácil de compartir. |
| 🌍 **3 idiomas** | English, Português (Brasil), Español. |
| 🐧 **Linux de verdad** | Regla udev, teclado virtual uinput (X11 *y* Wayland), volumen con PipeWire, servicio systemd de usuario y PKGBUILD para Arch/CachyOS. |

## Las páginas que trae

| Día a día | Windows | Assetto Corsa |
|---|---|---|
| ![Día a día](docs/img/pages/daily.png) | ![Windows](docs/img/pages/windows.png) | ![Assetto Corsa](docs/img/pages/assetto.png) |

| Flight Sim · Piloto automático | Flight Sim · Vuelo |
|---|---|
| ![MSFS piloto automático](docs/img/pages/msfs.png) | ![MSFS vuelo](docs/img/pages/msfs2.png) |

| Asistentes de IA | Euro Truck | BeamNG.drive |
|---|---|---|
| ![Asistentes de IA](docs/img/pages/ai.png) | ![Euro Truck](docs/img/pages/ets2.png) | ![BeamNG.drive](docs/img/pages/beamng.png) |

| Sonidos y DJ |
|---|
| ![Sonidos y DJ](docs/img/pages/sounds.png) |

<sub>Vistas previas generadas con `freedock preview --demo`, que alimenta datos simulados de los juegos. La app muestra los textos en tu idioma.</sub>

## Instalación

> Cierra antes la app oficial StreamDock (icono de la bandeja → Salir). Dos programas no pueden controlar las pantallas a la vez.

### Windows 10 / 11

**Exe listo:** descarga [FreeDock-windows-x64.zip](https://github.com/agentkyo/freedock/releases/download/nightly/FreeDock-windows-x64.zip) (se genera en cada actualización), descomprímelo donde quieras y ejecuta `FreeDock.exe`. O instálalo con Python:

```powershell
irm https://raw.githubusercontent.com/agentkyo/freedock/main/packaging/windows/install.ps1 | iex
```

Se instala en `%LOCALAPPDATA%\FreeDock` y se ejecuta con el `pythonw.exe` firmado de python.org,
así que funciona incluso con **Smart App Control** activado. Activa *Ajustes → Iniciar con el
equipo* para dejarlo en la bandeja.

**`FreeDock.exe` independiente** (sin Python en el PC de destino): ejecuta
`python packaging\windows\build_exe.py` en un clon con `pip install pyinstaller`. El exe no está
firmado, así que Windows lo bloquea mientras Smart App Control esté activado.

### Linux (cualquier distro)

**AppImage universal (recomendado):** descarga [FreeDock-linux-x86_64.AppImage](https://github.com/agentkyo/freedock/releases/download/nightly/FreeDock-linux-x86_64.AppImage), dale permiso de ejecución y configura las reglas USB una sola vez:

```bash
chmod +x FreeDock-linux-x86_64.AppImage
./FreeDock-linux-x86_64.AppImage setup-linux
./FreeDock-linux-x86_64.AppImage
```

`setup-linux` instala la regla udev, el icono oficial y el lanzador — y el AppImage se actualiza automáticamente desde GitHub Releases (con validación SHA-256 y botón para forzar actualización en *Ajustes → Actualizaciones*).

**O instala desde el código fuente:**

```bash
git clone https://github.com/agentkyo/freedock && cd freedock
./packaging/linux/install.sh
```

El instalador añade la regla udev (pide `sudo` una vez), un acceso en el menú y, si quieres, el
inicio automático. Después, desconecta y vuelve a conectar el N4.

### Arch / CachyOS / EndeavourOS

```bash
cd packaging/arch && makepkg -si
```

### Desde el código fuente (desarrolladores)

```bash
pip install -e ".[dev]"
freedock            # editor
pytest              # pruebas
```

## Línea de comandos

```text
freedock                       abre el editor (queda en la bandeja)
freedock run                   sin ventana, por ejemplo como servicio
freedock list                  lista los N4 conectados
freedock events                muestra cada tecla / perilla / toque recibido
freedock preview --out dir     renderiza todas las páginas en PNG
freedock import-streamdock     importa páginas de la app oficial
freedock reset-profile         hace copia de seguridad y restaura las páginas por defecto
freedock sound add <enlace|arch> añade un sonido (--name, --start 1:23, --end 1:30)
freedock sound list / remove   lista o elimina sonidos
--demo                         datos simulados de Assetto Corsa / MSFS (en cualquier comando)
```

El perfil está en `%APPDATA%\FreeDock\profile.json` o en `~/.config/freedock/profile.json`.

## Notas sobre los juegos

**Assetto Corsa.** La telemetría no necesita nada extra. Las teclas usan tus controles de
`Documentos/Assetto Corsa/cfg/controls.ini`, incluidos los extras de Content Manager y CSP (luces
de emergencia, limpiaparabrisas, mapa motor). Las ayudas propias de AC (ABS, TC…) llevan Ctrl
implícito, y FreeDock se encarga de ello. Si un comando solo está en un botón del volante, el
editor muestra *"sin tecla"*. Asígnale una tecla libre en los controles de AC y el deck la usará.

**Flight Simulator 2020/2024.** FreeDock carga `SimConnect.dll` desde el SDK de MSFS, desde la
carpeta del plugin MSFS de Logitech o desde una ruta que definas en *Ajustes → Integraciones*.
Cualquier SimVar y cualquier evento K: puede ir en cualquier tecla, perilla o zona.

## Problemas comunes

- **El N4 se conecta y desconecta sin parar (el sonido de Windows cada pocos segundos).** Es
  alimentación o cable. El enlace USB 3 del N4 falla, y el modo USB 2 no alcanza para alimentar
  las pantallas y el hub interno. Usa el cable original, conectado directamente a un puerto trasero
  de la placa base, o alimenta el N4 por su entrada de energía.
- **Las pantallas muestran el logo de fábrica.** Otro programa, normalmente la app oficial, tiene
  el deck tomado. Ciérralo.
- **Linux: "No MiraBox N4 found".** Falta la regla udev. Reconecta el N4 después de instalarla.
- **Linux: los atajos no hacen nada.** `/dev/uinput` también necesita la regla (`sudo modprobe uinput`).

## Cómo funciona

El N4 habla un protocolo HID sencillo, el "CRT": reportes de 1024 bytes, imágenes JPEG giradas
180° y un latido de conexión. Está documentado por completo en
**[docs/PROTOCOL.md](docs/PROTOCOL.md)** (en inglés). El motor dibuja cada tecla con QPainter a
30 fps y solo reenvía una tecla cuando su imagen cambia de verdad.

## Hoja de ruta

- [ ] Teclas con GIF animado
- [ ] Fondo de pantalla completa (`BGPIC`) en el N4
- [ ] Carátula de lo que suena (sesión multimedia de Windows / MPRIS)
- [ ] Entidades de Home Assistant
- [ ] Otros decks de la misma familia (N3, N4 Pro, Ajazz AKP05)

## Contribuir

Issues y PRs son bienvenidos, sobre todo pruebas en otras variantes del N4: ejecuta `freedock
events` y pega la salida. Las traducciones están en `tools/gen_locales.py`.

## Licencia

[MIT](LICENSE) © agentkyo. Iconos: Lucide (ISC). Fuentes: Inter y JetBrains Mono (OFL). Ver [THIRD_PARTY.md](THIRD_PARTY.md).
FreeDock no está afiliado a MiraBox / HotSpot.
