"""Gestión de usuarios para Flask-Login."""
from flask_login import UserMixin

from config import PASSWORD_ADMIN, USUARIO_ADMIN

# "Base de datos" de usuarios: con uno basta para la tarea
USUARIOS = {USUARIO_ADMIN: PASSWORD_ADMIN}


class User(UserMixin):
    """Usuario mínimo. Flask-Login usa .id para guardarlo en la sesión."""

    def __init__(self, username):
        self.id = username


def validar_credenciales(usuario, password):
    """True si el usuario existe y la contraseña coincide."""
    return usuario in USUARIOS and USUARIOS[usuario] == password


def cargar_usuario(user_id):
    """Recupera el usuario de la sesión (lo llama Flask-Login en cada petición)."""
    return User(user_id) if user_id in USUARIOS else None