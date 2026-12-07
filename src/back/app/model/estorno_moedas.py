from sqlalchemy import ForeignKey, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.enums import TipoTransacao
from app.model.transacao import Transacao

PREFIXO_DA_DESCRICAO = "Estorno — "


class EstornoMoedas(Transacao):
    """Operação compensatória que desfaz outra sem apagá-la: a original fica guardada e ligada."""

    __tablename__ = "estorno_moedas"
    __table_args__ = (
        Index("ix_estorno_moedas_id_aluno", "id_aluno"),
        Index("ix_estorno_moedas_id_professor", "id_professor"),
    )

    id_transacao: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("transacao.id_transacao", name="fk_estorno_moedas_transacao", ondelete="CASCADE"),
        primary_key=True,
    )
    id_original: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("transacao.id_transacao", name="fk_estorno_moedas_original"),
        unique=True,
        nullable=False,
    )
    id_aluno: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("aluno.id_usuario", name="fk_estorno_moedas_aluno"),
        nullable=False,
    )
    id_professor: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("professor.id_usuario", name="fk_estorno_moedas_professor"),
        nullable=True,
    )
    motivo: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    __mapper_args__ = {
        "polymorphic_identity": TipoTransacao.ESTORNO,
        "inherit_condition": id_transacao == Transacao.id_transacao,
    }

    original = relationship(
        "Transacao",
        foreign_keys=[id_original],
        primaryjoin="EstornoMoedas.id_original == Transacao.id_transacao",
    )
    aluno = relationship("Aluno", foreign_keys=[id_aluno])
    professor = relationship("Professor", foreign_keys=[id_professor])

    def valor_para(self, id_usuario: int) -> int:
        """Cada envolvido vê o contrário do que viu na operação original."""
        return -self.original.valor_para(id_usuario)

    def descricao_para(self, id_usuario: int) -> str:
        """Repete a descrição da operação original, marcada como estorno."""
        return f"{PREFIXO_DA_DESCRICAO}{self.original.descricao_para(id_usuario)}"
