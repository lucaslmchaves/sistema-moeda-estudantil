from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.base import Base
from app.model.enums import TipoTransacao


class Transacao(Base):
    """Modelo base de Transação com herança joined."""

    __tablename__ = "transacao"
    __table_args__ = (
        CheckConstraint("valor > 0", name="ck_transacao_valor_positivo"),
    )

    id_transacao: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    tipo_transacao: Mapped[TipoTransacao] = mapped_column(
        Enum(TipoTransacao, name="tipo_transacao_enum"),
        nullable=False,
    )
    data_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    valor: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    id_solicitante: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.id_usuario", name="fk_transacao_solicitante"),
        nullable=True,
    )

    __mapper_args__ = {
        "polymorphic_on": tipo_transacao,
    }

    solicitante = relationship("Usuario", foreign_keys=[id_solicitante])

    def valor_para(self, id_usuario: int) -> int:
        """Valor visto pelo usuário no extrato: positivo quando entra, negativo quando sai."""
        raise NotImplementedError("Cada tipo de transação define o próprio valor no extrato.")

    def descricao_para(self, id_usuario: int) -> str:
        """Texto da linha do extrato do ponto de vista do usuário."""
        raise NotImplementedError("Cada tipo de transação define a própria descrição no extrato.")

    def pode_ser_desfeita(self) -> bool:
        """Diz se a operação ainda pode ser desfeita por um estorno; por padrão, não pode."""
        return False

    def pode_ser_cancelada_por(self, id_usuario: int) -> bool:
        """Diz se o usuário pode pedir o cancelamento da operação que ainda não valeu."""
        return False


def ordenar_por_data_decrescente(transacoes: list[Transacao]) -> list[Transacao]:
    """Ordena as transações da mais recente para a mais antiga."""
    sem_data = datetime.min.replace(tzinfo=timezone.utc)
    return sorted(transacoes, key=lambda t: t.data_hora or sem_data, reverse=True)
