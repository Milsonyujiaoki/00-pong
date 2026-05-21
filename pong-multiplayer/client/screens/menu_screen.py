"""
Tela de menu principal.

Exibe opções principais do jogo após o login.
"""

from typing import Optional, Dict, Any, List
import pygame
import math

from client.screens.base_screen import BaseScreen
from client.ui.button import Button, ButtonStyle
from client.ui.panel import Panel, PanelStyle


class MenuScreen(BaseScreen):
    """
    Tela de menu principal do jogo.
    
    Mostra as opções principais: Jogar Online, Jogar vs IA,
    Ranking, Configurações, Sair.
    """
    
    def __init__(self, app):
        """
        Inicializa a tela de menu.
        
        Args:
            app: Referência à aplicação principal
        """
        super().__init__(app)
        
        self.buttons: List[Button] = []
        self.animation_time = 0.0
        
        # Partículas de fundo
        self.particles: List[Dict[str, float]] = []
        self._init_particles()
    
    def _init_particles(self) -> None:
        """Inicializa partículas de fundo."""
        import random
        
        for _ in range(50):
            self.particles.append({
                "x": random.random() * self.screen_width,
                "y": random.random() * self.screen_height,
                "vx": (random.random() - 0.5) * 0.5,
                "vy": (random.random() - 0.5) * 0.5,
                "size": random.random() * 3 + 1,
                "alpha": random.random() * 100 + 50
            })
    
    def initialize(self) -> None:
        """Inicializa os elementos da tela."""
        super().initialize()
        
        button_width = 280
        button_height = 50
        button_spacing = 15
        start_y = self.screen_height // 2 - 50
        
        # Estilo dos botões
        primary_style = ButtonStyle(
            background_color=(60, 130, 200, 255),
            hover_color=(80, 150, 220, 255),
            press_color=(50, 110, 180, 255),
            text_color=(255, 255, 255),
            border_radius=8
        )
        
        secondary_style = ButtonStyle(
            background_color=(50, 50, 70, 255),
            hover_color=(70, 70, 90, 255),
            press_color=(40, 40, 60, 255),
            text_color=(200, 200, 220),
            border_radius=8
        )
        
        danger_style = ButtonStyle(
            background_color=(150, 50, 50, 255),
            hover_color=(180, 60, 60, 255),
            press_color=(120, 40, 40, 255),
            text_color=(255, 255, 255),
            border_radius=8
        )
        
        # Botões do menu
        menu_items = [
            ("Jogar Online", self._on_play_online, primary_style),
            ("Jogar vs IA", self._on_play_ai, secondary_style),
            ("Torneios", self._on_tournaments, secondary_style),
            ("Ranking", self._on_ranking, secondary_style),
            ("Amigos", self._on_friends, secondary_style),
            ("Configurações", self._on_settings, secondary_style),
            ("Sair", self._on_quit, danger_style),
        ]
        
        for i, (text, callback, style) in enumerate(menu_items):
            button = Button(
                (self.screen_width - button_width) // 2,
                start_y + i * (button_height + button_spacing),
                button_width,
                button_height,
                text=text,
                font=self.font_body,
                on_click=callback,
                style=style
            )
            self.buttons.append(button)
    
    def on_enter(self, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Chamado ao entrar na tela.
        
        Args:
            data: Dados opcionais
        """
        self.app.audio.play_music("menu")
    
    def _on_play_online(self) -> None:
        """Handler do botão Jogar Online."""
        self.play_sound("click")
        self.goto("lobby")
    
    def _on_play_ai(self) -> None:
        """Handler do botão Jogar vs IA."""
        self.play_sound("click")
        self.goto("ai_game")
    
    def _on_tournaments(self) -> None:
        """Handler do botão Torneios."""
        self.play_sound("click")
        self.goto("tournaments")
    
    def _on_ranking(self) -> None:
        """Handler do botão Ranking."""
        self.play_sound("click")
        self.goto("ranking")
    
    def _on_friends(self) -> None:
        """Handler do botão Amigos."""
        self.play_sound("click")
        self.goto("friends")
    
    def _on_settings(self) -> None:
        """Handler do botão Configurações."""
        self.play_sound("click")
        self.goto("settings")
    
    def _on_quit(self) -> None:
        """Handler do botão Sair."""
        self.play_sound("click")
        self.app.quit()
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se consumido
        """
        for button in self.buttons:
            if button.handle_event(event):
                return True
        
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza a lógica da tela.
        
        Args:
            dt: Delta time em segundos
        """
        self.animation_time += dt
        self.update_transition(dt)
        
        # Atualiza partículas
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            
            # Wrap around
            if p["x"] < 0:
                p["x"] = self.screen_width
            elif p["x"] > self.screen_width:
                p["x"] = 0
            
            if p["y"] < 0:
                p["y"] = self.screen_height
            elif p["y"] > self.screen_height:
                p["y"] = 0
        
        # Atualiza botões
        for button in self.buttons:
            button.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha a tela.
        
        Args:
            screen: Surface de destino
        """
        # Fundo
        self.draw_background(screen)
        
        # Partículas
        for p in self.particles:
            color = (100, 150, 200, int(p["alpha"]))
            pygame.draw.circle(
                screen,
                color[:3],
                (int(p["x"]), int(p["y"])),
                int(p["size"])
            )
        
        # Título com animação
        title_y = 80 + math.sin(self.animation_time * 2) * 5
        
        # Sombra do título
        title_shadow = self.font_title.render("PONG MULTIPLAYER", True, (0, 0, 0))
        shadow_rect = title_shadow.get_rect(
            centerx=self.screen_width // 2 + 3,
            top=title_y + 3
        )
        screen.blit(title_shadow, shadow_rect)
        
        # Título
        title_surface = self.font_title.render("PONG MULTIPLAYER", True, (255, 255, 255))
        title_rect = title_surface.get_rect(
            centerx=self.screen_width // 2,
            top=title_y
        )
        screen.blit(title_surface, title_rect)
        
        # Subtítulo
        if self.app.network.is_authenticated():
            welcome_text = f"Bem-vindo, {self.app.network.nickname}!"
        else:
            welcome_text = "Conecte-se para jogar online"
        
        subtitle_surface = self.font_subtitle.render(welcome_text, True, (150, 200, 255))
        subtitle_rect = subtitle_surface.get_rect(
            centerx=self.screen_width // 2,
            top=title_rect.bottom + 15
        )
        screen.blit(subtitle_surface, subtitle_rect)
        
        # Botões
        for button in self.buttons:
            button.draw(screen)
        
        # Versão
        version_text = "v1.0.0"
        version_surface = self.font_small.render(version_text, True, (100, 100, 120))
        screen.blit(version_surface, (10, self.screen_height - 25))
        
        # Status de conexão
        if self.app.network.is_connected():
            status_color = (100, 200, 100)
            status_text = "Conectado"
        else:
            status_color = (200, 100, 100)
            status_text = "Desconectado"
        
        status_surface = self.font_small.render(status_text, True, status_color)
        status_rect = status_surface.get_rect(
            right=self.screen_width - 10,
            bottom=self.screen_height - 10
        )
        screen.blit(status_surface, status_rect)
        
        # Transição
        self.draw_transition_overlay(screen)
