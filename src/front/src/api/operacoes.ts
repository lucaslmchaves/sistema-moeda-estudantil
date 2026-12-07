// Cliente HTTP do histórico de operações, do cancelamento, do estorno e da confirmação do cupom.
import { requisicao } from './cliente';
import type { Operacao } from '../tipos/operacoes';

// Lista as operações que o usuário logado pode ver, da mais recente para a mais antiga.
export async function listarOperacoes(): Promise<Operacao[]> {
  return requisicao<Operacao[]>('/operacoes');
}

// Cancela um resgate que ainda não foi utilizado; as moedas voltam ao aluno.
export async function cancelarResgate(idTransacao: number): Promise<Operacao> {
  return requisicao<Operacao>(`/operacoes/${idTransacao}/cancelar`, { method: 'POST' });
}

// O administrador estorna uma operação, informando o motivo.
export async function estornarOperacao(idTransacao: number, motivo: string): Promise<Operacao> {
  return requisicao<Operacao>(`/operacoes/${idTransacao}/estornar`, {
    method: 'POST',
    body: JSON.stringify({ motivo: motivo.trim() }),
  });
}

// A empresa confirma a utilização do cupom pelo código que o aluno apresentou.
export async function confirmarResgate(codigo: string): Promise<Operacao> {
  return requisicao<Operacao>('/resgates/confirmar', {
    method: 'POST',
    body: JSON.stringify({ codigo: codigo.trim() }),
  });
}
