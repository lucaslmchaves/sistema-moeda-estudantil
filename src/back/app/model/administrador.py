from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.model.enums import TipoUsuario
from app.model.usuario import Usuario


class Administrador(Usuario):
    """Modelo da entidade Administrador, que estorna operações do sistema, com herança joined."""

    __tablename__ = "administrador"

    id_usuario: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("usuario.id_usuario", name="fk_administrador_usuario", ondelete="CASCADE"),
        primary_key=True,
    )
    nome: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    __mapper_args__ = {
        "polymorphic_identity": TipoUsuario.ADMINISTRADOR,
    }
