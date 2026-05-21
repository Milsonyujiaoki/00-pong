"""
Constantes globais compartilhadas entre servidor e cliente.

Este módulo contém todas as constantes que devem ser consistentes
entre o servidor e o cliente do jogo Pong Multiplayer.
"""

from typing import Final

# =============================================================================
# CONFIGURAÇÕES DO CAMPO DE JOGO
# =============================================================================

FIELD_WIDTH: Final[int] = 800
"""Largura do campo de jogo em pixels."""

FIELD_HEIGHT: Final[int] = 600
"""Altura do campo de jogo em pixels."""

# =============================================================================
# CONFIGURAÇÕES DAS RAQUETES
# =============================================================================

PADDLE_WIDTH: Final[int] = 10
"""Largura da raquete em pixels."""

PADDLE_HEIGHT: Final[int] = 80
"""Altura da raquete em pixels."""

PADDLE_SPEED: Final[float] = 500.0
"""Velocidade de movimento da raquete em pixels por segundo."""

PADDLE_MARGIN: Final[int] = 20
"""Distância da raquete até a borda do campo."""

# =============================================================================
# CONFIGURAÇÕES DA BOLA
# =============================================================================

BALL_SIZE: Final[int] = 15
"""Tamanho da bola (lado do quadrado) em pixels."""

BALL_INITIAL_SPEED: Final[float] = 400.0
"""Velocidade inicial da bola em pixels por segundo."""

BALL_SPEED_INCREMENT: Final[float] = 1.05
"""Multiplicador de velocidade por rebatida (5% de aumento)."""

BALL_MAX_SPEED: Final[float] = 800.0
"""Velocidade máxima da bola em pixels por segundo."""

BALL_MAX_ANGLE: Final[float] = 60.0
"""Ângulo máximo de rebatida em graus."""

# =============================================================================
# CONFIGURAÇÕES DE PONTUAÇÃO
# =============================================================================

WINNING_SCORE: Final[int] = 5
"""Pontuação necessária para vencer uma partida."""

# =============================================================================
# CONFIGURAÇÕES DE REDE
# =============================================================================

DEFAULT_SERVER_HOST: Final[str] = "0.0.0.0"
"""Host padrão do servidor."""

DEFAULT_SERVER_PORT: Final[int] = 8765
"""Porta padrão do servidor WebSocket."""

TICK_RATE: Final[int] = 60
"""Taxa de atualização do servidor em Hz (frames por segundo)."""

TICK_INTERVAL: Final[float] = 1.0 / TICK_RATE
"""Intervalo entre ticks em segundos."""

# =============================================================================
# CONFIGURAÇÕES DE HEARTBEAT
# =============================================================================

HEARTBEAT_INTERVAL: Final[float] = 10.0
"""Intervalo entre pings de heartbeat em segundos."""

HEARTBEAT_TIMEOUT: Final[float] = 30.0
"""Tempo máximo sem resposta antes de desconectar em segundos."""

# =============================================================================
# CONFIGURAÇÕES DE RATE LIMITING
# =============================================================================

RATE_LIMIT_MESSAGES: Final[int] = 5
"""Número máximo de mensagens de chat permitidas por janela."""

RATE_LIMIT_WINDOW: Final[float] = 5.0
"""Janela de tempo para rate limiting em segundos."""

MAX_CONNECTIONS_PER_IP: Final[int] = 5
"""Número máximo de conexões simultâneas por IP."""

MAX_LOGIN_ATTEMPTS: Final[int] = 5
"""Número máximo de tentativas de login por minuto."""

# =============================================================================
# CONFIGURAÇÕES DE SALAS
# =============================================================================

MAX_PLAYERS_PER_ROOM: Final[int] = 2
"""Número máximo de jogadores por sala."""

MAX_SPECTATORS_PER_ROOM: Final[int] = 8
"""Número máximo de espectadores por sala."""

ROOM_CODE_LENGTH: Final[int] = 6
"""Comprimento do código de sala privada."""

READY_CHECK_TIMEOUT: Final[float] = 30.0
"""Tempo máximo para ready check em segundos."""

COUNTDOWN_DURATION: Final[int] = 3
"""Duração do countdown antes do jogo em segundos."""

REMATCH_TIMEOUT: Final[float] = 60.0
"""Tempo máximo para aceitar revanche em segundos."""

# =============================================================================
# CONFIGURAÇÕES DE ELO
# =============================================================================

ELO_INITIAL: Final[int] = 1000
"""Elo inicial para novos jogadores."""

ELO_K_FACTOR: Final[int] = 32
"""K-factor padrão para cálculo de Elo."""

TOURNAMENT_ELO_BONUS: Final[int] = 50
"""Bônus de Elo para vencedor de torneio."""

# =============================================================================
# CONFIGURAÇÕES DE CHAT
# =============================================================================

MAX_MESSAGE_LENGTH: Final[int] = 500
"""Comprimento máximo de mensagem de chat."""

CHAT_HISTORY_SIZE: Final[int] = 100
"""Número de mensagens mantidas no histórico."""

# =============================================================================
# CONFIGURAÇÕES DE TORNEIO
# =============================================================================

MIN_TOURNAMENT_PLAYERS: Final[int] = 4
"""Número mínimo de jogadores para torneio."""

MAX_TOURNAMENT_PLAYERS: Final[int] = 8
"""Número máximo de jogadores para torneio."""

# =============================================================================
# CONFIGURAÇÕES DE ESPECTADOR
# =============================================================================

SPECTATOR_DELAY_OPTIONS: Final[tuple[float, ...]] = (0.0, 1.0, 2.0)
"""Opções de delay para modo espectador em segundos."""

DEFAULT_SPECTATOR_DELAY: Final[float] = 1.0
"""Delay padrão para modo espectador em segundos."""

# =============================================================================
# CONFIGURAÇÕES DE VALIDAÇÃO
# =============================================================================

MIN_NICKNAME_LENGTH: Final[int] = 3
"""Comprimento mínimo do nickname."""

MAX_NICKNAME_LENGTH: Final[int] = 20
"""Comprimento máximo do nickname."""

MIN_PASSWORD_LENGTH: Final[int] = 6
"""Comprimento mínimo da senha."""

MAX_PASSWORD_LENGTH: Final[int] = 100
"""Comprimento máximo da senha."""

MIN_ROOM_NAME_LENGTH: Final[int] = 1
"""Comprimento mínimo do nome da sala."""

MAX_ROOM_NAME_LENGTH: Final[int] = 30
"""Comprimento máximo do nome da sala."""

# =============================================================================
# CONFIGURAÇÕES DE JWT
# =============================================================================

JWT_EXPIRATION_HOURS: Final[int] = 24
"""Tempo de expiração do token JWT em horas."""

JWT_REFRESH_DAYS: Final[int] = 7
"""Tempo de expiração do refresh token em dias."""

# =============================================================================
# SKINS DISPONÍVEIS
# =============================================================================

PADDLE_SKINS: Final[tuple[str, ...]] = (
    "white",   # Padrão
    "blue",
    "red",
    "green",
    "yellow",
)
"""Cores disponíveis para raquetes."""

BALL_SKINS: Final[tuple[str, ...]] = (
    "classic",  # Branco sólido (padrão)
    "neon",     # Com brilho
    "pixel",    # Estilo retro
)
"""Estilos disponíveis para a bola."""

# =============================================================================
# BADGES / CONQUISTAS
# =============================================================================

BADGES: Final[dict[str, dict[str, str]]] = {
    "first_win": {
        "name": "Primeira Vitória",
        "description": "Vencer sua primeira partida",
        "icon": "trophy",
    },
    "veteran": {
        "name": "Veterano",
        "description": "Jogar 50 partidas",
        "icon": "star",
    },
    "on_fire": {
        "name": "Em Chamas",
        "description": "Vencer 5 partidas seguidas",
        "icon": "fire",
    },
    "legendary": {
        "name": "Lendário",
        "description": "Vencer 10 partidas seguidas",
        "icon": "diamond",
    },
    "scorer": {
        "name": "Atirador",
        "description": "Marcar 100 pontos no total",
        "icon": "target",
    },
    "top_10": {
        "name": "Campeão",
        "description": "Alcançar o top 10 do ranking",
        "icon": "crown",
    },
    "tournament_winner": {
        "name": "Campeão de Torneio",
        "description": "Vencer um torneio",
        "icon": "medal",
    },
}
"""Definições de todas as conquistas/badges do jogo."""

# =============================================================================
# DIFICULDADES DA IA
# =============================================================================

AI_DIFFICULTIES: Final[dict[str, dict[str, float]]] = {
    "easy": {
        "reaction_time": 0.3,     # Tempo de reação em segundos
        "accuracy": 0.6,          # Precisão (0-1)
        "speed_multiplier": 0.7,  # Multiplicador de velocidade
    },
    "medium": {
        "reaction_time": 0.15,
        "accuracy": 0.8,
        "speed_multiplier": 0.9,
    },
    "hard": {
        "reaction_time": 0.05,
        "accuracy": 0.95,
        "speed_multiplier": 1.0,
    },
}
"""Configurações de dificuldade para IA."""
