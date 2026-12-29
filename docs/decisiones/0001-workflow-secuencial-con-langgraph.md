# 0001. Workflow secuencial con LangGraph y validación en código
Fecha: 2026-12-29 · Estado: aceptada

## Contexto
Cada factura pasa siempre por los mismos pasos: leerla, extraer los datos y revisarlos. Un dato mal cargado puede terminar en un pago equivocado.

## Decisión
- Un workflow fijo (leer, extraer, validar) y no un agente que elija qué hacer.
- Dos llamadas al modelo: primero transcribe el documento y después extrae los campos. La transcripción queda como evidencia para comprobar los datos.
- La validación es código: dígito verificador del CUIT, cuentas, fecha y presencia del número y del total en el texto leído.
- LangGraph, porque el flujo va a sumar caminos por tipo de documento y pausas para una persona.
- Gemini detrás de una interfaz de dos métodos, con el modelo configurable en .env.

## Alternativas consideradas
- Una sola llamada que lee y extrae: más rápida y barata, pero sin un texto intermedio contra el cual comparar.
- Funciones de Python sin framework: alcanzaría para estos tres pasos. Se descarta por lo que viene.
- Un agente con herramientas: menos predecible y más difícil de probar, sin ninguna ventaja con pasos fijos.
- La Interactions API, que Google recomienda para código nuevo: generate_content sigue soportada y ya la conocemos. El cambio quedaría dentro de pipeline/modelo.py.

## Consecuencias
- Si la transcripción copia mal un número, la extracción arrastra el error. Las cuentas y el CUIT detectan parte de esos casos, no todos.
- Cada documento cuesta dos llamadas y más espera.
- Gemini 3.8 Flash estaba saturado en el plan gratuito (503 y 504 al probar), así que el modelo por defecto es gemini-3.5-flash.
- Hay reintentos automáticos ante 429 y errores 5xx, y un aviso claro si el modelo tarda más de 120 s. Todavía no hay modelo de respaldo, clasificación ni revisión humana.
