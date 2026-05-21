#!/usr/bin/env python3
"""
Ponto de entrada do servidor Pong Multiplayer.

Este módulo inicializa e executa o servidor WebSocket com todos os
componentes necessários: banco de dados, autenticação, conexões, etc.
"""

import asyncio
import signal
import sys
from pathlib import Path

# Adiciona o diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

import websockets

from server.config import get_config
from server.utils.logger import init_logging, get_main_logger
from server.database import init_db, close_db
from server.connection import get_connection_manager
from server.handlers import register_auth_handlers

# Logger global
logger = None


async def main() -> None:
    """
    Função principal do servidor.
    
    Inicializa todos os componentes e inicia o loop principal.
    """
    global logger
    
    # Carrega configurações
    config = get_config()
    
    # Inicializa logging
    init_logging(
        level=config.logging.level,
        log_file=config.logging.file,
        log_format=config.logging.format,
    )
    logger = get_main_logger()
    
    # Exibe avisos de configuração
    warnings = config.validate()
    for warning in warnings:
        logger.warning(warning)
    
    logger.info("=" * 60)
    logger.info("PONG MULTIPLAYER SERVER")
    logger.info("=" * 60)
    logger.info(f"Host: {config.server.host}")
    logger.info(f"Porta: {config.server.port}")
    logger.info("=" * 60)
    
    # Inicializa banco de dados
    logger.info("Inicializando banco de dados...")
    await init_db()
    
    # Inicializa connection manager
    logger.info("Inicializando connection manager...")
    conn_manager = await get_connection_manager()
    await conn_manager.start()
    
    # Registra handlers
    logger.info("Registrando handlers...")
    register_auth_handlers(conn_manager)
    # Outros handlers serão registrados aqui conforme implementados
    # register_room_handlers(conn_manager)
    # register_game_handlers(conn_manager)
    # register_chat_handlers(conn_manager)
    # register_social_handlers(conn_manager)
    # register_tournament_handlers(conn_manager)
    
    # Configura handlers de sinal para shutdown graceful
    loop = asyncio.get_running_loop()
    shutdown_event = asyncio.Event()
    
    def handle_shutdown():
        logger.info("Sinal de shutdown recebido...")
        shutdown_event.set()
    
    # Registra handlers de sinal (apenas em sistemas Unix-like)
    try:
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, handle_shutdown)
    except NotImplementedError:
        # Windows não suporta add_signal_handler
        pass
    
    # Inicia servidor WebSocket
    logger.info("Iniciando servidor WebSocket...")
    
    async with websockets.serve(
        conn_manager.handle_connection,
        config.server.host,
        config.server.port,
        ping_interval=None,  # Usamos nosso próprio heartbeat
        ping_timeout=None,
        max_size=1024 * 1024,  # 1MB máximo por mensagem
        max_queue=32,
    ) as server:
        logger.info(f"Servidor rodando em ws://{config.server.host}:{config.server.port}")
        logger.info("Pressione Ctrl+C para parar")
        
        # Aguarda sinal de shutdown
        try:
            await shutdown_event.wait()
        except asyncio.CancelledError:
            pass
    
    # Shutdown
    logger.info("Desligando servidor...")
    await conn_manager.stop()
    await close_db()
    logger.info("Servidor desligado com sucesso!")


def run() -> None:
    """
    Wrapper para executar o servidor.
    
    Lida com exceções e reinicialização se necessário.
    """
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServidor interrompido pelo usuário")
    except Exception as e:
        print(f"Erro fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    run()
