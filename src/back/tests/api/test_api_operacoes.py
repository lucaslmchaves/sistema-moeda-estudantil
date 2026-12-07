"""Testes de integração do histórico, do ciclo de vida do resgate, do cancelamento e do estorno."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.model.resgate_vantagem import ResgateVantagem
from tests.suporte.fabricas import FOTO_PNG
from tests.suporte.fakes import NotificadorFalso


@pytest.fixture
def cenario(cliente_api: TestClient, cadastrar_aluno, cadastrar_empresa, criar_professor, entrar):
    """Aluno com 200 moedas, empresa com uma vantagem de 60 e o professor que enviou o saldo."""
    aluno, empresa = cadastrar_aluno(), cadastrar_empresa()
    professor = criar_professor()
    cab = {
        "aluno": entrar(aluno["login"]),
        "empresa": entrar(empresa["login"]),
        "professor": entrar(professor.login),
    }
    envio = cliente_api.post(
        "/moedas/enviar",
        json={"id_aluno": aluno["id_usuario"], "valor": 200, "mensagem": "Ótima prova"},
        headers=cab["professor"],
    ).json()
    vantagem = cliente_api.post(
        "/vantagens",
        data={"descricao": "Almoço grátis", "custo": "60"},
        files={"foto": ("produto.png", FOTO_PNG, "image/png")},
        headers=cab["empresa"],
    ).json()
    return {"aluno": aluno, "empresa": empresa, "professor": professor, "cab": cab,
            "envio": envio, "vantagem": vantagem}


def _resgatar(cliente, cenario) -> dict:
    """O aluno resgata a vantagem do cenário e devolve o comprovante."""
    res = cliente.post(
        "/moedas/resgatar",
        json={"id_vantagem": cenario["vantagem"]["id_vantagem"]},
        headers=cenario["cab"]["aluno"],
    )
    assert res.status_code == status.HTTP_201_CREATED, res.text
    return res.json()


def _historico(cliente, cabecalhos) -> list[dict]:
    """Consulta o histórico do usuário."""
    res = cliente.get("/operacoes", headers=cabecalhos)
    assert res.status_code == status.HTTP_200_OK, res.text
    return res.json()


def _saldo(cliente, cabecalhos) -> int:
    """Lê o saldo pelo extrato."""
    return cliente.get("/moedas/extrato", headers=cabecalhos).json()["saldo"]


def _admin(entrar, criar_administrador) -> dict:
    """Cria um administrador e devolve o cabeçalho de login dele."""
    return entrar(criar_administrador().login)


def test_resgate_nasce_aguardando_utilizacao_com_validade_e_aparece_no_historico(
    cliente_api: TestClient, cenario
):
    """Depois do cupom enviado o resgate fica aguardando utilização, com 30 dias de prazo."""
    resgate = _resgatar(cliente_api, cenario)

    linha = next(
        o for o in _historico(cliente_api, cenario["cab"]["aluno"])
        if o["id_transacao"] == resgate["id_transacao"]
    )

    assert linha["situacao"] == "AGUARDANDO_UTILIZACAO"
    assert linha["situacao_rotulo"] == "Aguardando utilização"
    assert linha["valor"] == -60
    assert resgate["codigo"] in linha["descricao"]
    assert linha["solicitante"] == cenario["aluno"]["nome"]
    prazo = datetime.fromisoformat(linha["valido_ate"]) - datetime.fromisoformat(linha["data_hora"])
    assert timedelta(days=29, hours=23) < prazo <= timedelta(days=30, minutes=1)
    assert linha["pode_cancelar"] is True
    assert linha["pode_estornar"] is False


def test_empresa_confirma_pelo_codigo_e_o_resgate_nao_muda_mais(
    cliente_api: TestClient, cenario
):
    """A confirmação é definitiva: não se confirma duas vezes nem se cancela depois."""
    resgate = _resgatar(cliente_api, cenario)
    cab_empresa = cenario["cab"]["empresa"]

    res = cliente_api.post(
        "/resgates/confirmar", json={"codigo": f" {resgate['codigo'].lower()} "}, headers=cab_empresa
    )
    de_novo = cliente_api.post(
        "/resgates/confirmar", json={"codigo": resgate["codigo"]}, headers=cab_empresa
    )
    cancelar = cliente_api.post(
        f"/operacoes/{resgate['id_transacao']}/cancelar", headers=cenario["cab"]["aluno"]
    )

    assert res.status_code == status.HTTP_200_OK
    assert res.json()["situacao"] == "CONFIRMADO"
    assert res.json()["pode_cancelar"] is False
    assert de_novo.status_code == status.HTTP_409_CONFLICT
    assert "já foi utilizado" in de_novo.json()["detalhe"]
    assert cancelar.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 140


def test_confirmar_exige_empresa_dona_do_codigo(
    cliente_api: TestClient, cenario, cadastrar_empresa, entrar
):
    """Código inexistente ou de outra empresa dá 404; aluno e professor não confirmam."""
    resgate = _resgatar(cliente_api, cenario)
    outra = entrar(cadastrar_empresa()["login"])

    de_outra = cliente_api.post("/resgates/confirmar", json={"codigo": resgate["codigo"]}, headers=outra)
    inexistente = cliente_api.post(
        "/resgates/confirmar", json={"codigo": "NAOEXISTE"}, headers=cenario["cab"]["empresa"]
    )
    vazio = cliente_api.post(
        "/resgates/confirmar", json={"codigo": "  "}, headers=cenario["cab"]["empresa"]
    )
    do_aluno = cliente_api.post(
        "/resgates/confirmar", json={"codigo": resgate["codigo"]}, headers=cenario["cab"]["aluno"]
    )

    assert de_outra.status_code == status.HTTP_404_NOT_FOUND
    assert inexistente.status_code == status.HTTP_404_NOT_FOUND
    assert vazio.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert do_aluno.status_code == status.HTTP_403_FORBIDDEN


def test_aluno_cancela_o_resgate_e_as_moedas_voltam_com_um_estorno(
    cliente_api: TestClient, cenario, notificador: NotificadorFalso
):
    """O cancelamento devolve as moedas por um estorno e mantém o resgate original no histórico."""
    resgate = _resgatar(cliente_api, cenario)
    cab_aluno = cenario["cab"]["aluno"]
    assert _saldo(cliente_api, cab_aluno) == 140

    res = cliente_api.post(f"/operacoes/{resgate['id_transacao']}/cancelar", headers=cab_aluno)

    assert res.status_code == status.HTTP_200_OK
    assert res.json()["situacao"] == "CANCELADO"
    assert res.json()["estornada"] is True
    assert _saldo(cliente_api, cab_aluno) == 200
    historico = _historico(cliente_api, cab_aluno)
    original = next(o for o in historico if o["id_transacao"] == resgate["id_transacao"])
    estorno = next(o for o in historico if o["tipo"] == "ESTORNO")
    assert original["situacao"] == "CANCELADO" and original["estornada"] is True
    assert estorno["id_original"] == resgate["id_transacao"]
    assert estorno["valor"] == 60
    assert estorno["descricao"].startswith("Estorno — Resgate de")
    assert estorno["motivo"] == "Cancelado pelo aluno."
    assert [e.valor for e in notificador.estornos] == [60]


def test_empresa_cancela_o_resgate_e_ninguem_cancela_duas_vezes(
    cliente_api: TestClient, cenario
):
    """A empresa dona da vantagem também cancela; repetir o cancelamento é conflito."""
    resgate = _resgatar(cliente_api, cenario)
    caminho = f"/operacoes/{resgate['id_transacao']}/cancelar"

    res = cliente_api.post(caminho, headers=cenario["cab"]["empresa"])
    de_novo = cliente_api.post(caminho, headers=cenario["cab"]["aluno"])

    assert res.status_code == status.HTTP_200_OK
    assert _historico(cliente_api, cenario["cab"]["empresa"])[0]["situacao"] == "CANCELADO"
    assert de_novo.status_code == status.HTTP_409_CONFLICT
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 200


def test_cancelar_exige_ser_o_dono_do_resgate(
    cliente_api: TestClient, cenario, cadastrar_aluno, cadastrar_empresa, entrar
):
    """Outro aluno ou outra empresa não cancelam; envio e operação inexistente dão 404."""
    resgate = _resgatar(cliente_api, cenario)
    caminho = f"/operacoes/{resgate['id_transacao']}/cancelar"

    assert cliente_api.post(caminho, headers=entrar(cadastrar_aluno()["login"])).status_code == 403
    assert cliente_api.post(caminho, headers=entrar(cadastrar_empresa()["login"])).status_code == 403
    assert cliente_api.post(caminho, headers=cenario["cab"]["professor"]).status_code == 403
    envio = f"/operacoes/{cenario['envio']['id_transacao']}/cancelar"
    assert cliente_api.post(envio, headers=cenario["cab"]["aluno"]).status_code == 404
    assert cliente_api.post("/operacoes/9999/cancelar", headers=cenario["cab"]["aluno"]).status_code == 404
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 140


def test_cupom_vencido_expira_sem_devolver_as_moedas(
    cliente_api: TestClient, cenario, sessao, notificador: NotificadorFalso
):
    """Passado o prazo, o resgate vira Expirado ao consultar o histórico e não aceita mais nada."""
    resgate = _resgatar(cliente_api, cenario)
    registro = sessao.get(ResgateVantagem, resgate["id_transacao"])
    registro.valido_ate = datetime.now(timezone.utc) - timedelta(days=1)
    sessao.commit()

    linha = _historico(cliente_api, cenario["cab"]["aluno"])[0]
    confirmar = cliente_api.post(
        "/resgates/confirmar", json={"codigo": resgate["codigo"]}, headers=cenario["cab"]["empresa"]
    )
    cancelar = cliente_api.post(
        f"/operacoes/{resgate['id_transacao']}/cancelar", headers=cenario["cab"]["aluno"]
    )

    assert linha["situacao"] == "EXPIRADO"
    assert linha["pode_cancelar"] is False
    assert confirmar.status_code == status.HTTP_409_CONFLICT
    assert "expirou" in confirmar.json()["detalhe"]
    assert cancelar.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 140
    assert notificador.estornos == []


def test_cupom_vencido_nao_e_confirmado_nem_antes_da_consulta(
    cliente_api: TestClient, cenario, sessao
):
    """Mesmo sem passar pelo histórico, o prazo vencido impede a confirmação."""
    resgate = _resgatar(cliente_api, cenario)
    sessao.get(ResgateVantagem, resgate["id_transacao"]).valido_ate = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    sessao.commit()

    res = cliente_api.post(
        "/resgates/confirmar", json={"codigo": resgate["codigo"]}, headers=cenario["cab"]["empresa"]
    )

    assert res.status_code == status.HTTP_409_CONFLICT


def test_administrador_estorna_o_envio_e_os_dois_extratos_mostram_o_estorno(
    cliente_api: TestClient, cenario, entrar, criar_administrador, notificador: NotificadorFalso
):
    """O estorno devolve as moedas ao professor, não apaga o envio e aparece nos dois extratos."""
    cab_admin = _admin(entrar, criar_administrador)
    id_envio = cenario["envio"]["id_transacao"]

    res = cliente_api.post(
        f"/operacoes/{id_envio}/estornar", json={"motivo": "Enviado ao aluno errado"}, headers=cab_admin
    )

    assert res.status_code == status.HTTP_200_OK
    assert res.json()["estornada"] is True
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 0
    assert _saldo(cliente_api, cenario["cab"]["professor"]) == 1000
    extrato_aluno = cliente_api.get("/moedas/extrato", headers=cenario["cab"]["aluno"]).json()
    extrato_prof = cliente_api.get("/moedas/extrato", headers=cenario["cab"]["professor"]).json()
    assert [t["valor"] for t in extrato_aluno["transacoes"]] == [-200, 200]
    assert [t["valor"] for t in extrato_prof["transacoes"]] == [200, -200]
    assert extrato_aluno["transacoes"][0]["tipo"] == "ESTORNO"
    assert extrato_aluno["transacoes"][0]["descricao"].startswith("Estorno — De ")
    assert extrato_prof["transacoes"][0]["descricao"].startswith("Estorno — Para ")
    assert len(notificador.estornos) == 1
    linha = next(
        o for o in _historico(cliente_api, cab_admin) if o["id_transacao"] == id_envio
    )
    assert linha["estornada"] is True and linha["pode_estornar"] is False


def test_estorno_do_envio_recusa_quando_o_aluno_ja_gastou_as_moedas(
    cliente_api: TestClient, cenario, entrar, criar_administrador
):
    """Sem saldo para devolver, o estorno é recusado e nenhuma conta muda."""
    cab_admin = _admin(entrar, criar_administrador)
    for _ in range(3):
        _resgatar(cliente_api, cenario)
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 20

    res = cliente_api.post(
        f"/operacoes/{cenario['envio']['id_transacao']}/estornar",
        json={"motivo": "Erro"},
        headers=cab_admin,
    )

    assert res.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "já usou parte das moedas" in res.json()["detalhe"]
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 20
    assert _saldo(cliente_api, cenario["cab"]["professor"]) == 800


def test_envio_nao_e_estornado_duas_vezes_e_estorno_nao_e_estornado(
    cliente_api: TestClient, cenario, entrar, criar_administrador
):
    """O segundo estorno do mesmo envio é conflito; estornar um estorno é recusado."""
    cab_admin = _admin(entrar, criar_administrador)
    caminho = f"/operacoes/{cenario['envio']['id_transacao']}/estornar"

    primeiro = cliente_api.post(caminho, json={"motivo": "Erro"}, headers=cab_admin)
    repetido = cliente_api.post(caminho, json={"motivo": "Erro"}, headers=cab_admin)
    estorno = next(o for o in _historico(cliente_api, cab_admin) if o["tipo"] == "ESTORNO")
    do_estorno = cliente_api.post(
        f"/operacoes/{estorno['id_transacao']}/estornar", json={"motivo": "Erro"}, headers=cab_admin
    )

    assert primeiro.status_code == status.HTTP_200_OK
    assert repetido.status_code == status.HTTP_409_CONFLICT
    assert repetido.json()["detalhe"] == "Esta operação já foi estornada."
    assert do_estorno.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert estorno["pode_estornar"] is False
    assert _saldo(cliente_api, cenario["cab"]["professor"]) == 1000


def test_administrador_estorna_o_resgate_que_ainda_nao_foi_usado(
    cliente_api: TestClient, cenario, entrar, criar_administrador
):
    """Estornar um resgate aguardando é o mesmo que cancelá-lo: as moedas voltam."""
    resgate = _resgatar(cliente_api, cenario)
    cab_admin = _admin(entrar, criar_administrador)

    res = cliente_api.post(
        f"/operacoes/{resgate['id_transacao']}/estornar", json={"motivo": "Vantagem esgotada"}, headers=cab_admin
    )

    assert res.status_code == status.HTTP_200_OK
    assert res.json()["situacao"] == "CANCELADO"
    assert _saldo(cliente_api, cenario["cab"]["aluno"]) == 200


def test_resgate_confirmado_nao_pode_ser_estornado(
    cliente_api: TestClient, cenario, entrar, criar_administrador
):
    """Depois da confirmação, nem o administrador desfaz o resgate."""
    resgate = _resgatar(cliente_api, cenario)
    cliente_api.post(
        "/resgates/confirmar", json={"codigo": resgate["codigo"]}, headers=cenario["cab"]["empresa"]
    )
    cab_admin = _admin(entrar, criar_administrador)

    res = cliente_api.post(
        f"/operacoes/{resgate['id_transacao']}/estornar", json={"motivo": "Tentativa"}, headers=cab_admin
    )

    assert res.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    linha = next(o for o in _historico(cliente_api, cab_admin) if o["id_transacao"] == resgate["id_transacao"])
    assert linha["pode_estornar"] is False and linha["situacao"] == "CONFIRMADO"


def test_so_o_administrador_estorna_e_o_motivo_e_obrigatorio(
    cliente_api: TestClient, cenario, entrar, criar_administrador
):
    """Os demais perfis recebem 403; sem motivo ou com motivo enorme o pedido é recusado."""
    id_envio = cenario["envio"]["id_transacao"]
    caminho = f"/operacoes/{id_envio}/estornar"

    for perfil in ("aluno", "empresa", "professor"):
        res = cliente_api.post(caminho, json={"motivo": "x"}, headers=cenario["cab"][perfil])
        assert res.status_code == status.HTTP_403_FORBIDDEN
    cab_admin = _admin(entrar, criar_administrador)
    assert cliente_api.post(caminho, json={"motivo": "  "}, headers=cab_admin).status_code == 422
    assert cliente_api.post(caminho, json={"motivo": "x" * 501}, headers=cab_admin).status_code == 422
    assert cliente_api.post("/operacoes/9999/estornar", json={"motivo": "x"}, headers=cab_admin).status_code == 404
    assert cliente_api.post(caminho, json={"motivo": "x"}).status_code == status.HTTP_401_UNAUTHORIZED


def test_cada_perfil_ve_so_o_historico_que_lhe_diz_respeito(
    cliente_api: TestClient, cenario, cadastrar_aluno, entrar, criar_administrador
):
    """Aluno e professor veem as próprias operações; a empresa vê resgates; o admin vê tudo."""
    _resgatar(cliente_api, cenario)
    outro = entrar(cadastrar_aluno()["login"])

    aluno = _historico(cliente_api, cenario["cab"]["aluno"])
    professor = _historico(cliente_api, cenario["cab"]["professor"])
    empresa = _historico(cliente_api, cenario["cab"]["empresa"])
    admin = _historico(cliente_api, _admin(entrar, criar_administrador))

    assert {o["tipo"] for o in aluno} == {"ENVIO_MOEDAS", "RESGATE_VANTAGEM"}
    assert [o["tipo"] for o in professor] == ["ENVIO_MOEDAS"]
    assert [o["tipo"] for o in empresa] == ["RESGATE_VANTAGEM"]
    assert len(admin) == 2
    assert _historico(cliente_api, outro) == []
    assert empresa[0]["valor"] == 60 and "código" not in empresa[0]["descricao"]
    assert empresa[0]["descricao"] == f"{cenario['aluno']['nome']} resgatou \"Almoço grátis\""
    assert admin[1]["descricao"].startswith("Professor Teste para ")
    assert [o["solicitante"] for o in admin] == [cenario["aluno"]["nome"], "Professor Teste"]


def test_historico_exige_login(cliente_api: TestClient):
    """Sem token, o histórico não é entregue."""
    assert cliente_api.get("/operacoes").status_code == status.HTTP_401_UNAUTHORIZED
