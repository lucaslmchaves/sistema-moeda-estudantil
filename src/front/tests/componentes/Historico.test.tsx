// @vitest-environment jsdom
// Testes da página do histórico: situação do resgate, cancelamento, estorno e confirmação.
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  cancelarResgate,
  confirmarResgate,
  estornarOperacao,
  listarOperacoes,
} from '../../src/api/operacoes';
import { useAutenticacao } from '../../src/hooks/autenticacao/useAutenticacao';
import { Historico } from '../../src/paginas/moedas/Historico';
import type { TipoUsuario } from '../../src/tipos/autenticacao';
import type { Operacao } from '../../src/tipos/operacoes';

vi.mock('../../src/api/operacoes');
vi.mock('../../src/hooks/autenticacao/useAutenticacao');

afterEach(cleanup);

const operacao = (extra: Partial<Operacao>): Operacao => ({
  id_transacao: 1,
  tipo: 'RESGATE_VANTAGEM',
  data_hora: '2026-12-01T12:00:00Z',
  valor: -60,
  descricao: 'Resgate de "Almoço grátis" (código ABCD2345)',
  solicitante: 'Maria',
  situacao: 'AGUARDANDO_UTILIZACAO',
  situacao_rotulo: 'Aguardando utilização',
  valido_ate: '2026-12-31T12:00:00Z',
  estornada: false,
  id_original: null,
  motivo: null,
  pode_cancelar: false,
  pode_estornar: false,
  ...extra,
});

const entrarComo = (tipo_usuario: TipoUsuario) =>
  vi.mocked(useAutenticacao).mockReturnValue({
    usuario: { id_usuario: 1, tipo_usuario, nome: 'Teste', login: 'teste' },
  } as ReturnType<typeof useAutenticacao>);

describe('Historico', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(listarOperacoes).mockResolvedValue([]);
  });

  it('avisa quando ainda não há operações', async () => {
    entrarComo('ALUNO');

    render(<Historico />);

    expect(await screen.findByText('Nenhuma operação ainda')).toBeTruthy();
  });

  it('mostra a situação do cupom, o prazo e o botão de cancelar ao aluno', async () => {
    entrarComo('ALUNO');
    vi.mocked(listarOperacoes).mockResolvedValue([operacao({ pode_cancelar: true })]);

    render(<Historico />);

    expect(await screen.findByText('Aguardando utilização')).toBeTruthy();
    expect(screen.getByText(/Válido até 31 de dezembro de 2026/)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Cancelar resgate' })).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Estornar' })).toBeNull();
  });

  it('cancela o resgate só depois de o aluno confirmar na janela', async () => {
    entrarComo('ALUNO');
    vi.mocked(listarOperacoes).mockResolvedValue([operacao({ pode_cancelar: true })]);
    vi.mocked(cancelarResgate).mockResolvedValue(operacao({ situacao: 'CANCELADO' }));
    render(<Historico />);

    fireEvent.click(await screen.findByRole('button', { name: 'Cancelar resgate' }));
    expect(cancelarResgate).not.toHaveBeenCalled();
    const janela = screen.getByRole('dialog');
    fireEvent.click(within(janela).getByRole('button', { name: 'Cancelar resgate' }));

    await waitFor(() => expect(cancelarResgate).toHaveBeenCalledWith(1));
    expect(await screen.findByText(/Resgate cancelado/)).toBeTruthy();
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('não mostra botões de ação nos resgates já utilizados ou vencidos', async () => {
    entrarComo('ALUNO');
    vi.mocked(listarOperacoes).mockResolvedValue([
      operacao({ id_transacao: 1, situacao: 'CONFIRMADO', situacao_rotulo: 'Confirmado' }),
      operacao({ id_transacao: 2, situacao: 'EXPIRADO', situacao_rotulo: 'Expirado' }),
    ]);

    render(<Historico />);

    expect(await screen.findByText('Confirmado')).toBeTruthy();
    expect(screen.getByText('Expirado')).toBeTruthy();
    expect(screen.getByText(/Venceu em 31 de dezembro de 2026/)).toBeTruthy();
    expect(screen.queryByRole('button', { name: /Cancelar|Estornar/ })).toBeNull();
  });

  it('exige o motivo para o administrador estornar e envia o texto digitado', async () => {
    entrarComo('ADMINISTRADOR');
    vi.mocked(listarOperacoes).mockResolvedValue([
      operacao({
        tipo: 'ENVIO_MOEDAS',
        situacao: null,
        situacao_rotulo: null,
        pode_estornar: true,
      }),
    ]);
    vi.mocked(estornarOperacao).mockResolvedValue(operacao({ estornada: true }));
    render(<Historico />);

    fireEvent.click(await screen.findByRole('button', { name: 'Estornar' }));
    const janela = screen.getByRole('dialog');
    fireEvent.click(within(janela).getByRole('button', { name: 'Estornar' }));
    expect(await screen.findByText('Informe o motivo do estorno.')).toBeTruthy();
    expect(estornarOperacao).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText('Motivo do estorno'), {
      target: { value: 'Aluno errado' },
    });
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Estornar' }));

    await waitFor(() => expect(estornarOperacao).toHaveBeenCalledWith(1, 'Aluno errado'));
    expect(await screen.findByText(/Operação estornada/)).toBeTruthy();
  });

  it('deixa a empresa confirmar o cupom pelo código, em maiúsculas', async () => {
    entrarComo('EMPRESA_PARCEIRA');
    vi.mocked(confirmarResgate).mockResolvedValue(operacao({ situacao: 'CONFIRMADO' }));
    render(<Historico />);
    const campo = (await screen.findByLabelText('Código do cupom')) as HTMLInputElement;
    const botao = screen.getByRole('button', { name: /Confirmar utilização/ }) as HTMLButtonElement;
    expect(botao.disabled).toBe(true);

    fireEvent.change(campo, { target: { value: 'abcd2345' } });
    expect(campo.value).toBe('ABCD2345');
    fireEvent.click(botao);

    await waitFor(() => expect(confirmarResgate).toHaveBeenCalledWith('ABCD2345'));
    await waitFor(() => expect(campo.value).toBe(''));
    expect(await screen.findByText(/Cupom confirmado/)).toBeTruthy();
  });

  it('mantém o código digitado e mostra o erro quando a confirmação falha', async () => {
    entrarComo('EMPRESA_PARCEIRA');
    vi.mocked(confirmarResgate).mockRejectedValue(new Error('Este cupom já foi utilizado.'));
    render(<Historico />);
    const campo = (await screen.findByLabelText('Código do cupom')) as HTMLInputElement;

    fireEvent.change(campo, { target: { value: 'ABCD2345' } });
    fireEvent.click(screen.getByRole('button', { name: /Confirmar utilização/ }));

    expect(await screen.findByText('Este cupom já foi utilizado.')).toBeTruthy();
    expect(campo.value).toBe('ABCD2345');
  });

  it('filtra as operações em andamento e os estornos', async () => {
    entrarComo('ALUNO');
    vi.mocked(listarOperacoes).mockResolvedValue([
      operacao({ id_transacao: 1 }),
      operacao({
        id_transacao: 2,
        tipo: 'ENVIO_MOEDAS',
        situacao: null,
        situacao_rotulo: null,
        descricao: 'De Ana: parabéns',
        valor: 50,
      }),
      operacao({
        id_transacao: 3,
        tipo: 'ESTORNO',
        situacao: null,
        situacao_rotulo: null,
        descricao: 'Estorno — Resgate',
        motivo: 'Cancelado pelo aluno.',
        valor: 60,
      }),
    ]);
    render(<Historico />);
    await screen.findByText('Envio de moedas');

    fireEvent.click(screen.getByRole('button', { name: 'Em andamento' }));
    expect(screen.queryByText('Envio de moedas')).toBeNull();
    expect(screen.getByText('Resgate de vantagem')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Estornos' }));
    expect(screen.getByText('Motivo: Cancelado pelo aluno.')).toBeTruthy();
    expect(screen.queryByText('Resgate de vantagem')).toBeNull();
  });
});
