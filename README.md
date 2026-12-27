# Pantallazo

Capturas de pantalla con marca de agua, clon ligero del diálogo **Watermark Format** de Gadwin PrintScreen.
Python 3 + Tkinter + Pillow + mss + pynput + pystray. Un solo archivo: `pantallazo.py`.
Funciona en **Windows**, **Linux X11** y **Linux Wayland** (KDE Plasma, GNOME, etc.).
Interfaz en español por defecto, con botón para cambiar a inglés.

## Instalar

**Windows:** doble clic en `install.bat` (si no hay Python, lo instala con `winget`).
Crea `.venv` y un acceso directo `Pantallazo` en el escritorio con `icon.ico`.

**Linux:**
```bash
bash install.sh
```
Instala Python, Tkinter, `xclip` y la herramienta de captura según el escritorio
(`spectacle` en KDE, `gnome-screenshot` en GNOME, `scrot` en otros), crea `.venv`
y genera `~/.local/share/applications/pantallazo.desktop` con `icon.png`.
Se usa `bash install.sh` porque al subir por la web de GitHub se pierde el bit ejecutable.

## Uso

Abre **Pantallazo** y usa los botones de la barra inferior o el icono de la bandeja:
- **Pantalla completa**, **Región** (arrastra con el ratón; `Esc` cancela) y **Ventana** (resaltada en rojo; `Esc` cancela).
- Pestañas laterales: **Preferencias**, **Atajos**, **Imagen** y **Post-captura**.
- En **Imagen**, activa *Añadir marca de agua* y pulsa `...` para abrir **Watermark Format**
  (texto con variables de fecha como `%#d-%b-%y %#H.%M`, fuente, estilo, alineación,
  ángulo, color, opacidad y vista previa en vivo).
- *Post-captura*: guardar en carpeta (`png`/`jpg`/`bmp`, patrón `strftime`), copiar al
  portapapeles (`CF_DIB` en Windows; `wl-copy`/`xclip` en Linux) y abrir tras guardar.
- Al cerrar la ventana se minimiza a la bandeja (configurable en Preferencias).
  *Iniciar con el sistema, oculta* usa la clave `Run` de Windows o
  `~/.config/autostart/pantallazo.desktop` en Linux.

### Atajos

En Windows y Linux/X11 los atajos globales se registran con `pynput` y se graban
pulsando las teclas en los campos de la pestaña **Atajos** (`<print_screen>`,
`<ctrl>+<print_screen>`, `<ctrl>+<shift>+<print_screen>` por defecto).

**En Wayland el sistema no permite atajos globales.** Asígnale atajos a tu escritorio
(KDE: *Ajustes del sistema → Atajos de teclado*; GNOME: *Atajos personalizados*)
apuntando a una captura de un solo disparo:

```bash
pantallazo.py --full      # pantalla completa
pantallazo.py --region    # seleccionar región
pantallazo.py --window    # seleccionar ventana (solo X11/Windows)
```

Estos modos no abren ventana ni bandeja: capturan, guardan, notifican y salen.
En Wayland la captura se pide a `grim`, `spectacle -b -n -f -o`, `gnome-screenshot -f`,
`scrot` o `import -window root` (nunca a `mss`, que devuelve negro en Wayland),
y el modo Ventana avisa y sugiere usar Región.

> **KDE con script de tiling (Krohnkite/Polonium):** excluye la clase de ventana
> `Pantallazo` (o `python`) del modo mosaico, para que el overlay de selección no se
> coloque en mosaico y cubra toda la pantalla.

## Configuración

`~/.pantallazo.json` (migra automáticamente `~/.pyprintscreen.json` si existe).

## Generar iconos y binarios

`python pantallazo.py --export-icons` regenera `icon.png` (256 px) e `icon.ico` (16–256 px)
a partir del logotipo "Visor" dibujado por código con Pillow.

El workflow `.github/workflows/build.yml` genera con PyInstaller (`--onefile --windowed`)
`Pantallazo.exe` para Windows y `Pantallazo` para Linux al hacer un release/tag o a mano
desde *Actions → Build*.
