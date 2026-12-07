"""Evento do sistema: expira os cupons de resgate cujo prazo de validade já passou."""

from app.repository.database import SessionLocal
from app.repository.repositorio_conta import RepositorioConta
from app.repository.repositorio_transacao import RepositorioTransacao
from app.service.servico_email_externo import ServicoEmailExterno
from app.service.servico_operacoes import ServicoOperacoes


def expirar_resgates() -> int:
    """Expira os cupons vencidos e devolve quantos foram expirados."""
    sessao = SessionLocal()
    try:
        servico = ServicoOperacoes(
            RepositorioTransacao(sessao),
            RepositorioConta(sessao),
            ServicoEmailExterno("", 0, "", "", ""),
        )
        expirados = servico.expirar_vencidos()
        sessao.commit()
        print(f"[EXPIRACAO] {expirados} cupom(ns) expirado(s).")
        return expirados
    except Exception:
        sessao.rollback()
        raise
    finally:
        sessao.close()


if __name__ == "__main__":
    expirar_resgates()
