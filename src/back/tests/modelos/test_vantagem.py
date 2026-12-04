"""Testes unitários das regras da entidade Vantagem."""

from app.model.vantagem import Vantagem


def _vantagem() -> Vantagem:
    return Vantagem(id_empresa=7, descricao="Café", foto="/fotos/1", custo=10)


def test_vantagem_pertence_somente_a_empresa_que_a_cadastrou():
    """A vantagem reconhece a empresa dona e recusa as demais."""
    vantagem = _vantagem()

    assert vantagem.pertence_a(7) is True
    assert vantagem.pertence_a(8) is False


def test_excluir_marca_a_data_da_exclusao_logica():
    """Excluir não apaga a vantagem: só registra quando ela deixou de valer."""
    vantagem = _vantagem()
    assert vantagem.deletado_em is None

    vantagem.excluir()

    assert vantagem.deletado_em is not None
