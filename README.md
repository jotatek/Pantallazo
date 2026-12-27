<div align="center">

<img src="icon.png" width="110" alt="Logo de Pantallazo">

# Pantallazo

**Capturas de pantalla con marca de agua desde un círculo flotante, para Windows y Linux.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Plataformas](https://img.shields.io/badge/Plataformas-Windows%20%7C%20Linux-555)

[Instalación](#instalación) · [Uso](#uso) · [Configuración](#configuración) · [Problemas](#solución-de-problemas)

</div>

---

## Funciones

### Captura a un clic
- **Círculo flotante** con tres modos: pantalla, región y ventana. Se arrastra a donde quieras y se quita solo mientras captura.
- **Semitransparente en reposo**, para que estorbe poco.
- **Acceso directo a tu carpeta** de capturas con el clic derecho.

### Después de capturar
- **Miniatura** durante unos segundos: un clic abre la captura.
- **Capturas fijadas:** arrastra la miniatura y la imagen se queda flotando mientras copias datos o comparas.
- Guardado en `png`, `jpg` o `bmp`, copia al portapapeles y apertura automática, según lo que actives.

### Personalización
- **Marca de agua** con fecha y hora: fuente, color, ángulo, alineación y opacidad, con vista previa.
- Redimensionado e inclusión del cursor.
- Interfaz en **español e inglés**, y aviso de versiones nuevas.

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
| Clic derecho | **Abrir carpeta de capturas**, **Configuración** o **Cerrar** |
| Clic en **✕** | Cierra el círculo |

Las capturas se guardan por defecto en la carpeta `Pictures` de tu usuario.

### Miniatura y capturas fijadas

Tras capturar aparece una miniatura abajo a la derecha. Haz clic para abrir el archivo o **arrástrala para fijarla**.

| Sobre la captura fijada | Resultado |
|---|---|
| Arrastrar | La mueve |
| Rueda del ratón | La agranda o encoge |
| Doble clic | La cierra |
| Clic derecho | **Copiar**, **Abrir archivo** o **Cerrar** |

Puedes fijar varias a la vez y siguen en pantalla aunque cierres el círculo. Ten en cuenta que saldrán en las capturas que incluyan su zona.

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
| `--pin imagen.png` | Fija una imagen en pantalla |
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
| Preferencias | Ocultar al capturar, bandeja, inicio con el sistema, miniatura y transparencia |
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
- En Windows, el círculo solo confirma la captura con la miniatura.
- La miniatura y las capturas fijadas solo están disponibles desde el círculo.
- En Wayland, el círculo y las capturas fijadas pueden comportarse de forma distinta según el compositor.

## Solución de problemas

| Problema | Solución |
|---|---|
| Sigue saliendo la versión antigua | Ciérrala del todo y comprueba la versión en *Acerca de* |
| No copia al portapapeles en Linux | Instala `wl-clipboard` (Wayland) o `xclip` (X11) |
| `ImprPant` abre Recortes en Windows | Desactívalo en *Configuración → Accesibilidad → Teclado* |
| No aparece la miniatura | Actívala en *Configuración → Preferencias* |
| Sale el logo antiguo | Comprueba que `icon.png` está junto a `pantallazo.py` |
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
- El logo se lee de `icon.png`. `python pantallazo.py --export-icons` regenera `icon.ico` a partir de él.
- GitHub Actions compila los ejecutables al subir una etiqueta `v*` o al lanzar el flujo **Build** a mano. Se descargan como artefactos de la ejecución.
