"""Estados do resgate de vantagem (padrão State): cada situação decide o que ainda é permitido."""

from __future__ import annotations

from abc import ABC
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, ClassVar

from app.model.enums import SituacaoResgate

if TYPE_CHECKING:
    from app.model.resgate_vantagem import ResgateVantagem

VALIDADE_DO_CUPOM = timedelta(days=30)


class TransicaoInvalida(Exception):
    """Lançada quando o resgate recebe um pedido que a situação atual dele não permite."""

    def __init__(self, mensagem: str):
        self.mensagem = mensagem
        super().__init__(mensagem)


class EstadoDoResgate(ABC):
    """Estado base: recusa toda transição; cada estado concreto libera só as que lhe cabem."""

    situacao: ClassVar[SituacaoResgate]
    rotulo: ClassVar[str]
    # Texto usado quando a transição pedida não é permitida neste estado.
    motivo_da_recusa: ClassVar[str]

    def disponibilizar(self, resgate: "ResgateVantagem", agora: datetime) -> None:
        """Libera o cupom para uso, depois que ele foi gerado e enviado."""
        raise TransicaoInvalida(self.motivo_da_recusa)

    def confirmar(self, resgate: "ResgateVantagem", agora: datetime) -> None:
        """Registra que a empresa conferiu o código e entregou a vantagem."""
        raise TransicaoInvalida(self.motivo_da_recusa)

    def cancelar(self, resgate: "ResgateVantagem") -> None:
        """Cancela o resgate antes de ele ser utilizado."""
        raise TransicaoInvalida(self.motivo_da_recusa)

    def expirar(self, resgate: "ResgateVantagem") -> None:
        """Marca o cupom como vencido, sem devolver as moedas."""
        raise TransicaoInvalida(self.motivo_da_recusa)

    @property
    def pode_ser_desfeito(self) -> bool:
        """Só os resgates que ainda não foram utilizados podem ser cancelados."""
        return False


class Solicitado(EstadoDoResgate):
    """O aluno pediu a vantagem e as moedas foram descontadas; o cupom ainda vai ser enviado."""

    situacao = SituacaoResgate.SOLICITADO
    rotulo = "Solicitado"
    motivo_da_recusa = "O cupom deste resgate ainda não foi liberado para uso."

    def disponibilizar(self, resgate: "ResgateVantagem", agora: datetime) -> None:
        """O cupom foi enviado: passa a aguardar a utilização, com prazo de validade."""
        resgate.valido_ate = agora + VALIDADE_DO_CUPOM
        resgate.situacao = SituacaoResgate.AGUARDANDO_UTILIZACAO

    def cancelar(self, resgate: "ResgateVantagem") -> None:
        """Cancela o pedido antes de o cupom ser liberado."""
        resgate.situacao = SituacaoResgate.CANCELADO

    @property
    def pode_ser_desfeito(self) -> bool:
        return True


class AguardandoUtilizacao(EstadoDoResgate):
    """O cupom foi enviado ao aluno e espera ser apresentado na empresa."""

    situacao = SituacaoResgate.AGUARDANDO_UTILIZACAO
    rotulo = "Aguardando utilização"
    motivo_da_recusa = "O cupom deste resgate está aguardando utilização."

    def confirmar(self, resgate: "ResgateVantagem", agora: datetime) -> None:
        """A empresa conferiu o código: o resgate vira definitivo, sem volta."""
        if resgate.vencido(agora):
            raise TransicaoInvalida("O cupom venceu e não pode mais ser utilizado.")
        resgate.situacao = SituacaoResgate.CONFIRMADO

    def cancelar(self, resgate: "ResgateVantagem") -> None:
        """Cancela o cupom que ainda não foi usado."""
        resgate.situacao = SituacaoResgate.CANCELADO

    def expirar(self, resgate: "ResgateVantagem") -> None:
        """O prazo terminou sem uso."""
        resgate.situacao = SituacaoResgate.EXPIRADO

    @property
    def pode_ser_desfeito(self) -> bool:
        return True


class Confirmado(EstadoDoResgate):
    """A vantagem foi entregue; é um estado final."""

    situacao = SituacaoResgate.CONFIRMADO
    rotulo = "Confirmado"
    motivo_da_recusa = "Este cupom já foi utilizado e o resgate não pode mais mudar."


class Cancelado(EstadoDoResgate):
    """O resgate foi cancelado e as moedas voltaram ao aluno; é um estado final."""

    situacao = SituacaoResgate.CANCELADO
    rotulo = "Cancelado"
    motivo_da_recusa = "Este resgate foi cancelado."


class Expirado(EstadoDoResgate):
    """O cupom venceu sem ser usado; é um estado final."""

    situacao = SituacaoResgate.EXPIRADO
    rotulo = "Expirado"
    motivo_da_recusa = "O cupom deste resgate expirou."


ESTADOS: dict[SituacaoResgate, EstadoDoResgate] = {
    estado.situacao: estado
    for estado in (Solicitado(), AguardandoUtilizacao(), Confirmado(), Cancelado(), Expirado())
}
