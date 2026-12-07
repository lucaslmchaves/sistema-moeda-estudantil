// Histórico de operações: envios, resgates e estornos, com cancelamento, estorno e confirmação.
import React, { useState } from 'react';
import { Carregando } from '../../componentes/feedback/Carregando';
import { EstadoVazio } from '../../componentes/feedback/EstadoVazio';
import { MensagemAlerta } from '../../componentes/feedback/MensagemAlerta';
import { ModalConfirmacao } from '../../componentes/feedback/ModalConfirmacao';
import { Icone } from '../../componentes/icones/Icone';
import { CabecalhoPagina } from '../../componentes/layout/CabecalhoPagina';
import { ItemOperacao } from '../../componentes/moedas/ItemOperacao';
import { useAutenticacao } from '../../hooks/autenticacao/useAutenticacao';
import { useOperacoes } from '../../hooks/moedas/useOperacoes';
import type { Operacao } from '../../tipos/operacoes';
import { classeBotao, classeControle } from '../../utils/estilos';
import { type FiltroOperacoes, filtrarOperacoes } from '../../utils/operacoes';

const FILTROS: { id: FiltroOperacoes; rotulo: string }[] = [
  { id: 'todas', rotulo: 'Todas' },
  { id: 'andamento', rotulo: 'Em andamento' },
  { id: 'encerradas', rotulo: 'Encerradas' },
  { id: 'estornos', rotulo: 'Estornos' },
];

const DESCRICAO: Record<string, string> = {
  ALUNO: 'Seus recebimentos e resgates, com a situação de cada cupom.',
  PROFESSOR: 'Os envios que você fez e os estornos que o administrador aplicou.',
  EMPRESA_PARCEIRA:
    'Os resgates das suas vantagens. Confirme o cupom quando o aluno apresentar o código.',
  ADMINISTRADOR: 'Todas as operações do sistema. O estorno desfaz uma operação sem apagá-la.',
};

// Formulário em que a empresa digita o código apresentado pelo aluno.
const ConfirmarCupom: React.FC<{
  ocupado: boolean;
  aoConfirmar: (codigo: string) => Promise<boolean>;
}> = ({ ocupado, aoConfirmar }) => {
  const [codigo, setCodigo] = useState('');
  const enviar = async (evento: React.FormEvent) => {
    evento.preventDefault();
    if (await aoConfirmar(codigo)) setCodigo('');
  };
  return (
    <form
      onSubmit={enviar}
      className="mb-8 flex flex-col gap-3 rounded-cartao border border-linha bg-superficie p-5 sm:flex-row sm:items-end sm:p-6"
    >
      <div className="flex-1">
        <label htmlFor="codigo-cupom" className="text-sm font-medium text-tinta">
          Código do cupom
        </label>
        <input
          id="codigo-cupom"
          value={codigo}
          onChange={(e) => setCodigo(e.target.value.toUpperCase())}
          placeholder="Ex.: 4LG4BGTD"
          autoComplete="off"
          className={`${classeControle(false)} mt-1.5 font-mono tracking-wider`}
        />
      </div>
      <button
        type="submit"
        className={classeBotao('primario')}
        disabled={ocupado || !codigo.trim()}
      >
        <Icone nome="check-circle" tamanho={16} />
        Confirmar utilização
      </button>
    </form>
  );
};

// Mostra o histórico do perfil logado e as ações que cada perfil pode fazer.
export const Historico: React.FC = () => {
  const { usuario } = useAutenticacao();
  const h = useOperacoes();
  const [filtro, setFiltro] = useState<FiltroOperacoes>('todas');
  const [paraCancelar, setParaCancelar] = useState<Operacao | null>(null);
  const [paraEstornar, setParaEstornar] = useState<Operacao | null>(null);
  const [motivo, setMotivo] = useState('');
  const [erroMotivo, setErroMotivo] = useState<string | null>(null);
  const perfil = usuario?.tipo_usuario ?? 'ALUNO';
  const visiveis = filtrarOperacoes(h.operacoes, filtro);

  const cancelar = async () => {
    if (!paraCancelar) return;
    await h.cancelar(paraCancelar.id_transacao);
    setParaCancelar(null);
  };

  const fecharEstorno = () => {
    setParaEstornar(null);
    setMotivo('');
    setErroMotivo(null);
  };

  const estornar = async () => {
    if (!paraEstornar) return;
    if (!motivo.trim()) {
      setErroMotivo('Informe o motivo do estorno.');
      return;
    }
    await h.estornar(paraEstornar.id_transacao, motivo);
    fecharEstorno();
  };

  return (
    <div>
      <CabecalhoPagina titulo="Histórico de operações" descricao={DESCRICAO[perfil]} />
      <MensagemAlerta tipo="sucesso" mensagem={h.sucesso} onFechar={() => h.setSucesso(null)} />
      <MensagemAlerta tipo="erro" mensagem={h.erro} onFechar={() => h.setErro(null)} />

      {perfil === 'EMPRESA_PARCEIRA' && (
        <ConfirmarCupom ocupado={h.ocupado} aoConfirmar={h.confirmar} />
      )}

      {h.carregando ? (
        <Carregando mensagem="Carregando histórico..." />
      ) : h.operacoes.length === 0 ? (
        <EstadoVazio
          icone="receipt"
          titulo="Nenhuma operação ainda"
          mensagem="Quando houver envios, resgates ou estornos, eles aparecem aqui."
        />
      ) : (
        <section className="rounded-cartao border border-linha bg-superficie">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-linha px-5 py-3 sm:px-6">
            <h2 className="text-[15px] font-semibold tracking-[-0.01em]">Operações</h2>
            <div role="group" aria-label="Filtrar operações" className="flex flex-wrap gap-1">
              {FILTROS.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  aria-pressed={filtro === f.id}
                  onClick={() => setFiltro(f.id)}
                  className={`inline-flex h-8 cursor-pointer items-center rounded-full px-3 text-[13px] font-medium transition ${
                    filtro === f.id
                      ? 'bg-anil text-white'
                      : 'text-tinta-2 hover:bg-tinta/5 hover:text-tinta'
                  }`}
                >
                  {f.rotulo}
                </button>
              ))}
            </div>
          </div>
          {visiveis.length === 0 ? (
            <p className="px-6 py-12 text-center text-sm text-tinta-3">
              Nada por aqui com este filtro.
            </p>
          ) : (
            <ul className="divide-y divide-linha">
              {visiveis.map((o) => (
                <ItemOperacao
                  key={o.id_transacao}
                  operacao={o}
                  ocupado={h.ocupado}
                  comSinal={perfil === 'ALUNO' || perfil === 'PROFESSOR'}
                  aoCancelar={setParaCancelar}
                  aoEstornar={setParaEstornar}
                />
              ))}
            </ul>
          )}
        </section>
      )}

      <ModalConfirmacao
        aberto={paraCancelar !== null}
        titulo="Cancelar este resgate?"
        mensagem="O cupom deixa de valer e as moedas voltam para o aluno, com um estorno no extrato."
        textoConfirmar="Cancelar resgate"
        textoCarregando="Cancelando..."
        textoCancelar="Voltar"
        carregando={h.ocupado}
        onConfirmar={cancelar}
        onCancelar={() => setParaCancelar(null)}
      />

      <ModalConfirmacao
        aberto={paraEstornar !== null}
        titulo="Estornar esta operação?"
        mensagem="O estorno cria um lançamento contrário. A operação original continua no histórico."
        textoConfirmar="Estornar"
        textoCarregando="Estornando..."
        textoCancelar="Voltar"
        carregando={h.ocupado}
        onConfirmar={estornar}
        onCancelar={fecharEstorno}
      >
        <label htmlFor="motivo-estorno" className="text-sm font-medium text-tinta">
          Motivo do estorno
        </label>
        <textarea
          id="motivo-estorno"
          rows={3}
          maxLength={500}
          value={motivo}
          onChange={(e) => {
            setMotivo(e.target.value);
            setErroMotivo(null);
          }}
          aria-invalid={erroMotivo !== null}
          className={`${classeControle(erroMotivo !== null)} mt-1.5 resize-none`}
        />
        {erroMotivo && <p className="mt-1.5 text-sm text-negativo">{erroMotivo}</p>}
      </ModalConfirmacao>
    </div>
  );
};
