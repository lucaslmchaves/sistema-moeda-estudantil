"""Contrato dos comandos (padrão Command): cada operação sabe se executar e se desfazer."""

from abc import ABC, abstractmethod

from app.model.estorno_moedas import EstornoMoedas
from app.model.transacao import Transacao
from app.model.usuario import Usuario


class Comando(ABC):
    """Uma operação sobre as moedas, com a ação de volta (estorno) já prevista."""

    @abstractmethod
    def contas_envolvidas(self) -> list[int]:
        """Identificadores dos usuários cujas contas a operação altera."""

    @abstractmethod
    def executar(self) -> Transacao:
        """Aplica a operação nas contas e devolve a transação que a registra."""

    @abstractmethod
    def desfazer(self, solicitante: Usuario, motivo: str) -> EstornoMoedas:
        """Aplica a operação contrária nas contas e devolve o estorno, sem apagar a original."""
