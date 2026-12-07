"""Testes do padrão State: cada situação do resgate permite só as transições que lhe cabem."""

from datetime import datetime, timedelta, timezone

import pytest

from app.model.enums import SituacaoResgate
from app.model.resgate_vantagem import ResgateVantagem
from app.model.situacao_resgate import ESTADOS, VALIDADE_DO_CUPOM, TransicaoInvalida

AGORA = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def _resgate(situacao: SituacaoResgate, valido_ate: datetime | None = None) -> ResgateVantagem:
    """Resgate solto na memória, na situação informada."""
    return ResgateVantagem(
        id_aluno=1, id_vantagem=1, valor=10, codigo="ABCD2345", situacao=situacao,
        valido_ate=valido_ate,
    )


def test_todo_valor_da_situacao_tem_um_estado():
    """Cada situação gravada no banco tem o objeto de estado correspondente."""
    assert set(ESTADOS) == set(SituacaoResgate)


def test_resgate_solicitado_vira_aguardando_com_validade_de_30_dias():
    """Ao liberar o cupom, o resgate passa a aguardar utilização com prazo."""
    resgate = _resgate(SituacaoResgate.SOLICITADO)

    resgate.disponibilizar(AGORA)

    assert resgate.situacao == SituacaoResgate.AGUARDANDO_UTILIZACAO
    assert resgate.valido_ate == AGORA + VALIDADE_DO_CUPOM
    assert resgate.estado.rotulo == "Aguardando utilização"


def test_aguardando_pode_ser_confirmado_cancelado_ou_expirado():
    """Do estado Aguardando utilização saem os três caminhos possíveis."""
    for acao, esperado in (
        (lambda r: r.confirmar(AGORA), SituacaoResgate.CONFIRMADO),
        (lambda r: r.cancelar(), SituacaoResgate.CANCELADO),
        (lambda r: r.expirar(), SituacaoResgate.EXPIRADO),
    ):
        resgate = _resgate(SituacaoResgate.AGUARDANDO_UTILIZACAO, AGORA + timedelta(days=1))
        acao(resgate)
        assert resgate.situacao == esperado


def test_confirmar_recusa_cupom_vencido_e_mantem_a_situacao():
    """Um cupom fora do prazo não é confirmado, mesmo que ainda conste como aguardando."""
    resgate = _resgate(SituacaoResgate.AGUARDANDO_UTILIZACAO, AGORA - timedelta(seconds=1))

    with pytest.raises(TransicaoInvalida, match="venceu"):
        resgate.confirmar(AGORA)

    assert resgate.situacao == SituacaoResgate.AGUARDANDO_UTILIZACAO


@pytest.mark.parametrize(
    "final, mensagem",
    [
        (SituacaoResgate.CONFIRMADO, "já foi utilizado"),
        (SituacaoResgate.CANCELADO, "foi cancelado"),
        (SituacaoResgate.EXPIRADO, "expirou"),
    ],
)
def test_estados_finais_nao_tem_nenhuma_transicao(final, mensagem):
    """Confirmado, cancelado e expirado recusam qualquer mudança, inclusive voltar atrás."""
    for acao in (
        lambda r: r.disponibilizar(AGORA),
        lambda r: r.confirmar(AGORA),
        lambda r: r.cancelar(),
        lambda r: r.expirar(),
    ):
        resgate = _resgate(final)
        with pytest.raises(TransicaoInvalida, match=mensagem):
            acao(resgate)
        assert resgate.situacao == final
        assert resgate.estado.pode_ser_desfeito is False


def test_solicitado_nao_pode_ser_confirmado_nem_expirado():
    """Antes de o cupom ser liberado, ele não pode ser usado nem vencer."""
    for acao in (lambda r: r.confirmar(AGORA), lambda r: r.expirar()):
        with pytest.raises(TransicaoInvalida, match="ainda não foi liberado"):
            acao(_resgate(SituacaoResgate.SOLICITADO))


def test_aguardando_nao_pode_ser_liberado_de_novo():
    """O cupom já liberado não volta a ser liberado."""
    with pytest.raises(TransicaoInvalida, match="aguardando utilização"):
        _resgate(SituacaoResgate.AGUARDANDO_UTILIZACAO).disponibilizar(AGORA)


def test_so_solicitado_e_aguardando_podem_ser_desfeitos():
    """O estorno e o cancelamento só valem para o resgate ainda não utilizado."""
    desfaziveis = {s for s, e in ESTADOS.items() if e.pode_ser_desfeito}

    assert desfaziveis == {SituacaoResgate.SOLICITADO, SituacaoResgate.AGUARDANDO_UTILIZACAO}


def test_vencido_considera_so_a_data_de_validade():
    """Sem prazo definido o resgate não vence; com prazo, vence depois da data."""
    assert _resgate(SituacaoResgate.SOLICITADO).vencido(AGORA) is False
    assert _resgate(SituacaoResgate.AGUARDANDO_UTILIZACAO, AGORA).vencido(AGORA) is False
    ontem = AGORA - timedelta(days=1)
    assert _resgate(SituacaoResgate.AGUARDANDO_UTILIZACAO, ontem).vencido(AGORA) is True
    assert _resgate(
        SituacaoResgate.AGUARDANDO_UTILIZACAO, ontem.replace(tzinfo=None)
    ).vencido(AGORA) is True
