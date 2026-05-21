"""
Renderizador do jogo Pong.

Responsável por desenhar todos os elementos visuais do jogo.
"""

from typing import Optional, Dict, Any, Tuple, TYPE_CHECKING
import pygame
import math

if TYPE_CHECKING:
    from client.game.physics import PhysicsEngine, Ball, Paddle
    from client.skins.skin_manager import SkinManager


class GameRenderer:
    """
    Renderizador do jogo.
    
    Desenha campo, raquetes, bola, placar e efeitos visuais.
    """
    
    def __init__(
        self,
        field_width: int = 800,
        field_height: int = 600,
        skin_manager: Optional["SkinManager"] = None
    ):
        """
        Inicializa o renderizador.
        
        Args:
            field_width: Largura do campo
            field_height: Altura do campo
            skin_manager: Gerenciador de skins
        """
        self.field_width = field_width
        self.field_height = field_height
        self.skin_manager = skin_manager
        
        # Offset para centralizar o campo na tela
        self.offset_x = 0
        self.offset_y = 0
        
        # Cores padrão
        self.colors = {
            "background": (15, 15, 25),
            "field": (20, 20, 35),
            "line": (50, 50, 70),
            "ball": (255, 255, 255),
            "paddle_left": (100, 180, 255),
            "paddle_right": (255, 130, 100),
            "score": (80, 80, 100),
            "text": (200, 200, 220),
            "glow": (100, 150, 255, 50)
        }
        
        # Fontes
        self.font_score = pygame.font.Font(None, 120)
        self.font_info = pygame.font.Font(None, 24)
        self.font_large = pygame.font.Font(None, 64)
        
        # Efeitos visuais
        self.ball_trail: list = []
        self.max_trail_length = 10
        
        # Animações
        self.goal_animation = 0.0
        self.goal_side = 0
        
        # Partículas de impacto
        self.particles: list = []
    
    def set_offset(self, x: int, y: int) -> None:
        """
        Define o offset de renderização.
        
        Args:
            x: Offset X
            y: Offset Y
        """
        self.offset_x = x
        self.offset_y = y
    
    def world_to_screen(self, x: float, y: float) -> Tuple[int, int]:
        """
        Converte coordenadas do mundo para coordenadas de tela.
        
        Args:
            x: Coordenada X do mundo
            y: Coordenada Y do mundo
            
        Returns:
            Coordenadas de tela (x, y)
        """
        return (int(x + self.offset_x), int(y + self.offset_y))
    
    def render(
        self,
        screen: pygame.Surface,
        physics: "PhysicsEngine",
        player_names: Tuple[str, str] = ("Jogador 1", "Jogador 2"),
        is_spectator: bool = False,
        countdown: Optional[int] = None,
        game_over: bool = False,
        winner: Optional[int] = None
    ) -> None:
        """
        Renderiza o jogo completo.
        
        Args:
            screen: Surface de destino
            physics: Motor de física com estado do jogo
            player_names: Nomes dos jogadores
            is_spectator: Se está no modo espectador
            countdown: Contagem regressiva (se houver)
            game_over: Se o jogo terminou
            winner: Índice do vencedor (0 ou 1)
        """
        # Fundo
        screen.fill(self.colors["background"])
        
        # Campo
        self._render_field(screen)
        
        # Trail da bola
        self._update_ball_trail(physics.ball)
        self._render_ball_trail(screen)
        
        # Bola
        self._render_ball(screen, physics.ball)
        
        # Raquetes
        self._render_paddle(screen, physics.paddle_left, "left")
        self._render_paddle(screen, physics.paddle_right, "right")
        
        # Placar
        self._render_score(screen, physics.score_left, physics.score_right)
        
        # Nomes dos jogadores
        self._render_player_names(screen, player_names)
        
        # Partículas
        self._update_and_render_particles(screen)
        
        # Animação de gol
        if self.goal_animation > 0:
            self._render_goal_animation(screen)
        
        # Contagem regressiva
        if countdown is not None:
            self._render_countdown(screen, countdown)
        
        # Game over
        if game_over:
            self._render_game_over(screen, player_names, winner)
        
        # Indicador de espectador
        if is_spectator:
            self._render_spectator_indicator(screen)
    
    def _render_field(self, screen: pygame.Surface) -> None:
        """
        Desenha o campo de jogo.
        
        Args:
            screen: Surface de destino
        """
        # Retângulo do campo
        field_rect = pygame.Rect(
            self.offset_x, self.offset_y,
            self.field_width, self.field_height
        )
        pygame.draw.rect(screen, self.colors["field"], field_rect)
        
        # Borda do campo
        pygame.draw.rect(screen, self.colors["line"], field_rect, 3)
        
        # Linha central
        center_x = self.offset_x + self.field_width // 2
        
        # Linha pontilhada
        dash_length = 20
        gap_length = 15
        y = self.offset_y
        
        while y < self.offset_y + self.field_height:
            end_y = min(y + dash_length, self.offset_y + self.field_height)
            pygame.draw.line(
                screen,
                self.colors["line"],
                (center_x, y),
                (center_x, end_y),
                3
            )
            y += dash_length + gap_length
        
        # Círculo central
        pygame.draw.circle(
            screen,
            self.colors["line"],
            (center_x, self.offset_y + self.field_height // 2),
            50,
            2
        )
    
    def _render_ball(self, screen: pygame.Surface, ball: "Ball") -> None:
        """
        Desenha a bola.
        
        Args:
            screen: Surface de destino
            ball: Objeto bola
        """
        pos = self.world_to_screen(ball.position.x, ball.position.y)
        
        # Sombra/glow
        glow_surface = pygame.Surface((ball.radius * 4, ball.radius * 4), pygame.SRCALPHA)
        for i in range(3):
            alpha = 50 - i * 15
            radius = int(ball.radius + i * 5)
            pygame.draw.circle(
                glow_surface,
                (*self.colors["ball"][:3], alpha),
                (ball.radius * 2, ball.radius * 2),
                radius
            )
        
        screen.blit(
            glow_surface,
            (pos[0] - ball.radius * 2, pos[1] - ball.radius * 2)
        )
        
        # Bola principal
        pygame.draw.circle(screen, self.colors["ball"], pos, int(ball.radius))
    
    def _update_ball_trail(self, ball: "Ball") -> None:
        """
        Atualiza o rastro da bola.
        
        Args:
            ball: Objeto bola
        """
        self.ball_trail.append((ball.position.x, ball.position.y))
        
        if len(self.ball_trail) > self.max_trail_length:
            self.ball_trail.pop(0)
    
    def _render_ball_trail(self, screen: pygame.Surface) -> None:
        """
        Desenha o rastro da bola.
        
        Args:
            screen: Surface de destino
        """
        if len(self.ball_trail) < 2:
            return
        
        for i, (x, y) in enumerate(self.ball_trail):
            alpha = int(255 * (i / len(self.ball_trail)) * 0.3)
            radius = int(5 * (i / len(self.ball_trail)))
            
            if radius > 0:
                pos = self.world_to_screen(x, y)
                
                # Surface com alpha
                trail_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(
                    trail_surface,
                    (*self.colors["ball"][:3], alpha),
                    (radius, radius),
                    radius
                )
                screen.blit(trail_surface, (pos[0] - radius, pos[1] - radius))
    
    def _render_paddle(
        self,
        screen: pygame.Surface,
        paddle: "Paddle",
        side: str
    ) -> None:
        """
        Desenha uma raquete.
        
        Args:
            screen: Surface de destino
            paddle: Objeto raquete
            side: Lado ("left" ou "right")
        """
        color = self.colors[f"paddle_{side}"]
        
        x, y, w, h = paddle.get_rect()
        rect = pygame.Rect(
            *self.world_to_screen(x, y),
            int(w), int(h)
        )
        
        # Glow
        glow_rect = rect.inflate(10, 10)
        glow_surface = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            glow_surface,
            (*color[:3], 50),
            glow_surface.get_rect(),
            border_radius=8
        )
        screen.blit(glow_surface, glow_rect.topleft)
        
        # Raquete
        pygame.draw.rect(screen, color, rect, border_radius=5)
        
        # Highlight
        highlight_rect = pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, 10)
        highlight_color = tuple(min(255, c + 50) for c in color[:3])
        pygame.draw.rect(screen, highlight_color, highlight_rect, border_radius=3)
    
    def _render_score(
        self,
        screen: pygame.Surface,
        score_left: int,
        score_right: int
    ) -> None:
        """
        Desenha o placar.
        
        Args:
            screen: Surface de destino
            score_left: Pontuação esquerda
            score_right: Pontuação direita
        """
        center_x = self.offset_x + self.field_width // 2
        y = self.offset_y + 30
        
        # Placar esquerdo
        left_text = str(score_left)
        left_surface = self.font_score.render(left_text, True, self.colors["score"])
        left_rect = left_surface.get_rect(right=center_x - 50, top=y)
        screen.blit(left_surface, left_rect)
        
        # Placar direito
        right_text = str(score_right)
        right_surface = self.font_score.render(right_text, True, self.colors["score"])
        right_rect = right_surface.get_rect(left=center_x + 50, top=y)
        screen.blit(right_surface, right_rect)
    
    def _render_player_names(
        self,
        screen: pygame.Surface,
        names: Tuple[str, str]
    ) -> None:
        """
        Desenha os nomes dos jogadores.
        
        Args:
            screen: Surface de destino
            names: Nomes dos jogadores
        """
        y = self.offset_y + self.field_height + 10
        
        # Nome esquerdo
        left_surface = self.font_info.render(names[0], True, self.colors["paddle_left"])
        screen.blit(left_surface, (self.offset_x + 20, y))
        
        # Nome direito
        right_surface = self.font_info.render(names[1], True, self.colors["paddle_right"])
        right_rect = right_surface.get_rect(
            right=self.offset_x + self.field_width - 20,
            top=y
        )
        screen.blit(right_surface, right_rect)
    
    def _update_and_render_particles(self, screen: pygame.Surface) -> None:
        """
        Atualiza e renderiza partículas.
        
        Args:
            screen: Surface de destino
        """
        # Atualiza partículas
        self.particles = [p for p in self.particles if p["life"] > 0]
        
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.1  # Gravidade
            p["life"] -= 1
        
        # Renderiza
        for p in self.particles:
            alpha = int(255 * (p["life"] / p["max_life"]))
            pos = self.world_to_screen(p["x"], p["y"])
            
            particle_surface = pygame.Surface((p["size"] * 2, p["size"] * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                particle_surface,
                (*p["color"][:3], alpha),
                (p["size"], p["size"]),
                p["size"]
            )
            screen.blit(particle_surface, (pos[0] - p["size"], pos[1] - p["size"]))
    
    def spawn_impact_particles(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int],
        count: int = 10
    ) -> None:
        """
        Cria partículas de impacto.
        
        Args:
            x: Posição X
            y: Posição Y
            color: Cor das partículas
            count: Número de partículas
        """
        import random
        
        for _ in range(count):
            angle = random.random() * math.pi * 2
            speed = random.random() * 5 + 2
            
            self.particles.append({
                "x": x,
                "y": y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "size": random.randint(2, 5),
                "color": color,
                "life": random.randint(20, 40),
                "max_life": 40
            })
    
    def trigger_goal_animation(self, side: int) -> None:
        """
        Inicia animação de gol.
        
        Args:
            side: Lado que marcou (0 = esquerda, 1 = direita)
        """
        self.goal_animation = 1.0
        self.goal_side = side
        
        # Limpa trail
        self.ball_trail.clear()
    
    def _render_goal_animation(self, screen: pygame.Surface) -> None:
        """
        Renderiza animação de gol.
        
        Args:
            screen: Surface de destino
        """
        # Fade out
        self.goal_animation -= 0.02
        
        if self.goal_animation <= 0:
            return
        
        # Overlay
        alpha = int(100 * self.goal_animation)
        overlay = pygame.Surface((self.field_width, self.field_height), pygame.SRCALPHA)
        
        color = self.colors["paddle_left"] if self.goal_side == 0 else self.colors["paddle_right"]
        overlay.fill((*color[:3], alpha))
        
        screen.blit(overlay, (self.offset_x, self.offset_y))
        
        # Texto "GOL!"
        scale = 1.0 + (1 - self.goal_animation) * 0.5
        
        goal_text = "GOL!"
        goal_surface = self.font_large.render(goal_text, True, (255, 255, 255))
        
        # Escala
        scaled_width = int(goal_surface.get_width() * scale)
        scaled_height = int(goal_surface.get_height() * scale)
        scaled_surface = pygame.transform.scale(goal_surface, (scaled_width, scaled_height))
        scaled_surface.set_alpha(int(255 * self.goal_animation))
        
        rect = scaled_surface.get_rect(
            centerx=self.offset_x + self.field_width // 2,
            centery=self.offset_y + self.field_height // 2
        )
        screen.blit(scaled_surface, rect)
    
    def _render_countdown(self, screen: pygame.Surface, countdown: int) -> None:
        """
        Renderiza contagem regressiva.
        
        Args:
            screen: Surface de destino
            countdown: Número atual
        """
        # Overlay escuro
        overlay = pygame.Surface((self.field_width, self.field_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (self.offset_x, self.offset_y))
        
        # Número
        text = str(countdown) if countdown > 0 else "GO!"
        surface = self.font_large.render(text, True, (255, 255, 255))
        rect = surface.get_rect(
            centerx=self.offset_x + self.field_width // 2,
            centery=self.offset_y + self.field_height // 2
        )
        screen.blit(surface, rect)
    
    def _render_game_over(
        self,
        screen: pygame.Surface,
        player_names: Tuple[str, str],
        winner: Optional[int]
    ) -> None:
        """
        Renderiza tela de fim de jogo.
        
        Args:
            screen: Surface de destino
            player_names: Nomes dos jogadores
            winner: Índice do vencedor
        """
        # Overlay
        overlay = pygame.Surface((self.field_width, self.field_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (self.offset_x, self.offset_y))
        
        center_x = self.offset_x + self.field_width // 2
        center_y = self.offset_y + self.field_height // 2
        
        # Título
        title = "FIM DE JOGO"
        title_surface = self.font_large.render(title, True, (255, 255, 255))
        title_rect = title_surface.get_rect(centerx=center_x, centery=center_y - 50)
        screen.blit(title_surface, title_rect)
        
        # Vencedor
        if winner is not None:
            winner_name = player_names[winner]
            winner_color = self.colors["paddle_left"] if winner == 0 else self.colors["paddle_right"]
            
            winner_text = f"{winner_name} venceu!"
            winner_surface = self.font_info.render(winner_text, True, winner_color)
            winner_rect = winner_surface.get_rect(centerx=center_x, centery=center_y + 20)
            screen.blit(winner_surface, winner_rect)
    
    def _render_spectator_indicator(self, screen: pygame.Surface) -> None:
        """
        Renderiza indicador de modo espectador.
        
        Args:
            screen: Surface de destino
        """
        text = "ESPECTADOR"
        surface = self.font_info.render(text, True, (200, 200, 100))
        
        # Fundo
        padding = 10
        bg_rect = surface.get_rect()
        bg_rect.inflate_ip(padding * 2, padding)
        bg_rect.topright = (self.offset_x + self.field_width - 10, self.offset_y + 10)
        
        pygame.draw.rect(screen, (50, 50, 30), bg_rect, border_radius=5)
        
        text_rect = surface.get_rect(center=bg_rect.center)
        screen.blit(surface, text_rect)
