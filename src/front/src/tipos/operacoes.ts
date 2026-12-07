// Tipos do histórico de operações, do ciclo de vida do resgate e do estorno.
import type { TipoTransacao } from './moedas';

export type SituacaoResgate =
  'SOLICITADO' | 'AGUARDANDO_UTILIZACAO' | 'CONFIRMADO' | 'CANCELADO' | 'EXPIRADO';

// Uma linha do histórico, já do ponto de vista de quem consulta.
export interface Operacao {
  id_transacao: number;
  tipo: TipoTransacao;
  data_hora: string;
  valor: number;
  descricao: string;
  solicitante: string | null;
  situacao: SituacaoResgate | null;
  situacao_rotulo: string | null;
  valido_ate: string | null;
  estornada: boolean;
  id_original: number | null;
  motivo: string | null;
  pode_cancelar: boolean;
  pode_estornar: boolean;
}
