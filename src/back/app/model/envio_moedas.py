from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.enums import TipoTransacao
from app.model.transacao import Transacao


class EnvioMoedas(Transacao):
    """Modelo da entidade Envio de Moedas com herança joined de Transacao."""

    __tablename__ = "envio_moedas"
    __table_args__ = (
        CheckConstraint("length(mensagem) > 0", name="ck_envio_moedas_mensagem_nao_vazia"),
        Index("ix_envio_moedas_id_professor", "id_professor"),
        Index("ix_envio_moedas_id_aluno", "id_aluno"),
    )

    id_transacao: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("transacao.id_transacao", name="fk_envio_moedas_transacao", ondelete="CASCADE"),
        primary_key=True,
    )
    id_professor: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("professor.id_usuario", name="fk_envio_moedas_professor"),
        nullable=False,
    )
    id_aluno: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("aluno.id_usuario", name="fk_envio_moedas_aluno"),
        nullable=False,
    )
    mensagem: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    __mapper_args__ = {
        "polymorphic_identity": TipoTransacao.ENVIO_MOEDAS,
    }

    professor = relationship("Professor", foreign_keys=[id_professor])
    aluno = relationship("Aluno", foreign_keys=[id_aluno])

    def pode_ser_desfeita(self) -> bool:
        """O envio já vale na hora: só o administrador o estorna, e ele não é cancelável."""
        return True

    def valor_para(self, id_usuario: int) -> int:
        """Sai da conta do professor que enviou e entra na do aluno que recebeu."""
        return -self.valor if id_usuario == self.id_professor else self.valor

    def descricao_para(self, id_usuario: int) -> str:
        """O professor vê para quem enviou; o aluno vê quem o reconheceu; os demais veem os dois."""
        if id_usuario == self.id_professor:
            return f"Para {self.aluno.nome}: {self.mensagem}"
        if id_usuario == self.id_aluno:
            return f"De {self.professor.nome}: {self.mensagem}"
        return f"{self.professor.nome} para {self.aluno.nome}: {self.mensagem}"
