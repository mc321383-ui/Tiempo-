# PC Checkup 2.0.0

Monitor de escritorio para Windows 10/11 de 64 bits. Muestra el uso de CPU y memoria RAM en una burbuja flotante, y ofrece un panel con CPU, RAM, disco principal y batería cuando el hardware lo permite.

## Instalación para usuarios

La versión instalable se genera como `PC-Checkup-Setup-2.0.0.exe` mediante GitHub Actions:

1. Publica esta carpeta en un repositorio de GitHub.
2. En GitHub, abre **Actions → Build Windows installer → Run workflow**, o crea y publica la etiqueta `v2.0.0`.
3. Descarga el artefacto `PC-Checkup-Windows-2.0.0`.
4. Ejecuta `PC-Checkup-Setup-2.0.0.exe` y sigue el instalador.

El instalador es por usuario, no solicita permisos de administrador y crea accesos directos. La aplicación se ejecuta como un `.exe` de ventana, sin consola, VBS, PowerShell ni Python instalado en el equipo de destino. El paquete portable también se incluye en los artefactos.

**Importante sobre Windows:** el flujo produce un ejecutable sin firma si el mantenedor no configura un certificado Authenticode real. En ese caso, Microsoft Defender SmartScreen puede mostrar una advertencia de reputación para una aplicación nueva. No desactives las protecciones de Windows ni uses certificados autofirmados como supuesto atajo de confianza. Consulta [SECURITY.md](SECURITY.md).

## Burbuja flotante

- La burbuja inicia en modo expandido; el botón `−` la minimiza a un icono circular.
- Puedes mover el icono mediante arrastre.
- Un clic sencillo sobre el icono minimizado no abre nada.
- El doble clic expande solamente la burbuja.
- `Abrir panel` muestra el panel principal; cerrar su ventana lo oculta, pero la burbuja sigue trabajando.
- `Salir` detiene el monitor y cierra el programa.

## Privacidad y seguridad

- Todas las métricas se calculan localmente; no hay telemetría ni conexión a servidores.
- El programa es de solo lectura: no borra archivos, no detiene procesos y no modifica configuraciones.
- No requiere elevación administrativa ni crea servicios, tareas programadas o persistencia de inicio automático.
- Los registros de errores se guardan bajo `%LOCALAPPDATA%\\PC Checkup\\logs`.

Consulta [PRIVACY.md](PRIVACY.md) y [SECURITY.md](SECURITY.md).

## Desarrollo

Requiere Python 3.10 o posterior. Instala dependencias de desarrollo y aplicación:

```bash
python -m pip install -r requirements-build.txt
python -m pip install -e .
python -m unittest discover -s tests -v
```

Para crear el instalador nativo, usa Windows 10/11 x64 con PyInstaller e Inno Setup, o ejecuta el flujo de GitHub Actions. El paquete de Windows se construye en un runner Windows; no se intenta producir un EXE de Windows desde Linux/macOS.

## Firma Authenticode opcional

Configura los secretos `WINDOWS_SIGNING_PFX_BASE64` y `WINDOWS_SIGNING_PFX_PASSWORD` en GitHub Actions con un certificado de firma de código válido obtenido de un proveedor de confianza. El flujo firmará y verificará el ejecutable y el instalador con SHA-256 y sellado de tiempo RFC 3161. La firma identifica al editor, pero no garantiza que SmartScreen elimine inmediatamente toda advertencia: la reputación también depende del historial del archivo/editor.

## Licencia

MIT. Consulta `LICENSE`.
