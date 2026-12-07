// Hook do histórico de operações: carrega a lista e executa cancelamento, estorno e confirmação.
import { useCallback, useEffect, useState } from 'react';
import {
  cancelarResgate,
  confirmarResgate,
  estornarOperacao,
  listarOperacoes,
} from '../../api/operacoes';
import type { Operacao } from '../../tipos/operacoes';
import { extrairMensagemErro } from '../../utils/erros';

// Busca o histórico ao abrir a tela; cada ação recarrega a lista e conta o que aconteceu.
export function useOperacoes() {
  const [operacoes, setOperacoes] = useState<Operacao[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [sucesso, setSucesso] = useState<string | null>(null);

  const carregar = useCallback(async () => {
    try {
      setOperacoes(await listarOperacoes());
    } catch (falha) {
      setErro(extrairMensagemErro(falha));
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  // Roda a ação, mostra a mensagem de sucesso e atualiza a lista; devolve se deu certo.
  const executar = async (acao: () => Promise<unknown>, mensagem: string): Promise<boolean> => {
    setErro(null);
    setSucesso(null);
    setOcupado(true);
    try {
      await acao();
      setSucesso(mensagem);
      await carregar();
      return true;
    } catch (falha) {
      setErro(extrairMensagemErro(falha));
      return false;
    } finally {
      setOcupado(false);
    }
  };

  const cancelar = (id: number) =>
    executar(() => cancelarResgate(id), 'Resgate cancelado. As moedas voltaram para o aluno.');
  const estornar = (id: number, motivo: string) =>
    executar(
      () => estornarOperacao(id, motivo),
      'Operação estornada. A original continua no histórico.',
    );
  const confirmar = (codigo: string) =>
    executar(() => confirmarResgate(codigo), 'Cupom confirmado. A vantagem foi entregue.');

  return {
    operacoes,
    carregando,
    ocupado,
    erro,
    setErro,
    sucesso,
    setSucesso,
    cancelar,
    estornar,
    confirmar,
  };
}
