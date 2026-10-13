"""Imprime el OpenAPI de la API. Lo usa `web/` para generar sus tipos (`npm run gen:api`)."""

import json

from cuentas_claras_api.main import app

if __name__ == "__main__":
    print(json.dumps(app.openapi(), indent=2, ensure_ascii=False))
