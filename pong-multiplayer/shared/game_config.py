"""
Configurações específicas do jogo compartilhadas entre cliente e servidor.

Este módulo contém configurações relacionadas à física, renderização
e regras do jogo Pong.
"""

from dataclasses import dataclass, field
from typing import Final
import math

from .constants import (
    FIELD_WIDTH,
    FIELD_HEIGHT,
    PADDLE_WIDTH,
    PADDLE_HEIGHT,
    PADDLE_SPEED,
    PADDLE_MARGIN,
    BALL_SIZE,
    BALL_INITIAL_SPEED,
    BALL_SPEED_INCREMENT,
    BALL_MAX_SPEED,
    BALL_MAX_ANGLE,
    WINNING_SCORE,
)


@dataclass
class PaddleConfig:
    """
    Configuração de uma raquete.
    
    Atributos:
        width: Largura da raquete em pixels
        height: Altura da raquete em pixels
        speed: Velocidade de movimento em pixels/segundo
        margin: Distância da borda do campo
    """
    width: int = PADDLE_WIDTH
    height: int = PADDLE_HEIGHT
    speed: float = PADDLE_SPEED
    margin: int = PADDLE_MARGIN
    
    @property
    def half_height(self) -> float:
        """Metade da altura (útil para cálculos de colisão)."""
        return self.height / 2


@dataclass
class BallConfig:
    """
    Configuração da bola.
    
    Atributos:
        size: Tamanho da bola (lado do quadrado) em pixels
        initial_speed: Velocidade inicial em pixels/segundo
        speed_increment: Multiplicador de velocidade por rebatida
        max_speed: Velocidade máxima em pixels/segundo
        max_angle: Ângulo máximo de rebatida em graus
    """
    size: int = BALL_SIZE
    initial_speed: float = BALL_INITIAL_SPEED
    speed_increment: float = BALL_SPEED_INCREMENT
    max_speed: float = BALL_MAX_SPEED
    max_angle: float = BALL_MAX_ANGLE
    
    @property
    def half_size(self) -> float:
        """Metade do tamanho (útil para cálculos de colisão)."""
        return self.size / 2
    
    @property
    def max_angle_radians(self) -> float:
        """Ângulo máximo em radianos."""
        return math.radians(self.max_angle)


@dataclass
class FieldConfig:
    """
    Configuração do campo de jogo.
    
    Atributos:
        width: Largura do campo em pixels
        height: Altura do campo em pixels
    """
    width: int = FIELD_WIDTH
    height: int = FIELD_HEIGHT
    
    @property
    def center_x(self) -> float:
        """Centro X do campo."""
        return self.width / 2
    
    @property
    def center_y(self) -> float:
        """Centro Y do campo."""
        return self.height / 2


@dataclass
class GameRules:
    """
    Regras do jogo.
    
    Atributos:
        winning_score: Pontuação necessária para vencer
        serve_delay: Delay após ponto antes de novo saque (segundos)
        countdown_duration: Duração do countdown inicial (segundos)
    """
    winning_score: int = WINNING_SCORE
    serve_delay: float = 1.0
    countdown_duration: int = 3


@dataclass
class GameConfig:
    """
    Configuração completa do jogo.
    
    Agrupa todas as configurações individuais em uma única classe.
    """
    paddle: PaddleConfig = field(default_factory=PaddleConfig)
    ball: BallConfig = field(default_factory=BallConfig)
    field: FieldConfig = field(default_factory=FieldConfig)
    rules: GameRules = field(default_factory=GameRules)
    
    def get_paddle1_x(self) -> float:
        """Posição X inicial da raquete 1 (esquerda)."""
        return self.paddle.margin
    
    def get_paddle2_x(self) -> float:
        """Posição X inicial da raquete 2 (direita)."""
        return self.field.width - self.paddle.margin - self.paddle.width
    
    def get_paddle_initial_y(self) -> float:
        """Posição Y inicial das raquetes (centro)."""
        return (self.field.height - self.paddle.height) / 2
    
    def get_ball_initial_position(self) -> tuple[float, float]:
        """Posição inicial da bola (centro do campo)."""
        return self.field.center_x, self.field.center_y
    
    def clamp_paddle_y(self, y: float) -> float:
        """
        Limita a posição Y da raquete dentro do campo.
        
        Args:
            y: Posição Y a ser limitada
            
        Retorna:
            Posição Y limitada entre 0 e (altura_campo - altura_raquete)
        """
        return max(0, min(y, self.field.height - self.paddle.height))


# =============================================================================
# CORES (para renderização consistente)
# =============================================================================

@dataclass
class Colors:
    """Cores padrão do jogo."""
    
    # Cores básicas
    BLACK: tuple[int, int, int] = (0, 0, 0)
    WHITE: tuple[int, int, int] = (255, 255, 255)
    
    # Cores de raquete
    PADDLE_WHITE: tuple[int, int, int] = (255, 255, 255)
    PADDLE_BLUE: tuple[int, int, int] = (100, 149, 237)
    PADDLE_RED: tuple[int, int, int] = (220, 20, 60)
    PADDLE_GREEN: tuple[int, int, int] = (50, 205, 50)
    PADDLE_YELLOW: tuple[int, int, int] = (255, 215, 0)
    
    # Cores de UI
    BACKGROUND: tuple[int, int, int] = (20, 20, 30)
    FIELD_BACKGROUND: tuple[int, int, int] = (10, 10, 20)
    FIELD_LINE: tuple[int, int, int] = (60, 60, 80)
    TEXT_PRIMARY: tuple[int, int, int] = (255, 255, 255)
    TEXT_SECONDARY: tuple[int, int, int] = (180, 180, 200)
    BUTTON_NORMAL: tuple[int, int, int] = (70, 70, 90)
    BUTTON_HOVER: tuple[int, int, int] = (90, 90, 120)
    BUTTON_ACTIVE: tuple[int, int, int] = (100, 100, 140)
    BUTTON_DISABLED: tuple[int, int, int] = (50, 50, 60)
    INPUT_BACKGROUND: tuple[int, int, int] = (40, 40, 55)
    INPUT_BORDER: tuple[int, int, int] = (80, 80, 100)
    INPUT_FOCUS: tuple[int, int, int] = (100, 149, 237)
    SUCCESS: tuple[int, int, int] = (50, 205, 50)
    ERROR: tuple[int, int, int] = (220, 20, 60)
    WARNING: tuple[int, int, int] = (255, 165, 0)
    
    @classmethod
    def get_paddle_color(cls, skin: str) -> tuple[int, int, int]:
        """
        Retorna a cor da raquete baseado no nome da skin.
        
        Args:
            skin: Nome da skin ("white", "blue", "red", "green", "yellow")
            
        Retorna:
            Tupla RGB da cor
        """
        colors = {
            "white": cls.PADDLE_WHITE,
            "blue": cls.PADDLE_BLUE,
            "red": cls.PADDLE_RED,
            "green": cls.PADDLE_GREEN,
            "yellow": cls.PADDLE_YELLOW,
        }
        return colors.get(skin, cls.PADDLE_WHITE)


# =============================================================================
# INSTÂNCIAS PADRÃO
# =============================================================================

DEFAULT_GAME_CONFIG: Final[GameConfig] = GameConfig()
"""Configuração padrão do jogo."""

DEFAULT_COLORS: Final[Colors] = Colors()
"""Cores padrão."""
