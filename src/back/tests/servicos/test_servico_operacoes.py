"""Testes do ServicoOperacoes e dos comandos: executar, desfazer, histórico e expiração."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.model.enums import SituacaoResgate, TipoUsuario
from app.model.estorno_moedas import EstornoMoedas
from app.model.vantagem import Vantagem
from app.repository.repositorio_aluno import RepositorioAluno
from app.repository.repositorio_conta import RepositorioConta
from app.repository.repositorio_empresa import RepositorioEmpresa
from app.repository.repositorio_instituicao import RepositorioInstituicao
from app.repository.repositorio_professor import RepositorioProfessor
from app.repository.repositorio_transacao import RepositorioTransacao
from app.repository.repositorio_vantagem import RepositorioVantagem
from app.service.excecoes import Conflito, DadoInvalido, NaoEncontrado
from app.service.servico_aluno import ServicoAluno
from app.service.servico_empresa import ServicoEmpresa
from app.service.servico_moedas import ServicoMoedas
from app.service.servico_operacoes import COMANDOS_POR_TIPO, ServicoOperacoes
from app.model.enums import TipoTransacao
from tests.suporte.fabricas import dados_aluno, dados_empresa
from tests.suporte.fakes import NotificadorFalso


@pytest.fixture
def moedas(sessao: Session, notificador: NotificadorFalso) -> ServicoMoedas:
    """Serviço de moedas ligado ao banco de teste."""
    return ServicoMoedas(
        RepositorioAluno(sessao), RepositorioProfessor(sessao), RepositorioVantagem(sessao),
        RepositorioConta(sessao), RepositorioTransacao(sessao), notificador,
    )


@pytest.fixture
def operacoes(sessao: Session, notificador: NotificadorFalso) -> ServicoOperacoes:
    """Serviço de operações ligado ao banco de teste."""
    return ServicoOperacoes(RepositorioTransacao(sessao), RepositorioConta(sessao), notificador)


@pytest.fixture
def aluno(sessao: Session, instituicao_padrao):
    """Aluno cadastrado, sem moedas."""
    cadastro = ServicoAluno(RepositorioAluno(sessao), RepositorioInstituicao(sessao))
    return cadastro.cadastrar_aluno(dados_aluno(id_instituicao=instituicao_padrao.id_instituicao))


@pytest.fixture
def empresa(sessao: Session):
    """Empresa parceira cadastrada."""
    return ServicoEmpresa(RepositorioEmpresa(sessao)).cadastrar_empresa(dados_empresa())


@pytest.fixture
def vantagem(sessao: Session, empresa) -> Vantagem:
    """Vantagem de 60 moedas."""
    nova = Vantagem(id_empresa=empresa.id_usuario, descricao="Almoço", foto="/fotos/1", custo=60)
    return RepositorioVantagem(sessao).salvar(nova)


@pytest.fixture
def resgate(moedas, criar_professor, aluno, vantagem):
    """Resgate feito por um aluno com 100 moedas."""
    professor = criar_professor()
    moedas.enviar_moedas(
        professor.id_usuario, {"id_aluno": aluno.id_usuario, "valor": 100, "mensagem": "x"}
    )
    return moedas.resgatar_vantagem(aluno.id_usuario, vantagem.id_vantagem)


def _saldo(sessao: Session, id_usuario: int) -> int:
    """Lê o saldo da conta."""
    return RepositorioConta(sessao).buscar_por_usuario(id_usuario).saldo


def test_envio_e_resgate_registram_quem_pediu(moedas, criar_professor, aluno, vantagem):
    """O executor grava o solicitante: o professor no envio e o aluno no resgate."""
    professor = criar_professor()

    envio = moedas.enviar_moedas(
        professor.id_usuario, {"id_aluno": aluno.id_usuario, "valor": 100, "mensagem": "x"}
    )
    resgate = moedas.resgatar_vantagem(aluno.id_usuario, vantagem.id_vantagem)

    assert envio.id_solicitante == professor.id_usuario
    assert resgate.id_solicitante == aluno.id_usuario


def test_resgate_sai_do_servico_aguardando_utilizacao(resgate):
    """O serviço de moedas libera o cupom depois de enviá-lo."""
    assert resgate.situacao == SituacaoResgate.AGUARDANDO_UTILIZACAO
    assert resgate.valido_ate is not None


def test_resgate_sem_saldo_nao_cria_nada(moedas, aluno, vantagem, notificador, sessao):
    """O comando não é executado quando o saldo não cobre o custo."""
    with pytest.raises(DadoInvalido, match="Saldo insuficiente: você tem 0 moedas"):
        moedas.resgatar_vantagem(aluno.id_usuario, vantagem.id_vantagem)

    assert notificador.resgates == []
    assert RepositorioTransacao(sessao).listar_do_aluno(aluno.id_usuario) == []


def test_cancelar_resgate_devolve_as_moedas_e_liga_o_estorno_ao_original(
    operacoes, resgate, aluno, sessao
):
    """O cancelamento muda a situação, credita o aluno e preserva o resgate original."""
    assert _saldo(sessao, aluno.id_usuario) == 40

    operacao = operacoes.cancelar_resgate(aluno, resgate.id_transacao)

    assert operacao.transacao.situacao == SituacaoResgate.CANCELADO
    assert _saldo(sessao, aluno.id_usuario) == 100
    estorno = sessao.query(EstornoMoedas).one()
    assert estorno.id_original == resgate.id_transacao
    assert estorno.id_solicitante == aluno.id_usuario
    assert estorno.valor == 60
    assert estorno.valor_para(aluno.id_usuario) == 60
    assert sessao.get(type(resgate), resgate.id_transacao) is resgate


def test_expirar_vencidos_so_atinge_cupons_aguardando_fora_do_prazo(operacoes, resgate, sessao):
    """Cupom no prazo permanece; vencido expira; repetir não expira de novo."""
    assert operacoes.expirar_vencidos() == 0

    resgate.valido_ate = datetime.now(timezone.utc) - timedelta(seconds=1)
    sessao.flush()

    assert operacoes.expirar_vencidos() == 1
    assert resgate.situacao == SituacaoResgate.EXPIRADO
    assert operacoes.expirar_vencidos() == 0


def test_confirmar_resgate_normaliza_o_codigo_e_confere_a_empresa(operacoes, resgate, empresa):
    """O código é aceito em minúsculas e com espaços; outra empresa não o encontra."""
    with pytest.raises(NaoEncontrado):
        operacoes.confirmar_resgate(empresa.id_usuario + 100, resgate.codigo)

    operacao = operacoes.confirmar_resgate(empresa.id_usuario, f" {resgate.codigo.lower()} ")

    assert operacao.transacao.situacao == SituacaoResgate.CONFIRMADO
    assert operacao.pode_cancelar is False


def test_estornar_recusa_motivo_enorme_e_operacao_inexistente(operacoes, aluno):
    """Valida o motivo e a existência da operação antes de qualquer alteração."""
    with pytest.raises(DadoInvalido, match="no máximo"):
        operacoes.estornar(aluno, 1, "x" * 501)
    with pytest.raises(NaoEncontrado):
        operacoes.estornar(aluno, 9999, "motivo")


def test_estorno_repetido_e_conflito(operacoes, resgate, aluno):
    """Depois de estornado, o resgate não aceita outro estorno."""
    operacoes.cancelar_resgate(aluno, resgate.id_transacao)

    with pytest.raises(Conflito, match="já foi estornada"):
        operacoes.estornar(aluno, resgate.id_transacao, "de novo")


def test_cada_tipo_desfazivel_tem_um_comando_e_o_estorno_nao():
    """O mapa de comandos cobre envio e resgate; estorno é final e fica de fora."""
    assert set(COMANDOS_POR_TIPO) == {TipoTransacao.ENVIO_MOEDAS, TipoTransacao.RESGATE_VANTAGEM}


def test_administrador_enxerga_todo_o_historico(operacoes, resgate, criar_administrador):
    """O perfil administrador lista tudo, e só ele pode estornar."""
    admin = criar_administrador()

    historico = operacoes.listar_historico(admin)

    assert admin.tipo_usuario == TipoUsuario.ADMINISTRADOR
    assert len(historico) == 2
    assert all(o.pode_estornar for o in historico)
    assert not any(o.pode_cancelar for o in historico)
