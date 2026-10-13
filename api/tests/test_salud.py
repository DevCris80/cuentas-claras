from fastapi.testclient import TestClient


def test_la_api_informa_que_esta_viva_y_llega_a_la_base_de_datos(anonimo: TestClient):
    respuesta = anonimo.get("/salud")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}
