from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.enums import SituacaoResgate, TipoTransacao
from app.model.situacao_resgate import ESTADOS, EstadoDoResgate
from app.model.transacao import Transacao


class ResgateVantagem(Transacao):
    """Modelo da entidade Resgate de Vantagem com herança joined de Transacao.

    O resgate é o contexto do padrão State: guarda a situação em que está e entrega a decisão
    de cada transição ao objeto de estado correspondente.
    """

    __tablename__ = "resgate_vantagem"
    __table_args__ = (
        Index("ix_resgate_vantagem_id_aluno", "id_aluno"),
    )

    id_transacao: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "transacao.id_transacao", name="fk_resgate_vantagem_transacao", ondelete="CASCADE"
        ),
        primary_key=True,
    )
    id_aluno: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("aluno.id_usuario", name="fk_resgate_vantagem_aluno"),
        nullable=False,
    )
    id_vantagem: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vantagem.id_vantagem", name="fk_resgate_vantagem_vantagem"),
        nullable=False,
    )
    codigo: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False
    )
    situacao: Mapped[SituacaoResgate] = mapped_column(
        Enum(SituacaoResgate, name="situacao_resgate_enum"),
        default=SituacaoResgate.SOLICITADO,
        nullable=False,
    )
    valido_ate: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __mapper_args__ = {
        "polymorphic_identity": TipoTransacao.RESGATE_VANTAGEM,
    }

    aluno = relationship("Aluno", foreign_keys=[id_aluno])
    vantagem = relationship("Vantagem", foreign_keys=[id_vantagem])

    @property
    def estado(self) -> EstadoDoResgate:
        """Objeto de estado que corresponde à situação gravada."""
        return ESTADOS[self.situacao or SituacaoResgate.SOLICITADO]

    def disponibilizar(self, agora: datetime | None = None) -> None:
        """Libera o cupom já enviado, passando a aguardar a utilização."""
        self.estado.disponibilizar(self, agora or datetime.now(timezone.utc))

    def confirmar(self, agora: datetime | None = None) -> None:
        """Confirma a utilização do cupom pela empresa."""
        self.estado.confirmar(self, agora or datetime.now(timezone.utc))

    def cancelar(self) -> None:
        """Cancela o resgate que ainda não foi utilizado."""
        self.estado.cancelar(self)

    def expirar(self) -> None:
        """Expira o cupom que passou do prazo sem ser utilizado."""
        self.estado.expirar(self)

    def vencido(self, agora: datetime | None = None) -> bool:
        """Diz se o prazo de validade do cupom já passou."""
        if self.valido_ate is None:
            return False
        limite = self.valido_ate
        if limite.tzinfo is None:
            limite = limite.replace(tzinfo=timezone.utc)
        return limite < (agora or datetime.now(timezone.utc))

    def pode_ser_desfeita(self) -> bool:
        """O resgate só pode ser desfeito enquanto o cupom não foi utilizado, vencido ou cancelado."""
        return self.estado.pode_ser_desfeito

    def pode_ser_cancelada_por(self, id_usuario: int) -> bool:
        """O aluno que resgatou e a empresa dona da vantagem podem cancelar antes do uso."""
        dono = id_usuario in (self.id_aluno, self.vantagem.id_empresa)
        return dono and self.estado.pode_ser_desfeito

    def valor_para(self, id_usuario: int) -> int:
        """O resgate sempre sai do saldo do aluno."""
        return -self.valor

    def descricao_para(self, id_usuario: int) -> str:
        """O aluno vê a vantagem e o código do cupom; a empresa vê quem resgatou, sem o código."""
        if id_usuario == self.vantagem.id_empresa:
            return f"{self.aluno.nome} resgatou \"{self.vantagem.descricao}\""
        return f"Resgate de \"{self.vantagem.descricao}\" (código {self.codigo})"
