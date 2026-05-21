"""
Handler de autenticação.

Processa mensagens de registro, login, logout e refresh de tokens.
"""

from typing import Optional
from datetime import datetime

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.utils.validators import validate_nickname, validate_password
from server.auth.password import hash_password, verify_password
from server.auth.jwt_handler import get_jwt_handler, TokenType
from server.database import get_db, User
from server.connection import Connection, get_connection_manager
from server.connection.rate_limiter import get_rate_limiter
from shared.messages import Message, MessageType, ErrorCode
from shared.constants import ELO_INITIAL

logger = get_logger("auth_handler")


class AuthHandler:
    """
    Handler para operações de autenticação.
    
    Processa:
    - AUTH_REGISTER: Registro de novo usuário
    - AUTH_LOGIN: Login de usuário existente
    - AUTH_LOGOUT: Logout
    - AUTH_REFRESH: Renovação de token
    - SESSION_RESUME: Reconexão com sessão existente
    """
    
    def __init__(self):
        """Inicializa o handler."""
        self._jwt = get_jwt_handler()
    
    async def handle_register(
        self,
        connection: Connection,
        message: Message,
    ) -> None:
        """
        Processa registro de novo usuário.
        
        Payload esperado:
            - nickname: str
            - password: str
        """
        payload = message.payload
        nickname = payload.get("nickname", "")
        password = payload.get("password", "")
        
        # Valida nickname
        nick_result = validate_nickname(nickname)
        if not nick_result.is_valid:
            await self._send_error(connection, message, ErrorCode.INVALID_NICKNAME, nick_result.error_message)
            return
        
        nickname = nick_result.sanitized_value
        
        # Valida senha
        pass_result = validate_password(password)
        if not pass_result.is_valid:
            await self._send_error(connection, message, ErrorCode.INVALID_PASSWORD, pass_result.error_message)
            return
        
        # Verifica se nickname já existe
        db = await get_db()
        existing = await db.fetch_one(
            "SELECT id FROM users WHERE LOWER(nickname) = LOWER(?)",
            (nickname,)
        )
        
        if existing:
            await self._send_error(connection, message, ErrorCode.NICKNAME_TAKEN, "Nickname já está em uso")
            return
        
        # Cria hash da senha
        password_hash = hash_password(password)
        
        # Insere no banco
        user_id = await db.insert("users", {
            "nickname": nickname,
            "password_hash": password_hash,
            "elo": ELO_INITIAL,
            "created_at": datetime.utcnow().isoformat(),
            "last_seen": datetime.utcnow().isoformat(),
        })
        
        # Gera tokens
        access_token, refresh_token, session_id = self._jwt.create_token_pair(
            user_id=user_id,
            nickname=nickname,
        )
        
        # Autentica conexão
        conn_manager = await get_connection_manager()
        await conn_manager.authenticate(connection, user_id, nickname)
        
        logger.info(f"Novo usuário registrado: {nickname} (id={user_id})")
        
        # Envia resposta
        await self._send_response(
            connection,
            message,
            success=True,
            token=access_token,
            refresh_token=refresh_token,
            user_id=user_id,
            nickname=nickname,
            elo=ELO_INITIAL,
            session_id=session_id,
        )
    
    async def handle_login(
        self,
        connection: Connection,
        message: Message,
    ) -> None:
        """
        Processa login de usuário.
        
        Payload esperado:
            - nickname: str
            - password: str
        """
        payload = message.payload
        nickname = payload.get("nickname", "")
        password = payload.get("password", "")
        
        # Rate limiting
        rate_limiter = await get_rate_limiter()
        allowed, wait_time = await rate_limiter.check_login_rate(connection.ip)
        if not allowed:
            await self._send_error(
                connection, message, ErrorCode.RATE_LIMITED,
                f"Muitas tentativas. Aguarde {wait_time:.0f} segundos."
            )
            return
        
        # Busca usuário
        db = await get_db()
        user_data = await db.fetch_one(
            "SELECT * FROM users WHERE LOWER(nickname) = LOWER(?)",
            (nickname,)
        )
        
        if not user_data:
            await self._send_error(connection, message, ErrorCode.INVALID_CREDENTIALS, "Credenciais inválidas")
            return
        
        # Verifica senha
        if not verify_password(password, user_data["password_hash"]):
            await self._send_error(connection, message, ErrorCode.INVALID_CREDENTIALS, "Credenciais inválidas")
            return
        
        user = User.from_dict(user_data)
        
        # Atualiza last_seen
        await db.update(
            "users",
            {"last_seen": datetime.utcnow().isoformat()},
            "id = ?",
            (user.id,)
        )
        
        # Gera tokens
        access_token, refresh_token, session_id = self._jwt.create_token_pair(
            user_id=user.id,
            nickname=user.nickname,
        )
        
        # Autentica conexão
        conn_manager = await get_connection_manager()
        await conn_manager.authenticate(connection, user.id, user.nickname)
        
        logger.info(f"Login: {user.nickname} (id={user.id})")
        
        # Busca badges do usuário
        badges = await db.fetch_all(
            "SELECT badge_id FROM user_badges WHERE user_id = ?",
            (user.id,)
        )
        badge_ids = [b["badge_id"] for b in badges]
        
        # Envia resposta
        await self._send_response(
            connection,
            message,
            success=True,
            token=access_token,
            refresh_token=refresh_token,
            user_id=user.id,
            nickname=user.nickname,
            elo=user.elo,
            wins=user.wins,
            losses=user.losses,
            winrate=round(user.winrate, 1),
            current_streak=user.current_streak,
            max_streak=user.max_streak,
            total_points_scored=user.total_points_scored,
            paddle_skin=user.paddle_skin,
            ball_skin=user.ball_skin,
            tutorial_completed=user.tutorial_completed,
            badges=badge_ids,
            session_id=session_id,
        )
    
    async def handle_logout(
        self,
        connection: Connection,
        message: Message,
    ) -> None:
        """
        Processa logout de usuário.
        """
        if connection.session:
            from server.connection import get_session_manager
            session_manager = await get_session_manager()
            await session_manager.end_session(connection.session.session_id)
            
            logger.info(f"Logout: {connection.nickname}")
        
        connection.session = None
        connection.authenticated = False
        
        await self._send_response(connection, message, success=True)
    
    async def handle_refresh(
        self,
        connection: Connection,
        message: Message,
    ) -> None:
        """
        Processa refresh de token.
        
        Payload esperado:
            - refresh_token: str
        """
        refresh_token = message.payload.get("refresh_token", "")
        
        new_access_token, error = self._jwt.refresh_access_token(refresh_token)
        
        if error or not new_access_token:
            await self._send_error(
                connection, message, ErrorCode.INVALID_TOKEN,
                error or "Token de refresh inválido"
            )
            return
        
        await self._send_response(
            connection,
            message,
            success=True,
            token=new_access_token,
        )
    
    async def handle_session_resume(
        self,
        connection: Connection,
        message: Message,
    ) -> None:
        """
        Processa retomada de sessão após reconexão.
        
        Payload esperado:
            - session_id: str
            - token: str
        """
        session_id = message.payload.get("session_id", "")
        token = message.payload.get("token", "")
        
        # Valida token
        is_valid, payload, error = self._jwt.validate_token(token, TokenType.ACCESS)
        
        if not is_valid or not payload:
            await self._send_error(
                connection, message, ErrorCode.INVALID_TOKEN,
                error or "Token inválido"
            )
            return
        
        # Verifica se session_id corresponde
        if payload.session_id != session_id:
            await self._send_error(
                connection, message, ErrorCode.INVALID_TOKEN,
                "Session ID não corresponde ao token"
            )
            return
        
        # Tenta retomar sessão
        conn_manager = await get_connection_manager()
        session = await conn_manager.resume_session(connection, session_id)
        
        if not session:
            await self._send_error(
                connection, message, ErrorCode.INVALID_TOKEN,
                "Sessão expirada ou inválida"
            )
            return
        
        logger.info(f"Sessão retomada: {session.nickname}")
        
        # Envia resposta com estado da sessão
        response_payload = {
            "success": True,
            "user_id": session.user_id,
            "nickname": session.nickname,
            "session_id": session.session_id,
        }
        
        # Se estava em uma sala, inclui info
        if session.room_id:
            response_payload["room_id"] = session.room_id
            response_payload["room_role"] = session.room_role
        
        response = Message(
            type=MessageType.SESSION_RESUMED,
            payload=response_payload,
            request_id=message.request_id,
        )
        await conn_manager.send(connection, response)
    
    # =========================================================================
    # HELPERS
    # =========================================================================
    
    async def _send_response(
        self,
        connection: Connection,
        original_message: Message,
        **kwargs,
    ) -> None:
        """Envia resposta de autenticação."""
        conn_manager = await get_connection_manager()
        
        response = Message(
            type=MessageType.AUTH_RESPONSE,
            payload=kwargs,
            request_id=original_message.request_id,
        )
        await conn_manager.send(connection, response)
    
    async def _send_error(
        self,
        connection: Connection,
        original_message: Message,
        code: ErrorCode,
        message: str,
    ) -> None:
        """Envia erro de autenticação."""
        await self._send_response(
            connection,
            original_message,
            success=False,
            error=code.value,
            message=message,
        )


# =============================================================================
# REGISTRO DE HANDLERS
# =============================================================================

def register_auth_handlers(connection_manager) -> None:
    """
    Registra todos os handlers de autenticação no connection manager.
    
    Args:
        connection_manager: Instância do ConnectionManager
    """
    handler = AuthHandler()
    
    connection_manager.register_handler(MessageType.AUTH_REGISTER, handler.handle_register)
    connection_manager.register_handler(MessageType.AUTH_LOGIN, handler.handle_login)
    connection_manager.register_handler(MessageType.AUTH_LOGOUT, handler.handle_logout)
    connection_manager.register_handler(MessageType.AUTH_REFRESH, handler.handle_refresh)
    connection_manager.register_handler(MessageType.SESSION_RESUME, handler.handle_session_resume)
    
    logger.info("Handlers de autenticação registrados")
