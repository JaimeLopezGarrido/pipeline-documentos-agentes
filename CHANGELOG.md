# Cambios

## 0.3.0 · 2026-12-29

- Clasificación y extractores propios para facturas, órdenes de compra y remitos.
- Cola de revisión para documentos desconocidos o ilegibles.
- Modelo de respaldo y registro del modelo que hizo cada paso.
- El comando procesa varios archivos. En el registro, la clave factura pasa a llamarse datos.
- Modelo principal: gemini-3.6-flash, porque gemini-3.5-flash quedó deprecado.

## 0.2.0 · 2026-12-29

- Pipeline secuencial con LangGraph: leer, extraer y validar facturas en PDF o foto.
- Reglas en código para CUIT, cuentas, fecha y datos faltantes.
- Dos facturas ficticias de ejemplo y tests con un modelo falso.
- Reintentos ante 429 y 5xx y modelo por defecto gemini-3.5-flash (3.8 Flash saturado en el plan gratuito).

## 0.1.0 · 2026-12-28

- Esqueleto del proyecto.
