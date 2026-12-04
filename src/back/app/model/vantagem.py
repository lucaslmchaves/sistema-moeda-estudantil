from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.base import Base


class Vantagem(Base):
    """Modelo da entidade Vantagem oferecida por empresa parceira."""

    __tablename__ = "vantagem"
    __table_args__ = (
        CheckConstraint("custo > 0", name="ck_vantagem_custo_positivo"),
        Index("ix_vantagem_id_empresa", "id_empresa"),
    )

    id_vantagem: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    id_empresa: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "empresa_parceira.id_usuario", name="fk_vantagem_empresa_parceira", ondelete="CASCADE"
        ),
        nullable=False,
    )
    descricao: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    foto: Mapped[str] = mapped_column(
        String(500), nullable=False
    )
    custo: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    deletado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    empresa = relationship("EmpresaParceira", back_populates="vantagens")

    def pertence_a(self, id_empresa: int) -> bool:
        """Diz se a vantagem foi cadastrada pela empresa informada."""
        return self.id_empresa == id_empresa

    def excluir(self) -> None:
        """Aplica a exclusão lógica: a vantagem sai do catálogo e os resgates já feitos ficam.

        A regra de como uma vantagem deixa de valer pertence à própria vantagem, que tem o dado
        (deletado_em); o repositório só grava o estado (GRASP Especialista na Informação).
        """
        self.deletado_em = datetime.now(timezone.utc)
