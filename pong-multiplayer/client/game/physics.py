"""
Física do jogo Pong.

Implementação client-side para previsão de movimento.
A física autoritativa roda no servidor.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple
import math


@dataclass
class Vector2:
    """Vetor 2D simples."""
    x: float = 0.0
    y: float = 0.0
    
    def __add__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar: float) -> "Vector2":
        return Vector2(self.x * scalar, self.y * scalar)
    
    def length(self) -> float:
        return math.sqrt(self.x ** 2 + self.y ** 2)
    
    def normalize(self) -> "Vector2":
        length = self.length()
        if length > 0:
            return Vector2(self.x / length, self.y / length)
        return Vector2(0, 0)
    
    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)


@dataclass
class Ball:
    """
    Representa a bola do jogo.
    
    Attributes:
        position: Posição atual (centro)
        velocity: Velocidade atual
        radius: Raio da bola
        speed: Velocidade base
        max_speed: Velocidade máxima
    """
    position: Vector2 = field(default_factory=lambda: Vector2(400, 300))
    velocity: Vector2 = field(default_factory=lambda: Vector2(5, 3))
    radius: float = 10.0
    speed: float = 7.0
    max_speed: float = 15.0
    
    def update(self, dt: float) -> None:
        """
        Atualiza a posição da bola.
        
        Args:
            dt: Delta time em segundos
        """
        self.position.x += self.velocity.x * dt * 60
        self.position.y += self.velocity.y * dt * 60
    
    def reset(self, field_width: int, field_height: int, direction: int = 1) -> None:
        """
        Reseta a bola para o centro.
        
        Args:
            field_width: Largura do campo
            field_height: Altura do campo
            direction: Direção inicial (-1 ou 1)
        """
        self.position = Vector2(field_width / 2, field_height / 2)
        
        # Ângulo aleatório para a direção inicial
        import random
        angle = random.uniform(-math.pi / 4, math.pi / 4)
        
        self.velocity = Vector2(
            math.cos(angle) * self.speed * direction,
            math.sin(angle) * self.speed
        )
    
    def increase_speed(self, factor: float = 1.05) -> None:
        """
        Aumenta a velocidade da bola.
        
        Args:
            factor: Fator de aumento
        """
        current_speed = self.velocity.length()
        new_speed = min(current_speed * factor, self.max_speed)
        
        normalized = self.velocity.normalize()
        self.velocity = normalized * new_speed


@dataclass
class Paddle:
    """
    Representa uma raquete do jogo.
    
    Attributes:
        position: Posição (centro)
        width: Largura da raquete
        height: Altura da raquete
        speed: Velocidade de movimento
        side: Lado (0 = esquerda, 1 = direita)
    """
    position: Vector2 = field(default_factory=lambda: Vector2(50, 300))
    width: float = 15.0
    height: float = 100.0
    speed: float = 8.0
    side: int = 0  # 0 = esquerda, 1 = direita
    
    # Limites
    min_y: float = 0.0
    max_y: float = 600.0
    
    def move_up(self, dt: float) -> None:
        """
        Move a raquete para cima.
        
        Args:
            dt: Delta time em segundos
        """
        self.position.y -= self.speed * dt * 60
        self._clamp_position()
    
    def move_down(self, dt: float) -> None:
        """
        Move a raquete para baixo.
        
        Args:
            dt: Delta time em segundos
        """
        self.position.y += self.speed * dt * 60
        self._clamp_position()
    
    def set_y(self, y: float) -> None:
        """
        Define a posição Y diretamente.
        
        Args:
            y: Nova posição Y
        """
        self.position.y = y
        self._clamp_position()
    
    def _clamp_position(self) -> None:
        """Limita a posição da raquete aos limites do campo."""
        half_height = self.height / 2
        self.position.y = max(self.min_y + half_height, 
                              min(self.max_y - half_height, self.position.y))
    
    def get_rect(self) -> Tuple[float, float, float, float]:
        """
        Retorna o retângulo da raquete.
        
        Returns:
            (x, y, width, height) onde x, y é o canto superior esquerdo
        """
        return (
            self.position.x - self.width / 2,
            self.position.y - self.height / 2,
            self.width,
            self.height
        )
    
    def contains_point(self, x: float, y: float) -> bool:
        """
        Verifica se um ponto está dentro da raquete.
        
        Args:
            x: Coordenada X
            y: Coordenada Y
            
        Returns:
            True se o ponto está dentro
        """
        rx, ry, rw, rh = self.get_rect()
        return rx <= x <= rx + rw and ry <= y <= ry + rh


class PhysicsEngine:
    """
    Motor de física simplificado para previsão client-side.
    
    O servidor é autoritativo - esta física é apenas para
    interpolação e previsão suave.
    """
    
    def __init__(
        self,
        field_width: int = 800,
        field_height: int = 600,
        paddle_margin: int = 30
    ):
        """
        Inicializa o motor de física.
        
        Args:
            field_width: Largura do campo
            field_height: Altura do campo
            paddle_margin: Margem das raquetes
        """
        self.field_width = field_width
        self.field_height = field_height
        self.paddle_margin = paddle_margin
        
        # Objetos do jogo
        self.ball = Ball()
        self.paddle_left = Paddle(side=0)
        self.paddle_right = Paddle(side=1)
        
        # Posiciona raquetes
        self.paddle_left.position = Vector2(paddle_margin, field_height / 2)
        self.paddle_right.position = Vector2(field_width - paddle_margin, field_height / 2)
        
        # Configura limites
        for paddle in [self.paddle_left, self.paddle_right]:
            paddle.min_y = 0
            paddle.max_y = field_height
        
        # Pontuação
        self.score_left = 0
        self.score_right = 0
    
    def update(self, dt: float) -> Optional[int]:
        """
        Atualiza a física do jogo.
        
        Args:
            dt: Delta time em segundos
            
        Returns:
            Lado que marcou ponto (0 ou 1), ou None se ninguém marcou
        """
        # Atualiza bola
        self.ball.update(dt)
        
        # Colisão com paredes superior/inferior
        if self.ball.position.y - self.ball.radius <= 0:
            self.ball.position.y = self.ball.radius
            self.ball.velocity.y *= -1
        
        elif self.ball.position.y + self.ball.radius >= self.field_height:
            self.ball.position.y = self.field_height - self.ball.radius
            self.ball.velocity.y *= -1
        
        # Colisão com raquetes
        self._check_paddle_collision(self.paddle_left)
        self._check_paddle_collision(self.paddle_right)
        
        # Verifica gol
        if self.ball.position.x - self.ball.radius <= 0:
            # Gol do jogador da direita
            self.score_right += 1
            self.ball.reset(self.field_width, self.field_height, direction=1)
            return 1
        
        elif self.ball.position.x + self.ball.radius >= self.field_width:
            # Gol do jogador da esquerda
            self.score_left += 1
            self.ball.reset(self.field_width, self.field_height, direction=-1)
            return 0
        
        return None
    
    def _check_paddle_collision(self, paddle: Paddle) -> bool:
        """
        Verifica e processa colisão com uma raquete.
        
        Args:
            paddle: Raquete a verificar
            
        Returns:
            True se houve colisão
        """
        ball_x = self.ball.position.x
        ball_y = self.ball.position.y
        ball_r = self.ball.radius
        
        px, py, pw, ph = paddle.get_rect()
        
        # Encontra o ponto mais próximo na raquete
        closest_x = max(px, min(ball_x, px + pw))
        closest_y = max(py, min(ball_y, py + ph))
        
        # Calcula distância
        dist_x = ball_x - closest_x
        dist_y = ball_y - closest_y
        distance = math.sqrt(dist_x ** 2 + dist_y ** 2)
        
        if distance <= ball_r:
            # Colisão detectada
            
            # Calcula o ângulo de rebote baseado em onde a bola bateu
            relative_y = (ball_y - paddle.position.y) / (paddle.height / 2)
            relative_y = max(-1, min(1, relative_y))  # Clamp
            
            # Ângulo máximo de 60 graus
            max_angle = math.pi / 3
            angle = relative_y * max_angle
            
            # Direção baseada no lado
            direction = 1 if paddle.side == 0 else -1
            
            speed = self.ball.velocity.length()
            self.ball.velocity = Vector2(
                math.cos(angle) * speed * direction,
                math.sin(angle) * speed
            )
            
            # Move a bola para fora da raquete
            if paddle.side == 0:
                self.ball.position.x = px + pw + ball_r
            else:
                self.ball.position.x = px - ball_r
            
            # Aumenta velocidade
            self.ball.increase_speed()
            
            return True
        
        return False
    
    def apply_server_state(
        self,
        ball_x: float,
        ball_y: float,
        ball_vx: float,
        ball_vy: float,
        paddle_left_y: float,
        paddle_right_y: float,
        score_left: int,
        score_right: int
    ) -> None:
        """
        Aplica estado recebido do servidor.
        
        Args:
            ball_x: Posição X da bola
            ball_y: Posição Y da bola
            ball_vx: Velocidade X da bola
            ball_vy: Velocidade Y da bola
            paddle_left_y: Posição Y da raquete esquerda
            paddle_right_y: Posição Y da raquete direita
            score_left: Pontuação esquerda
            score_right: Pontuação direita
        """
        self.ball.position = Vector2(ball_x, ball_y)
        self.ball.velocity = Vector2(ball_vx, ball_vy)
        
        self.paddle_left.set_y(paddle_left_y)
        self.paddle_right.set_y(paddle_right_y)
        
        self.score_left = score_left
        self.score_right = score_right
    
    def interpolate_state(
        self,
        prev_state: dict,
        next_state: dict,
        alpha: float
    ) -> None:
        """
        Interpola entre dois estados para suavizar movimento.
        
        Args:
            prev_state: Estado anterior
            next_state: Próximo estado
            alpha: Fator de interpolação (0-1)
        """
        # Interpola posição da bola
        self.ball.position.x = prev_state["ball_x"] + (next_state["ball_x"] - prev_state["ball_x"]) * alpha
        self.ball.position.y = prev_state["ball_y"] + (next_state["ball_y"] - prev_state["ball_y"]) * alpha
        
        # Interpola raquetes
        self.paddle_left.set_y(
            prev_state["paddle_left_y"] + (next_state["paddle_left_y"] - prev_state["paddle_left_y"]) * alpha
        )
        self.paddle_right.set_y(
            prev_state["paddle_right_y"] + (next_state["paddle_right_y"] - prev_state["paddle_right_y"]) * alpha
        )
    
    def reset(self) -> None:
        """Reseta o estado do jogo."""
        self.ball.reset(self.field_width, self.field_height)
        
        self.paddle_left.position.y = self.field_height / 2
        self.paddle_right.position.y = self.field_height / 2
        
        self.score_left = 0
        self.score_right = 0
