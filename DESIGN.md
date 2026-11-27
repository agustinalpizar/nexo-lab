# Nexo Lab · dirección de diseño

Consola de operaciones para un laboratorio doméstico. Cada red conserva un color en Máquinas y Red. La pregunta que responde primero es: ¿qué máquina llega a mi casa, a internet o está aislada?

## Resumen (primera pantalla)
1. Una frase de estado (alertas, VM encendidas, servicios) junto a los recursos del PC.
2. **Home Lab, máquinas por grupo:** una tarjeta por grupo con cada VM, su estado y una etiqueta con palabras de hasta dónde llega (sin internet, con internet, en tu red de casa), seguida de con qué más se conecta. Cada tarjeta enlaza a Control. Se probó una matriz de cables y se descartó porque no se entendía; la vista por grupos del Home Lab se conserva.

No se repiten conteos: los de cada estado viven en los filtros de Máquinas.

El panel describe la configuración de los adaptadores; no comprueba que una red esté aislada, y el texto lo dice.

## Demás secciones
- **Alertas:** acciones discretas por fila; la guía lleva un fondo suave, sin botones sólidos repetidos.
- **Máquinas:** cada tarjeta muestra sus cables; el estado marca el borde superior.
- **Red:** vista «Por red», una columna por red con sus máquinas y quién puede llegar a ellas (sustituye al diagrama de líneas). «Con IP y ayuda» conserva el detalle.
- **Actividad:** historial agrupado por día; «Documentar» como icono con texto para lector de pantalla.
- **Control:** en cada VM solo se ven las acciones disponibles. Las confirmaciones no cambian.

## Aplicación de escritorio
Ventana propia con pywebview (componente WebView2 de Windows), maximizada; Edge o Chrome en modo «app» solo como respaldo. La pantalla de carga vive dentro de la ventana. La app lleva copia propia de la interfaz: copia los archivos o recompila con `tools\app\construir-app.ps1`.

## Sistema
- **Cables:** puente rojo, NAT ámbar, solo anfitrión azul, redes internas verde azulado, violeta y magenta (se repiten si hay más de tres). El mapa de Red usa los mismos colores base. El color nunca es la única señal: cada columna tiene nombre y cada conexión un texto para lector de pantalla.
- **Estados:** verde encendida o responde; violeta pausa o guardada; gris apagada; ámbar advertencia; rojo crítica.
- **Severidad de alertas:** crítica, advertencia e información; colorea barra lateral, icono y etiqueta.
- **Tipografía:** Bahnschrift en rótulos y títulos, Segoe UI en texto, Cascadia Mono en IP, horas y porcentajes. Fuentes del sistema porque la CSP no permite cargar fuentes. Sin rótulos en mayúsculas forzadas.
- **Superficies:** pizarra azulada en oscuro, gris frío en claro; el color fuerte queda para cables y estados.
- **Radios:** 6 px en controles y 8 px en paneles. Botones de 32 px (40 px en táctil).
- **Movimiento:** solo transiciones cortas y la entrada de hojas; se desactiva con «reducir movimiento».

## Distribución
- **Monitoreo:** Resumen, Alertas, Máquinas, Red y Actividad.
- **Operaciones:** Control, en un recuadro naranja separado de la lectura.
- **Detalle de máquina:** panel lateral derecho en escritorio y hoja inferior en móvil.
- **Móvil:** barra inferior; en el panel de conexiones los nombres de red van en vertical y el estado bajo el nombre de la VM.

## Al cambiar la interfaz
Sube el `?v=` de todos los archivos en `index.html`; el servidor compara la versión de `app.js` para avisar de una interfaz antigua.
