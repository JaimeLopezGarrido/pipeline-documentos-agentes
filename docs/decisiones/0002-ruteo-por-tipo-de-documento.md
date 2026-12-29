# 0002. Ruteo por tipo de documento, con modelo de respaldo
Fecha: 2026-12-29 · Estado: aceptada

## Contexto
Además de facturas llegan órdenes de compra y remitos, con datos y reglas distintas. También llegan papeles que no son ninguno de los tres y fotos que no se leen. En el plan gratuito, los modelos a veces responden 429 o 503.

## Decisión
- Un nodo clasifica y una arista condicional elige el extractor. El modelo pone la etiqueta; el camino lo decide el código.
- La etiqueta «desconocido» existe siempre. Lo desconocido y lo ilegible va a una cola de revisión, sin extraer datos.
- Lo ilegible se detecta en código, por cantidad de texto, antes de llamar al clasificador.
- Clasifica gemini-3.5-flash-lite; leen y extraen con gemini-3.6-flash. Cada uno es el respaldo del otro.
- Ante una falla pasajera, el SDK reintenta una vez y después se cambia de modelo. Un error 400 o 404 corta y se explica.
- Cada registro guarda qué modelo hizo cada paso.
- Un catálogo (pipeline/documentos.py) reúne esquema, indicaciones y reglas de cada tipo.

## Alternativas consideradas
- Un solo esquema con todos los campos opcionales: menos código, pero no distingue un dato que falta de uno que no corresponde.
- Clasificar por palabras clave: gratis, pero un remito dice «no válido como factura».
- Clasificar la imagen antes de transcribir: ahorra una llamada con los documentos desconocidos. Se descarta por ahora para tener una sola bifurcación y clasificar con texto corto.
- RetryPolicy de LangGraph: se sumaría a los reintentos del SDK y multiplicaría las llamadas.

## Consecuencias
- Un error del clasificador manda el documento al extractor equivocado. Las reglas detectan parte de esos casos, no todos.
- El respaldo puede leer peor que el modelo principal.
- Cada documento reconocido cuesta tres llamadas en vez de dos.
- La cola es una carpeta de archivos: dos documentos con el mismo nombre se pisan. Se resuelve en P03.
- gemini-3.5-flash quedó deprecado y redirige a gemini-3.6-flash, así que se nombra ese modelo.
