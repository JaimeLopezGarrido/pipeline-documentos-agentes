# pipeline-documentos-agentes

![CI](https://github.com/JaimeLopezGarrido/pipeline-documentos-agentes/actions/workflows/ci.yml/badge.svg)

Pipeline con agentes que lee documentos (PDF o foto), los clasifica, extrae los datos con salida estructurada validada, los cruza con reglas del negocio, pide aprobación humana cuando hay dudas y los carga en una base o planilla. Con evals por campo, trazas y demo pública.

> **Caso:** Área de Operaciones de una distribuidora mayorista (datos ficticios): llegan facturas de proveedores, órdenes de compra y remitos en PDF o foto, y hoy se cargan a mano en una planilla.. Todos los datos de este repo son ficticios.
> Proyecto de portfolio de Jaime López Garrido (Proyecto A · Pipeline de documentos para Operaciones).

## Demo

Una página web pública donde subís una factura o una orden de compra de ejemplo, ves cada paso del pipeline, aprobás o corregís lo dudoso y el registro aparece en la tabla de resultados.

_(GIF o video de la demo: se agrega al cerrar el proyecto)_

## Arquitectura

```mermaid
flowchart LR
  U[Usuario] --> A[Asistente]
  A --> H[Herramientas]
```

_(Se actualiza a medida que se suman módulos.)_

## Stack

Python 3.12, LangGraph, Pydantic, Gemini (gratis, lee PDF e imágenes) y Claude, SQLite, FastAPI, interfaz web simple, Langfuse (trazas), Docker, GitHub Actions

## Cómo correrlo

```bash
git clone https://github.com/JaimeLopezGarrido/pipeline-documentos-agentes.git && cd pipeline-documentos-agentes
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # completar claves
pytest
```

## Roadmap

Cada ítem es una issue; se cierra con el commit que la resuelve (`Closes #N`).

- [ ] P01 · Pipeline secuencial: del documento a datos validados
- [ ] P02 · Ruteo: clasificar y mandar cada documento por su camino
- [ ] P03 · Humano en el medio y persistencia
- [ ] P04 · Evals y trazas del pipeline
- [ ] P05 · Demo pública del pipeline y ficha de portfolio

## Decisiones

Ver [docs/decisiones/](docs/decisiones/).

## Licencia

MIT
