// Leitura das operações do histórico: título, situação, prazo do cupom e filtros.
import type { Operacao, SituacaoResgate } from '../tipos/operacoes';

export type FiltroOperacoes = 'todas' | 'andamento' | 'encerradas' | 'estornos';

const ABERTAS: SituacaoResgate[] = ['SOLICITADO', 'AGUARDANDO_UTILIZACAO'];

// Classes de cor do selo de cada situação do resgate.
export const TOM_DA_SITUACAO: Record<SituacaoResgate, string> = {
  SOLICITADO: 'bg-superficie-2 text-tinta-2',
  AGUARDANDO_UTILIZACAO: 'bg-aviso-fundo text-aviso',
  CONFIRMADO: 'bg-positivo-fundo text-positivo',
  CANCELADO: 'bg-superficie-2 text-tinta-3',
  EXPIRADO: 'bg-negativo-fundo text-negativo',
};

// Nome da operação, para o título da linha.
export function tituloDaOperacao(operacao: Operacao): string {
  if (operacao.tipo === 'ENVIO_MOEDAS') return 'Envio de moedas';
  if (operacao.tipo === 'RESGATE_VANTAGEM') return 'Resgate de vantagem';
  return 'Estorno';
}

// Texto da operação; no estorno, tira o prefixo que o título já diz.
export function descricaoDaOperacao(operacao: Operacao): string {
  return operacao.tipo === 'ESTORNO'
    ? operacao.descricao.replace(/^Estorno — /, '')
    : operacao.descricao;
}

// Diz se o resgate ainda pode ser usado, cancelado ou vencer.
export function estaEmAndamento(operacao: Operacao): boolean {
  return operacao.situacao !== null && ABERTAS.includes(operacao.situacao);
}

// Aplica o filtro escolhido: em andamento (cupons abertos), encerradas ou só os estornos.
export function filtrarOperacoes(operacoes: Operacao[], filtro: FiltroOperacoes): Operacao[] {
  switch (filtro) {
    case 'andamento':
      return operacoes.filter(estaEmAndamento);
    case 'encerradas':
      return operacoes.filter((o) => o.tipo !== 'ESTORNO' && !estaEmAndamento(o));
    case 'estornos':
      return operacoes.filter((o) => o.tipo === 'ESTORNO' || o.estornada);
    default:
      return operacoes;
  }
}

const DATA = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' });

// Escreve o prazo do cupom: até quando vale, ou desde quando venceu.
export function legendaDoPrazo(operacao: Operacao): string | null {
  if (!operacao.valido_ate || operacao.situacao === null) return null;
  const data = new Date(operacao.valido_ate);
  if (Number.isNaN(data.getTime())) return null;
  if (operacao.situacao === 'EXPIRADO') return `Venceu em ${DATA.format(data)}`;
  if (estaEmAndamento(operacao)) return `Válido até ${DATA.format(data)}`;
  return null;
}
