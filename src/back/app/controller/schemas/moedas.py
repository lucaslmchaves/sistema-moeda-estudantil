"""Schemas Pydantic do envio de moedas, do resgate de vantagens e do extrato."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.model.enums import TipoTransacao
from app.model.transacao import Transacao
from app.controller.schemas.tipos import TipoId
from app.service.servico_moedas import Extrato

TipoMensagem = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class EnvioMoedasCriarSchema(BaseModel):
    """Dados do envio de moedas de um professor a um aluno."""

    id_aluno: TipoId
    valor: int
    mensagem: TipoMensagem


class ResgateCriarSchema(BaseModel):
    """Vantagem que o aluno quer resgatar."""

    id_vantagem: TipoId


class EnvioMoedasRespostaSchema(BaseModel):
    """Comprovante do envio de moedas."""

    id_transacao: int
    id_aluno: int
    valor: int
    mensagem: str


class ResgateRespostaSchema(BaseModel):
    """Comprovante do resgate, com o código do cupom."""

    id_transacao: int
    id_vantagem: int
    valor: int
    codigo: str


class TransacaoExtratoSchema(BaseModel):
    """Uma linha do extrato, com o valor já assinado (positivo entra, negativo sai)."""

    id_transacao: int
    tipo: TipoTransacao
    data_hora: datetime
    valor: int
    descricao: str


class ExtratoRespostaSchema(BaseModel):
    """Saldo atual e movimentações do usuário."""

    saldo: int
    transacoes: list[TransacaoExtratoSchema]


def _linha_do_extrato(transacao: Transacao, id_usuario: int) -> TransacaoExtratoSchema:
    """Converte uma transação na linha do extrato; o valor e o texto vêm da própria transação."""
    return TransacaoExtratoSchema(
        id_transacao=transacao.id_transacao,
        tipo=transacao.tipo_transacao,
        data_hora=transacao.data_hora,
        valor=transacao.valor_para(id_usuario),
        descricao=transacao.descricao_para(id_usuario),
    )


def montar_extrato(extrato: Extrato, id_usuario: int) -> ExtratoRespostaSchema:
    """Monta a resposta do extrato do ponto de vista do usuário que consulta."""
    return ExtratoRespostaSchema(
        saldo=extrato.saldo,
        transacoes=[_linha_do_extrato(t, id_usuario) for t in extrato.transacoes],
    )
