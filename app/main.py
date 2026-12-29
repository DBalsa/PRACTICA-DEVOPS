import os
import asyncio
import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Response, HTTPException, Query, Request,BackgroundTasks, status
from fastapi.responses import HTMLResponse

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import text

from app.database import get_db, init_db, engine, create_session_factory
from app.models import UserDB, OrderDB
from app.schemas import User, Order, OrderUpdate

# --- Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# --- FastAPI setup ---
VERSION = os.getenv("VERSION") or "1.0.0"

async def enviar_email_bienvenida(email: str):
    logger.info(f"📧 Simulando envío de email a {email}...")
    # asyncio.sleep cede el control al event loop. Con time.sleep(10) aquí
    # bloquearíamos TODO el servidor 10 segundos.
    await asyncio.sleep(10)
    logger.info(f"✅ Email de bienvenida enviado a {email}")


async def registrar_auditoria(user_id: int, order_id: int, cambios: dict):
    # Simula escribir en un sistema externo de auditoría (lento)
    await asyncio.sleep(3)
    logger.info(f"📝 Auditoría: usuario {user_id} modificó pedido {order_id} -> {cambios}")


def create_app(db_engine):

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("Inicializando la base de datos")
        init_db(db_engine)
        logger.info("Aplicación iniciada")
        yield
        logger.info("Aplicación finalizada")


    app = FastAPI(
        title="Mi primera API con FastAPI",
        description="Una API de ejemplo con base de datos SQLite.",
        version=VERSION,
        lifespan=lifespan
    )

    app.state.SessionLocal = create_session_factory(db_engine)


# NOTA ASYNC: todos los endpoints son "async def". Corren en el event loop (un solo hilo),
# así que NUNCA deben hacer operaciones bloqueantes (time.sleep, requests, I/O síncrono pesado).
# La sesión de SQLAlchemy que usamos es síncrona: con SQLite local es rápida y vale para clase,
# pero en producción habría que usar SQLAlchemy async (create_async_engine + aiosqlite/asyncpg).


    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: HTTPException):
        logger.warning(f"Ruta no encontrada: {request.method} {request.url}")
        html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>404 - Not Found</title>
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');

                * { margin: 0; padding: 0; box-sizing: border-box; }

                body {
                    background: #000;
                    min-height: 100vh;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    overflow: hidden;
                    perspective: 400px;
                }

                .stars {
                    position: fixed;
                    top: 0; left: 0;
                    width: 100%; height: 100%;
                    background: radial-gradient(2px 2px at 20px 30px, #fff, transparent),
                                radial-gradient(2px 2px at 40px 70px, #fff, transparent),
                                radial-gradient(1px 1px at 90px 40px, #fff, transparent),
                                radial-gradient(2px 2px at 160px 120px, #fff, transparent),
                                radial-gradient(1px 1px at 200px 60px, #fff, transparent),
                                radial-gradient(2px 2px at 300px 200px, #fff, transparent),
                                radial-gradient(1px 1px at 400px 100px, #fff, transparent),
                                radial-gradient(2px 2px at 500px 300px, #fff, transparent),
                                radial-gradient(1px 1px at 600px 180px, #fff, transparent),
                                radial-gradient(2px 2px at 700px 250px, #fff, transparent);
                    background-repeat: repeat;
                    background-size: 800px 400px;
                    animation: twinkle 4s ease-in-out infinite alternate;
                    z-index: 0;
                }

                @keyframes twinkle {
                    0% { opacity: 0.5; }
                    100% { opacity: 1; }
                }

                .error-code {
                    font-family: 'Press Start 2P', monospace;
                    font-size: 6rem;
                    color: #FFE81F;
                    text-shadow: 0 0 20px rgba(255, 232, 31, 0.5),
                                 0 0 40px rgba(255, 232, 31, 0.3);
                    z-index: 1;
                    margin-bottom: 2rem;
                    animation: pulse 2s ease-in-out infinite;
                }

                @keyframes pulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.7; }
                }

                .crawl-container {
                    z-index: 1;
                    transform: rotateX(25deg);
                    animation: float 3s ease-in-out infinite;
                }

                @keyframes float {
                    0%, 100% { transform: rotateX(25deg) translateY(0); }
                    50% { transform: rotateX(25deg) translateY(-15px); }
                }

                .message {
                    font-family: 'Press Start 2P', monospace;
                    font-size: 1.6rem;
                    color: #FFE81F;
                    text-align: center;
                    line-height: 2.2;
                    text-shadow: 0 0 10px rgba(255, 232, 31, 0.4);
                }

                .home-btn {
                    margin-top: 3rem;
                    z-index: 1;
                    font-family: 'Press Start 2P', monospace;
                    font-size: 0.9rem;
                    color: #FFE81F;
                    background: transparent;
                    border: 2px solid #FFE81F;
                    padding: 1rem 2rem;
                    cursor: pointer;
                    text-decoration: none;
                    transition: all 0.3s ease;
                }

                .home-btn:hover {
                    background: #FFE81F;
                    color: #000;
                    box-shadow: 0 0 20px rgba(255, 232, 31, 0.6);
                }
            </style>
        </head>
        <body>
            <div class="stars"></div>
            <div class="error-code">404</div>
            <div class="crawl-container">
                <p class="message">This is not the page<br>you were looking for.</p>
            </div>
            <a href="/docs" class="home-btn">Return to safety</a>
        </body>
        </html>
        """
        return HTMLResponse(content=html, status_code=404)

    @app.get("/hello")
    async def initial_greeting():
        logger.info("Recibida petición al saludo genérico")
        return {"msg": "Hola mundo!!!"}

    @app.get("/hello/{name}")
    async def custom_greeting(name: str):
        logger.info(f"Recibida petición al saludo personalizado para {name}")
        processed_name = name.capitalize()
        if processed_name == "Pepe":
            logger.warning("Pepe ha entrado a la web!!")
        return {"msg": f"Hello, {processed_name}!!!"}

    @app.post("/users/")
    async def create_user(user: User, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
        logger.info(f"📥 Registro de usuario recibido: {user}")
    
        existing = db.query(UserDB).filter(UserDB.email == user.email).first()
        if existing:
            raise HTTPException(status_code=400, detail="El email ya está registrado")

        user_db = UserDB(username=user.username, email=user.email, age=user.age)
        db.add(user_db)
        db.commit()
        db.refresh(user_db)
        logger.info(f"✅ Usuario guardado en DB: {user_db.username}")
        # Tarea en segundo plano
        background_tasks.add_task(enviar_email_bienvenida, user.email)
        return {
            "msg": "Usuario registrado correctamente",
            "usuario": {
                "id": user_db.id,
                "username": user_db.username,
                "email": user_db.email,
                "age": user_db.age
            }
        }

    @app.get("/users/")
    def get_users(db: Session = Depends(get_db)):
        users = db.query(UserDB).order_by(UserDB.id).all()

        return {
            "usuarios": [
                {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "age": user.age
                }
                for user in users
            ]
        }

    @app.get("/users/{user_id}")
    def get_user(user_id: int, db: Session = Depends(get_db)):
        user = db.get(UserDB, user_id)

        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Usuario no encontrado")

        return {
            "usuario": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "age": user.age
            }
        }

    @app.put("/users/{user_id}")
    def update_user(user_id: int, user: User, db: Session = Depends(get_db)):
        user_db = db.get(UserDB, user_id)

        if not user_db:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Usuario no encontrado")

        existing = db.query(UserDB).filter(
            UserDB.email == user.email,
            UserDB.id != user_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está registrado"
            )

        user_db.username = user.username
        user_db.email = user.email
        user_db.age = user.age

        try:
            db.commit()

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está registrado"
            )

        db.refresh(user_db)

        logger.info(f"Usuario {user_id} actualizado")

        return {
            "msg": "Usuario actualizado correctamente",
            "usuario": {
                "id": user_db.id,
                "username": user_db.username,
                "email": user_db.email,
                "age": user_db.age
            }
        }

    @app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_user(user_id: int, db: Session = Depends(get_db)):
        user = db.get(UserDB, user_id)

        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Usuario no encontrado")

        if user.orders:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="El usuario tiene pedidos asociados")

        db.delete(user)

        try:
            db.commit()

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede eliminar el usuario"
            )

        logger.info(f"Usuario {user_id} eliminado")

        return Response(status_code=status.HTTP_204_NO_CONTENT)


    # --- Order endpoints ---

    @app.post("/orders/")
    async def create_order(order: Order, db: Session = Depends(get_db)):
        logger.info(f"📦 Pedido recibido: {order}")
        user = db.query(UserDB).filter(UserDB.id == order.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        existing = db.query(OrderDB).filter(
            OrderDB.user_id == order.user_id,
            OrderDB.product == order.product
        ).first()
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"El usuario ya tiene un pedido del producto '{order.product}'"
            )

        order_db = OrderDB(
            user_id=order.user_id,
            product=order.product,
            quantity=order.quantity,
            price=order.price
        )
        db.add(order_db)
        db.commit()
        db.refresh(order_db)
        logger.info(f"✅ Pedido guardado: {order_db.product} para usuario {order_db.user_id}")
        return {
            "msg": "Pedido creado correctamente",
            "order": {
                "id": order_db.id,
                "user_id": order_db.user_id,
                "product": order_db.product,
                "quantity": order_db.quantity,
                "price": order_db.price
            }
        }


    @app.get("/users/{user_id}/orders")
    async def get_user_orders(user_id: int, db: Session = Depends(get_db)):
        user = db.query(UserDB).filter(UserDB.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        # orders = db.query(OrderDB).filter(OrderDB.user_id == user_id).all()
        orders = user.orders
        return {
            "user": user.username,
            "orders": [
                {
                    "id": o.id,
                    "product": o.product,
                    "quantity": o.quantity,
                    "price": o.price
                }
                for o in orders
            ]
        }


    # --- Ejemplo completo: path params + query params + body + background task ---

    @app.patch("/users/{user_id}/orders/{order_id}")
    async def update_order(
        user_id: int,                                   # PATH param
        order_id: int,                                  # PATH param
        changes: OrderUpdate,                           # BODY (modelo Pydantic)
        background_tasks: BackgroundTasks,              # BACKGROUND TASK
        notify: bool = Query(False, description="Registrar el cambio en auditoría"),  # QUERY param
        discount: float = Query(0, ge=0, le=100, description="Descuento % sobre el precio"),  # QUERY param
        db: Session = Depends(get_db)
    ):
        # Ejemplo: PATCH /users/1/orders/3?notify=true&discount=10   body: {"quantity": 5}
        order_db = db.query(OrderDB).filter(
            OrderDB.id == order_id, OrderDB.user_id == user_id
        ).first()
        if not order_db:
            raise HTTPException(status_code=404, detail="Pedido no encontrado para ese usuario")

        cambios = changes.model_dump(exclude_unset=True)  # solo los campos enviados
        for campo, valor in cambios.items():
            setattr(order_db, campo, valor)
        if discount:
            order_db.price = round(order_db.price * (1 - discount / 100), 2)
            cambios["discount_%"] = discount

        db.commit()
        db.refresh(order_db)
        respuesta = {
            "id": order_db.id,
            "user_id": order_db.user_id,
            "product": order_db.product,
            "quantity": order_db.quantity,
            "price": order_db.price,
        }

        if notify:
            # Se ejecuta DESPUÉS de enviar la respuesta al cliente
            background_tasks.add_task(registrar_auditoria, user_id, order_id, cambios)

        return {"msg": "Pedido actualizado", "order": respuesta, "notificado": notify}


    @app.delete("/users/{user_id}/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_order(user_id: int, order_id: int, db: Session = Depends(get_db)):

        order_db = db.query(OrderDB).filter(
            OrderDB.id == order_id,
            OrderDB.user_id == user_id
        ).first()

        if not order_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pedido no encontrado para ese usuario"
            )

        db.delete(order_db)
        db.commit()

        logger.info(f"Pedido {order_id} eliminado")



    # --- Permite comprobar que la aplicación responde y que puede acceder a SQLite ---
    @app.get("/health")
    def health_check(db: Session = Depends(get_db)):

        try:

            db.execute(text("SELECT 1"))

            return {
                "status": "ok",
                "database": "connected"
            }

        except SQLAlchemyError:

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database unavailable"
            )


    # --- Endpoint para devolver la versión de la aplicación ---
    @app.get("/version")
    def get_version():

        return {"version": VERSION}

    return app
app = create_app(engine)
