"""Repositório de persistência das transações de moedas."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.model.enums import SituacaoResgate
from app.model.envio_moedas import EnvioMoedas
from app.model.estorno_moedas import EstornoMoedas
from app.model.resgate_vantagem import ResgateVantagem
from app.model.transacao import Transacao, ordenar_por_data_decrescente
from app.model.vantagem import Vantagem
from app.repository.interfaces import IRepositorioTransacao


class RepositorioTransacao(IRepositorioTransacao):
    """Grava e consulta envios de moedas, resgates de vantagens e estornos por meio do ORM."""

    def __init__(self, sessao: Session):
        """Recebe a sessão do banco usada em todas as operações."""
        self.sessao = sessao

    def salvar(self, transacao: Transacao) -> Transacao:
        """Salva a transação na base de dados."""
        self.sessao.add(transacao)
        self.sessao.flush()
        return transacao

    def codigo_existe(self, codigo: str) -> bool:
        """Confere se algum resgate já usa o código."""
        consulta = select(ResgateVantagem.id_transacao).where(ResgateVantagem.codigo == codigo)
        return self.sessao.execute(consulta).first() is not None

    def buscar_por_id(self, id_transacao: int, para_atualizar: bool = False) -> Transacao | None:
        """Busca a transação; para atualizar, trava a linha até o fim da transação."""
        consulta = select(Transacao).where(Transacao.id_transacao == id_transacao)
        if para_atualizar:
            consulta = consulta.with_for_update(of=Transacao)
        return self.sessao.execute(consulta).scalar_one_or_none()

    def buscar_resgate_por_codigo(self, codigo: str) -> ResgateVantagem | None:
        """Busca o resgate pelo código do cupom, travando a linha para a confirmação."""
        consulta = select(ResgateVantagem).where(ResgateVantagem.codigo == codigo)
        return self.sessao.execute(consulta.with_for_update(of=ResgateVantagem)).scalar_one_or_none()

    def listar_do_aluno(self, id_aluno: int) -> list[Transacao]:
        """Junta envios recebidos, resgates e estornos do aluno, do mais recente ao mais antigo."""
        consultas = (
            select(EnvioMoedas).where(EnvioMoedas.id_aluno == id_aluno),
            select(ResgateVantagem).where(ResgateVantagem.id_aluno == id_aluno),
            select(EstornoMoedas).where(EstornoMoedas.id_aluno == id_aluno),
        )
        return self._juntar(consultas)

    def listar_do_professor(self, id_professor: int) -> list[Transacao]:
        """Junta os envios e os estornos do professor, do mais recente ao mais antigo."""
        consultas = (
            select(EnvioMoedas).where(EnvioMoedas.id_professor == id_professor),
            select(EstornoMoedas).where(EstornoMoedas.id_professor == id_professor),
        )
        return self._juntar(consultas)

    def listar_da_empresa(self, id_empresa: int) -> list[Transacao]:
        """Lista os resgates das vantagens da empresa, do mais recente ao mais antigo."""
        consulta = (
            select(ResgateVantagem)
            .join(Vantagem, Vantagem.id_vantagem == ResgateVantagem.id_vantagem)
            .where(Vantagem.id_empresa == id_empresa)
        )
        return self._juntar((consulta,))

    def listar_todas(self) -> list[Transacao]:
        """Lista todas as transações, do mais recente ao mais antigo."""
        consultas = (select(EnvioMoedas), select(ResgateVantagem), select(EstornoMoedas))
        return self._juntar(consultas)

    def listar_resgates_vencidos(self, agora: datetime) -> list[ResgateVantagem]:
        """Busca, com trava, os resgates aguardando utilização com o prazo vencido."""
        self.sessao.flush()  # grava as expirações pendentes, para o mesmo cupom não voltar na busca
        consulta = (
            select(ResgateVantagem)
            .where(
                ResgateVantagem.situacao == SituacaoResgate.AGUARDANDO_UTILIZACAO,
                ResgateVantagem.valido_ate < agora,
            )
            .with_for_update(of=ResgateVantagem)
        )
        return list(self.sessao.execute(consulta).scalars())

    def ids_estornados(self, ids: list[int]) -> set[int]:
        """Devolve os ids, entre os informados, que já têm um estorno registrado."""
        if not ids:
            return set()
        consulta = select(EstornoMoedas.id_original).where(EstornoMoedas.id_original.in_(ids))
        return set(self.sessao.execute(consulta).scalars())

    def _juntar(self, consultas: tuple) -> list[Transacao]:
        """Executa as consultas e devolve tudo junto, da transação mais recente à mais antiga."""
        juntas: list[Transacao] = []
        for consulta in consultas:
            juntas.extend(self.sessao.execute(consulta).scalars())
        return ordenar_por_data_decrescente(juntas)
