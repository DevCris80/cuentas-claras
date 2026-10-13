from fastapi import FastAPI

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

app.include_router(salud.router)
app.include_router(yo.router)
app.include_router(cuentas.router)
app.include_router(categorias.router)
app.include_router(movimientos.router)
app.include_router(transferencias.router)
app.include_router(reportes.router)
