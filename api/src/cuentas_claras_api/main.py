from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from cuentas_claras_api.bolsillos import rutas as bolsillos
from cuentas_claras_api.categorias import rutas as categorias
from cuentas_claras_api.config import get_settings
from cuentas_claras_api.cuentas import rutas as cuentas
from cuentas_claras_api.deudas import rutas as deudas
from cuentas_claras_api.errores import validacion_en_espanol
from cuentas_claras_api.metas import rutas as metas
from cuentas_claras_api.movimientos import rutas as movimientos
from cuentas_claras_api.presupuestos import rutas as presupuestos
from cuentas_claras_api.reportes import rutas as reportes
from cuentas_claras_api.sistema import rutas as sistema
from cuentas_claras_api.transferencias import rutas as transferencias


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

    app.include_router(sistema.router)
    app.include_router(cuentas.router)
    app.include_router(deudas.router)
    app.include_router(categorias.router)
    app.include_router(movimientos.router)
    app.include_router(transferencias.router)
    app.include_router(reportes.router)
    app.include_router(presupuestos.router)
    app.include_router(metas.router)
    app.include_router(bolsillos.router)
    return app


app = crear_app()
