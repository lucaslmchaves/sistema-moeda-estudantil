"""Schemas Pydantic do histórico de operações, do cancelamento, do estorno e da confirmação."""

from datetime import datetime

from pydantic import BaseModel

from app.controller.schemas.tipos import TipoId
from app.model.enums import SituacaoResgate, TipoTransacao, TipoUsuario
from app.model.resgate_vantagem import ResgateVantagem
from app.model.estorno_moedas import EstornoMoedas
from app.model.usuario import Usuario
from app.service.servico_operacoes import Operacao


class EstornoCriarSchema(BaseModel):
    """Motivo do estorno, informado pelo administrador."""

    motivo: str


class ConfirmacaoResgateSchema(BaseModel):
    """Código do cupom que o aluno apresentou à empresa."""

    codigo: str


class OperacaoRespostaSchema(BaseModel):
    """Uma operação do histórico, com a situação e as ações permitidas ao usuário."""

    id_transacao: int
    tipo: TipoTransacao
    data_hora: datetime
    valor: int
    descricao: str
    solicitante: str | None
    situacao: SituacaoResgate | None
    situacao_rotulo: str | None
    valido_ate: datetime | None
    estornada: bool
    id_original: int | None
    motivo: str | None
    pode_cancelar: bool
    pode_estornar: bool


def _nome_do(usuario: Usuario | None) -> str | None:
    """Nome de quem pediu a operação; usa o login quando o perfil não tem nome."""
    if usuario is None:
        return None
    return getattr(usuario, "nome", usuario.login)


def montar_operacao(operacao: Operacao, usuario_id: int, perfil: TipoUsuario) -> OperacaoRespostaSchema:
    """Monta a linha do histórico do ponto de vista de quem consulta."""
    transacao = operacao.transacao
    participante = perfil in (TipoUsuario.ALUNO, TipoUsuario.PROFESSOR)
    solicitante = transacao.solicitante
    resgate = transacao if isinstance(transacao, ResgateVantagem) else None
    estorno = transacao if isinstance(transacao, EstornoMoedas) else None
    return OperacaoRespostaSchema(
        id_transacao=transacao.id_transacao,
        tipo=transacao.tipo_transacao,
        data_hora=transacao.data_hora,
        valor=transacao.valor_para(usuario_id) if participante else transacao.valor,
        descricao=transacao.descricao_para(usuario_id),
        solicitante=_nome_do(solicitante),
        situacao=resgate.situacao if resgate else None,
        situacao_rotulo=resgate.estado.rotulo if resgate else None,
        valido_ate=resgate.valido_ate if resgate else None,
        estornada=operacao.estornada,
        id_original=estorno.id_original if estorno else None,
        motivo=estorno.motivo if estorno else None,
        pode_cancelar=operacao.pode_cancelar,
        pode_estornar=operacao.pode_estornar,
    )
