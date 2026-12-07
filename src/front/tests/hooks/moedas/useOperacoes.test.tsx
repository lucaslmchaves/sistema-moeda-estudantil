// @vitest-environment jsdom
// Testes do hook do histórico, com a API simulada.
import { act, renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  cancelarResgate,
  confirmarResgate,
  estornarOperacao,
  listarOperacoes,
} from '../../../src/api/operacoes';
import { useOperacoes } from '../../../src/hooks/moedas/useOperacoes';
import type { Operacao } from '../../../src/tipos/operacoes';

vi.mock('../../../src/api/operacoes');

const operacao = { id_transacao: 1, tipo: 'RESGATE_VANTAGEM' } as Operacao;

describe('useOperacoes', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(listarOperacoes).mockResolvedValue([operacao]);
  });

  it('carrega o histórico ao abrir', async () => {
    const hook = renderHook(() => useOperacoes());
    await waitFor(() => expect(hook.result.current.carregando).toBe(false));

    expect(hook.result.current.operacoes).toEqual([operacao]);
    expect(hook.result.current.erro).toBeNull();
  });

  it('mostra o erro quando o histórico não carrega', async () => {
    vi.mocked(listarOperacoes).mockRejectedValue(new Error('Erro interno do servidor.'));

    const hook = renderHook(() => useOperacoes());
    await waitFor(() => expect(hook.result.current.carregando).toBe(false));

    expect(hook.result.current.erro).toBe('Erro interno do servidor.');
    expect(hook.result.current.operacoes).toEqual([]);
  });

  it('cancela o resgate, avisa o sucesso e recarrega a lista', async () => {
    vi.mocked(cancelarResgate).mockResolvedValue(operacao);
    const hook = renderHook(() => useOperacoes());
    await waitFor(() => expect(hook.result.current.carregando).toBe(false));

    let deuCerto = false;
    await act(async () => {
      deuCerto = await hook.result.current.cancelar(1);
    });

    expect(deuCerto).toBe(true);
    expect(cancelarResgate).toHaveBeenCalledWith(1);
    expect(listarOperacoes).toHaveBeenCalledTimes(2);
    expect(hook.result.current.sucesso).toContain('Resgate cancelado');
    expect(hook.result.current.ocupado).toBe(false);
  });

  it('estorna e confirma pelos clientes da API', async () => {
    vi.mocked(estornarOperacao).mockResolvedValue(operacao);
    vi.mocked(confirmarResgate).mockResolvedValue(operacao);
    const hook = renderHook(() => useOperacoes());
    await waitFor(() => expect(hook.result.current.carregando).toBe(false));

    await act(async () => {
      await hook.result.current.estornar(1, 'Erro de envio');
    });
    expect(estornarOperacao).toHaveBeenCalledWith(1, 'Erro de envio');
    expect(hook.result.current.sucesso).toContain('Operação estornada');

    await act(async () => {
      await hook.result.current.confirmar('ABC12345');
    });
    expect(confirmarResgate).toHaveBeenCalledWith('ABC12345');
    expect(hook.result.current.sucesso).toContain('Cupom confirmado');
  });

  it('mostra o erro da ação e não recarrega a lista', async () => {
    vi.mocked(confirmarResgate).mockRejectedValue(new Error('O cupom deste resgate expirou.'));
    const hook = renderHook(() => useOperacoes());
    await waitFor(() => expect(hook.result.current.carregando).toBe(false));

    let deuCerto = true;
    await act(async () => {
      deuCerto = await hook.result.current.confirmar('ABC12345');
    });

    expect(deuCerto).toBe(false);
    expect(hook.result.current.erro).toBe('O cupom deste resgate expirou.');
    expect(hook.result.current.sucesso).toBeNull();
    expect(listarOperacoes).toHaveBeenCalledTimes(1);
  });
});
