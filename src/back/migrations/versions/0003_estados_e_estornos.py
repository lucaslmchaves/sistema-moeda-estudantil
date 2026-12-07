"""Situação do resgate, solicitante das operações, estornos e perfil de administrador."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_estados_e_estornos"
down_revision: Union[str, None] = "0002_foto_vantagem"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SITUACOES = ("SOLICITADO", "AGUARDANDO_UTILIZACAO", "CONFIRMADO", "CANCELADO", "EXPIRADO")
situacao_enum = postgresql.ENUM(*SITUACOES, name="situacao_resgate_enum", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()

    # Novos valores dos enums existentes; precisam ser confirmados antes de qualquer uso.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE tipo_usuario_enum ADD VALUE IF NOT EXISTS 'ADMINISTRADOR'")
        op.execute("ALTER TYPE tipo_transacao_enum ADD VALUE IF NOT EXISTS 'ESTORNO'")
    sa.Enum(*SITUACOES, name="situacao_resgate_enum").create(bind, checkfirst=True)

    # Resgates já feitos ficam aguardando utilização, com 30 dias de validade a partir do resgate.
    op.add_column(
        "resgate_vantagem",
        sa.Column(
            "situacao",
            situacao_enum,
            server_default="AGUARDANDO_UTILIZACAO",
            nullable=False,
        ),
    )
    op.alter_column("resgate_vantagem", "situacao", server_default=None)
    op.add_column(
        "resgate_vantagem", sa.Column("valido_ate", sa.DateTime(timezone=True), nullable=True)
    )
    op.execute(
        "UPDATE resgate_vantagem SET valido_ate = transacao.data_hora + INTERVAL '30 days' "
        "FROM transacao WHERE transacao.id_transacao = resgate_vantagem.id_transacao"
    )

    # Quem pediu cada operação; as antigas ficam com o professor ou o aluno que as fez.
    op.add_column("transacao", sa.Column("id_solicitante", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_transacao_solicitante", "transacao", "usuario", ["id_solicitante"], ["id_usuario"]
    )
    op.execute(
        "UPDATE transacao SET id_solicitante = envio_moedas.id_professor "
        "FROM envio_moedas WHERE envio_moedas.id_transacao = transacao.id_transacao"
    )
    op.execute(
        "UPDATE transacao SET id_solicitante = resgate_vantagem.id_aluno "
        "FROM resgate_vantagem WHERE resgate_vantagem.id_transacao = transacao.id_transacao"
    )

    op.create_table(
        "administrador",
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=150), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_usuario"], ["usuario.id_usuario"],
            name="fk_administrador_usuario", ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id_usuario", name="pk_administrador"),
    )

    op.create_table(
        "estorno_moedas",
        sa.Column("id_transacao", sa.Integer(), nullable=False),
        sa.Column("id_original", sa.Integer(), nullable=False),
        sa.Column("id_aluno", sa.Integer(), nullable=False),
        sa.Column("id_professor", sa.Integer(), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_transacao"], ["transacao.id_transacao"],
            name="fk_estorno_moedas_transacao", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["id_original"], ["transacao.id_transacao"], name="fk_estorno_moedas_original"
        ),
        sa.ForeignKeyConstraint(
            ["id_aluno"], ["aluno.id_usuario"], name="fk_estorno_moedas_aluno"
        ),
        sa.ForeignKeyConstraint(
            ["id_professor"], ["professor.id_usuario"], name="fk_estorno_moedas_professor"
        ),
        sa.PrimaryKeyConstraint("id_transacao", name="pk_estorno_moedas"),
        sa.UniqueConstraint("id_original", name="uq_estorno_moedas_id_original"),
    )
    op.create_index("ix_estorno_moedas_id_aluno", "estorno_moedas", ["id_aluno"])
    op.create_index("ix_estorno_moedas_id_professor", "estorno_moedas", ["id_professor"])


def downgrade() -> None:
    op.drop_index("ix_estorno_moedas_id_professor", table_name="estorno_moedas")
    op.drop_index("ix_estorno_moedas_id_aluno", table_name="estorno_moedas")
    op.drop_table("estorno_moedas")
    op.drop_table("administrador")
    op.drop_constraint("fk_transacao_solicitante", "transacao", type_="foreignkey")
    op.drop_column("transacao", "id_solicitante")
    op.drop_column("resgate_vantagem", "valido_ate")
    op.drop_column("resgate_vantagem", "situacao")
    sa.Enum(name="situacao_resgate_enum").drop(op.get_bind(), checkfirst=True)
    # Os valores ADMINISTRADOR e ESTORNO ficam nos enums: o PostgreSQL não permite removê-los.
