import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from tests.conftest import UsuarioDePrueba


def test_con_jwt_real_la_api_reconoce_al_usuario(cliente: TestClient, usuario: UsuarioDePrueba):
    respuesta = cliente.get("/yo")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"id": usuario.id, "email": usuario.email}


def test_sin_jwt_la_api_rechaza_la_peticion(anonimo: TestClient):
    respuesta = anonimo.get("/yo")

    assert respuesta.status_code == 401


def test_con_un_jwt_que_no_es_un_jwt_la_api_rechaza_la_peticion(anonimo: TestClient):
    respuesta = anonimo.get("/yo", headers={"Authorization": "Bearer no-soy-un-jwt"})

    assert respuesta.status_code == 401


def test_con_un_jwt_de_firma_alterada_la_api_rechaza_la_peticion(
    anonimo: TestClient, usuario: UsuarioDePrueba
):
    cabecera, contenido, firma = usuario.token.split(".")
    firma_alterada = ("A" if firma[0] != "A" else "B") + firma[1:]

    respuesta = anonimo.get(
        "/yo", headers={"Authorization": f"Bearer {cabecera}.{contenido}.{firma_alterada}"}
    )

    assert respuesta.status_code == 401


def test_con_un_jwt_firmado_por_otro_emisor_la_api_rechaza_la_peticion(
    anonimo: TestClient, usuario: UsuarioDePrueba
):
    """Un token bien formado y con los mismos datos, pero firmado con una clave ajena."""
    datos = jwt.decode(usuario.token, options={"verify_signature": False})
    kid = jwt.get_unverified_header(usuario.token)["kid"]
    falsificado = jwt.encode(
        datos, ec.generate_private_key(ec.SECP256R1()), algorithm="ES256", headers={"kid": kid}
    )

    respuesta = anonimo.get("/yo", headers={"Authorization": f"Bearer {falsificado}"})

    assert respuesta.status_code == 401
