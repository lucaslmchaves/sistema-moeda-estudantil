"""Testes da criação do administrador na carga inicial."""

from sqlalchemy import select

from app.model.administrador import Administrador
from app.tarefas import seed


def test_administrador_so_e_criado_quando_a_senha_esta_configurada(sessao, monkeypatch):
    """Sem senha configurada não há administrador; com senha ele é criado uma única vez."""
    monkeypatch.setattr(seed.settings, "ADMIN_SENHA", "")
    seed._criar_administrador(sessao)
    sessao.flush()
    assert sessao.execute(select(Administrador)).first() is None

    monkeypatch.setattr(seed.settings, "ADMIN_SENHA", "senhaAdmin123")
    monkeypatch.setattr(seed.settings, "ADMIN_LOGIN", "admin.teste")
    seed._criar_administrador(sessao)
    sessao.flush()
    seed._criar_administrador(sessao)
    sessao.flush()

    admin = sessao.execute(select(Administrador)).scalar_one()
    assert admin.login == "admin.teste"
    assert admin.autenticar("senhaAdmin123") is True
