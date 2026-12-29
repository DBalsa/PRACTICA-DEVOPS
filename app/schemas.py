from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

class User(BaseModel):
    username: str = Field(..., min_length=3, description="Nombre de usuario (mínimo 3 caracteres)")
    email: str = Field(..., description="Email del usuario")
    age: Optional[int] = Field(None, ge=0, description="Edad no negativa (opcional)")

    @field_validator("username")
    def username_with_values(cls, value):
        if not any(vowel in value for vowel in ["a", "e", "i", "o", "u"]):
            raise ValueError("You need vowels in your username!")
        return value

    @model_validator(mode="after")
    def long_username_if_age_ge_50(self):

        if self.age is not None and self.age >= 50:
            if len(self.username) < 20:
                raise ValueError(
                    "You must provide a username longer than 20 chars"
                )

        return self


class Order(BaseModel):
    user_id: int = Field(..., description="ID del usuario que realiza el pedido")
    product: str = Field(..., min_length=1, description="Nombre del producto")
    quantity: int = Field(1, ge=1, description="Cantidad (mínimo 1)")
    price: float = Field(..., gt=0, description="Precio unitario (mayor que 0)")


class OrderUpdate(BaseModel):
    # Todos opcionales: solo se actualiza lo que venga en el body
    quantity: Optional[int] = Field(None, ge=1, description="Nueva cantidad")
    price: Optional[float] = Field(None, gt=0, allow_inf_nan=False, description="Nuevo precio unitario")

    @field_validator("quantity", "price")
    @classmethod
    def validate_not_null(cls, value):
        if value is None:
            raise ValueError("El campo no puede ser nulo")

        return value


