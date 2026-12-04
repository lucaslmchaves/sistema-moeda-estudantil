"""Testes unitários de como cada tipo de transação aparece no extrato (polimorfismo)."""

from app.model.aluno import Aluno
from app.model.envio_moedas import EnvioMoedas
from app.model.professor import Professor
from app.model.resgate_vantagem import ResgateVantagem
from app.model.vantagem import Vantagem

ID_PROFESSOR, ID_ALUNO = 1, 2


def _envio() -> EnvioMoedas:
    return EnvioMoedas(
        id_professor=ID_PROFESSOR,
        id_aluno=ID_ALUNO,
        professor=Professor(id_usuario=ID_PROFESSOR, nome="Ana Souza"),
        aluno=Aluno(id_usuario=ID_ALUNO, nome="João Lima"),
        valor=50,
        mensagem="Ótima participação",
    )


def test_envio_sai_do_professor_e_entra_no_aluno():
    """O mesmo envio é negativo para quem enviou e positivo para quem recebeu."""
    envio = _envio()

    assert envio.valor_para(ID_PROFESSOR) == -50
    assert envio.valor_para(ID_ALUNO) == 50


def test_envio_descreve_o_outro_lado_da_transferencia():
    """O professor vê para quem enviou; o aluno vê quem o reconheceu."""
    envio = _envio()

    assert envio.descricao_para(ID_PROFESSOR) == "Para João Lima: Ótima participação"
    assert envio.descricao_para(ID_ALUNO) == "De Ana Souza: Ótima participação"


def test_resgate_sai_do_saldo_e_mostra_vantagem_e_codigo():
    """O resgate é sempre uma saída e traz a vantagem e o código do cupom."""
    resgate = ResgateVantagem(
        id_aluno=ID_ALUNO,
        vantagem=Vantagem(descricao="Café grátis"),
        valor=30,
        codigo="K7Q2MXRA",
    )

    assert resgate.valor_para(ID_ALUNO) == -30
    assert resgate.descricao_para(ID_ALUNO) == 'Resgate de "Café grátis" (código K7Q2MXRA)'
