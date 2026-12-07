"""Comando do envio de moedas de um professor a um aluno."""

from datetime import datetime, timezone

from app.model.aluno import Aluno
from app.model.envio_moedas import EnvioMoedas
from app.model.estorno_moedas import EstornoMoedas
from app.model.professor import Professor
from app.model.usuario import Usuario
from app.service.excecoes import DadoInvalido
from app.service.operacoes.comando import Comando


class ComandoEnviarMoedas(Comando):
    """Guarda quem envia, quem recebe e quanto; executa o envio e sabe estorná-lo."""

    def __init__(
        self,
        professor: Professor,
        aluno: Aluno,
        valor: int,
        mensagem: str,
        envio: EnvioMoedas | None = None,
    ):
        """Recebe os participantes e os dados do envio; `envio` só vem quando já foi executado."""
        self.professor = professor
        self.aluno = aluno
        self.valor = valor
        self.mensagem = mensagem
        self.envio = envio

    @classmethod
    def de_envio(cls, envio: EnvioMoedas) -> "ComandoEnviarMoedas":
        """Recria o comando a partir de um envio já gravado, para poder desfazê-lo."""
        return cls(envio.professor, envio.aluno, envio.valor, envio.mensagem, envio)

    def contas_envolvidas(self) -> list[int]:
        """O envio mexe na conta do professor e na do aluno."""
        return [self.professor.id_usuario, self.aluno.id_usuario]

    def executar(self) -> EnvioMoedas:
        """Debita o professor, credita o aluno e cria o registro do envio."""
        self.envio = self.professor.enviar_moedas(self.aluno, self.valor, self.mensagem)
        if self.envio is None:
            saldo = self.professor.conta.saldo if self.professor.conta is not None else 0
            raise DadoInvalido(
                f"Saldo insuficiente: você tem {saldo} moedas e tentou enviar {self.valor}."
            )
        return self.envio

    def desfazer(self, solicitante: Usuario, motivo: str) -> EstornoMoedas:
        """Devolve as moedas ao professor, se o aluno ainda tiver saldo para devolvê-las."""
        conta_aluno, conta_professor = self.aluno.conta, self.professor.conta
        if conta_aluno is None or conta_professor is None:
            raise DadoInvalido("Conta não encontrada.")
        if not conta_aluno.debitar(self.valor):
            raise DadoInvalido(
                f"O aluno {self.aluno.nome} já usou parte das moedas: o saldo dele é "
                f"{conta_aluno.saldo} e o estorno é de {self.valor}."
            )
        conta_professor.creditar(self.valor)
        return EstornoMoedas(
            original=self.envio,
            id_original=self.envio.id_transacao,
            id_aluno=self.aluno.id_usuario,
            id_professor=self.professor.id_usuario,
            id_solicitante=solicitante.id_usuario,
            valor=self.valor,
            motivo=motivo,
            data_hora=datetime.now(timezone.utc),
        )
