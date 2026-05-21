"""
Tela de lobby.

Exibe lista de salas disponíveis e permite criar novas salas.
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import pygame

from client.screens.base_screen import BaseScreen
from client.ui.button import Button, ButtonStyle
from client.ui.text_input import TextInput
from client.ui.panel import Panel, ScrollablePanel, PanelStyle
from client.ui.modal import Modal, ModalType, ModalResult
from client.ui.chat_box import TabChatBox, ChatMessage


@dataclass
class RoomInfo:
    """Informações de uma sala."""
    room_id: str
    name: str
    player_count: int
    spectator_count: int
    max_spectators: int
    is_private: bool
    is_playing: bool
    host_name: str


class LobbyScreen(BaseScreen):
    """
    Tela de lobby com lista de salas e chat global.
    """
    
    def __init__(self, app):
        """
        Inicializa a tela de lobby.
        
        Args:
            app: Referência à aplicação principal
        """
        super().__init__(app)
        
        self.rooms: List[RoomInfo] = []
        self.selected_room: Optional[RoomInfo] = None
        self.loading = False
        
        # UI elements
        self.rooms_panel: Optional[ScrollablePanel] = None
        self.chat_box: Optional[TabChatBox] = None
        self.create_room_button: Optional[Button] = None
        self.join_button: Optional[Button] = None
        self.spectate_button: Optional[Button] = None
        self.refresh_button: Optional[Button] = None
        self.back_button: Optional[Button] = None
        
        # Modal de criação de sala
        self.create_modal: Optional[Modal] = None
        self.room_name_input: Optional[TextInput] = None
        self.room_password_input: Optional[TextInput] = None
        self.private_checkbox = False
    
    def initialize(self) -> None:
        """Inicializa os elementos da tela."""
        super().initialize()
        
        # Layout
        sidebar_width = 350
        chat_height = 200
        
        # Painel de salas (área principal)
        panel_style = PanelStyle(
            background_color=(25, 25, 35, 230),
            border_color=(50, 50, 70, 255),
            border_width=1,
            border_radius=8
        )
        
        self.rooms_panel = ScrollablePanel(
            20, 80,
            self.screen_width - sidebar_width - 40,
            self.screen_height - 100 - chat_height,
            content_height=500,
            style=panel_style,
            title="Salas Disponíveis",
            title_font=self.font_subtitle
        )
        
        # Chat no canto inferior esquerdo
        self.chat_box = TabChatBox(
            20,
            self.screen_height - chat_height - 10,
            self.screen_width - sidebar_width - 40,
            chat_height,
            tabs=["Global", "Sistema"],
            on_send=self._on_chat_send,
            my_nickname=self.app.network.nickname or ""
        )
        
        # Sidebar direita
        sidebar_x = self.screen_width - sidebar_width - 10
        
        # Estilo dos botões
        primary_style = ButtonStyle(
            background_color=(60, 130, 200, 255),
            hover_color=(80, 150, 220, 255),
            text_color=(255, 255, 255),
            border_radius=6
        )
        
        secondary_style = ButtonStyle(
            background_color=(50, 50, 70, 255),
            hover_color=(70, 70, 90, 255),
            text_color=(200, 200, 220),
            border_radius=6
        )
        
        # Botões da sidebar
        self.create_room_button = Button(
            sidebar_x, 100,
            sidebar_width - 20, 45,
            text="Criar Sala",
            font=self.font_body,
            on_click=self._on_create_room,
            style=primary_style
        )
        
        self.join_button = Button(
            sidebar_x, 160,
            (sidebar_width - 30) // 2, 40,
            text="Entrar",
            font=self.font_body,
            on_click=self._on_join_room,
            style=secondary_style
        )
        
        self.spectate_button = Button(
            sidebar_x + (sidebar_width - 30) // 2 + 10, 160,
            (sidebar_width - 30) // 2, 40,
            text="Assistir",
            font=self.font_body,
            on_click=self._on_spectate,
            style=secondary_style
        )
        
        self.refresh_button = Button(
            sidebar_x, 220,
            sidebar_width - 20, 35,
            text="Atualizar Lista",
            font=self.font_small,
            on_click=self._on_refresh,
            style=secondary_style
        )
        
        self.back_button = Button(
            sidebar_x, self.screen_height - 60,
            sidebar_width - 20, 40,
            text="Voltar ao Menu",
            font=self.font_body,
            on_click=self._on_back,
            style=secondary_style
        )
        
        # Registra handlers
        self.app.network.register_handler("room_list", self._on_room_list)
        self.app.network.register_handler("room_created", self._on_room_created)
        self.app.network.register_handler("room_joined", self._on_room_joined)
        self.app.network.register_handler("chat_global", self._on_chat_global)
        self.app.network.register_handler("error", self._on_error)
    
    def on_enter(self, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Chamado ao entrar na tela.
        
        Args:
            data: Dados opcionais
        """
        self.selected_room = None
        self._request_room_list()
        
        if self.chat_box:
            self.chat_box.set_my_nickname(self.app.network.nickname or "")
    
    def _request_room_list(self) -> None:
        """Solicita lista de salas ao servidor."""
        self.app.network.send({"type": "room_list_request"})
        self.loading = True
    
    def _on_room_list(self, data: Dict[str, Any]) -> None:
        """
        Handler da lista de salas.
        
        Args:
            data: Dados da resposta
        """
        self.loading = False
        self.rooms = []
        
        for room_data in data.get("rooms", []):
            self.rooms.append(RoomInfo(
                room_id=room_data["id"],
                name=room_data["name"],
                player_count=room_data["player_count"],
                spectator_count=room_data["spectator_count"],
                max_spectators=room_data["max_spectators"],
                is_private=room_data["is_private"],
                is_playing=room_data["is_playing"],
                host_name=room_data["host_name"]
            ))
        
        self._update_rooms_panel()
    
    def _update_rooms_panel(self) -> None:
        """Atualiza o conteúdo do painel de salas."""
        # Calcula altura do conteúdo
        room_height = 60
        total_height = max(len(self.rooms) * room_height, 200)
        self.rooms_panel.set_content_height(total_height)
    
    def _on_create_room(self) -> None:
        """Handler do botão criar sala."""
        self.play_sound("click")
        
        # Mostra modal de criação
        self.create_modal = Modal(
            self.screen_width,
            self.screen_height,
            title="Criar Sala",
            message="",
            modal_type=ModalType.CUSTOM,
            width=400,
            height=280,
            on_close=self._on_create_modal_close
        )
        
        # Adiciona inputs ao modal
        self.room_name_input = TextInput(
            self.create_modal.x + 30,
            self.create_modal.y + 70,
            340, 40,
            font=self.font_body,
            placeholder="Nome da sala",
            max_length=30
        )
        
        self.room_password_input = TextInput(
            self.create_modal.x + 30,
            self.create_modal.y + 130,
            340, 40,
            font=self.font_body,
            placeholder="Senha (opcional)",
            is_password=True,
            max_length=20
        )
        
        self.create_modal.show()
    
    def _on_create_modal_close(self, result: ModalResult) -> None:
        """
        Handler do fechamento do modal de criação.
        
        Args:
            result: Resultado do modal
        """
        if result == ModalResult.OK:
            name = self.room_name_input.text.strip()
            password = self.room_password_input.text
            
            if name:
                self.app.network.send({
                    "type": "room_create",
                    "name": name,
                    "password": password if password else None,
                    "is_private": bool(password)
                })
        
        self.create_modal = None
    
    def _on_join_room(self) -> None:
        """Handler do botão entrar na sala."""
        if not self.selected_room:
            self.show_notification("Selecione uma sala primeiro", "warning")
            return
        
        self.play_sound("click")
        
        if self.selected_room.is_private:
            # Mostra modal de senha
            # TODO: Implementar modal de senha
            pass
        else:
            self.app.network.send({
                "type": "room_join",
                "room_id": self.selected_room.room_id
            })
    
    def _on_spectate(self) -> None:
        """Handler do botão assistir."""
        if not self.selected_room:
            self.show_notification("Selecione uma sala primeiro", "warning")
            return
        
        self.play_sound("click")
        
        self.app.network.send({
            "type": "room_spectate",
            "room_id": self.selected_room.room_id
        })
    
    def _on_refresh(self) -> None:
        """Handler do botão atualizar."""
        self.play_sound("click")
        self._request_room_list()
    
    def _on_back(self) -> None:
        """Handler do botão voltar."""
        self.play_sound("click")
        self.goto("menu")
    
    def _on_room_created(self, data: Dict[str, Any]) -> None:
        """
        Handler de sala criada.
        
        Args:
            data: Dados da resposta
        """
        self.show_notification("Sala criada com sucesso!", "success")
        self.goto("room", {"room_id": data["room_id"]})
    
    def _on_room_joined(self, data: Dict[str, Any]) -> None:
        """
        Handler de entrada na sala.
        
        Args:
            data: Dados da resposta
        """
        self.goto("room", {"room_id": data["room_id"], "is_spectator": data.get("is_spectator", False)})
    
    def _on_chat_global(self, data: Dict[str, Any]) -> None:
        """
        Handler de mensagem de chat global.
        
        Args:
            data: Dados da mensagem
        """
        from client.ui.chat_box import ChatMessage
        
        self.chat_box.add_message_to_tab("Global", ChatMessage(
            author=data["author"],
            content=data["content"]
        ))
    
    def _on_chat_send(self, message: str, tab: str) -> None:
        """
        Handler de envio de mensagem.
        
        Args:
            message: Mensagem a enviar
            tab: Aba atual
        """
        if tab == "Global":
            self.app.network.send({
                "type": "chat_message",
                "content": message,
                "channel": "global"
            })
    
    def _on_error(self, data: Dict[str, Any]) -> None:
        """
        Handler de erro.
        
        Args:
            data: Dados do erro
        """
        self.loading = False
        self.show_notification(data.get("message", "Erro desconhecido"), "error")
        self.play_sound("error")
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se consumido
        """
        # Modal tem prioridade
        if self.create_modal and self.create_modal.visible:
            if self.room_name_input.handle_event(event):
                return True
            if self.room_password_input.handle_event(event):
                return True
            
            # Enter confirma criação
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self._on_create_modal_close(ModalResult.OK)
                return True
            
            if self.create_modal.handle_event(event):
                return True
            return True
        
        # Clique para selecionar sala
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_x, mouse_y = event.pos
            
            content_rect = self.rooms_panel.get_content_rect()
            if content_rect.collidepoint(mouse_x, mouse_y):
                # Calcula qual sala foi clicada
                relative_y = mouse_y - content_rect.y + self.rooms_panel.scroll_y
                room_index = int(relative_y // 60)
                
                if 0 <= room_index < len(self.rooms):
                    self.selected_room = self.rooms[room_index]
                    self.play_sound("click")
                    return True
        
        # Double-click para entrar
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # TODO: Implementar double-click
            pass
        
        # Scroll no painel de salas
        if self.rooms_panel.handle_event(event):
            return True
        
        # Chat
        if self.chat_box.handle_event(event):
            return True
        
        # Botões
        if self.create_room_button.handle_event(event):
            return True
        if self.join_button.handle_event(event):
            return True
        if self.spectate_button.handle_event(event):
            return True
        if self.refresh_button.handle_event(event):
            return True
        if self.back_button.handle_event(event):
            return True
        
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza a lógica da tela.
        
        Args:
            dt: Delta time em segundos
        """
        self.update_transition(dt)
        
        # Atualiza UI
        self.create_room_button.update(dt)
        self.join_button.update(dt)
        self.spectate_button.update(dt)
        self.refresh_button.update(dt)
        self.back_button.update(dt)
        self.chat_box.update(dt)
        
        if self.create_modal:
            self.create_modal.update(dt)
            if self.room_name_input:
                self.room_name_input.update(dt)
            if self.room_password_input:
                self.room_password_input.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha a tela.
        
        Args:
            screen: Surface de destino
        """
        # Fundo
        self.draw_background(screen)
        
        # Título
        self.draw_title(screen, "Lobby", f"{len(self.rooms)} salas disponíveis")
        
        # Painel de salas
        self.rooms_panel.draw(screen)
        
        # Desenha lista de salas no painel
        self._draw_room_list(screen)
        
        # Chat
        self.chat_box.draw(screen)
        
        # Sidebar
        sidebar_x = self.screen_width - 360
        
        # Info da sala selecionada
        if self.selected_room:
            self._draw_selected_room_info(screen, sidebar_x)
        
        # Botões
        self.create_room_button.draw(screen)
        self.join_button.draw(screen)
        self.spectate_button.draw(screen)
        self.refresh_button.draw(screen)
        self.back_button.draw(screen)
        
        # Modal
        if self.create_modal and self.create_modal.visible:
            self.create_modal.draw(screen)
            if self.room_name_input:
                self.room_name_input.draw(screen)
            if self.room_password_input:
                self.room_password_input.draw(screen)
            
            # Botões do modal
            confirm_btn = Button(
                self.create_modal.x + 30,
                self.create_modal.y + 200,
                160, 40,
                text="Criar",
                font=self.font_body,
                on_click=lambda: self._on_create_modal_close(ModalResult.OK)
            )
            cancel_btn = Button(
                self.create_modal.x + 210,
                self.create_modal.y + 200,
                160, 40,
                text="Cancelar",
                font=self.font_body,
                on_click=lambda: self._on_create_modal_close(ModalResult.CANCEL)
            )
            confirm_btn.draw(screen)
            cancel_btn.draw(screen)
        
        # Loading
        if self.loading:
            self.show_loading(screen, "Carregando salas...")
        
        # Transição
        self.draw_transition_overlay(screen)
    
    def _draw_room_list(self, screen: pygame.Surface) -> None:
        """
        Desenha a lista de salas.
        
        Args:
            screen: Surface de destino
        """
        if not self.rooms:
            # Mensagem de nenhuma sala
            no_rooms_text = "Nenhuma sala disponível. Crie uma!"
            text_surface = self.font_body.render(no_rooms_text, True, (150, 150, 170))
            content_rect = self.rooms_panel.get_content_rect()
            text_rect = text_surface.get_rect(center=content_rect.center)
            screen.blit(text_surface, text_rect)
            return
        
        content_rect = self.rooms_panel.get_content_rect()
        room_height = 60
        
        for i, room in enumerate(self.rooms):
            room_y = content_rect.y + i * room_height - self.rooms_panel.scroll_y
            
            # Skip se fora da área visível
            if room_y + room_height < content_rect.y or room_y > content_rect.bottom:
                continue
            
            # Background
            is_selected = self.selected_room and self.selected_room.room_id == room.room_id
            bg_color = (60, 80, 100) if is_selected else (35, 35, 50)
            
            room_rect = pygame.Rect(content_rect.x, room_y, content_rect.width - 10, room_height - 5)
            
            # Clip ao content rect
            room_rect = room_rect.clip(content_rect)
            if room_rect.height <= 0:
                continue
            
            pygame.draw.rect(screen, bg_color, room_rect, border_radius=6)
            
            if is_selected:
                pygame.draw.rect(screen, (80, 130, 180), room_rect, 2, border_radius=6)
            
            # Nome da sala
            name_text = room.name
            if room.is_private:
                name_text = "🔒 " + name_text
            
            name_surface = self.font_body.render(name_text, True, (255, 255, 255))
            screen.blit(name_surface, (room_rect.x + 15, room_rect.y + 8))
            
            # Info
            status = "Em jogo" if room.is_playing else "Aguardando"
            status_color = (255, 150, 100) if room.is_playing else (100, 200, 100)
            
            info_text = f"{room.player_count}/2 jogadores | {room.spectator_count}/{room.max_spectators} espectadores | {status}"
            info_surface = self.font_small.render(info_text, True, (150, 150, 170))
            screen.blit(info_surface, (room_rect.x + 15, room_rect.y + 32))
            
            # Host
            host_text = f"Host: {room.host_name}"
            host_surface = self.font_small.render(host_text, True, (100, 150, 200))
            host_rect = host_surface.get_rect(right=room_rect.right - 15, top=room_rect.y + 8)
            screen.blit(host_surface, host_rect)
    
    def _draw_selected_room_info(self, screen: pygame.Surface, x: int) -> None:
        """
        Desenha informações da sala selecionada.
        
        Args:
            screen: Surface de destino
            x: Posição X
        """
        room = self.selected_room
        y = 280
        
        # Título
        title_surface = self.font_body.render("Sala Selecionada", True, (200, 200, 220))
        screen.blit(title_surface, (x, y))
        y += 30
        
        # Nome
        name_surface = self.font_subtitle.render(room.name, True, (255, 255, 255))
        screen.blit(name_surface, (x, y))
        y += 35
        
        # Detalhes
        details = [
            f"Host: {room.host_name}",
            f"Jogadores: {room.player_count}/2",
            f"Espectadores: {room.spectator_count}/{room.max_spectators}",
            f"Status: {'Em jogo' if room.is_playing else 'Aguardando'}",
            f"Privada: {'Sim' if room.is_private else 'Não'}"
        ]
        
        for detail in details:
            detail_surface = self.font_small.render(detail, True, (170, 170, 190))
            screen.blit(detail_surface, (x, y))
            y += 22
