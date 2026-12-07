from datetime import datetime, timezone
from typing import ClassVar, TYPE_CHECKING
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.enums import TipoUsuario
from app.model.envio_moedas import EnvioMoedas
from app.model.membro_instituicao import MembroInstituicao
from app.model.transacao import ordenar_por_data_decrescente

if TYPE_CHECKING:
    from app.model.aluno import Aluno
    from app.model.estorno_moedas import EstornoMoedas
    from app.model.transacao import Transacao


class Professor(MembroInstituicao):
    """Modelo da entidade Professor com herança joined."""

    __tablename__ = "professor"

    CREDITO_SEMESTRAL: ClassVar[int] = 1000

    id_usuario: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("usuario.id_usuario", name="fk_professor_usuario", ondelete="CASCADE"),
        primary_key=True,
    )
    departamento: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    __mapper_args__ = {
        "polymorphic_identity": TipoUsuario.PROFESSOR,
    }

    envios_enviados: Mapped[list["EnvioMoedas"]] = relationship(
        "EnvioMoedas",
        foreign_keys="[EnvioMoedas.id_professor]",
        viewonly=True,
    )
    estornos: Mapped[list["EstornoMoedas"]] = relationship(
        "EstornoMoedas",
        foreign_keys="[EstornoMoedas.id_professor]",
        viewonly=True,
    )

    def receber_credito_semestral(self) -> bool:
        """Credita 1000 moedas na conta do professor. Retorna True em sucesso."""
        if self.conta is not None:
            return self.conta.creditar(self.CREDITO_SEMESTRAL)
        return False

    def enviar_moedas(self, aluno: "Aluno", valor: int, mensagem: str) -> EnvioMoedas | None:
        """Transfere moedas da conta do professor para a do aluno e cria o registro do envio.

        O professor é o Criador do EnvioMoedas (registra os próprios envios em envios_enviados e
        tem os dados para inicializá-lo) e o Especialista na Informação do saldo (conhece a conta).
        Devolve None, sem alterar nenhuma conta, quando o saldo não cobre o valor.
        """
        if self.conta is None or aluno.conta is None or not self.conta.debitar(valor):
            return None
        aluno.conta.creditar(valor)
        return EnvioMoedas(
            id_professor=self.id_usuario,
            id_aluno=aluno.id_usuario,
            professor=self,
            aluno=aluno,
            valor=valor,
            mensagem=mensagem,
            data_hora=datetime.now(timezone.utc),
        )

    def extrato(self) -> list["Transacao"]:
        """Devolve os envios e os estornos do professor, do mais recente ao mais antigo."""
        return ordenar_por_data_decrescente([*self.envios_enviados, *self.estornos])
