
import pytest

from fastapi import status
from app import main


class TestAPI:

    # ----------------------------------------------
    # Configuración de las tareas en segundo plano
    # ----------------------------------------------

    @pytest.fixture(autouse=True)
    def background_events(self, monkeypatch):

        events = {"emails": [], "auditorias": []}

        async def fake_email(email):
            events["emails"].append(email)

        async def fake_auditoria(user_id, order_id, cambios):
            events["auditorias"].append({
                "user_id": user_id,
                "order_id": order_id,
                "cambios": cambios
            })

        monkeypatch.setattr(main, "enviar_email_bienvenida", fake_email)
        monkeypatch.setattr(main, "registrar_auditoria", fake_auditoria)

        return events


    # ----------------------------------------------
    # Métodos auxiliares
    # ----------------------------------------------

    def _create_user(self, client):

        response = client.post("/users/", json={
                "username": "username",
                "email": "username@example.com",
                "age": 40
            }
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["msg"] == "Usuario registrado correctamente"

        return response.json()["usuario"]


    def _create_order(self, client, user_id):

        response = client.post("/orders/", json={
                "user_id": user_id,
                "product": "Pizza",
                "quantity": 2,
                "price": 20
            }
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["msg"] == "Pedido creado correctamente"

        return response.json()["order"]


    # ----------------------------------------------
    # Tests de DevOps
    # ----------------------------------------------

    def test_health(self, client):
        response = client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {
            "status": "ok",
            "database": "connected"
        }


    def test_version(self, client):
        response = client.get("/version")
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["version"] == main.VERSION

        openapi = client.get("/openapi.json").json()

        assert response.json()["version"] == openapi["info"]["version"]


    # ----------------------------------------------
    # Tests generales
    # ----------------------------------------------

    def test_hello(self, client):
        response = client.get("/hello")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"msg": "Hola mundo!!!"}


    def test_custom_greeting(self, client):
        response = client.get("/hello/username")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"msg": "Hello, Username!!!"}


    def test_not_found(self, client):
        response = client.get("/ruta_inexistente")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "text/html" in response.headers["content-type"]
        assert "404" in response.text


    # ----------------------------------------------
    # Tests de usuarios
    # ----------------------------------------------

    def test_create_user(self, client, background_events):
        user = self._create_user(client)
        assert user["id"] > 0
        assert user["username"] == "username"
        assert user["email"] == "username@example.com"
        assert user["age"] == 40

        assert background_events["emails"] == [
            "username@example.com"
        ]


    def test_duplicate_user(self, client):
        user = self._create_user(client)
        response = client.post(
            "/users/",
            json={
                "username": "username",
                "email": user["email"],
                "age": 40
            }
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == "El email ya está registrado"


    def test_user_without_age(self, client):
        response = client.post(
            "/users/",
            json={
                "username": "username",
                "email": "username@example.com"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["usuario"]["age"] is None


    def test_get_users(self, client):
        user = self._create_user(client)
        response = client.get("/users/")
        assert response.status_code == status.HTTP_200_OK

        users = response.json()["usuarios"]

        assert len(users) == 1
        assert users[0] == user


    def test_get_user(self, client):
        user = self._create_user(client)
        response = client.get(f"/users/{user['id']}")

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["usuario"] == user


    def test_update_user(self, client):
        user = self._create_user(client)
        response = client.put(
            f"/users/{user['id']}",
            json={
                "username": "Carlos",
                "email": "carlos@example.com",
                "age": 35
            }
        )

        assert response.status_code == status.HTTP_200_OK

        updated = response.json()["usuario"]

        assert updated["id"] == user["id"]
        assert updated["username"] == "Carlos"
        assert updated["email"] == "carlos@example.com"
        assert updated["age"] == 35

        # Comprobar la persistencia de los cambios
        response = client.get(f"/users/{user['id']}")

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["usuario"] == updated


    def test_delete_user(self, client):
        user = self._create_user(client)
        response = client.delete(f"/users/{user['id']}")

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert response.content == b""

        # Comprobar que realmente se ha eliminado
        response = client.get(f"/users/{user['id']}")

        assert response.status_code == status.HTTP_404_NOT_FOUND


    # ----------------------------------------------
    # Tests de pedidos
    # ----------------------------------------------

    def test_create_order(self, client):
        user = self._create_user(client)
        order = self._create_order(
            client,
            user["id"]
        )

        assert order["id"] > 0
        assert order["user_id"] == user["id"]
        assert order["product"] == "Pizza"
        assert order["quantity"] == 2
        assert order["price"] == 20


    def test_duplicate_order(self, client):
        user = self._create_user(client)
        order = self._create_order(client, user["id"])

        response = client.post(
            "/orders/",
            json={
                "user_id": user["id"],
                "product": order["product"],
                "quantity": 1,
                "price": 15
            }
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "pedido" in response.json()["detail"]


    def test_order_user_not_found(self, client):
        response = client.post(
            "/orders/",
            json={
                "user_id": 999,
                "product": "Pizza",
                "quantity": 2,
                "price": 20
            }
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND


    def test_get_user_orders(self, client):
        user = self._create_user(client)
        order = self._create_order(client, user["id"])
        response = client.get(
            f"/users/{user['id']}/orders"
        )

        assert response.status_code == status.HTTP_200_OK

        data = response.json()

        assert data["user"] == user["username"]
        assert len(data["orders"]) == 1

        saved_order = data["orders"][0]

        assert saved_order["id"] == order["id"]
        assert saved_order["product"] == "Pizza"
        assert saved_order["quantity"] == 2
        assert saved_order["price"] == 20


    def test_user_without_orders(self, client):

        user = self._create_user(client)

        response = client.get(
            f"/users/{user['id']}/orders"
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["orders"] == []


    def test_update_order(self, client):

        user = self._create_user(client)
        order = self._create_order(client, user["id"])

        response = client.patch(
            f"/users/{user['id']}/orders/{order['id']}",
            json={
                "quantity": 5
            }
        )

        assert response.status_code == status.HTTP_200_OK

        updated = response.json()["order"]

        assert updated["quantity"] == 5
        assert updated["price"] == order["price"]


    def test_update_order_not_found(self, client):

        user = self._create_user(client)

        response = client.patch(
            f"/users/{user['id']}/orders/999",
            json={
                "quantity": 5
            }
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND


    def test_delete_order(self, client):
        user = self._create_user(client)
        order = self._create_order(client, user["id"])

        response = client.delete(
            f"/users/{user['id']}/orders/{order['id']}"
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert response.content == b""

        # Comprobar que el pedido ya no existe
        response = client.get(f"/users/{user['id']}/orders")

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["orders"] == []


    def test_delete_order_not_found(self, client):
        user = self._create_user(client)

        response = client.delete(f"/users/{user['id']}/orders/999")

        assert response.status_code == status.HTTP_404_NOT_FOUND


