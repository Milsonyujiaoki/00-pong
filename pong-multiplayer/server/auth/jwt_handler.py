"""
Gerenciamento de tokens JWT para autenticação.

Este módulo fornece funções para criar, validar e decodificar
tokens JWT (JSON Web Tokens).
"""

import jwt
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.config import get_config

logger = get_logger("jwt")


class TokenType(str, Enum):
    """Tipo de token JWT."""
    ACCESS = "access"
    REFRESH = "refresh"


@dataclass
class TokenPayload:
    """
    Payload decodificado de um token JWT.
    
    Atributos:
        user_id: ID do usuário
        nickname: Nickname do usuário
        session_id: ID da sessão (para reconexão)
        token_type: Tipo do token (access ou refresh)
        issued_at: Timestamp de emissão
        expires_at: Timestamp de expiração
    """
    user_id: int
    nickname: str
    session_id: str
    token_type: TokenType
    issued_at: datetime
    expires_at: datetime
    
    @property
    def is_expired(self) -> bool:
        """Verifica se o token expirou."""
        return datetime.utcnow() > self.expires_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte para dicionário."""
        return {
            "user_id": self.user_id,
            "nickname": self.nickname,
            "session_id": self.session_id,
            "token_type": self.token_type.value,
            "iat": int(self.issued_at.timestamp()),
            "exp": int(self.expires_at.timestamp()),
        }


class JWTHandler:
    """
    Handler para operações com tokens JWT.
    
    Gerencia criação, validação e decodificação de tokens.
    """
    
    def __init__(self):
        """Inicializa o handler com configurações do servidor."""
        config = get_config()
        self._secret = config.jwt.secret
        self._algorithm = config.jwt.algorithm
        self._access_expiration_hours = config.jwt.expiration_hours
        self._refresh_expiration_days = config.jwt.refresh_days
    
    def create_access_token(
        self,
        user_id: int,
        nickname: str,
        session_id: Optional[str] = None,
    ) -> str:
        """
        Cria um token de acesso.
        
        Args:
            user_id: ID do usuário
            nickname: Nickname do usuário
            session_id: ID da sessão (gerado se não fornecido)
            
        Retorna:
            Token JWT codificado
        """
        now = datetime.utcnow()
        session_id = session_id or str(uuid.uuid4())
        
        payload = {
            "user_id": user_id,
            "nickname": nickname,
            "session_id": session_id,
            "token_type": TokenType.ACCESS.value,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=self._access_expiration_hours)).timestamp()),
        }
        
        token = jwt.encode(payload, self._secret, algorithm=self._algorithm)
        
        logger.debug(f"Token de acesso criado para user_id={user_id}")
        return token
    
    def create_refresh_token(
        self,
        user_id: int,
        nickname: str,
        session_id: str,
    ) -> str:
        """
        Cria um token de refresh.
        
        Args:
            user_id: ID do usuário
            nickname: Nickname do usuário
            session_id: ID da sessão (deve ser o mesmo do access token)
            
        Retorna:
            Token JWT codificado
        """
        now = datetime.utcnow()
        
        payload = {
            "user_id": user_id,
            "nickname": nickname,
            "session_id": session_id,
            "token_type": TokenType.REFRESH.value,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(days=self._refresh_expiration_days)).timestamp()),
        }
        
        token = jwt.encode(payload, self._secret, algorithm=self._algorithm)
        
        logger.debug(f"Token de refresh criado para user_id={user_id}")
        return token
    
    def create_token_pair(
        self,
        user_id: int,
        nickname: str,
    ) -> Tuple[str, str, str]:
        """
        Cria um par de tokens (access + refresh).
        
        Args:
            user_id: ID do usuário
            nickname: Nickname do usuário
            
        Retorna:
            Tupla (access_token, refresh_token, session_id)
        """
        session_id = str(uuid.uuid4())
        
        access_token = self.create_access_token(
            user_id=user_id,
            nickname=nickname,
            session_id=session_id,
        )
        
        refresh_token = self.create_refresh_token(
            user_id=user_id,
            nickname=nickname,
            session_id=session_id,
        )
        
        return access_token, refresh_token, session_id
    
    def decode_token(self, token: str) -> Optional[TokenPayload]:
        """
        Decodifica e valida um token JWT.
        
        Args:
            token: Token JWT codificado
            
        Retorna:
            TokenPayload se válido, None se inválido/expirado
        """
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
            )
            
            return TokenPayload(
                user_id=payload["user_id"],
                nickname=payload["nickname"],
                session_id=payload["session_id"],
                token_type=TokenType(payload["token_type"]),
                issued_at=datetime.fromtimestamp(payload["iat"]),
                expires_at=datetime.fromtimestamp(payload["exp"]),
            )
        
        except jwt.ExpiredSignatureError:
            logger.debug("Token expirado")
            return None
        
        except jwt.InvalidTokenError as e:
            logger.warning(f"Token inválido: {e}")
            return None
        
        except Exception as e:
            logger.error(f"Erro ao decodificar token: {e}")
            return None
    
    def validate_token(
        self,
        token: str,
        expected_type: Optional[TokenType] = None,
    ) -> Tuple[bool, Optional[TokenPayload], Optional[str]]:
        """
        Valida um token JWT completamente.
        
        Args:
            token: Token JWT codificado
            expected_type: Tipo esperado (access ou refresh)
            
        Retorna:
            Tupla (is_valid, payload, error_message)
        """
        if not token:
            return False, None, "Token não fornecido"
        
        payload = self.decode_token(token)
        
        if payload is None:
            return False, None, "Token inválido ou expirado"
        
        if payload.is_expired:
            return False, None, "Token expirado"
        
        if expected_type and payload.token_type != expected_type:
            return False, None, f"Tipo de token incorreto (esperado: {expected_type.value})"
        
        return True, payload, None
    
    def refresh_access_token(
        self,
        refresh_token: str,
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Gera novo access token usando um refresh token válido.
        
        Args:
            refresh_token: Token de refresh válido
            
        Retorna:
            Tupla (novo_access_token, error_message)
        """
        is_valid, payload, error = self.validate_token(
            refresh_token,
            expected_type=TokenType.REFRESH,
        )
        
        if not is_valid or payload is None:
            return None, error or "Refresh token inválido"
        
        # Cria novo access token com mesmo session_id
        new_access_token = self.create_access_token(
            user_id=payload.user_id,
            nickname=payload.nickname,
            session_id=payload.session_id,
        )
        
        logger.info(f"Access token renovado para user_id={payload.user_id}")
        return new_access_token, None


# =============================================================================
# INSTÂNCIA GLOBAL
# =============================================================================

_jwt_handler: Optional[JWTHandler] = None


def get_jwt_handler() -> JWTHandler:
    """
    Retorna a instância global do JWT handler.
    
    Retorna:
        Instância do JWTHandler
    """
    global _jwt_handler
    if _jwt_handler is None:
        _jwt_handler = JWTHandler()
    return _jwt_handler
