# pipeline-documentos-agentes

![CI](https://github.com/JaimeLopezGarrido/pipeline-documentos-agentes/actions/workflows/ci.yml/badge.svg)

Pipeline con agentes que lee documentos (PDF o foto), los clasifica, extrae los datos con salida estructurada validada, los cruza con reglas del negocio, pide aprobación humana cuando hay dudas y los carga en una base o planilla. Con evals por campo, trazas y demo pública.

> **Caso:** Área de Operaciones de una distribuidora mayorista (datos ficticios): llegan facturas de proveedores, órdenes de compra y remitos en PDF o foto, y hoy se cargan a mano en una planilla. Todos los datos de este repo son ficticios.
> Proyecto de portfolio de Jaime López Garrido (Proyecto A · Pipeline de documentos para Operaciones).

## Demo

Una página web pública donde subís una factura o una orden de compra de ejemplo, ves cada paso del pipeline, aprobás o corregís lo dudoso y el registro aparece en la tabla de resultados.

_(GIF o video de la demo: se agrega al cerrar el proyecto)_

## Arquitectura

```mermaid
flowchart LR
  D[Documento en PDF o foto] --> L[leer: Gemini Flash transcribe]
  L --> C{clasificar: Flash-Lite}
  C -->|factura| F[extraer_factura]
  C -->|orden de compra| O[extraer_orden_de_compra]
  C -->|remito| M[extraer_remito]
  C -->|desconocido o ilegible| Q[Cola de revisión]
  F --> V[validar: reglas en Python]
  O --> V
  M --> V
  V --> R[Registro validado o con problemas]
```

Es un grafo de LangGraph. El modelo pone la etiqueta y el código elige el camino. La validación no usa ningún modelo.

## Qué sabe hacer

- ✓ Leer facturas, órdenes de compra y remitos en PDF, JPG o PNG.
- ✓ Clasificar cada documento y extraer sus datos con un esquema de Pydantic propio de cada tipo.
- ✓ Mandar lo desconocido o ilegible a una cola de revisión, sin inventar datos.
- ✓ Reintentar y pasar a un modelo de respaldo, dejando registrado cuál respondió.
- ✓ Detectar totales que no cierran, CUIT inválidos, fechas futuras y datos faltantes.
- ✓ Comprobar que el número y el total figuren en el texto leído.

**Límites de hoy:** la cola de revisión es una carpeta y todavía no se puede aprobar ni corregir. La calidad de la clasificación y de la extracción todavía no está medida.

## Stack

Python 3.12, LangGraph, Pydantic, Gemini (gratis, lee PDF e imágenes) y Claude, SQLite, FastAPI, interfaz web simple, Langfuse (trazas), Docker, GitHub Actions

## Cómo correrlo

```bash
git clone https://github.com/JaimeLopezGarrido/pipeline-documentos-agentes.git && cd pipeline-documentos-agentes
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # completar GEMINI_API_KEY
python -m pytest
python -m pipeline datos/ejemplos/*.pdf datos/ejemplos/*.jpg
```

## Roadmap

Cada ítem es una issue; se cierra con el commit que la resuelve (`Closes #N`).

- [x] P01 · Pipeline secuencial: del documento a datos validados
- [x] P02 · Ruteo: clasificar y mandar cada documento por su camino
- [ ] P03 · Humano en el medio y persistencia
- [ ] P04 · Evals y trazas del pipeline
- [ ] P05 · Demo pública del pipeline y ficha de portfolio

## Decisiones

Ver [docs/decisiones/](docs/decisiones/).

## Licencia

MIT
