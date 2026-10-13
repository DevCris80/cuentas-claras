from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from cuentas_claras_api.errores import validacion_en_espanol
from cuentas_claras_api.rutas import (
    categorias,
    cuentas,
    movimientos,
    reportes,
    salud,
    transferencias,
    yo,
)

app = FastAPI(title="Cuentas Claras", version="0.1.0")
app.add_exception_handler(RequestValidationError, validacion_en_espanol)

app.include_router(salud.router)
app.include_router(yo.router)
app.include_router(cuentas.router)
app.include_router(categorias.router)
app.include_router(movimientos.router)
app.include_router(transferencias.router)
app.include_router(reportes.router)
