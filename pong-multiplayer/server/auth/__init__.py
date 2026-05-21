"""
Módulo de autenticação.

Contém funções para hash de senhas e gerenciamento de tokens JWT.
"""

from .password import (
    hash_password,
    verify_password,
    needs_rehash,
    get_password_strength,
    generate_random_password,
    BCRYPT_COST,
)

from .jwt_handler import (
    JWTHandler,
    TokenPayload,
    TokenType,
    get_jwt_handler,
)

__all__ = [
    # Password
    "hash_password",
    "verify_password",
    "needs_rehash",
    "get_password_strength",
    "generate_random_password",
    "BCRYPT_COST",
    
    # JWT
    "JWTHandler",
    "TokenPayload",
    "TokenType",
    "get_jwt_handler",
]
