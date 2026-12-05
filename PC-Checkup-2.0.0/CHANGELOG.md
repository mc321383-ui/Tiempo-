# Registro de cambios

## 2.0.0
- Rediseño de la burbuja flotante: tipografía más legible, espacios coherentes, tarjetas de métricas más amplias y controles con objetivos de clic mayores.
- Icono minimizado simplificado, con símbolo de monitor dibujado de forma vectorial y sin texto diminuto.
- Mantiene el gesto: un clic no abre; arrastrar solo mueve; doble clic expande exclusivamente la burbuja.
- Distribución nativa de Windows mediante PyInstaller `onedir` y un instalador Inno Setup por usuario.
- Eliminados los lanzadores VBS y el bootstrap con instalación de dependencias en tiempo de ejecución.
- Ejecutable sin consola; ya no necesita Python ni conexión a Internet en el equipo de destino.
- Añadidos pipeline de Windows, checksum SHA-256, firma Authenticode opcional, política de seguridad y nota de privacidad.
- El instalador no solicita elevación administrativa ni desactiva protecciones de Windows.

## 1.7.0
- Doble clic sobre el icono minimizado restaura únicamente la burbuja flotante.
- El panel principal permanece oculto al iniciar y solo se abre mediante “Abrir panel”.
- Rediseño de la burbuja expandida y del icono circular.
