# Guía de estilo de la interfaz del grupo

Se conserva la base visual de Benjamín. Esta guía describe el código de `frontend/src/styles.css` y `connected.css`; no propone una interfaz diferente.

| Elemento | Regla usada |
|---|---|
| Fuente del cuerpo | DM Sans, con alternativa sans-serif si no hay conexión |
| Títulos | Manrope, con alternativa sans-serif |
| Texto | Azul oscuro #17243b sobre superficies claras |
| Menú | Fondo #101b33; opción activa #213452 y texto blanco |
| Acción principal | Botón azul #286ac0 con texto blanco |
| Error | Texto #a11b26 sobre fondo #fff0f1, acompañado de mensaje |
| Foco de teclado | Contorno de 3 px #df981c; no se depende solo del color |
| Panel | Fondo blanco, borde claro, esquinas de 12 px y separación entre secciones |
| Valores | Ocho decimales, alineación numérica y nombre de columna del HDU |

En escritorio el menú está a la izquierda. Bajo 850 px se reduce su ancho; bajo 600 px pasa arriba y permite desplazamiento horizontal. Los filtros quedan en dos columnas y los 30 montos o factores se ordenan en una columna. La tabla conserva desplazamiento horizontal y tres columnas de identificación fijas; no comprime los 30 factores hasta volverlos ilegibles. El formulario sigue mostrando el paso, las etiquetas, Cancelar, Volver y la acción principal.

Para comprobarlo se recorre la misma tarea a 1440 px y 390 px: iniciar sesión, filtrar, ingresar, calcular, guardar, recargar, editar, confirmar baja, importar y revisar auditoría. Se registra cada resultado observado. Una revisión de diseño realizada durante el desarrollo no sustituye la retroalimentación de usuarios o pares solicitada por el profesor.
