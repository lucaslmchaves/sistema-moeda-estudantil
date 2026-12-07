"""Comando do resgate de uma vantagem por um aluno."""

from datetime import datetime, timezone

from app.model.aluno import Aluno
from app.model.enums import SituacaoResgate
from app.model.estorno_moedas import EstornoMoedas
from app.model.resgate_vantagem import ResgateVantagem
from app.model.usuario import Usuario
from app.model.vantagem import Vantagem
from app.service.excecoes import DadoInvalido
from app.service.operacoes.comando import Comando


class ComandoResgatarVantagem(Comando):
    """Guarda o aluno, a vantagem e o código; executa o resgate e sabe cancelá-lo."""

    def __init__(
        self,
        aluno: Aluno,
        vantagem: Vantagem,
        codigo: str,
        resgate: ResgateVantagem | None = None,
    ):
        """Recebe o aluno, a vantagem e o código; `resgate` só vem quando já foi executado."""
        self.aluno = aluno
        self.vantagem = vantagem
        self.codigo = codigo
        self.resgate = resgate

    @classmethod
    def de_resgate(cls, resgate: ResgateVantagem) -> "ComandoResgatarVantagem":
        """Recria o comando a partir de um resgate já gravado, para poder cancelá-lo."""
        return cls(resgate.aluno, resgate.vantagem, resgate.codigo, resgate)

    def contas_envolvidas(self) -> list[int]:
        """O resgate só mexe na conta do aluno."""
        return [self.aluno.id_usuario]

    def executar(self) -> ResgateVantagem:
        """Desconta o custo do saldo do aluno e cria o resgate no estado Solicitado."""
        conta = self.aluno.conta
        if conta is None or not conta.debitar(self.vantagem.custo):
            saldo = conta.saldo if conta is not None else 0
            raise DadoInvalido(
                f"Saldo insuficiente: você tem {saldo} moedas "
                f"e a vantagem custa {self.vantagem.custo}."
            )
        self.resgate = ResgateVantagem(
            id_aluno=self.aluno.id_usuario,
            id_vantagem=self.vantagem.id_vantagem,
            aluno=self.aluno,
            vantagem=self.vantagem,
            valor=self.vantagem.custo,
            codigo=self.codigo,
            situacao=SituacaoResgate.SOLICITADO,
            data_hora=datetime.now(timezone.utc),
        )
        return self.resgate

    def desfazer(self, solicitante: Usuario, motivo: str) -> EstornoMoedas:
        """Cancela o resgate pelo seu estado e devolve as moedas ao aluno."""
        conta = self.aluno.conta
        if conta is None:
            raise DadoInvalido("Conta não encontrada.")
        self.resgate.cancelar()
        conta.creditar(self.resgate.valor)
        return EstornoMoedas(
            original=self.resgate,
            id_original=self.resgate.id_transacao,
            id_aluno=self.aluno.id_usuario,
            id_professor=None,
            id_solicitante=solicitante.id_usuario,
            valor=self.resgate.valor,
            motivo=motivo,
            data_hora=datetime.now(timezone.utc),
        )
