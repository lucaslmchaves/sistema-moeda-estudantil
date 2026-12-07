// Linha do histórico: o que foi feito, a situação do resgate e as ações permitidas.
import React from 'react';
import type { Operacao } from '../../tipos/operacoes';
import { horaDe, rotuloDoDia } from '../../utils/extrato';
import { classeBotao } from '../../utils/estilos';
import {
  descricaoDaOperacao,
  legendaDoPrazo,
  TOM_DA_SITUACAO,
  tituloDaOperacao,
} from '../../utils/operacoes';
import { Icone, type NomeIcone } from '../icones/Icone';
import { ValorMoedas } from '../marca/Moedas';

const ICONE: Record<Operacao['tipo'], { icone: NomeIcone; tom: string }> = {
  ENVIO_MOEDAS: { icone: 'paper-plane-tilt', tom: 'bg-anil-100 text-anil' },
  RESGATE_VANTAGEM: { icone: 'ticket', tom: 'bg-aviso-fundo text-aviso' },
  ESTORNO: { icone: 'arrow-down-left', tom: 'bg-superficie-2 text-tinta-2' },
};

const Selo: React.FC<{ tom: string; children: React.ReactNode }> = ({ tom, children }) => (
  <span
    className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${tom}`}
  >
    {children}
  </span>
);

interface ItemOperacaoProps {
  operacao: Operacao;
  ocupado: boolean;
  comSinal: boolean;
  aoCancelar: (operacao: Operacao) => void;
  aoEstornar: (operacao: Operacao) => void;
}

// Mostra uma operação com selo de situação e os botões de cancelar ou estornar, quando cabem.
export const ItemOperacao: React.FC<ItemOperacaoProps> = ({
  operacao,
  ocupado,
  comSinal,
  aoCancelar,
  aoEstornar,
}) => {
  const visual = ICONE[operacao.tipo];
  const prazo = legendaDoPrazo(operacao);
  const quando = `${rotuloDoDia(operacao.data_hora)}, ${horaDe(operacao.data_hora)}`;

  return (
    <li className="flex items-start gap-4 px-5 py-4 sm:px-6">
      <span
        className={`mt-0.5 inline-flex size-10 shrink-0 items-center justify-center rounded-full ${visual.tom}`}
      >
        <Icone nome={visual.icone} tamanho={18} />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <p className="text-[15px] font-medium text-tinta">{tituloDaOperacao(operacao)}</p>
          {operacao.situacao && operacao.situacao_rotulo && (
            <Selo tom={TOM_DA_SITUACAO[operacao.situacao]}>{operacao.situacao_rotulo}</Selo>
          )}
          {operacao.estornada && operacao.tipo === 'ENVIO_MOEDAS' && (
            <Selo tom="bg-superficie-2 text-tinta-3">Estornado</Selo>
          )}
        </div>
        <p className="mt-0.5 line-clamp-2 text-sm leading-relaxed text-tinta-2">
          {descricaoDaOperacao(operacao)}
        </p>
        {operacao.motivo && (
          <p className="mt-0.5 text-sm text-tinta-3">Motivo: {operacao.motivo}</p>
        )}
        <p className="mt-1 text-xs text-tinta-3">
          {[
            operacao.solicitante && `Pedido por ${operacao.solicitante}`,
            prazo,
            `#${operacao.id_transacao}`,
          ]
            .filter(Boolean)
            .join(' · ')}
        </p>
        {(operacao.pode_cancelar || operacao.pode_estornar) && (
          <div className="mt-3 flex flex-wrap gap-2">
            {operacao.pode_cancelar && (
              <button
                type="button"
                className={classeBotao('secundario', true)}
                disabled={ocupado}
                onClick={() => aoCancelar(operacao)}
              >
                Cancelar resgate
              </button>
            )}
            {operacao.pode_estornar && (
              <button
                type="button"
                className={classeBotao('secundario', true)}
                disabled={ocupado}
                onClick={() => aoEstornar(operacao)}
              >
                Estornar
              </button>
            )}
          </div>
        )}
      </div>
      <div className="flex shrink-0 flex-col items-end gap-1 pl-2">
        <ValorMoedas valor={operacao.valor} sinal={comSinal} semUnidade tamanho="md" />
        <span className="numeros text-xs text-tinta-3">{quando}</span>
      </div>
    </li>
  );
};
