"""
Conexão assíncrona com o banco de dados SQLite.

Este módulo gerencia a conexão com o banco de dados usando aiosqlite
para operações assíncronas.
"""

import asyncio
from pathlib import Path
from typing import Optional, Any, AsyncIterator
from contextlib import asynccontextmanager

import aiosqlite

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.config import get_config

logger = get_logger("database")


class DatabaseConnection:
    """
    Gerenciador de conexão com o banco de dados SQLite.
    
    Fornece pool de conexões e métodos utilitários para queries.
    """
    
    _instance: Optional["DatabaseConnection"] = None
    _lock: asyncio.Lock = asyncio.Lock()
    
    def __init__(self, db_path: str):
        """
        Inicializa o gerenciador de conexão.
        
        Args:
            db_path: Caminho para o arquivo do banco de dados
        """
        self.db_path = db_path
        self._connection: Optional[aiosqlite.Connection] = None
        self._initialized = False
    
    @classmethod
    async def get_instance(cls) -> "DatabaseConnection":
        """
        Retorna a instância singleton do gerenciador de conexão.
        
        Retorna:
            Instância do DatabaseConnection
        """
        async with cls._lock:
            if cls._instance is None:
                config = get_config()
                cls._instance = cls(config.database.path)
            return cls._instance
    
    async def connect(self) -> None:
        """Estabelece conexão com o banco de dados."""
        if self._connection is not None:
            return
        
        # Garante que o diretório existe
        db_path = Path(self.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Conectando ao banco de dados: {self.db_path}")
        
        self._connection = await aiosqlite.connect(
            self.db_path,
            isolation_level=None,  # Autocommit mode
        )
        
        # Configurações de performance
        await self._connection.execute("PRAGMA journal_mode=WAL")
        await self._connection.execute("PRAGMA synchronous=NORMAL")
        await self._connection.execute("PRAGMA cache_size=-64000")  # 64MB cache
        await self._connection.execute("PRAGMA foreign_keys=ON")
        
        # Retorna dicionários ao invés de tuplas
        self._connection.row_factory = aiosqlite.Row
        
        logger.info("Conexão com banco de dados estabelecida")
    
    async def disconnect(self) -> None:
        """Fecha a conexão com o banco de dados."""
        if self._connection is not None:
            await self._connection.close()
            self._connection = None
            logger.info("Conexão com banco de dados fechada")
    
    async def get_connection(self) -> aiosqlite.Connection:
        """
        Retorna a conexão ativa.
        
        Retorna:
            Conexão aiosqlite
            
        Levanta:
            RuntimeError: Se não estiver conectado
        """
        if self._connection is None:
            await self.connect()
        return self._connection
    
    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[aiosqlite.Connection]:
        """
        Context manager para transações.
        
        Uso:
            async with db.transaction() as conn:
                await conn.execute(...)
                await conn.execute(...)
            # Commit automático ao sair
        
        Yields:
            Conexão dentro de uma transação
        """
        conn = await self.get_connection()
        await conn.execute("BEGIN")
        try:
            yield conn
            await conn.execute("COMMIT")
        except Exception:
            await conn.execute("ROLLBACK")
            raise
    
    async def execute(
        self,
        query: str,
        params: tuple = (),
    ) -> aiosqlite.Cursor:
        """
        Executa uma query SQL.
        
        Args:
            query: Query SQL a executar
            params: Parâmetros da query
            
        Retorna:
            Cursor com resultados
        """
        conn = await self.get_connection()
        return await conn.execute(query, params)
    
    async def execute_many(
        self,
        query: str,
        params_list: list[tuple],
    ) -> None:
        """
        Executa uma query SQL múltiplas vezes.
        
        Args:
            query: Query SQL a executar
            params_list: Lista de parâmetros
        """
        conn = await self.get_connection()
        await conn.executemany(query, params_list)
    
    async def fetch_one(
        self,
        query: str,
        params: tuple = (),
    ) -> Optional[dict[str, Any]]:
        """
        Executa query e retorna uma linha.
        
        Args:
            query: Query SQL
            params: Parâmetros
            
        Retorna:
            Dicionário com a linha ou None
        """
        cursor = await self.execute(query, params)
        row = await cursor.fetchone()
        if row is None:
            return None
        return dict(row)
    
    async def fetch_all(
        self,
        query: str,
        params: tuple = (),
    ) -> list[dict[str, Any]]:
        """
        Executa query e retorna todas as linhas.
        
        Args:
            query: Query SQL
            params: Parâmetros
            
        Retorna:
            Lista de dicionários com as linhas
        """
        cursor = await self.execute(query, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    
    async def insert(
        self,
        table: str,
        data: dict[str, Any],
    ) -> int:
        """
        Insere uma linha em uma tabela.
        
        Args:
            table: Nome da tabela
            data: Dicionário com colunas e valores
            
        Retorna:
            ID da linha inserida
        """
        columns = ", ".join(data.keys())
        placeholders = ", ".join("?" * len(data))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        
        cursor = await self.execute(query, tuple(data.values()))
        return cursor.lastrowid
    
    async def update(
        self,
        table: str,
        data: dict[str, Any],
        where: str,
        where_params: tuple = (),
    ) -> int:
        """
        Atualiza linhas em uma tabela.
        
        Args:
            table: Nome da tabela
            data: Dicionário com colunas e valores a atualizar
            where: Cláusula WHERE
            where_params: Parâmetros do WHERE
            
        Retorna:
            Número de linhas afetadas
        """
        set_clause = ", ".join(f"{key} = ?" for key in data.keys())
        query = f"UPDATE {table} SET {set_clause} WHERE {where}"
        
        cursor = await self.execute(query, tuple(data.values()) + where_params)
        return cursor.rowcount
    
    async def delete(
        self,
        table: str,
        where: str,
        where_params: tuple = (),
    ) -> int:
        """
        Deleta linhas de uma tabela.
        
        Args:
            table: Nome da tabela
            where: Cláusula WHERE
            where_params: Parâmetros do WHERE
            
        Retorna:
            Número de linhas deletadas
        """
        query = f"DELETE FROM {table} WHERE {where}"
        cursor = await self.execute(query, where_params)
        return cursor.rowcount


# =============================================================================
# FUNÇÕES DE CONVENIÊNCIA
# =============================================================================

async def get_db() -> DatabaseConnection:
    """
    Retorna a instância do banco de dados.
    
    Atalho para DatabaseConnection.get_instance()
    """
    return await DatabaseConnection.get_instance()


async def init_db() -> DatabaseConnection:
    """
    Inicializa o banco de dados.
    
    Conecta e executa migrations.
    
    Retorna:
        Instância conectada do banco de dados
    """
    from .migrations import run_migrations
    
    db = await get_db()
    await db.connect()
    await run_migrations(db)
    
    return db


async def close_db() -> None:
    """Fecha a conexão com o banco de dados."""
    db = await get_db()
    await db.disconnect()
