"""
Gerenciador central de conexões WebSocket.

Este módulo é o ponto central de gerenciamento de todas as conexões,
integrando rate limiting, heartbeat e sessões.
"""

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from typing import Dict, Optional, Set, Callable, Awaitable, Any
import time
import websockets
from websockets.server import WebSocketServerProtocol

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.config import get_config
from shared.messages import Message, MessageType, ErrorCode
from .rate_limiter import get_rate_limiter, RateLimiter
from .heartbeat import get_heartbeat_manager, HeartbeatManager
from .session import get_session_manager, SessionManager, SessionData

logger = get_logger("connection_manager")


@dataclass
class Connection:
    """
    Representa uma conexão WebSocket ativa.
    
    Atributos:
        id: ID único da conexão
        websocket: Instância do WebSocket
        ip: Endereço IP do cliente
        session: Sessão associada (após autenticação)
        connected_at: Timestamp de conexão
        authenticated: Se está autenticado
    """
    id: str
    websocket: WebSocketServerProtocol
    ip: str
    session: Optional[SessionData] = None
    connected_at: float = field(default_factory=time.time)
    authenticated: bool = False
    
    @property
    def user_id(self) -> Optional[int]:
        """ID do usuário se autenticado."""
        return self.session.user_id if self.session else None
    
    @property
    def nickname(self) -> Optional[str]:
        """Nickname do usuário se autenticado."""
        return self.session.nickname if self.session else None


# Tipo para handlers de mensagens
MessageHandler = Callable[[Connection, Message], Awaitable[None]]


class ConnectionManager:
    """
    Gerenciador central de conexões WebSocket.
    
    Responsabilidades:
    - Aceitar/rejeitar novas conexões
    - Rotear mensagens para handlers
    - Gerenciar autenticação
    - Integrar rate limiting, heartbeat e sessões
    - Broadcast de mensagens
    """
    
    def __init__(self):
        """Inicializa o gerenciador de conexões."""
        self._config = get_config()
        
        # Conexões ativas por ID
        self._connections: Dict[str, Connection] = {}
        
        # Mapeamento user_id -> connection_id
        self._user_connections: Dict[int, str] = {}
        
        # Handlers de mensagens por tipo
        self._handlers: Dict[MessageType, MessageHandler] = {}
        
        # Componentes integrados
        self._rate_limiter: Optional[RateLimiter] = None
        self._heartbeat: Optional[HeartbeatManager] = None
        self._session_manager: Optional[SessionManager] = None
        
        # Lock para operações thread-safe
        self._lock = asyncio.Lock()
        
        # Status
        self._started = False
    
    async def start(self) -> None:
        """Inicia o gerenciador e seus componentes."""
        if self._started:
            return
        
        # Inicializa componentes
        self._rate_limiter = await get_rate_limiter()
        await self._rate_limiter.start()
        
        self._heartbeat = await get_heartbeat_manager()
        self._heartbeat.set_callbacks(
            send_callback=self._send_to_connection,
            disconnect_callback=self._force_disconnect,
        )
        await self._heartbeat.start()
        
        self._session_manager = await get_session_manager()
        await self._session_manager.start()
        
        self._started = True
        logger.info("Connection manager iniciado")
    
    async def stop(self) -> None:
        """Para o gerenciador e seus componentes."""
        if not self._started:
            return
        
        # Desconecta todos
        async with self._lock:
            connections = list(self._connections.values())
        
        for conn in connections:
            try:
                await conn.websocket.close(1001, "Server shutting down")
            except Exception:
                pass
        
        # Para componentes
        if self._rate_limiter:
            await self._rate_limiter.stop()
        if self._heartbeat:
            await self._heartbeat.stop()
        if self._session_manager:
            await self._session_manager.stop()
        
        self._started = False
        logger.info("Connection manager parado")
    
    # =========================================================================
    # REGISTRO DE HANDLERS
    # =========================================================================
    
    def register_handler(
        self,
        message_type: MessageType,
        handler: MessageHandler,
    ) -> None:
        """
        Registra um handler para um tipo de mensagem.
        
        Args:
            message_type: Tipo de mensagem
            handler: Função handler assíncrona
        """
        self._handlers[message_type] = handler
        logger.debug(f"Handler registrado para {message_type.value}")
    
    def register_handlers(
        self,
        handlers: Dict[MessageType, MessageHandler],
    ) -> None:
        """
        Registra múltiplos handlers de uma vez.
        
        Args:
            handlers: Dicionário de tipo -> handler
        """
        for msg_type, handler in handlers.items():
            self.register_handler(msg_type, handler)
    
    # =========================================================================
    # GERENCIAMENTO DE CONEXÕES
    # =========================================================================
    
    async def handle_connection(
        self,
        websocket: WebSocketServerProtocol,
        path: str,
    ) -> None:
        """
        Handler principal para novas conexões WebSocket.
        
        Args:
            websocket: Conexão WebSocket
            path: Caminho da URL
        """
        # Extrai IP
        ip = websocket.remote_address[0] if websocket.remote_address else "unknown"
        
        # Verifica rate limit de conexões
        if self._rate_limiter:
            allowed = await self._rate_limiter.add_connection(ip)
            if not allowed:
                logger.warning(f"Conexão rejeitada - limite de IP excedido: {ip}")
                await websocket.close(1008, "Too many connections")
                return
        
        # Cria conexão
        connection_id = str(uuid.uuid4())
        connection = Connection(
            id=connection_id,
            websocket=websocket,
            ip=ip,
        )
        
        async with self._lock:
            self._connections[connection_id] = connection
        
        # Registra no heartbeat
        if self._heartbeat:
            await self._heartbeat.register(connection_id)
        
        logger.info(f"Nova conexão: {connection_id} de {ip}")
        
        try:
            # Loop de mensagens
            async for raw_message in websocket:
                await self._handle_message(connection, raw_message)
        except websockets.exceptions.ConnectionClosed as e:
            logger.info(f"Conexão fechada: {connection_id} ({e.code})")
        except Exception as e:
            logger.error(f"Erro na conexão {connection_id}: {e}")
        finally:
            await self._cleanup_connection(connection)
    
    async def _handle_message(
        self,
        connection: Connection,
        raw_message: str,
    ) -> None:
        """
        Processa uma mensagem recebida.
        
        Args:
            connection: Conexão que enviou
            raw_message: Mensagem raw JSON
        """
        try:
            # Parse da mensagem
            data = json.loads(raw_message)
            message = Message.from_dict(data)
            
            # Trata pong especialmente
            if message.type == MessageType.PONG:
                if self._heartbeat:
                    await self._heartbeat.handle_pong(connection.id)
                return
            
            # Verifica autenticação para mensagens protegidas
            if not connection.authenticated:
                allowed_unauthenticated = {
                    MessageType.AUTH_LOGIN,
                    MessageType.AUTH_REGISTER,
                    MessageType.SESSION_RESUME,
                }
                if message.type not in allowed_unauthenticated:
                    await self._send_error(
                        connection,
                        ErrorCode.INVALID_TOKEN,
                        "Autenticação necessária",
                    )
                    return
            
            # Busca e executa handler
            handler = self._handlers.get(message.type)
            if handler:
                await handler(connection, message)
            else:
                logger.warning(f"Handler não encontrado para {message.type.value}")
                await self._send_error(
                    connection,
                    ErrorCode.UNKNOWN_MESSAGE_TYPE,
                    f"Tipo de mensagem desconhecido: {message.type.value}",
                )
        
        except json.JSONDecodeError:
            logger.warning(f"Mensagem inválida de {connection.id}: JSON inválido")
            await self._send_error(
                connection,
                ErrorCode.INTERNAL_ERROR,
                "Formato de mensagem inválido",
            )
        except Exception as e:
            logger.exception(f"Erro ao processar mensagem de {connection.id}: {e}")
            await self._send_error(
                connection,
                ErrorCode.INTERNAL_ERROR,
                "Erro interno do servidor",
            )
    
    async def _cleanup_connection(self, connection: Connection) -> None:
        """
        Limpa recursos de uma conexão encerrada.
        
        Args:
            connection: Conexão a limpar
        """
        # Remove da lista de conexões
        async with self._lock:
            self._connections.pop(connection.id, None)
            if connection.user_id:
                self._user_connections.pop(connection.user_id, None)
        
        # Remove do heartbeat
        if self._heartbeat:
            await self._heartbeat.unregister(connection.id)
        
        # Remove do rate limiter
        if self._rate_limiter:
            await self._rate_limiter.remove_connection(connection.ip)
        
        # Desassocia sessão (mas não encerra)
        if self._session_manager and connection.session:
            await self._session_manager.detach_connection(connection.id)
        
        logger.info(f"Conexão limpa: {connection.id}")
    
    async def _force_disconnect(self, connection_id: str) -> None:
        """
        Força desconexão de uma conexão.
        
        Args:
            connection_id: ID da conexão
        """
        async with self._lock:
            connection = self._connections.get(connection_id)
        
        if connection:
            try:
                await connection.websocket.close(1000, "Connection timeout")
            except Exception:
                pass
            await self._cleanup_connection(connection)
    
    # =========================================================================
    # AUTENTICAÇÃO
    # =========================================================================
    
    async def authenticate(
        self,
        connection: Connection,
        user_id: int,
        nickname: str,
    ) -> SessionData:
        """
        Autentica uma conexão.
        
        Args:
            connection: Conexão a autenticar
            user_id: ID do usuário
            nickname: Nickname do usuário
            
        Retorna:
            SessionData da nova sessão
        """
        # Cria sessão
        session = await self._session_manager.create_session(
            user_id=user_id,
            nickname=nickname,
            connection_id=connection.id,
        )
        
        # Atualiza conexão
        connection.session = session
        connection.authenticated = True
        
        # Registra mapeamento user -> connection
        async with self._lock:
            # Remove conexão anterior do mesmo usuário
            old_conn_id = self._user_connections.get(user_id)
            if old_conn_id and old_conn_id != connection.id:
                old_conn = self._connections.get(old_conn_id)
                if old_conn:
                    await self._send_error(
                        old_conn,
                        ErrorCode.INVALID_TOKEN,
                        "Nova sessão iniciada em outro dispositivo",
                    )
                    await old_conn.websocket.close(1000, "Session replaced")
            
            self._user_connections[user_id] = connection.id
        
        logger.info(f"Usuário {nickname} autenticado (conn={connection.id})")
        return session
    
    async def resume_session(
        self,
        connection: Connection,
        session_id: str,
    ) -> Optional[SessionData]:
        """
        Tenta retomar uma sessão existente.
        
        Args:
            connection: Nova conexão
            session_id: ID da sessão a retomar
            
        Retorna:
            SessionData se sucesso, None se sessão inválida
        """
        # Tenta associar conexão à sessão
        success = await self._session_manager.attach_connection(
            session_id=session_id,
            connection_id=connection.id,
        )
        
        if not success:
            return None
        
        # Obtém sessão atualizada
        session = await self._session_manager.get_session(session_id)
        if not session:
            return None
        
        # Atualiza conexão
        connection.session = session
        connection.authenticated = True
        
        async with self._lock:
            self._user_connections[session.user_id] = connection.id
        
        logger.info(f"Sessão retomada: {session_id} para {session.nickname}")
        return session
    
    # =========================================================================
    # ENVIO DE MENSAGENS
    # =========================================================================
    
    async def _send_to_connection(
        self,
        connection_id: str,
        message: dict,
    ) -> None:
        """
        Envia mensagem para uma conexão específica.
        
        Args:
            connection_id: ID da conexão
            message: Mensagem a enviar
        """
        async with self._lock:
            connection = self._connections.get(connection_id)
        
        if connection:
            try:
                await connection.websocket.send(json.dumps(message))
            except Exception as e:
                logger.warning(f"Erro ao enviar para {connection_id}: {e}")
    
    async def send(
        self,
        connection: Connection,
        message: Message,
    ) -> None:
        """
        Envia mensagem para uma conexão.
        
        Args:
            connection: Conexão destino
            message: Mensagem a enviar
        """
        try:
            await connection.websocket.send(json.dumps(message.to_dict()))
        except Exception as e:
            logger.warning(f"Erro ao enviar para {connection.id}: {e}")
    
    async def send_to_user(
        self,
        user_id: int,
        message: Message,
    ) -> bool:
        """
        Envia mensagem para um usuário por ID.
        
        Args:
            user_id: ID do usuário
            message: Mensagem a enviar
            
        Retorna:
            True se enviou, False se usuário não conectado
        """
        async with self._lock:
            connection_id = self._user_connections.get(user_id)
            connection = self._connections.get(connection_id) if connection_id else None
        
        if connection:
            await self.send(connection, message)
            return True
        return False
    
    async def broadcast(
        self,
        message: Message,
        exclude: Optional[Set[str]] = None,
        only_authenticated: bool = True,
    ) -> int:
        """
        Envia mensagem para todas as conexões.
        
        Args:
            message: Mensagem a enviar
            exclude: IDs de conexão a excluir
            only_authenticated: Se deve enviar apenas para autenticados
            
        Retorna:
            Número de conexões que receberam
        """
        exclude = exclude or set()
        
        async with self._lock:
            connections = list(self._connections.values())
        
        count = 0
        for conn in connections:
            if conn.id in exclude:
                continue
            if only_authenticated and not conn.authenticated:
                continue
            
            try:
                await conn.websocket.send(json.dumps(message.to_dict()))
                count += 1
            except Exception:
                pass
        
        return count
    
    async def _send_error(
        self,
        connection: Connection,
        code: ErrorCode,
        message: str,
    ) -> None:
        """
        Envia mensagem de erro.
        
        Args:
            connection: Conexão destino
            code: Código de erro
            message: Mensagem de erro
        """
        error_msg = Message(
            type=MessageType.ERROR,
            payload={
                "code": code.value,
                "message": message,
            },
        )
        await self.send(connection, error_msg)
    
    # =========================================================================
    # UTILIDADES
    # =========================================================================
    
    async def get_connection(self, connection_id: str) -> Optional[Connection]:
        """
        Obtém uma conexão por ID.
        
        Args:
            connection_id: ID da conexão
            
        Retorna:
            Connection ou None
        """
        async with self._lock:
            return self._connections.get(connection_id)
    
    async def get_connection_by_user(self, user_id: int) -> Optional[Connection]:
        """
        Obtém conexão de um usuário.
        
        Args:
            user_id: ID do usuário
            
        Retorna:
            Connection ou None
        """
        async with self._lock:
            connection_id = self._user_connections.get(user_id)
            if connection_id:
                return self._connections.get(connection_id)
            return None
    
    async def is_user_online(self, user_id: int) -> bool:
        """
        Verifica se um usuário está online.
        
        Args:
            user_id: ID do usuário
            
        Retorna:
            True se online
        """
        async with self._lock:
            return user_id in self._user_connections
    
    async def get_online_users(self) -> Set[int]:
        """
        Retorna IDs de todos os usuários online.
        
        Retorna:
            Set de user_ids
        """
        async with self._lock:
            return set(self._user_connections.keys())
    
    async def get_stats(self) -> dict:
        """
        Retorna estatísticas do gerenciador.
        
        Retorna:
            Dicionário com estatísticas
        """
        async with self._lock:
            total = len(self._connections)
            authenticated = sum(1 for c in self._connections.values() if c.authenticated)
        
        heartbeat_stats = {}
        if self._heartbeat:
            heartbeat_stats = await self._heartbeat.get_stats()
        
        session_stats = {}
        if self._session_manager:
            session_stats = await self._session_manager.get_stats()
        
        return {
            "total_connections": total,
            "authenticated_connections": authenticated,
            "anonymous_connections": total - authenticated,
            "online_users": len(self._user_connections),
            "heartbeat": heartbeat_stats,
            "sessions": session_stats,
        }


# =============================================================================
# INSTÂNCIA GLOBAL
# =============================================================================

_connection_manager: Optional[ConnectionManager] = None


async def get_connection_manager() -> ConnectionManager:
    """
    Retorna a instância global do connection manager.
    
    Retorna:
        Instância do ConnectionManager
    """
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = ConnectionManager()
    return _connection_manager
