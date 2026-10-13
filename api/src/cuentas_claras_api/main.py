from fastapi import FastAPI

from cuentas_claras_api.rutas import cuentas, salud, yo

app = FastAPI(title="Cuentas Claras", version="0.1.0")

app.include_router(salud.router)
app.include_router(yo.router)
app.include_router(cuentas.router)
