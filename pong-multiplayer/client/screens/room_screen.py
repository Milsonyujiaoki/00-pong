"""
Tela de sala de jogo.

Exibe a sala com jogadores, chat, e controles de ready.
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import pygame

from client.screens.base_screen import BaseScreen
from client.ui.button import Button, ButtonStyle
from client.ui.panel import Panel, PanelStyle
from client.ui.chat_box import ChatBox, ChatMessage, ChatMessageType


@dataclass
class PlayerInfo:
    """Informações de um jogador na sala."""
    user_id: int
    nickname: str
    elo: int
    is_ready: bool
    is_host: bool
    paddle_skin: str
    ball_skin: str


class RoomScreen(BaseScreen):
    """
    Tela da sala de jogo.
    
    Mostra jogadores, status de ready, chat e controles.
    """
    
    def __init__(self, app):
        """
        Inicializa a tela da sala.
        
        Args:
            app: Referência à aplicação principal
        """
        super().__init__(app)
        
        self.room_id: Optional[str] = None
        self.room_name: str = ""
        self.is_spectator: bool = False
        self.is_host: bool = False
        self.is_ready: bool = False
        
        self.players: List[PlayerInfo] = []
        self.spectators: List[str] = []
        
        # UI
        self.chat_box: Optional[ChatBox] = None
        self.ready_button: Optional[Button] = None
        self.leave_button: Optional[Button] = None
        self.start_button: Optional[Button] = None
        self.skin_button: Optional[Button] = None
        
        self.player_panels: List[Panel] = []
    
    def initialize(self) -> None:
        """Inicializa os elementos da tela."""
        super().initialize()
        
        # Chat
        self.chat_box = ChatBox(
            20, self.screen_height - 220,
            350, 200,
            title="Chat da Sala",
            on_send=self._on_chat_send,
            my_nickname=self.app.network.nickname or ""
        )
        
        # Estilos
        primary_style = ButtonStyle(
            background_color=(60, 180, 100, 255),
            hover_color=(80, 200, 120, 255),
            text_color=(255, 255, 255),
            border_radius=8
        )
        
        secondary_style = ButtonStyle(
            background_color=(50, 50, 70, 255),
            hover_color=(70, 70, 90, 255),
            text_color=(200, 200, 220),
            border_radius=8
        )
        
        danger_style = ButtonStyle(
            background_color=(180, 60, 60, 255),
            hover_color=(200, 80, 80, 255),
            text_color=(255, 255, 255),
            border_radius=8
        )
        
        # Botões
        button_x = self.screen_width - 200
        
        self.ready_button = Button(
            button_x, self.screen_height - 180,
            170, 45,
            text="Pronto!",
            font=self.font_body,
            on_click=self._on_ready_toggle,
            style=primary_style
        )
        
        self.start_button = Button(
            button_x, self.screen_height - 120,
            170, 45,
            text="Iniciar Partida",
            font=self.font_body,
            on_click=self._on_start_game,
            style=primary_style
        )
        self.start_button.visible = False
        
        self.skin_button = Button(
            button_x, self.screen_height - 240,
            170, 40,
            text="Mudar Skin",
            font=self.font_small,
            on_click=self._on_change_skin,
            style=secondary_style
        )
        
        self.leave_button = Button(
            button_x, self.screen_height - 55,
            170, 40,
            text="Sair da Sala",
            font=self.font_body,
            on_click=self._on_leave,
            style=danger_style
        )
        
        # Painéis dos jogadores
        panel_style = PanelStyle(
            background_color=(30, 30, 45, 230),
            border_color=(60, 60, 80, 255),
            border_width=2,
            border_radius=12
        )
        
        panel_width = 300
        panel_height = 200
        center_x = self.screen_width // 2
        
        # Jogador 1 (esquerda)
        self.player_panels.append(Panel(
            center_x - panel_width - 50,
            150,
            panel_width,
            panel_height,
            style=panel_style
        ))
        
        # Jogador 2 (direita)
        self.player_panels.append(Panel(
            center_x + 50,
            150,
            panel_width,
            panel_height,
            style=panel_style
        ))
        
        # Registra handlers
        self.app.network.register_handler("room_state", self._on_room_state)
        self.app.network.register_handler("player_joined", self._on_player_joined)
        self.app.network.register_handler("player_left", self._on_player_left)
        self.app.network.register_handler("player_ready", self._on_player_ready)
        self.app.network.register_handler("game_starting", self._on_game_starting)
        self.app.network.register_handler("chat_room", self._on_chat_room)
    
    def on_enter(self, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Chamado ao entrar na tela.
        
        Args:
            data: Dados opcionais (room_id, is_spectator)
        """
        if data:
            self.room_id = data.get("room_id")
            self.is_spectator = data.get("is_spectator", False)
        
        self.is_ready = False
        self.players = []
        self.spectators = []
        
        if self.chat_box:
            self.chat_box.clear()
            self.chat_box.set_my_nickname(self.app.network.nickname or "")
        
        # Solicita estado da sala
        if self.room_id:
            self.app.network.send({
                "type": "room_state_request",
                "room_id": self.room_id
            })
    
    def _on_room_state(self, data: Dict[str, Any]) -> None:
        """
        Handler do estado da sala.
        
        Args:
            data: Dados do estado
        """
        self.room_name = data.get("name", "")
        self.players = []
        
        for player_data in data.get("players", []):
            self.players.append(PlayerInfo(
                user_id=player_data["user_id"],
                nickname=player_data["nickname"],
                elo=player_data["elo"],
                is_ready=player_data["is_ready"],
                is_host=player_data["is_host"],
                paddle_skin=player_data.get("paddle_skin", "default"),
                ball_skin=player_data.get("ball_skin", "default")
            ))
        
        self.spectators = data.get("spectators", [])
        
        # Verifica se somos host
        self.is_host = any(
            p.is_host and p.user_id == self.app.network.user_id
            for p in self.players
        )
        
        # Atualiza visibilidade do botão de iniciar
        self.start_button.visible = self.is_host
        
        # Se espectador, esconde botões de jogador
        if self.is_spectator:
            self.ready_button.visible = False
            self.start_button.visible = False
            self.skin_button.visible = False
    
    def _on_player_joined(self, data: Dict[str, Any]) -> None:
        """
        Handler de jogador entrando.
        
        Args:
            data: Dados do jogador
        """
        self.chat_box.add_system_message(f"{data['nickname']} entrou na sala")
        self.play_sound("player_join")
        
        # Atualiza estado da sala
        self.app.network.send({
            "type": "room_state_request",
            "room_id": self.room_id
        })
    
    def _on_player_left(self, data: Dict[str, Any]) -> None:
        """
        Handler de jogador saindo.
        
        Args:
            data: Dados do jogador
        """
        self.chat_box.add_system_message(f"{data['nickname']} saiu da sala")
        self.play_sound("player_leave")
        
        # Remove jogador da lista
        self.players = [p for p in self.players if p.user_id != data["user_id"]]
    
    def _on_player_ready(self, data: Dict[str, Any]) -> None:
        """
        Handler de mudança de ready.
        
        Args:
            data: Dados do jogador
        """
        user_id = data["user_id"]
        is_ready = data["is_ready"]
        
        for player in self.players:
            if player.user_id == user_id:
                player.is_ready = is_ready
                break
        
        if is_ready:
            self.play_sound("ready")
    
    def _on_game_starting(self, data: Dict[str, Any]) -> None:
        """
        Handler de início de jogo.
        
        Args:
            data: Dados do jogo
        """
        self.play_sound("game_start")
        self.goto("game", {
            "room_id": self.room_id,
            "is_spectator": self.is_spectator,
            "game_state": data.get("initial_state")
        })
    
    def _on_chat_room(self, data: Dict[str, Any]) -> None:
        """
        Handler de mensagem do chat.
        
        Args:
            data: Dados da mensagem
        """
        self.chat_box.add_message(ChatMessage(
            author=data["author"],
            content=data["content"]
        ))
    
    def _on_chat_send(self, message: str) -> None:
        """
        Handler de envio de mensagem.
        
        Args:
            message: Mensagem a enviar
        """
        self.app.network.send({
            "type": "chat_message",
            "content": message,
            "channel": "room"
        })
    
    def _on_ready_toggle(self) -> None:
        """Handler do botão de ready."""
        self.play_sound("click")
        self.is_ready = not self.is_ready
        
        self.app.network.send({"type": "player_ready_toggle"})
        
        # Atualiza visual do botão
        if self.is_ready:
            self.ready_button.text = "Cancelar"
            self.ready_button.style.background_color = (180, 100, 60, 255)
            self.ready_button.style.hover_color = (200, 120, 80, 255)
        else:
            self.ready_button.text = "Pronto!"
            self.ready_button.style.background_color = (60, 180, 100, 255)
            self.ready_button.style.hover_color = (80, 200, 120, 255)
    
    def _on_start_game(self) -> None:
        """Handler do botão de iniciar."""
        # Verifica se todos estão prontos
        all_ready = len(self.players) >= 2 and all(p.is_ready for p in self.players)
        
        if not all_ready:
            self.show_notification("Todos os jogadores devem estar prontos!", "warning")
            return
        
        self.play_sound("click")
        self.app.network.send({"type": "game_start"})
    
    def _on_change_skin(self) -> None:
        """Handler do botão de mudar skin."""
        self.play_sound("click")
        # TODO: Abrir modal de seleção de skin
        self.show_notification("Seleção de skins em breve!", "info")
    
    def _on_leave(self) -> None:
        """Handler do botão de sair."""
        self.play_sound("click")
        self.app.network.send({"type": "room_leave"})
        self.goto("lobby")
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se consumido
        """
        # Chat
        if self.chat_box.handle_event(event):
            return True
        
        # Botões
        if not self.is_spectator:
            if self.ready_button.handle_event(event):
                return True
            if self.is_host and self.start_button.handle_event(event):
                return True
            if self.skin_button.handle_event(event):
                return True
        
        if self.leave_button.handle_event(event):
            return True
        
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza a lógica da tela.
        
        Args:
            dt: Delta time em segundos
        """
        self.update_transition(dt)
        
        self.chat_box.update(dt)
        self.ready_button.update(dt)
        self.start_button.update(dt)
        self.skin_button.update(dt)
        self.leave_button.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha a tela.
        
        Args:
            screen: Surface de destino
        """
        # Fundo
        self.draw_background(screen)
        
        # Título
        title = self.room_name or "Sala"
        if self.is_spectator:
            title += " (Espectador)"
        self.draw_title(screen, title)
        
        # "VS" no centro
        vs_surface = self.font_title.render("VS", True, (100, 100, 120))
        vs_rect = vs_surface.get_rect(
            centerx=self.screen_width // 2,
            centery=250
        )
        screen.blit(vs_surface, vs_rect)
        
        # Painéis dos jogadores
        for i, panel in enumerate(self.player_panels):
            panel.draw(screen)
            
            if i < len(self.players):
                self._draw_player_info(screen, panel, self.players[i], i)
            else:
                self._draw_empty_slot(screen, panel)
        
        # Info de espectadores
        if self.spectators:
            spec_text = f"Espectadores: {', '.join(self.spectators[:5])}"
            if len(self.spectators) > 5:
                spec_text += f" +{len(self.spectators) - 5}"
            spec_surface = self.font_small.render(spec_text, True, (150, 150, 170))
            screen.blit(spec_surface, (20, 380))
        
        # Chat
        self.chat_box.draw(screen)
        
        # Botões
        if not self.is_spectator:
            self.ready_button.draw(screen)
            if self.is_host:
                self.start_button.draw(screen)
            self.skin_button.draw(screen)
        
        self.leave_button.draw(screen)
        
        # Status dos jogadores prontos
        ready_count = sum(1 for p in self.players if p.is_ready)
        status_text = f"{ready_count}/{len(self.players)} prontos"
        status_surface = self.font_body.render(status_text, True, (150, 200, 150))
        status_rect = status_surface.get_rect(
            centerx=self.screen_width // 2,
            top=370
        )
        screen.blit(status_surface, status_rect)
        
        # Transição
        self.draw_transition_overlay(screen)
    
    def _draw_player_info(
        self,
        screen: pygame.Surface,
        panel: Panel,
        player: PlayerInfo,
        index: int
    ) -> None:
        """
        Desenha informações de um jogador.
        
        Args:
            screen: Surface de destino
            panel: Painel do jogador
            player: Informações do jogador
            index: Índice do jogador (0 ou 1)
        """
        x = panel.x + 20
        y = panel.y + 20
        
        # Lado do jogador
        side = "Esquerda" if index == 0 else "Direita"
        side_surface = self.font_small.render(f"Jogador {index + 1} - {side}", True, (120, 120, 140))
        screen.blit(side_surface, (x, y))
        y += 25
        
        # Nickname
        name_color = (100, 200, 255) if player.is_host else (255, 255, 255)
        name_text = player.nickname
        if player.is_host:
            name_text += " (Host)"
        name_surface = self.font_subtitle.render(name_text, True, name_color)
        screen.blit(name_surface, (x, y))
        y += 40
        
        # Elo
        elo_surface = self.font_body.render(f"Elo: {player.elo}", True, (200, 180, 100))
        screen.blit(elo_surface, (x, y))
        y += 30
        
        # Status de ready
        if player.is_ready:
            ready_color = (100, 200, 100)
            ready_text = "PRONTO"
        else:
            ready_color = (200, 100, 100)
            ready_text = "AGUARDANDO"
        
        ready_surface = self.font_body.render(ready_text, True, ready_color)
        screen.blit(ready_surface, (x, y))
        
        # Indicador visual de ready
        indicator_x = panel.x + panel.width - 40
        indicator_y = panel.y + panel.height - 40
        indicator_color = (100, 200, 100) if player.is_ready else (80, 80, 80)
        pygame.draw.circle(screen, indicator_color, (indicator_x, indicator_y), 15)
    
    def _draw_empty_slot(self, screen: pygame.Surface, panel: Panel) -> None:
        """
        Desenha slot vazio.
        
        Args:
            screen: Surface de destino
            panel: Painel do slot
        """
        text = "Aguardando jogador..."
        text_surface = self.font_body.render(text, True, (100, 100, 120))
        text_rect = text_surface.get_rect(
            centerx=panel.x + panel.width // 2,
            centery=panel.y + panel.height // 2
        )
        screen.blit(text_surface, text_rect)
