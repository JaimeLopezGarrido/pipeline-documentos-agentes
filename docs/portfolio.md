# Bitácora del proyecto

Qué se construyó en cada sesión, por qué y con qué evidencia. Todos los datos son ficticios.

## P01 · Pipeline secuencial: del documento a datos validados

**Qué construí:** un pipeline que lee una factura en PDF o en foto, extrae sus datos y los valida. Son tres pasos fijos armados con LangGraph, y se usa con un comando.

**Decisión y trade-off:** elegí un workflow y no un agente, porque los pasos son siempre los mismos. Separé la lectura de la extracción en dos llamadas: cuesta más y tarda más, pero me deja un texto para comprobar que el total no sea inventado.

**Evidencia:** `docs/evidencia/p01-factura-pdf.txt` (factura correcta) y `docs/evidencia/p01-factura-foto.txt` (foto con el total mal impreso). 13 tests sin red.

**Cómo lo explicaría:** Un modelo puede devolver un JSON con la forma perfecta y un dato equivocado. Por eso le pido que lea y ordene, y reviso el resultado con código: que las cuentas cierren, que el CUIT sea válido y que el total figure en el documento. Lo que no pasa queda marcado con el motivo. En una empresa, eso significa que una persona mira solo las facturas con dudas. Todavía son dos ejemplos, así que no puedo hablar de precisión: eso lo mido más adelante.
