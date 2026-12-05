# Estado de la compilación de PC Checkup 2.0.0

Este paquete contiene el código fuente, el rediseño probado, la configuración del instalador y el flujo de compilación de Windows.

El entorno de trabajo de esta entrega no es Windows y no dispone de un compilador PyInstaller para producir un ejecutable PE nativo ni Inno Setup. Por eso no se incluye un `PC Checkup.exe` ni un `PC-Checkup-Setup.exe` precompilado en este ZIP. El workflow `.github/workflows/windows-package.yml` crea ambos artefactos en un runner oficial `windows-latest`, ejecuta pruebas y auditoría de dependencias, construye el instalador por usuario y genera hashes SHA-256.

La compilación inicial estará sin firma Authenticode hasta que el propietario del repositorio configure un certificado de firma de código real en los secretos de GitHub Actions. No se incluye ni recomienda un certificado autofirmado como sustituto de confianza. SmartScreen puede seguir mostrando avisos de reputación para una aplicación nueva.
