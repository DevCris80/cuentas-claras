from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from cuentas_claras_api.config import get_settings
from cuentas_claras_api.errores import validacion_en_espanol
from cuentas_claras_api.rutas import (
    categorias,
    cuentas,
    metas,
    movimientos,
    presupuestos,
    reportes,
    salud,
    transferencias,
    yo,
)


def crear_app() -> FastAPI:
    app = FastAPI(title="Cuentas Claras", version="0.1.0")
    app.add_exception_handler(RequestValidationError, validacion_en_espanol)
    # Sin cookies (el JWT va en `Authorization`): no se habilitan credenciales.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(salud.router)
    app.include_router(yo.router)
    app.include_router(cuentas.router)
    app.include_router(categorias.router)
    app.include_router(movimientos.router)
    app.include_router(transferencias.router)
    app.include_router(reportes.router)
    app.include_router(presupuestos.router)
    app.include_router(metas.router)
    return app


app = crear_app()
