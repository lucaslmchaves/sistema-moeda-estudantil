// Testes da leitura das operações do histórico.
import { describe, expect, it } from 'vitest';
import type { Operacao } from '../../src/tipos/operacoes';
import {
  descricaoDaOperacao,
  estaEmAndamento,
  filtrarOperacoes,
  legendaDoPrazo,
  tituloDaOperacao,
} from '../../src/utils/operacoes';

const base: Operacao = {
  id_transacao: 1,
  tipo: 'ENVIO_MOEDAS',
  data_hora: '2026-12-01T12:00:00Z',
  valor: 50,
  descricao: 'De Ana: ótimo trabalho',
  solicitante: 'Ana',
  situacao: null,
  situacao_rotulo: null,
  valido_ate: null,
  estornada: false,
  id_original: null,
  motivo: null,
  pode_cancelar: false,
  pode_estornar: false,
};
const resgate = (situacao: Operacao['situacao'], extra: Partial<Operacao> = {}): Operacao => ({
  ...base,
  id_transacao: 2,
  tipo: 'RESGATE_VANTAGEM',
  situacao,
  valido_ate: '2026-12-31T12:00:00Z',
  ...extra,
});

describe('operações do histórico', () => {
  it('dá nome a cada tipo de operação', () => {
    expect(tituloDaOperacao(base)).toBe('Envio de moedas');
    expect(tituloDaOperacao(resgate('CONFIRMADO'))).toBe('Resgate de vantagem');
    expect(tituloDaOperacao({ ...base, tipo: 'ESTORNO' })).toBe('Estorno');
  });

  it('considera em andamento só o resgate solicitado ou aguardando utilização', () => {
    expect(estaEmAndamento(resgate('SOLICITADO'))).toBe(true);
    expect(estaEmAndamento(resgate('AGUARDANDO_UTILIZACAO'))).toBe(true);
    expect(estaEmAndamento(resgate('CONFIRMADO'))).toBe(false);
    expect(estaEmAndamento(resgate('EXPIRADO'))).toBe(false);
    expect(estaEmAndamento(base)).toBe(false);
  });

  it('filtra por andamento, encerradas e estornos', () => {
    const aberto = resgate('AGUARDANDO_UTILIZACAO');
    const usado = resgate('CONFIRMADO', { id_transacao: 3 });
    const estorno: Operacao = { ...base, id_transacao: 4, tipo: 'ESTORNO' };
    const estornado: Operacao = { ...base, id_transacao: 5, estornada: true };
    const todas = [aberto, usado, estorno, estornado, base];

    expect(filtrarOperacoes(todas, 'todas')).toEqual(todas);
    expect(filtrarOperacoes(todas, 'andamento')).toEqual([aberto]);
    expect(filtrarOperacoes(todas, 'encerradas')).toEqual([usado, estornado, base]);
    expect(filtrarOperacoes(todas, 'estornos')).toEqual([estorno, estornado]);
  });

  it('escreve o prazo do cupom aberto, do vencido e nada para os demais', () => {
    expect(legendaDoPrazo(resgate('AGUARDANDO_UTILIZACAO'))).toBe(
      'Válido até 31 de dezembro de 2026',
    );
    expect(legendaDoPrazo(resgate('EXPIRADO'))).toBe('Venceu em 31 de dezembro de 2026');
    expect(legendaDoPrazo(resgate('CONFIRMADO'))).toBeNull();
    expect(legendaDoPrazo(resgate('CANCELADO'))).toBeNull();
    expect(legendaDoPrazo(base)).toBeNull();
    expect(legendaDoPrazo(resgate('EXPIRADO', { valido_ate: 'lixo' }))).toBeNull();
  });
});

describe('descricaoDaOperacao', () => {
  it('tira o prefixo só da descrição de estorno', () => {
    expect(
      descricaoDaOperacao({ ...base, tipo: 'ESTORNO', descricao: 'Estorno — De Ana: oi' }),
    ).toBe('De Ana: oi');
    expect(descricaoDaOperacao({ ...base, descricao: 'Estorno — texto' })).toBe('Estorno — texto');
  });
});
