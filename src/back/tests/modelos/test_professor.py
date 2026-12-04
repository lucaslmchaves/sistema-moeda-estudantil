"""Testes unitários das operações específicas da entidade Professor."""

from app.model.aluno import Aluno
from app.model.conta import Conta
from app.model.envio_moedas import EnvioMoedas
from app.model.enums import TipoUsuario
from app.model.professor import Professor


def test_professor_receber_credito_semestral_incrementa_saldo():
    """Valida se o crédito semestral adiciona exatamente 1000 moedas ao saldo da conta."""
    conta = Conta(id_usuario=10, saldo=500)
    professor = Professor(
        id_usuario=10,
        login="prof.teste",
        senha_hash="hash",
        tipo_usuario=TipoUsuario.PROFESSOR,
        ativo=True,
        nome="Professor Teste",
        cpf="11144477735",
        departamento="Computação",
        id_instituicao=1,
    )
    professor.conta = conta

    assert professor.CREDITO_SEMESTRAL == 1000
    assert professor.receber_credito_semestral() is True
    assert conta.consultar_saldo() == 1500


def test_professor_receber_credito_semestral_sem_conta_retorna_false():
    """Verifica que o método retorna False de forma segura quando o professor não possui conta vinculada."""
    professor = Professor(
        id_usuario=11,
        login="prof.sem.conta",
        senha_hash="hash",
        tipo_usuario=TipoUsuario.PROFESSOR,
        ativo=True,
        nome="Professor Sem Conta",
        cpf="22255588846",
        departamento="Computação",
        id_instituicao=1,
    )
    assert professor.receber_credito_semestral() is False


def _professor_com_conta(saldo: int) -> Professor:
    professor = Professor(
        id_usuario=20,
        login="prof.envio",
        senha_hash="hash",
        tipo_usuario=TipoUsuario.PROFESSOR,
        ativo=True,
        nome="Professor Envio",
        cpf="11144477735",
        departamento="Computação",
        id_instituicao=1,
    )
    professor.conta = Conta(id_usuario=20, saldo=saldo)
    return professor


def _aluno_com_conta(saldo: int) -> Aluno:
    aluno = Aluno(
        id_usuario=21,
        login="aluno.envio",
        senha_hash="hash",
        tipo_usuario=TipoUsuario.ALUNO,
        ativo=True,
        nome="Aluno Envio",
        cpf="52998224725",
        email="aluno@teste.com",
        rg="MG-1",
        endereco="Rua A, 1",
        curso="Engenharia de Software",
        id_instituicao=1,
    )
    aluno.conta = Conta(id_usuario=21, saldo=saldo)
    return aluno


def test_professor_enviar_moedas_move_o_saldo_e_cria_o_envio():
    """O professor debita a própria conta, credita a do aluno e cria o EnvioMoedas (Criador)."""
    professor, aluno = _professor_com_conta(500), _aluno_com_conta(10)

    envio = professor.enviar_moedas(aluno, 200, "Ótima participação")

    assert isinstance(envio, EnvioMoedas)
    assert (envio.professor, envio.aluno, envio.valor, envio.mensagem) == (
        professor, aluno, 200, "Ótima participação"
    )
    assert envio.data_hora is not None
    assert professor.conta.consultar_saldo() == 300
    assert aluno.conta.consultar_saldo() == 210


def test_professor_enviar_moedas_sem_saldo_nao_altera_nenhuma_conta():
    """Sem saldo suficiente, o envio não é criado e as duas contas ficam como estavam."""
    professor, aluno = _professor_com_conta(50), _aluno_com_conta(10)

    assert professor.enviar_moedas(aluno, 51, "Ótima participação") is None
    assert professor.conta.consultar_saldo() == 50
    assert aluno.conta.consultar_saldo() == 10
