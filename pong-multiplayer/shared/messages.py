"""
Tipos de mensagens WebSocket para comunicação cliente-servidor.

Este módulo define todas as constantes de tipos de mensagens utilizadas
no protocolo de comunicação entre cliente e servidor.
"""

from enum import Enum, auto
from typing import TypedDict, Any, Optional
from dataclasses import dataclass, field
import uuid


class MessageType(str, Enum):
    """
    Tipos de mensagens do protocolo WebSocket.
    
    Organizado por categorias:
    - Conexão e heartbeat
    - Autenticação
    - Salas
    - Jogo
    - Chat
    - Social (amigos)
    - Torneios
    - Espectador
    """
    
    # =========================================================================
    # CONEXÃO E HEARTBEAT
    # =========================================================================
    
    PING = "ping"
    """Ping de heartbeat do servidor."""
    
    PONG = "pong"
    """Resposta de heartbeat do cliente."""
    
    SESSION_RESUME = "session_resume"
    """Tentativa de retomar sessão após reconexão."""
    
    SESSION_RESUMED = "session_resumed"
    """Confirmação de sessão retomada."""
    
    ERROR = "error"
    """Mensagem de erro genérico."""
    
    # =========================================================================
    # AUTENTICAÇÃO
    # =========================================================================
    
    AUTH_REGISTER = "auth_register"
    """Solicitação de registro de novo usuário."""
    
    AUTH_LOGIN = "auth_login"
    """Solicitação de login."""
    
    AUTH_LOGOUT = "auth_logout"
    """Solicitação de logout."""
    
    AUTH_REFRESH = "auth_refresh"
    """Solicitação de renovação de token."""
    
    AUTH_RESPONSE = "auth_response"
    """Resposta de autenticação (sucesso ou erro)."""
    
    # =========================================================================
    # SALAS
    # =========================================================================
    
    ROOM_CREATE = "room_create"
    """Solicitação de criação de sala."""
    
    ROOM_JOIN = "room_join"
    """Solicitação de entrada em sala."""
    
    ROOM_LEAVE = "room_leave"
    """Solicitação de saída de sala."""
    
    ROOM_LIST = "room_list"
    """Solicitação/resposta de lista de salas."""
    
    ROOM_UPDATE = "room_update"
    """Atualização de estado da sala."""
    
    ROOM_READY = "room_ready"
    """Jogador marcou como pronto."""
    
    ROOM_UNREADY = "room_unready"
    """Jogador desmarcou pronto."""
    
    ROOM_COUNTDOWN = "room_countdown"
    """Countdown antes do início do jogo."""
    
    ROOM_REMATCH = "room_rematch"
    """Solicitação de revanche."""
    
    ROOM_REMATCH_RESPONSE = "room_rematch_response"
    """Resposta à solicitação de revanche."""
    
    ROOM_INVITE = "room_invite"
    """Convite para amigo entrar na sala."""
    
    ROOM_INVITE_RECEIVED = "room_invite_received"
    """Notificação de convite recebido."""
    
    # =========================================================================
    # JOGO
    # =========================================================================
    
    GAME_START = "game_start"
    """Notificação de início de jogo."""
    
    GAME_INPUT = "game_input"
    """Input do jogador (movimento da raquete)."""
    
    GAME_STATE = "game_state"
    """Estado atual do jogo (posições, placar)."""
    
    GAME_SCORE = "game_score"
    """Notificação de ponto marcado."""
    
    GAME_END = "game_end"
    """Notificação de fim de jogo."""
    
    GAME_PAUSE = "game_pause"
    """Solicitação/notificação de pausa."""
    
    GAME_RESUME = "game_resume"
    """Solicitação/notificação de retomada."""
    
    # =========================================================================
    # CHAT
    # =========================================================================
    
    CHAT_GLOBAL = "chat_global"
    """Mensagem no chat global (lobby)."""
    
    CHAT_ROOM = "chat_room"
    """Mensagem no chat da sala."""
    
    CHAT_PRIVATE = "chat_private"
    """Mensagem privada (DM)."""
    
    CHAT_TOURNAMENT = "chat_tournament"
    """Mensagem no chat do torneio."""
    
    CHAT_MESSAGE = "chat_message"
    """Mensagem de chat recebida (genérica)."""
    
    # =========================================================================
    # SOCIAL
    # =========================================================================
    
    FRIEND_REQUEST = "friend_request"
    """Solicitação de amizade."""
    
    FRIEND_ACCEPT = "friend_accept"
    """Aceitar solicitação de amizade."""
    
    FRIEND_REJECT = "friend_reject"
    """Rejeitar solicitação de amizade."""
    
    FRIEND_REMOVE = "friend_remove"
    """Remover amigo."""
    
    FRIEND_LIST = "friend_list"
    """Solicitação/resposta da lista de amigos."""
    
    FRIEND_REQUEST_RECEIVED = "friend_request_received"
    """Notificação de solicitação recebida."""
    
    FRIEND_ONLINE = "friend_online"
    """Notificação de amigo ficou online."""
    
    FRIEND_OFFLINE = "friend_offline"
    """Notificação de amigo ficou offline."""
    
    BLOCK_USER = "block_user"
    """Bloquear usuário."""
    
    UNBLOCK_USER = "unblock_user"
    """Desbloquear usuário."""
    
    BLOCK_LIST = "block_list"
    """Lista de usuários bloqueados."""
    
    USER_STATUS = "user_status"
    """Atualização de status do usuário."""
    
    USER_PROFILE = "user_profile"
    """Solicitação/resposta de perfil de usuário."""
    
    # =========================================================================
    # TORNEIO
    # =========================================================================
    
    TOURNAMENT_CREATE = "tournament_create"
    """Criar novo torneio."""
    
    TOURNAMENT_JOIN = "tournament_join"
    """Entrar em torneio."""
    
    TOURNAMENT_LEAVE = "tournament_leave"
    """Sair de torneio."""
    
    TOURNAMENT_LIST = "tournament_list"
    """Lista de torneios disponíveis."""
    
    TOURNAMENT_BRACKET = "tournament_bracket"
    """Bracket/chaves do torneio."""
    
    TOURNAMENT_MATCH_READY = "tournament_match_ready"
    """Notificação de partida de torneio pronta."""
    
    TOURNAMENT_UPDATE = "tournament_update"
    """Atualização de estado do torneio."""
    
    TOURNAMENT_END = "tournament_end"
    """Fim do torneio."""
    
    # =========================================================================
    # ESPECTADOR
    # =========================================================================
    
    SPECTATE_JOIN = "spectate_join"
    """Entrar como espectador em sala."""
    
    SPECTATE_LEAVE = "spectate_leave"
    """Sair do modo espectador."""
    
    SPECTATE_STATE = "spectate_state"
    """Estado do jogo para espectadores (com delay)."""
    
    SPECTATE_LIST = "spectate_list"
    """Lista de jogos disponíveis para assistir."""
    
    # =========================================================================
    # RANKING
    # =========================================================================
    
    LEADERBOARD = "leaderboard"
    """Solicitação/resposta do ranking global."""
    
    BADGE_UNLOCKED = "badge_unlocked"
    """Notificação de conquista desbloqueada."""


# =============================================================================
# ESTRUTURAS DE MENSAGEM
# =============================================================================

@dataclass
class Message:
    """
    Estrutura base de mensagem WebSocket.
    
    Atributos:
        type: Tipo da mensagem (MessageType)
        payload: Dados da mensagem
        token: Token JWT para autenticação (opcional)
        request_id: ID único para correlação de request/response
    """
    type: MessageType
    payload: dict[str, Any] = field(default_factory=dict)
    token: Optional[str] = None
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def to_dict(self) -> dict[str, Any]:
        """Converte a mensagem para dicionário (para serialização JSON)."""
        return {
            "type": self.type.value,
            "payload": self.payload,
            "token": self.token,
            "request_id": self.request_id,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Message":
        """Cria uma mensagem a partir de um dicionário."""
        return cls(
            type=MessageType(data.get("type", "")),
            payload=data.get("payload", {}),
            token=data.get("token"),
            request_id=data.get("request_id", str(uuid.uuid4())),
        )


# =============================================================================
# PAYLOADS TIPADOS
# =============================================================================

class AuthRegisterPayload(TypedDict):
    """Payload para registro de usuário."""
    nickname: str
    password: str


class AuthLoginPayload(TypedDict):
    """Payload para login."""
    nickname: str
    password: str


class AuthResponsePayload(TypedDict, total=False):
    """Payload de resposta de autenticação."""
    success: bool
    token: str
    refresh_token: str
    user_id: int
    nickname: str
    elo: int
    error: str


class RoomCreatePayload(TypedDict, total=False):
    """Payload para criação de sala."""
    name: str
    is_private: bool
    password: str  # Opcional, para salas com senha


class RoomJoinPayload(TypedDict, total=False):
    """Payload para entrada em sala."""
    room_id: str
    password: str  # Opcional, para salas com senha
    room_code: str  # Opcional, código de 6 dígitos


class GameInputPayload(TypedDict):
    """Payload de input do jogador."""
    direction: str  # "up", "down", "none"


class GameStatePayload(TypedDict):
    """Payload de estado do jogo."""
    ball_x: float
    ball_y: float
    ball_vx: float
    ball_vy: float
    paddle1_y: float
    paddle2_y: float
    score1: int
    score2: int
    timestamp: float


class ChatMessagePayload(TypedDict, total=False):
    """Payload de mensagem de chat."""
    content: str
    channel: str  # "global", "room", "private", "tournament"
    target: str  # Para DM, o nickname do destinatário
    sender: str
    mentions: list[str]
    timestamp: str


class FriendRequestPayload(TypedDict):
    """Payload de solicitação de amizade."""
    target_nickname: str


class TournamentCreatePayload(TypedDict, total=False):
    """Payload para criação de torneio."""
    name: str
    format: str  # "single_elimination", "best_of_3", "best_of_5", "round_robin"
    max_players: int
    best_of: int  # 1, 3, ou 5


class UserStatusPayload(TypedDict):
    """Payload de status do usuário."""
    user_id: int
    nickname: str
    status: str  # "online", "in_game", "away", "offline"


class ErrorPayload(TypedDict):
    """Payload de erro."""
    code: str
    message: str


# =============================================================================
# CÓDIGOS DE ERRO
# =============================================================================

class ErrorCode(str, Enum):
    """Códigos de erro padronizados."""
    
    # Autenticação
    INVALID_CREDENTIALS = "invalid_credentials"
    NICKNAME_TAKEN = "nickname_taken"
    INVALID_TOKEN = "invalid_token"
    TOKEN_EXPIRED = "token_expired"
    
    # Validação
    INVALID_NICKNAME = "invalid_nickname"
    INVALID_PASSWORD = "invalid_password"
    INVALID_MESSAGE = "invalid_message"
    INVALID_ROOM_NAME = "invalid_room_name"
    
    # Rate limiting
    RATE_LIMITED = "rate_limited"
    TOO_MANY_CONNECTIONS = "too_many_connections"
    
    # Salas
    ROOM_NOT_FOUND = "room_not_found"
    ROOM_FULL = "room_full"
    ROOM_WRONG_PASSWORD = "room_wrong_password"
    ALREADY_IN_ROOM = "already_in_room"
    NOT_IN_ROOM = "not_in_room"
    
    # Jogo
    GAME_NOT_FOUND = "game_not_found"
    GAME_NOT_STARTED = "game_not_started"
    GAME_ALREADY_STARTED = "game_already_started"
    
    # Social
    USER_NOT_FOUND = "user_not_found"
    ALREADY_FRIENDS = "already_friends"
    REQUEST_PENDING = "request_pending"
    USER_BLOCKED = "user_blocked"
    CANNOT_BLOCK_SELF = "cannot_block_self"
    CANNOT_FRIEND_SELF = "cannot_friend_self"
    
    # Torneio
    TOURNAMENT_NOT_FOUND = "tournament_not_found"
    TOURNAMENT_FULL = "tournament_full"
    TOURNAMENT_STARTED = "tournament_started"
    NOT_IN_TOURNAMENT = "not_in_tournament"
    
    # Genérico
    INTERNAL_ERROR = "internal_error"
    UNKNOWN_MESSAGE_TYPE = "unknown_message_type"
