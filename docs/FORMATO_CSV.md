# Formato de carga del grupo

UTF-8 con o sin BOM. Separador coma o punto y coma. Encabezados exactos y en este orden:

```text
instrument,market,year,sequence,payment_date,dividend,historical_value,description,isfut,update_factor,mode,c8,c9,c10,c11,c12,c13,c14,c15,c16,c17,c18,c19,c20,c21,c22,c23,c24,c25,c26,c27,c28,c29,c30,c31,c32,c33,c34,c35,c36,c37
```

| Campo | Regla |
|---|---|
|instrument|Nemotécnico, hasta50caracteres, letras/números/punto/guion/guionbajo|
|market|Acciones, CFI o Fondos mutuos; debe coincidir con el instrumento existente|
|year|Ejercicio entre1900y2200|
|sequence|Entero mayor a10000|
|payment_date|AAAA-MM-DD, fecha válida|
|dividend,historical_value|Decimales no negativos, punto decimal, hasta8posiciones|
|description|Obligatoria, hasta500caracteres; fórmulas iniciales=,+,-,@rechazadas|
|isfut|true/false o 1/0|
|update_factor|Decimal no negativo, punto, hasta ocho posiciones|
|mode|amounts para montos; factors para factores directos|
|c8..c37|Exactamente30valores no negativos, punto decimal y hasta8posiciones; no vacíos: usar0|

Máximo2MiB y2000filas. Las30columnas corresponden a numeración delHDU, no a la posición física en este archivo. Como permite clase12, el grupo define un formato propio, explicado y descargable. No se afirma compatibilidad automática con un formato distinto del docente; debe adaptarse explícitamente después de revisarlo.

Una fila por evento, sin columna de corredora: se toma de la sesión. Se rechaza una llave repetida dentro del mismoarchivo. La vista previa valida todas las filas antes de guardar. Política: todo o nada. Confirmar crea o actualiza porllave; repetir el mismo lote confirmado no realiza cambios nuevos. Un archivo nuevo con las mismasllavesactualiza sin duplicar y deja auditoría.

El original se conserva en ImportBatch.original con SHA-256, usuario, corredora y fecha. El log tiene una FK al lote. Solo la corredora propietaria puede descargarlo y solo el usuario que creó el lote puede confirmarlo. No se ejecuta contenido CSV.

Ejemplo descargable: frontend/public/plantilla_nuam.csv. Pruebas: docs/fixtures/carga_valida.csv y carga_errores.csv.

## Formato docente del AAI

También se aceptan exactamente los encabezados `tipo_carga;ejercicio;mercado;instrumento;fecha_pago;secuencia;numero_dividendo;valor_historico;descripcion;c8;...;c37`. MONTOS/FACTORES en mayúsculas; ACN=Acciones, CFI=CFI y FM=Fondos mutuos; fecha DD-MM-AAAA; decimales con coma y sin miles. Se convierten explícitamente a los valores internos, sin usar float. ISFUT=false y actualización=0 porque no vienen en ese formato. El número de dividendo es entero no negativo de hasta diez dígitos.

El ejemplo `carga_masiva_prueba_nuam.csv` contiene 33 filas y también casos inválidos. En la comprobación de navegador se obtuvieron 19 válidas y 14 errores; se bloqueó confirmar todo el lote. El archivo de errores también está en fixtures y se prueba automáticamente. Los originales se conservan sin corregir ni eliminar filas. El README docente respondió 404 y no se presume su contenido.

La vista previa muestra los 30 factores y los montos, paginados de diez en diez filas. La suma estricta después del redondeo puede rechazar un registro que produzca 1,00000001; esa diferencia se informa, no se redistribuye silenciosamente.
