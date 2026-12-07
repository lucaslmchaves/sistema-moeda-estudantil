"""Executor dos comandos (invocador do padrão Command): aplica, desfaz e registra cada operação."""

from app.model.estorno_moedas import EstornoMoedas
from app.model.transacao import Transacao
from app.model.usuario import Usuario
from app.repository.interfaces import IRepositorioConta, IRepositorioTransacao
from app.service.excecoes import NaoEncontrado
from app.service.operacoes.comando import Comando


class ExecutorDeComandos:
    """Roda os comandos e grava no histórico quem pediu cada operação."""

    def __init__(self, repo_transacao: IRepositorioTransacao, repo_conta: IRepositorioConta):
        """Recebe os repositórios por interface; o executor não conhece nenhum comando concreto."""
        self.repo_transacao = repo_transacao
        self.repo_conta = repo_conta

    def executar(self, comando: Comando, id_solicitante: int) -> Transacao:
        """Executa o comando e registra a transação, com o solicitante, no histórico."""
        transacao = comando.executar()
        transacao.id_solicitante = id_solicitante
        return self.repo_transacao.salvar(transacao)

    def desfazer(self, comando: Comando, solicitante: Usuario, motivo: str) -> EstornoMoedas:
        """Trava as contas, desfaz o comando e registra o estorno ligado à operação original."""
        for id_usuario in sorted(set(comando.contas_envolvidas())):
            if self.repo_conta.buscar_por_usuario(id_usuario, para_atualizar=True) is None:
                raise NaoEncontrado("Conta não encontrada.")
        estorno = comando.desfazer(solicitante, motivo)
        return self.repo_transacao.salvar(estorno)
