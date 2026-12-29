# Bitácora del proyecto

Qué se construyó en cada sesión, por qué y con qué evidencia. Todos los datos son ficticios.

## P01 · Pipeline secuencial: del documento a datos validados

**Qué construí:** un pipeline que lee una factura en PDF o en foto, extrae sus datos y los valida. Son tres pasos fijos armados con LangGraph, y se usa con un comando.

**Decisión y trade-off:** elegí un workflow y no un agente, porque los pasos son siempre los mismos. Separé la lectura de la extracción en dos llamadas: cuesta más y tarda más, pero me deja un texto para comprobar que el total no sea inventado.

**Evidencia:** `docs/evidencia/p01-factura-pdf.txt` (factura correcta) y `docs/evidencia/p01-factura-foto.txt` (foto con el total mal impreso). 13 tests sin red.

**Cómo lo explicaría:** Un modelo puede devolver un JSON con la forma perfecta y un dato equivocado. Por eso le pido que lea y ordene, y reviso el resultado con código: que las cuentas cierren, que el CUIT sea válido y que el total figure en el documento. Lo que no pasa queda marcado con el motivo. En una empresa, eso significa que una persona mira solo las facturas con dudas. Todavía son dos ejemplos, así que no puedo hablar de precisión: eso lo mido más adelante.

## P02 · Ruteo: clasificar y mandar cada documento por su camino

**Qué construí:** el pipeline ahora reconoce facturas, órdenes de compra y remitos, y usa un extractor y unas reglas distintas para cada uno. Lo que no reconoce o no puede leer queda en una cola de revisión. Procesa varios documentos con un solo comando.

**Decisión y trade-off:** clasifica un modelo barato, y otro mejor lee y extrae. Si uno no responde, entra el otro. Gano disponibilidad, pero el de respaldo puede leer peor: por eso guardo qué modelo hizo cada paso y las reglas revisan siempre.

**Evidencia:** `docs/evidencia/p02-lote.txt`, con seis documentos ficticios: cuatro por su camino y dos a revisión. Esa corrida es real y el respaldo trabajó de verdad: el modelo principal se quedó sin cupo diario (429) y el barato leyó o extrajo en cuatro de los seis documentos, sin que el lote se cortara. La regla de la factura con la suma mal hecha la detectó igual. 28 tests sin red, incluidas las fallas simuladas de los modelos.

**Cómo lo explicaría:** Es como la recepción de una guardia: alguien mira qué es y lo manda al especialista. El modelo solo pone la etiqueta y mi código decide el camino, así que puedo probar todos los caminos sin llamar a la IA. Lo más importante es que el sistema puede decir «no sé»: una lista de precios no termina cargada como factura, sino en una cola para que la mire una persona. Todavía no medí cuánto acierta el clasificador: seis documentos muestran que funciona, no qué tan bien.
