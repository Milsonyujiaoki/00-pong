"""
Modelos de dados do banco de dados.

Este módulo define dataclasses que representam as entidades do banco.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class FriendshipStatus(str, Enum):
    """Status de uma solicitação de amizade."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class TournamentStatus(str, Enum):
    """Status de um torneio."""
    REGISTRATION = "registration"
    STARTING = "starting"
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class TournamentFormat(str, Enum):
    """Formato de torneio."""
    SINGLE_ELIMINATION = "single_elimination"
    BEST_OF_3 = "best_of_3"
    BEST_OF_5 = "best_of_5"
    ROUND_ROBIN = "round_robin"


class MatchStatus(str, Enum):
    """Status de uma partida de torneio."""
    PENDING = "pending"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"


@dataclass
class User:
    """
    Representa um usuário do jogo.
    
    Atributos:
        id: ID único do usuário
        nickname: Nome de exibição único
        password_hash: Hash bcrypt da senha
        elo: Pontuação Elo atual
        wins: Total de vitórias
        losses: Total de derrotas
        current_streak: Streak atual (positivo = vitórias, negativo = derrotas)
        max_streak: Maior streak de vitórias
        total_points_scored: Total de pontos marcados
        paddle_skin: Skin da raquete selecionada
        ball_skin: Skin da bola selecionada
        tutorial_completed: Se completou o tutorial
        created_at: Data de criação da conta
        last_seen: Última vez online
    """
    id: int
    nickname: str
    password_hash: str
    elo: int = 1000
    wins: int = 0
    losses: int = 0
    current_streak: int = 0
    max_streak: int = 0
    total_points_scored: int = 0
    paddle_skin: str = "white"
    ball_skin: str = "classic"
    tutorial_completed: bool = False
    created_at: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    
    @property
    def total_games(self) -> int:
        """Total de partidas jogadas."""
        return self.wins + self.losses
    
    @property
    def winrate(self) -> float:
        """Taxa de vitórias (0-100)."""
        if self.total_games == 0:
            return 0.0
        return (self.wins / self.total_games) * 100
    
    @classmethod
    def from_dict(cls, data: dict) -> "User":
        """Cria um User a partir de um dicionário (do banco)."""
        return cls(
            id=data["id"],
            nickname=data["nickname"],
            password_hash=data["password_hash"],
            elo=data.get("elo", 1000),
            wins=data.get("wins", 0),
            losses=data.get("losses", 0),
            current_streak=data.get("current_streak", 0),
            max_streak=data.get("max_streak", 0),
            total_points_scored=data.get("total_points_scored", 0),
            paddle_skin=data.get("paddle_skin", "white"),
            ball_skin=data.get("ball_skin", "classic"),
            tutorial_completed=bool(data.get("tutorial_completed", False)),
            created_at=data.get("created_at"),
            last_seen=data.get("last_seen"),
        )
    
    def to_public_dict(self) -> dict:
        """Converte para dicionário público (sem senha)."""
        return {
            "id": self.id,
            "nickname": self.nickname,
            "elo": self.elo,
            "wins": self.wins,
            "losses": self.losses,
            "winrate": round(self.winrate, 1),
            "current_streak": self.current_streak,
            "max_streak": self.max_streak,
            "total_points_scored": self.total_points_scored,
            "paddle_skin": self.paddle_skin,
            "ball_skin": self.ball_skin,
        }


@dataclass
class Match:
    """
    Representa uma partida jogada.
    
    Atributos:
        id: ID único da partida
        player1_id: ID do jogador 1
        player2_id: ID do jogador 2
        player1_score: Pontuação final do jogador 1
        player2_score: Pontuação final do jogador 2
        winner_id: ID do vencedor
        elo_change_p1: Mudança de Elo do jogador 1
        elo_change_p2: Mudança de Elo do jogador 2
        tournament_id: ID do torneio (se aplicável)
        played_at: Data/hora da partida
    """
    id: int
    player1_id: int
    player2_id: int
    player1_score: int
    player2_score: int
    winner_id: int
    elo_change_p1: int
    elo_change_p2: int
    tournament_id: Optional[int] = None
    played_at: Optional[datetime] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "Match":
        """Cria um Match a partir de um dicionário."""
        return cls(
            id=data["id"],
            player1_id=data["player1_id"],
            player2_id=data["player2_id"],
            player1_score=data["player1_score"],
            player2_score=data["player2_score"],
            winner_id=data["winner_id"],
            elo_change_p1=data["elo_change_p1"],
            elo_change_p2=data["elo_change_p2"],
            tournament_id=data.get("tournament_id"),
            played_at=data.get("played_at"),
        )


@dataclass
class Badge:
    """
    Representa uma conquista desbloqueada.
    
    Atributos:
        user_id: ID do usuário
        badge_id: ID da conquista
        unlocked_at: Data de desbloqueio
    """
    user_id: int
    badge_id: str
    unlocked_at: Optional[datetime] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "Badge":
        """Cria um Badge a partir de um dicionário."""
        return cls(
            user_id=data["user_id"],
            badge_id=data["badge_id"],
            unlocked_at=data.get("unlocked_at"),
        )


@dataclass
class Friendship:
    """
    Representa uma relação de amizade.
    
    Atributos:
        id: ID único da relação
        user_id: ID de quem enviou o pedido
        friend_id: ID de quem recebeu o pedido
        status: Status atual da amizade
        created_at: Data da solicitação
    """
    id: int
    user_id: int
    friend_id: int
    status: FriendshipStatus = FriendshipStatus.PENDING
    created_at: Optional[datetime] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "Friendship":
        """Cria um Friendship a partir de um dicionário."""
        return cls(
            id=data["id"],
            user_id=data["user_id"],
            friend_id=data["friend_id"],
            status=FriendshipStatus(data.get("status", "pending")),
            created_at=data.get("created_at"),
        )


@dataclass
class Block:
    """
    Representa um bloqueio de usuário.
    
    Atributos:
        blocker_id: ID de quem bloqueou
        blocked_id: ID de quem foi bloqueado
        created_at: Data do bloqueio
    """
    blocker_id: int
    blocked_id: int
    created_at: Optional[datetime] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "Block":
        """Cria um Block a partir de um dicionário."""
        return cls(
            blocker_id=data["blocker_id"],
            blocked_id=data["blocked_id"],
            created_at=data.get("created_at"),
        )


@dataclass
class Tournament:
    """
    Representa um torneio.
    
    Atributos:
        id: ID único do torneio
        name: Nome do torneio
        creator_id: ID do criador
        format: Formato do torneio
        best_of: Melhor de X jogos por confronto
        max_players: Máximo de participantes
        status: Status atual
        elo_bonus: Bônus de Elo para o campeão
        created_at: Data de criação
        started_at: Data de início
        finished_at: Data de término
        winner_id: ID do vencedor
    """
    id: int
    name: str
    creator_id: int
    format: TournamentFormat = TournamentFormat.SINGLE_ELIMINATION
    best_of: int = 1
    max_players: int = 8
    status: TournamentStatus = TournamentStatus.REGISTRATION
    elo_bonus: int = 50
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    winner_id: Optional[int] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "Tournament":
        """Cria um Tournament a partir de um dicionário."""
        return cls(
            id=data["id"],
            name=data["name"],
            creator_id=data["creator_id"],
            format=TournamentFormat(data.get("format", "single_elimination")),
            best_of=data.get("best_of", 1),
            max_players=data.get("max_players", 8),
            status=TournamentStatus(data.get("status", "registration")),
            elo_bonus=data.get("elo_bonus", 50),
            created_at=data.get("created_at"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            winner_id=data.get("winner_id"),
        )


@dataclass
class TournamentParticipant:
    """
    Representa um participante de torneio.
    
    Atributos:
        tournament_id: ID do torneio
        user_id: ID do usuário
        seed: Seed no bracket
        eliminated: Se foi eliminado
        placement: Colocação final
        joined_at: Data de inscrição
    """
    tournament_id: int
    user_id: int
    seed: Optional[int] = None
    eliminated: bool = False
    placement: Optional[int] = None
    joined_at: Optional[datetime] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "TournamentParticipant":
        """Cria um TournamentParticipant a partir de um dicionário."""
        return cls(
            tournament_id=data["tournament_id"],
            user_id=data["user_id"],
            seed=data.get("seed"),
            eliminated=bool(data.get("eliminated", False)),
            placement=data.get("placement"),
            joined_at=data.get("joined_at"),
        )


@dataclass
class TournamentMatch:
    """
    Representa uma partida de torneio.
    
    Atributos:
        id: ID único da partida
        tournament_id: ID do torneio
        round: Rodada (1, 2, 3...)
        match_number: Número da partida na rodada
        player1_id: ID do jogador 1
        player2_id: ID do jogador 2
        winner_id: ID do vencedor
        games_won_p1: Jogos vencidos pelo jogador 1
        games_won_p2: Jogos vencidos pelo jogador 2
        status: Status da partida
        room_code: Código da sala gerada
        scheduled_at: Horário agendado
        started_at: Horário de início
        finished_at: Horário de término
    """
    id: int
    tournament_id: int
    round: int
    match_number: int
    player1_id: Optional[int] = None
    player2_id: Optional[int] = None
    winner_id: Optional[int] = None
    games_won_p1: int = 0
    games_won_p2: int = 0
    status: MatchStatus = MatchStatus.PENDING
    room_code: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> "TournamentMatch":
        """Cria um TournamentMatch a partir de um dicionário."""
        return cls(
            id=data["id"],
            tournament_id=data["tournament_id"],
            round=data["round"],
            match_number=data["match_number"],
            player1_id=data.get("player1_id"),
            player2_id=data.get("player2_id"),
            winner_id=data.get("winner_id"),
            games_won_p1=data.get("games_won_p1", 0),
            games_won_p2=data.get("games_won_p2", 0),
            status=MatchStatus(data.get("status", "pending")),
            room_code=data.get("room_code"),
            scheduled_at=data.get("scheduled_at"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
        )


@dataclass
class Session:
    """
    Representa uma sessão de usuário.
    
    Atributos:
        id: ID único da sessão (UUID)
        user_id: ID do usuário
        created_at: Data de criação
        expires_at: Data de expiração
        room_id: ID da sala atual (se em uma)
        is_valid: Se a sessão é válida
    """
    id: str
    user_id: int
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    room_id: Optional[str] = None
    is_valid: bool = True
    
    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        """Cria uma Session a partir de um dicionário."""
        return cls(
            id=data["id"],
            user_id=data["user_id"],
            created_at=data.get("created_at"),
            expires_at=data.get("expires_at"),
            room_id=data.get("room_id"),
            is_valid=bool(data.get("is_valid", True)),
        )
