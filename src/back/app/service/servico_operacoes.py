"""Serviço das operações já feitas: histórico, cancelamento, estorno e confirmação de resgates."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

from app.model.enums import TipoTransacao, TipoUsuario
from app.model.envio_moedas import EnvioMoedas
from app.model.resgate_vantagem import ResgateVantagem
from app.model.transacao import Transacao
from app.model.usuario import Usuario
from app.repository.interfaces import IRepositorioConta, IRepositorioTransacao
from app.service.excecoes import AcessoNegado, Conflito, DadoInvalido, NaoEncontrado
from app.service.notificador_email import NotificadorEmail
from app.service.operacoes.comando import Comando
from app.service.operacoes.comando_enviar_moedas import ComandoEnviarMoedas
from app.service.operacoes.comando_resgatar_vantagem import ComandoResgatarVantagem
from app.service.operacoes.executor import ExecutorDeComandos
from app.service.regras_cadastro import exigir_texto

MOTIVO_TAMANHO_MAXIMO = 500

# Cada tipo de transação sabe qual comando a desfaz; um estorno não tem comando, pois é final.
COMANDOS_POR_TIPO: dict[TipoTransacao, Callable[[Transacao], Comando]] = {
    TipoTransacao.ENVIO_MOEDAS: ComandoEnviarMoedas.de_envio,
    TipoTransacao.RESGATE_VANTAGEM: ComandoResgatarVantagem.de_resgate,
}


@dataclass(frozen=True)
class Operacao:
    """Uma linha do histórico: a transação e o que o usuário que consulta pode fazer com ela."""

    transacao: Transacao
    estornada: bool
    pode_cancelar: bool
    pode_estornar: bool


class ServicoOperacoes:
    """Consulta o histórico e desfaz operações pelos comandos, sem apagar o que foi registrado."""

    def __init__(
        self,
        repo_transacao: IRepositorioTransacao,
        repo_conta: IRepositorioConta,
        notificador: NotificadorEmail,
    ):
        """Recebe os repositórios e o notificador por interface."""
        self.repo_transacao = repo_transacao
        self.notificador = notificador
        self.executor = ExecutorDeComandos(repo_transacao, repo_conta)

    def listar_historico(self, usuario: Usuario) -> list[Operacao]:
        """Devolve as operações que o usuário pode ver, da mais recente para a mais antiga."""
        self.expirar_vencidos()
        transacoes = self._transacoes_do(usuario)
        estornadas = self.repo_transacao.ids_estornados([t.id_transacao for t in transacoes])
        return [self._descrever(t, usuario, t.id_transacao in estornadas) for t in transacoes]

    def confirmar_resgate(self, id_empresa: int, codigo: object) -> Operacao:
        """A empresa confere o código do cupom e confirma a utilização do resgate."""
        texto = exigir_texto("código", codigo).upper()
        self.expirar_vencidos()
        resgate = self.repo_transacao.buscar_resgate_por_codigo(texto)
        if resgate is None or resgate.vantagem.id_empresa != id_empresa:
            raise NaoEncontrado("Nenhum resgate da sua empresa tem este código.")
        resgate.confirmar()
        empresa = resgate.vantagem.empresa
        return self._descrever(resgate, empresa, estornada=False)

    def cancelar_resgate(self, usuario: Usuario, id_transacao: int) -> Operacao:
        """O aluno ou a empresa cancela um resgate que ainda não foi utilizado."""
        self.expirar_vencidos()
        resgate = self.repo_transacao.buscar_por_id(id_transacao, para_atualizar=True)
        if not isinstance(resgate, ResgateVantagem):
            raise NaoEncontrado("Resgate não encontrado.")
        if usuario.id_usuario not in (resgate.id_aluno, resgate.vantagem.id_empresa):
            raise AcessoNegado("Você só pode cancelar os seus próprios resgates.")
        quem = "pela empresa parceira" if usuario.tipo_usuario == TipoUsuario.EMPRESA_PARCEIRA else "pelo aluno"
        self._desfazer(resgate, usuario, f"Cancelado {quem}.")
        return self._descrever(resgate, usuario, estornada=True)

    def estornar(self, administrador: Usuario, id_transacao: int, motivo: object) -> Operacao:
        """O administrador estorna uma operação, que continua no histórico junto com o estorno."""
        texto = exigir_texto("motivo", motivo)
        if len(texto) > MOTIVO_TAMANHO_MAXIMO:
            raise DadoInvalido(f"O motivo deve ter no máximo {MOTIVO_TAMANHO_MAXIMO} caracteres.")
        self.expirar_vencidos()
        transacao = self.repo_transacao.buscar_por_id(id_transacao, para_atualizar=True)
        if transacao is None:
            raise NaoEncontrado("Operação não encontrada.")
        self._desfazer(transacao, administrador, texto)
        return self._descrever(transacao, administrador, estornada=True)

    def expirar_vencidos(self) -> int:
        """Marca como expirados os cupons que passaram do prazo; devolve quantos mudaram."""
        vencidos = self.repo_transacao.listar_resgates_vencidos(datetime.now(timezone.utc))
        for resgate in vencidos:
            resgate.expirar()
        return len(vencidos)

    def _desfazer(self, transacao: Transacao, solicitante: Usuario, motivo: str) -> None:
        """Monta o comando da operação e o desfaz, recusando o que já foi estornado ou é final."""
        criar_comando = COMANDOS_POR_TIPO.get(transacao.tipo_transacao)
        if criar_comando is None:
            raise DadoInvalido("Um estorno não pode ser estornado.")
        if self.repo_transacao.ids_estornados([transacao.id_transacao]):
            raise Conflito("Esta operação já foi estornada.")
        if not transacao.pode_ser_desfeita():
            raise DadoInvalido("Esta operação não pode mais ser desfeita.")
        estorno = self.executor.desfazer(criar_comando(transacao), solicitante, motivo)
        self.notificador.notificar_estorno(estorno)

    def _transacoes_do(self, usuario: Usuario) -> list[Transacao]:
        """Escolhe as transações visíveis pelo perfil: cada um vê só o que lhe diz respeito."""
        if usuario.tipo_usuario == TipoUsuario.ALUNO:
            return self.repo_transacao.listar_do_aluno(usuario.id_usuario)
        if usuario.tipo_usuario == TipoUsuario.PROFESSOR:
            return self.repo_transacao.listar_do_professor(usuario.id_usuario)
        if usuario.tipo_usuario == TipoUsuario.EMPRESA_PARCEIRA:
            return self.repo_transacao.listar_da_empresa(usuario.id_usuario)
        return self.repo_transacao.listar_todas()

    def _descrever(self, transacao: Transacao, usuario: Usuario, estornada: bool) -> Operacao:
        """Calcula o que o usuário pode fazer com a operação."""
        administrador = usuario.tipo_usuario == TipoUsuario.ADMINISTRADOR
        desfazivel = not estornada and transacao.pode_ser_desfeita()
        return Operacao(
            transacao=transacao,
            estornada=estornada,
            pode_cancelar=desfazivel and transacao.pode_ser_cancelada_por(usuario.id_usuario),
            pode_estornar=desfazivel and administrador,
        )
