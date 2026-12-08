# Revisión manual en navegador — 30 noviembre 2026

Aplicación real en http://127.0.0.1:5173, con Vite→Django→PostgreSQL. Datos ficticios. Esta revisión la realizó el proceso de implementación; no se presenta como opinión independiente de Benjamín, Fabián o un usuario del cliente.

1. Login alfa_operador: sesión real, corredora Alfa, registro oficialCHILE10001 visible con30factores.
2. Ingreso UI-RICHARD,2026,10001,pago2026-11-30,dividendo1,valorhistórico100,descripción de prueba. Paso1→2; montosHDU8/9/11; paso3mostró.52277431,.17400052,.30322517.
3. Guardar: mensaje de calificación guardada y cambio registrado. Recargar navegador: UI-RICHARD permaneció en la grilla.
4. Editar: datos precargados y llave deshabilitada; fecha correcta. Monto9→64161879, cálculo y guardado; factor11 cambió a.30322516. Auditoría mostró eventos crear/actualizar y detalle antes/después.
5. Cancelar eliminación: UI-RICHARD permaneció. Confirmar: desapareció con aviso de cambio registrado.
6. CSV docs/fixtures/carga_valida.csv:3filas,0errores,SHA256 350882fb373d2cc7d8ad6a59f61147363f6a5f50b62b92e5a6e22199e29b9826. Confirmación correcta. DEMO-0,DEMO-1,DEMO-2 aparecieron con fuente «Local · archivo».
7. CSV de errores:1válida,2errores. Fila3secuencia9999;fila4suma>1. BotónConfirmar deshabilitado; no se confirmó el lote.
8. Cerrar sesión: regresó a login. beta_admin buscóDEMO-:0registros. Quitando filtro, solo apareció el registro oficialCHILE. Esto complementa los testsAPI con los3roles.
9. Vista390x844:documento375px,tabla318px,contenido3156px; desplazamiento de tabla independiente. Se redujo el ancho de las3columnasfijas en móvil para dar espacio a factores. El tamaño temporal del navegador se restableció.

Incidencia encontrada: el control nativo de fecha no conservó la entrada en este recorrido automatizado del navegador. Se cambió por un campoISOexplícito con patrón y validación del servidor; el recorrido se repitió y guardó correctamente. No se presenta como un problema confirmado en todos los navegadores.

Pendiente: revisión de otro integrante, instalación en otro equipo y capturas finales para anexos. Las pruebas visuales y API registradas no sustituyen esas evidencias independientes.

## Revisión de mejoras del 1 de diciembre

Nueva base nuam_eva3, sin alterar la anterior. El calendario propio sustituyó al control nativo que no conservó el valor en la automatización. Se seleccionaron año 2025, diciembre, día 10. CFI y 2025 se precargaron del mantenedor. Registro CFI-RICHARD, secuencia 10001, ISFUT true y actualización 1.12345678. El cálculo de oro mostró .52277431/.17400052/.30322517. Ajustado F8 a .5 y guardado; al reabrir edición, el monto 8 permaneció 192770580.00000000.

CSV docente: 33 filas, 19 válidas y 14 errores informados, botón confirmar deshabilitado, navegación de página 1 a 2 de factores comprobada. CSV del grupo: tres filas y cero errores, confirmado con mensaje de carga sin duplicados.

El control de viewport solicitado a 390 no se aplicó en esta repetición: se observó ancho1280 y se restableció el control. No se declara verificación móvil actual a partir de ese intento. La evidencia anterior corresponde a la versión anterior.
