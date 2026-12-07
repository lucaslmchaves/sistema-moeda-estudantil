"""Rotas e controladores HTTP do histórico de operações, do estorno e do ciclo do resgate."""

from fastapi import APIRouter, Depends, status

from app.controller.dependencias import obter_servico_operacoes
from app.controller.permissoes import exigir_perfil, usuario_autenticado
from app.controller.schemas.operacoes import (
    ConfirmacaoResgateSchema,
    EstornoCriarSchema,
    OperacaoRespostaSchema,
    montar_operacao,
)
from app.controller.schemas.tipos import IdDaRota
from app.model.enums import TipoUsuario
from app.model.usuario import Usuario
from app.service.servico_operacoes import ServicoOperacoes

router = APIRouter(prefix="/operacoes", tags=["Operações"])
router_resgates = APIRouter(prefix="/resgates", tags=["Operações"])


@router.get(
    "",
    response_model=list[OperacaoRespostaSchema],
    status_code=status.HTTP_200_OK,
    summary="Consultar o histórico de operações",
    description="Lista as operações do usuário, com a situação e as ações permitidas em cada uma.",
)
def listar_historico(
    usuario: Usuario = Depends(usuario_autenticado),
    servico: ServicoOperacoes = Depends(obter_servico_operacoes),
) -> list[OperacaoRespostaSchema]:
    """Devolve o histórico visível para o perfil do usuário autenticado."""
    operacoes = servico.listar_historico(usuario)
    return [montar_operacao(o, usuario.id_usuario, usuario.tipo_usuario) for o in operacoes]


@router.post(
    "/{id}/cancelar",
    response_model=OperacaoRespostaSchema,
    status_code=status.HTTP_200_OK,
    summary="Cancelar um resgate",
    description="O aluno ou a empresa cancela o resgate que ainda não foi utilizado; as moedas voltam.",
)
def cancelar_resgate(
    id: IdDaRota,
    usuario: Usuario = Depends(exigir_perfil(TipoUsuario.ALUNO, TipoUsuario.EMPRESA_PARCEIRA)),
    servico: ServicoOperacoes = Depends(obter_servico_operacoes),
) -> OperacaoRespostaSchema:
    """Cancela o resgate pedido e devolve a operação já atualizada."""
    operacao = servico.cancelar_resgate(usuario, id)
    return montar_operacao(operacao, usuario.id_usuario, usuario.tipo_usuario)


@router.post(
    "/{id}/estornar",
    response_model=OperacaoRespostaSchema,
    status_code=status.HTTP_200_OK,
    summary="Estornar uma operação",
    description="O administrador desfaz uma operação com um estorno, sem apagar a original.",
)
def estornar_operacao(
    id: IdDaRota,
    dados: EstornoCriarSchema,
    administrador: Usuario = Depends(exigir_perfil(TipoUsuario.ADMINISTRADOR)),
    servico: ServicoOperacoes = Depends(obter_servico_operacoes),
) -> OperacaoRespostaSchema:
    """Estorna a operação informada e devolve a operação já marcada como estornada."""
    operacao = servico.estornar(administrador, id, dados.motivo)
    return montar_operacao(operacao, administrador.id_usuario, administrador.tipo_usuario)


@router_resgates.post(
    "/confirmar",
    response_model=OperacaoRespostaSchema,
    status_code=status.HTTP_200_OK,
    summary="Confirmar a utilização de um cupom",
    description="A empresa confere o código apresentado pelo aluno e confirma o resgate.",
)
def confirmar_resgate(
    dados: ConfirmacaoResgateSchema,
    empresa: Usuario = Depends(exigir_perfil(TipoUsuario.EMPRESA_PARCEIRA)),
    servico: ServicoOperacoes = Depends(obter_servico_operacoes),
) -> OperacaoRespostaSchema:
    """Confirma o resgate de código informado, se ele for de uma vantagem da empresa."""
    operacao = servico.confirmar_resgate(empresa.id_usuario, dados.codigo)
    return montar_operacao(operacao, empresa.id_usuario, empresa.tipo_usuario)
