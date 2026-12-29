"""Errores que el pipeline explica en vez de mostrar una traza larga."""


class ErrorDePipeline(Exception):
    """Un paso no pudo terminar y el documento no se procesó."""
