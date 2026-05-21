"""
Módulo de componentes de interface do usuário.

Este módulo contém todos os componentes visuais reutilizáveis
para a interface do cliente do jogo Pong Multiplayer.
"""

from client.ui.button import Button, ButtonStyle, IconButton
from client.ui.text_input import TextInput, TextInputStyle
from client.ui.panel import Panel, PanelStyle, ScrollablePanel
from client.ui.notification import (
    Notification,
    NotificationStyle,
    NotificationType,
    NotificationManager,
    show_notification
)
from client.ui.modal import (
    Modal,
    ModalStyle,
    ModalType,
    ModalResult,
    ModalManager,
    show_info,
    show_error,
    show_confirm
)
from client.ui.chat_box import (
    ChatBox,
    ChatBoxStyle,
    ChatMessage,
    ChatMessageType,
    TabChatBox
)

__all__ = [
    # Button
    "Button",
    "ButtonStyle",
    "IconButton",
    
    # TextInput
    "TextInput",
    "TextInputStyle",
    
    # Panel
    "Panel",
    "PanelStyle",
    "ScrollablePanel",
    
    # Notification
    "Notification",
    "NotificationStyle",
    "NotificationType",
    "NotificationManager",
    "show_notification",
    
    # Modal
    "Modal",
    "ModalStyle",
    "ModalType",
    "ModalResult",
    "ModalManager",
    "show_info",
    "show_error",
    "show_confirm",
    
    # ChatBox
    "ChatBox",
    "ChatBoxStyle",
    "ChatMessage",
    "ChatMessageType",
    "TabChatBox",
]
