import enum


class TipoUsuario(str, enum.Enum):
    """Tipos de usuário suportados no sistema."""
    ALUNO = "ALUNO"
    PROFESSOR = "PROFESSOR"
    EMPRESA_PARCEIRA = "EMPRESA_PARCEIRA"
    ADMINISTRADOR = "ADMINISTRADOR"


class TipoTransacao(str, enum.Enum):
    """Tipos de transação financeira no sistema."""
    ENVIO_MOEDAS = "ENVIO_MOEDAS"
    RESGATE_VANTAGEM = "RESGATE_VANTAGEM"
    ESTORNO = "ESTORNO"


class SituacaoResgate(str, enum.Enum):
    """Situações do ciclo de vida de um resgate de vantagem."""
    SOLICITADO = "SOLICITADO"
    AGUARDANDO_UTILIZACAO = "AGUARDANDO_UTILIZACAO"
    CONFIRMADO = "CONFIRMADO"
    CANCELADO = "CANCELADO"
    EXPIRADO = "EXPIRADO"
