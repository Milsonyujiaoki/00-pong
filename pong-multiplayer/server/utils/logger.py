"""
Sistema de logging estruturado para o servidor.

Este módulo configura o logging para escrever tanto em arquivo
quanto no console, com formatação consistente.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

# Níveis de log customizados
TRACE = 5
logging.addLevelName(TRACE, "TRACE")


class ColoredFormatter(logging.Formatter):
    """
    Formatter que adiciona cores ao output do console.
    
    Cores são aplicadas apenas se o output for um terminal.
    """
    
    # Códigos ANSI para cores
    COLORS = {
        "TRACE": "\033[37m",      # Cinza
        "DEBUG": "\033[36m",      # Ciano
        "INFO": "\033[32m",       # Verde
        "WARNING": "\033[33m",    # Amarelo
        "ERROR": "\033[31m",      # Vermelho
        "CRITICAL": "\033[35m",   # Magenta
    }
    RESET = "\033[0m"
    
    def __init__(self, fmt: str, use_colors: bool = True):
        """
        Inicializa o formatter.
        
        Args:
            fmt: Formato da mensagem de log
            use_colors: Se deve usar cores (desabilitado para arquivos)
        """
        super().__init__(fmt)
        self.use_colors = use_colors
    
    def format(self, record: logging.LogRecord) -> str:
        """Formata o registro de log, opcionalmente com cores."""
        if self.use_colors and record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"
            )
        return super().format(record)


def setup_logger(
    name: str = "pong_server",
    level: str = "INFO",
    log_file: Optional[str] = "server.log",
    log_format: str = "%(asctime)s - %(levelname)s - %(name)s - %(message)s",
) -> logging.Logger:
    """
    Configura e retorna um logger.
    
    Args:
        name: Nome do logger
        level: Nível mínimo de log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Caminho do arquivo de log (None para desabilitar)
        log_format: Formato das mensagens de log
        
    Retorna:
        Logger configurado
    """
    logger = logging.getLogger(name)
    
    # Evita configurar múltiplas vezes
    if logger.handlers:
        return logger
    
    # Define o nível
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # Handler para console (com cores)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_formatter = ColoredFormatter(log_format, use_colors=sys.stdout.isatty())
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # Handler para arquivo (sem cores)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Obtém um logger filho do logger principal.
    
    Args:
        name: Nome do módulo (será prefixado com "pong_server.")
        
    Retorna:
        Logger para o módulo
    """
    return logging.getLogger(f"pong_server.{name}")


# =============================================================================
# DECORADORES ÚTEIS
# =============================================================================

def log_call(logger: logging.Logger):
    """
    Decorador que loga chamadas de função.
    
    Uso:
        @log_call(logger)
        async def minha_funcao(arg1, arg2):
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            logger.debug(f"Chamando {func.__name__} com args={args}, kwargs={kwargs}")
            try:
                result = await func(*args, **kwargs)
                logger.debug(f"{func.__name__} retornou: {result}")
                return result
            except Exception as e:
                logger.error(f"Erro em {func.__name__}: {e}")
                raise
        return wrapper
    return decorator


def log_exception(logger: logging.Logger):
    """
    Decorador que loga exceções não tratadas.
    
    Uso:
        @log_exception(logger)
        async def minha_funcao():
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.exception(f"Exceção não tratada em {func.__name__}: {e}")
                raise
        return wrapper
    return decorator


# =============================================================================
# LOGGER GLOBAL
# =============================================================================

# Logger principal do servidor (configurado depois com config)
_main_logger: Optional[logging.Logger] = None


def init_logging(
    level: str = "INFO",
    log_file: Optional[str] = "server.log",
    log_format: str = "%(asctime)s - %(levelname)s - %(name)s - %(message)s",
) -> logging.Logger:
    """
    Inicializa o sistema de logging.
    
    Deve ser chamado uma vez na inicialização do servidor.
    
    Args:
        level: Nível de log
        log_file: Arquivo de log
        log_format: Formato das mensagens
        
    Retorna:
        Logger principal configurado
    """
    global _main_logger
    _main_logger = setup_logger(
        name="pong_server",
        level=level,
        log_file=log_file,
        log_format=log_format,
    )
    return _main_logger


def get_main_logger() -> logging.Logger:
    """
    Retorna o logger principal.
    
    Se não foi inicializado, cria um com configurações padrão.
    
    Retorna:
        Logger principal
    """
    global _main_logger
    if _main_logger is None:
        _main_logger = init_logging()
    return _main_logger
