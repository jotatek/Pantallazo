<div align="center">

<img src="icon.png" width="110" alt="Logo de Pantallazo">

# Pantallazo

**Capturas de pantalla con marca de agua desde un círculo flotante, para Windows y Linux.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Plataformas](https://img.shields.io/badge/Plataformas-Windows%20%7C%20Linux-555)

</div>

---

## Índice

- [Funciones](#funciones)
- [Instalación](#instalación)
- [Uso](#uso)
- [Configuración](#configuración)
- [Compatibilidad](#compatibilidad)
- [Solución de problemas](#solución-de-problemas)
- [Actualizar y desinstalar](#actualizar-y-desinstalar)
- [Desarrollo](#desarrollo)

## Funciones

- **Círculo flotante** con tres capturas: pantalla, región y ventana. Se puede arrastrar y no debe salir en las capturas.
- **Marca de agua** configurable: texto con fecha y hora, fuente, color, ángulo, alineación y opacidad, con vista previa.
- **Después de capturar:** guardar en `png`, `jpg` o `bmp`, copiar al portapapeles y abrir el archivo.
- **Opciones de imagen:** redimensionar e incluir el cursor.
- **Atajos globales** (Windows y Linux X11) e icono en la bandeja.
- **Línea de órdenes** para asignar capturas a atajos del escritorio.
- **Español e inglés**, y aviso de versiones nuevas en *Acerca de*.

## Instalación

Descarga el proyecto con `git clone` o con **Code → Download ZIP**:

```bash
git clone https://github.com/jotatek/Pantallazo.git
cd Pantallazo
```

No muevas la carpeta después de instalar: los accesos directos apuntan a ella.

### Windows

1. Haz doble clic en `install.bat`.
2. Si no tienes Python, el instalador intenta instalarlo con `winget`. Cuando termine, cierra la ventana y ejecuta `install.bat` otra vez.
3. Abre el acceso directo **Pantallazo** del escritorio.

### Linux

```bash
bash install.sh
```

El script admite `apt`, `dnf` y `pacman` (Debian, Ubuntu, Fedora, Arch, CachyOS...). Instala las dependencias, crea un entorno `.venv` y añade **Pantallazo** al menú de aplicaciones.

En Wayland, instala además `wl-clipboard` para copiar al portapapeles.

## Uso

Abre **Pantallazo** y aparecerá el círculo flotante.

| Acción | Resultado |
|---|---|
| Clic en **Pantalla** | Captura la pantalla |
| Clic en **Región** | Arrastra para elegir la zona (`Esc` cancela) |
| Clic en **Ventana** | Haz clic en la ventana que quieras |
| Arrastrar el círculo | Lo cambia de sitio |
| Clic derecho | **Configuración** o **Cerrar** |
| Clic en **✕** | Cierra el círculo |

Las capturas se guardan por defecto en la carpeta `Pictures` de tu usuario.

### Línea de órdenes

Desde la carpeta del proyecto, en Linux usa `.venv/bin/python` y en Windows `.venv\Scripts\python`:

```bash
.venv/bin/python pantallazo.py [opción]
```

| Opción | Función |
|---|---|
| *(ninguna)* o `--menu` | Abre el círculo flotante |
| `--full` | Captura la pantalla y sale |
| `--region` | Captura una región y sale |
| `--window` | Captura una ventana y sale |
| `--hidden` | Arranca en la bandeja, con atajos globales |

### Atajos de teclado

Con `--hidden` (es lo que usa *Iniciar con el sistema*), en Windows y X11:

| Atajo | Captura |
|---|---|
| `ImprPant` | Pantalla |
| `Ctrl` + `ImprPant` | Región |
| `Ctrl` + `Shift` + `ImprPant` | Ventana |

En **Wayland** no hay atajos globales propios. Créalos en tu escritorio (en KDE: *Preferencias del sistema → Teclado → Atajos de teclado*) con una orden como:

```
/ruta/a/Pantallazo/.venv/bin/python /ruta/a/Pantallazo/pantallazo.py --region
```

## Configuración

Haz **clic derecho sobre el círculo → Configuración**.

| Pestaña | Contenido |
|---|---|
| Preferencias | Ocultar al capturar, bandeja e inicio con el sistema |
| Atajos | Combinaciones de teclas |
| Imagen | Cursor, tamaño y marca de agua |
| Post-captura | Carpeta, formato, nombre, portapapeles y apertura |
| Acerca de | Versión, repositorio y actualizaciones |

El nombre del archivo y el texto de la marca de agua admiten códigos de fecha como `%d`, `%m`, `%Y`, `%H` y `%M`.

Los ajustes se guardan en `~/.pantallazo.json`.

## Compatibilidad

| Sistema | Estado |
|---|---|
| Windows | Compatible por diseño; las últimas funciones están pendientes de prueba |
| Linux X11 | Compatible |
| Linux Wayland (KDE) | Compatible; la captura de ventana requiere Spectacle |
| Linux Wayland (otros) | Sin captura de ventana si no está Spectacle |

**Limitaciones conocidas**

- Con varios monitores, el soporte es limitado.
- En Windows, el círculo no muestra aviso al guardar.
- En Wayland, el círculo puede comportarse de forma distinta según el compositor.

## Solución de problemas

| Problema | Solución |
|---|---|
| Sigue saliendo la versión antigua | Ciérrala del todo y comprueba la versión en *Acerca de* |
| No copia al portapapeles en Linux | Instala `wl-clipboard` (Wayland) o `xclip` (X11) |
| `ImprPant` abre Recortes en Windows | Desactívalo en *Configuración → Accesibilidad → Teclado* |
| El selector de región sale en mosaico | Excluye `Pantallazo` del script de tiling (Krohnkite, Polonium) |

Si el fallo continúa, ejecuta la app desde una terminal y [abre una incidencia](https://github.com/jotatek/Pantallazo/issues) con el mensaje y tu sistema.

## Actualizar y desinstalar

**Actualizar:** ejecuta `git pull` (o descarga de nuevo el ZIP sobre la misma carpeta) y reinicia la app.

**Desinstalar:**

1. Desmarca *Iniciar con el sistema*.
2. Borra la carpeta del proyecto y el acceso directo (en Linux, `~/.local/share/applications/pantallazo.desktop`).
3. Opcional: borra `~/.pantallazo.json`.

## Desarrollo

Hecho con Python, Tkinter, [Pillow](https://python-pillow.org/), mss, pynput y pystray. Todo el código está en `pantallazo.py`.

- Sube `VERSION` en cada publicación para que funcione el aviso de actualizaciones.
- `python pantallazo.py --export-icons` regenera los iconos.
- GitHub Actions compila los ejecutables al subir una etiqueta `v*` o al lanzar el flujo **Build** a mano. Se descargan como artefactos de la ejecución.
