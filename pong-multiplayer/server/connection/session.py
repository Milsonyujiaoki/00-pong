"""
Sistema de sessões para reconexão.

Este módulo gerencia sessões de usuário para permitir
reconexão transparente após desconexão temporária.
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
import time

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.database import get_db

logger = get_logger("session")


@dataclass
class SessionData:
    """
    Dados de uma sessão ativa.
    
    Atributos:
        session_id: ID único da sessão
        user_id: ID do usuário
        nickname: Nickname do usuário
        connection_id: ID da conexão WebSocket atual
        room_id: ID da sala atual (se em uma)
        room_role: Papel na sala ("player" ou "spectator")
        created_at: Timestamp de criação
        expires_at: Timestamp de expiração
        state: Estado adicional da sessão
    """
    session_id: str
    user_id: int
    nickname: str
    connection_id: Optional[str] = None
    room_id: Optional[str] = None
    room_role: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    expires_at: float = field(default_factory=lambda: time.time() + 3600)  # 1 hora
    state: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_expired(self) -> bool:
        """Verifica se a sessão expirou."""
        return time.time() > self.expires_at
    
    @property
    def is_connected(self) -> bool:
        """Verifica se há uma conexão ativa."""
        return self.connection_id is not None
    
    def extend(self, hours: int = 1) -> None:
        """Estende a validade da sessão."""
        self.expires_at = time.time() + (hours * 3600)


class SessionManager:
    """
    Gerenciador de sessões de usuário.
    
    Permite:
    - Criar sessões após login
    - Associar/desassociar conexões
    - Retomar sessão após reconexão
    - Restaurar estado (sala, etc)
    """
    
    def __init__(self):
        """Inicializa o gerenciador de sessões."""
        # Sessões por ID de sessão
        self._sessions: Dict[str, SessionData] = {}
        
        # Mapeamento user_id -> session_id
        self._user_sessions: Dict[int, str] = {}
        
        # Mapeamento connection_id -> session_id
        self._connection_sessions: Dict[str, str] = {}
        
        # Lock para operações thread-safe
        self._lock = asyncio.Lock()
        
        # Tarefa de limpeza
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # Tempo de graça para reconexão (segundos)
        self._reconnect_grace_period = 120  # 2 minutos
    
    async def start(self) -> None:
        """Inicia o gerenciador de sessões."""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Session manager iniciado")
    
    async def stop(self) -> None:
        """Para o gerenciador de sessões."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("Session manager parado")
    
    async def _cleanup_loop(self) -> None:
        """Loop de limpeza de sessões expiradas."""
        while True:
            await asyncio.sleep(60)  # A cada minuto
            await self._cleanup_expired()
    
    async def _cleanup_expired(self) -> None:
        """Remove sessões expiradas."""
        async with self._lock:
            now = time.time()
            expired = []
            
            for session_id, session in self._sessions.items():
                # Sessão expirou e não está conectada
                if session.is_expired and not session.is_connected:
                    expired.append(session_id)
            
            for session_id in expired:
                session = self._sessions.pop(session_id)
                self._user_sessions.pop(session.user_id, None)
                logger.debug(f"Sessão expirada removida: {session_id}")
            
            if expired:
                logger.info(f"Limpeza de sessões: {len(expired)} removidas")
    
    # =========================================================================
    # CRIAÇÃO E GESTÃO DE SESSÕES
    # =========================================================================
    
    async def create_session(
        self,
        user_id: int,
        nickname: str,
        connection_id: str,
    ) -> SessionData:
        """
        Cria uma nova sessão para o usuário.
        
        Args:
            user_id: ID do usuário
            nickname: Nickname do usuário
            connection_id: ID da conexão WebSocket
            
        Retorna:
            SessionData da nova sessão
        """
        async with self._lock:
            # Remove sessão anterior se existir
            old_session_id = self._user_sessions.get(user_id)
            if old_session_id:
                old_session = self._sessions.pop(old_session_id, None)
                if old_session and old_session.connection_id:
                    self._connection_sessions.pop(old_session.connection_id, None)
            
            # Cria nova sessão
            session_id = str(uuid.uuid4())
            session = SessionData(
                session_id=session_id,
                user_id=user_id,
                nickname=nickname,
                connection_id=connection_id,
            )
            
            self._sessions[session_id] = session
            self._user_sessions[user_id] = session_id
            self._connection_sessions[connection_id] = session_id
            
            logger.info(f"Sessão criada: {session_id} para user {nickname}")
            return session
    
    async def get_session(self, session_id: str) -> Optional[SessionData]:
        """
        Obtém uma sessão por ID.
        
        Args:
            session_id: ID da sessão
            
        Retorna:
            SessionData ou None se não encontrada/expirada
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if session and not session.is_expired:
                return session
            return None
    
    async def get_session_by_user(self, user_id: int) -> Optional[SessionData]:
        """
        Obtém sessão de um usuário.
        
        Args:
            user_id: ID do usuário
            
        Retorna:
            SessionData ou None
        """
        async with self._lock:
            session_id = self._user_sessions.get(user_id)
            if session_id:
                session = self._sessions.get(session_id)
                if session and not session.is_expired:
                    return session
            return None
    
    async def get_session_by_connection(self, connection_id: str) -> Optional[SessionData]:
        """
        Obtém sessão de uma conexão.
        
        Args:
            connection_id: ID da conexão
            
        Retorna:
            SessionData ou None
        """
        async with self._lock:
            session_id = self._connection_sessions.get(connection_id)
            if session_id:
                session = self._sessions.get(session_id)
                if session and not session.is_expired:
                    return session
            return None
    
    # =========================================================================
    # CONEXÃO E DESCONEXÃO
    # =========================================================================
    
    async def attach_connection(
        self,
        session_id: str,
        connection_id: str,
    ) -> bool:
        """
        Associa uma conexão a uma sessão (para reconexão).
        
        Args:
            session_id: ID da sessão
            connection_id: Nova ID de conexão
            
        Retorna:
            True se sucesso, False se sessão não existe
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if not session or session.is_expired:
                return False
            
            # Remove conexão antiga se existir
            if session.connection_id:
                self._connection_sessions.pop(session.connection_id, None)
            
            # Associa nova conexão
            session.connection_id = connection_id
            session.extend()
            self._connection_sessions[connection_id] = session_id
            
            logger.info(f"Conexão {connection_id} associada à sessão {session_id}")
            return True
    
    async def detach_connection(self, connection_id: str) -> Optional[SessionData]:
        """
        Desassocia uma conexão de uma sessão.
        
        A sessão continua válida por um período para permitir reconexão.
        
        Args:
            connection_id: ID da conexão
            
        Retorna:
            SessionData da sessão ou None
        """
        async with self._lock:
            session_id = self._connection_sessions.pop(connection_id, None)
            if not session_id:
                return None
            
            session = self._sessions.get(session_id)
            if session:
                session.connection_id = None
                # Define expiração para grace period
                session.expires_at = time.time() + self._reconnect_grace_period
                logger.info(
                    f"Conexão {connection_id} desassociada. "
                    f"Sessão válida por {self._reconnect_grace_period}s"
                )
            
            return session
    
    async def end_session(self, session_id: str) -> None:
        """
        Encerra uma sessão completamente.
        
        Args:
            session_id: ID da sessão
        """
        async with self._lock:
            session = self._sessions.pop(session_id, None)
            if session:
                self._user_sessions.pop(session.user_id, None)
                if session.connection_id:
                    self._connection_sessions.pop(session.connection_id, None)
                logger.info(f"Sessão encerrada: {session_id}")
    
    # =========================================================================
    # ESTADO DA SESSÃO
    # =========================================================================
    
    async def set_room(
        self,
        session_id: str,
        room_id: Optional[str],
        role: Optional[str] = None,
    ) -> None:
        """
        Define a sala atual da sessão.
        
        Args:
            session_id: ID da sessão
            room_id: ID da sala (None para sair)
            role: Papel na sala ("player" ou "spectator")
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.room_id = room_id
                session.room_role = role
    
    async def set_state(
        self,
        session_id: str,
        key: str,
        value: Any,
    ) -> None:
        """
        Define um valor no estado da sessão.
        
        Args:
            session_id: ID da sessão
            key: Chave do estado
            value: Valor a armazenar
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.state[key] = value
    
    async def get_state(
        self,
        session_id: str,
        key: str,
        default: Any = None,
    ) -> Any:
        """
        Obtém um valor do estado da sessão.
        
        Args:
            session_id: ID da sessão
            key: Chave do estado
            default: Valor padrão se não existir
            
        Retorna:
            Valor armazenado ou default
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if session:
                return session.state.get(key, default)
            return default
    
    # =========================================================================
    # ESTATÍSTICAS
    # =========================================================================
    
    async def get_stats(self) -> dict:
        """
        Retorna estatísticas das sessões.
        
        Retorna:
            Dicionário com estatísticas
        """
        async with self._lock:
            total = len(self._sessions)
            connected = sum(1 for s in self._sessions.values() if s.is_connected)
            in_room = sum(1 for s in self._sessions.values() if s.room_id)
            
            return {
                "total_sessions": total,
                "connected_sessions": connected,
                "disconnected_sessions": total - connected,
                "sessions_in_room": in_room,
            }


# =============================================================================
# INSTÂNCIA GLOBAL
# =============================================================================

_session_manager: Optional[SessionManager] = None


async def get_session_manager() -> SessionManager:
    """
    Retorna a instância global do session manager.
    
    Retorna:
        Instância do SessionManager
    """
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
