// Testes do cliente HTTP das operações: caminho, método e corpo enviados.
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { requisicao } from '../../src/api/cliente';
import {
  cancelarResgate,
  confirmarResgate,
  estornarOperacao,
  listarOperacoes,
} from '../../src/api/operacoes';

vi.mock('../../src/api/cliente');

describe('cliente das operações', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(requisicao).mockResolvedValue(null);
  });

  it('lista o histórico', async () => {
    await listarOperacoes();

    expect(requisicao).toHaveBeenCalledWith('/operacoes');
  });

  it('cancela o resgate pelo número da operação', async () => {
    await cancelarResgate(12);

    expect(requisicao).toHaveBeenCalledWith('/operacoes/12/cancelar', { method: 'POST' });
  });

  it('estorna com o motivo sem espaços nas pontas', async () => {
    await estornarOperacao(5, '  Enviado ao aluno errado ');

    expect(requisicao).toHaveBeenCalledWith('/operacoes/5/estornar', {
      method: 'POST',
      body: JSON.stringify({ motivo: 'Enviado ao aluno errado' }),
    });
  });

  it('confirma o cupom com o código sem espaços nas pontas', async () => {
    await confirmarResgate(' 4LG4BGTD ');

    expect(requisicao).toHaveBeenCalledWith('/resgates/confirmar', {
      method: 'POST',
      body: JSON.stringify({ codigo: '4LG4BGTD' }),
    });
  });
});
