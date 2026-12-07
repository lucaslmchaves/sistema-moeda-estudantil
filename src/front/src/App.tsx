// Componente raiz: sessão, roteador, cabeçalho e área de conteúdo das páginas.
import React, { useEffect } from 'react';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { acordarServidor } from './api/cliente';
import { EsperaComMoedas } from './componentes/feedback/EsperaComMoedas';
import { EstruturaApp, EstruturaPublica } from './componentes/layout/Cabecalho';
import { useAutenticacao } from './hooks/autenticacao/useAutenticacao';
import { RotaProtegida } from './componentes/acesso/RotaProtegida';
import { ProvedorAutenticacao } from './contextos/ProvedorAutenticacao';
import { AlunoFormulario } from './paginas/cadastros/AlunoFormulario';
import { CatalogoVantagens } from './paginas/moedas/CatalogoVantagens';
import { EmpresaFormulario } from './paginas/cadastros/EmpresaFormulario';
import { EnviarMoedas } from './paginas/moedas/EnviarMoedas';
import { Entrar } from './paginas/publicas/Entrar';
import { Extrato } from './paginas/moedas/Extrato';
import { Historico } from './paginas/moedas/Historico';
import { Inicio } from './paginas/publicas/Inicio';
import { NaoEncontrada } from './paginas/publicas/NaoEncontrada';
import { MinhasVantagens } from './paginas/vantagens/MinhasVantagens';
import { tituloDaRota } from './utils/titulos';
import { VantagemFormulario } from './paginas/vantagens/VantagemFormulario';

// Escolhe a casca da página: menu lateral para quem entrou, barra pública para visitantes
// e tela cheia para o login.
const Estrutura: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { usuario } = useAutenticacao();
  const { pathname } = useLocation();
  useEffect(() => {
    document.title = tituloDaRota(pathname);
  }, [pathname]);
  // A chave pela rota faz cada página entrar com animação e começar com o estado limpo.
  const pagina = (
    <div key={pathname} className="animate-pagina">
      {children}
    </div>
  );
  if (usuario) return <EstruturaApp usuario={usuario}>{pagina}</EstruturaApp>;
  if (pathname.startsWith('/entrar')) return pagina;
  return <EstruturaPublica>{pagina}</EstruturaPublica>;
};

// Liga cada rota à sua página, protegendo as telas de cada perfil.
export const App: React.FC = () => {
  useEffect(acordarServidor, []);

  return (
    <BrowserRouter>
      <ProvedorAutenticacao>
        <Estrutura>
          <Routes>
            <Route path="/" element={<Inicio />} />
            <Route path="/entrar" element={<Entrar />} />
            <Route path="/entrar/professor" element={<Entrar perfil="professor" />} />
            <Route path="/entrar/administrador" element={<Entrar perfil="administrador" />} />
            <Route path="/cadastro/aluno" element={<AlunoFormulario />} />
            <Route path="/cadastro/empresa" element={<EmpresaFormulario />} />
            <Route
              path="/alunos/:id/editar"
              element={
                <RotaProtegida perfis={['ALUNO']}>
                  <AlunoFormulario />
                </RotaProtegida>
              }
            />
            <Route
              path="/empresas/:id/editar"
              element={
                <RotaProtegida perfis={['EMPRESA_PARCEIRA']}>
                  <EmpresaFormulario />
                </RotaProtegida>
              }
            />
            <Route
              path="/extrato"
              element={
                <RotaProtegida perfis={['ALUNO', 'PROFESSOR']}>
                  <Extrato />
                </RotaProtegida>
              }
            />
            <Route
              path="/historico"
              element={
                <RotaProtegida perfis={['ALUNO', 'PROFESSOR', 'EMPRESA_PARCEIRA', 'ADMINISTRADOR']}>
                  <Historico />
                </RotaProtegida>
              }
            />
            <Route
              path="/enviar-moedas"
              element={
                <RotaProtegida perfis={['PROFESSOR']}>
                  <EnviarMoedas />
                </RotaProtegida>
              }
            />
            <Route
              path="/vantagens"
              element={
                <RotaProtegida perfis={['ALUNO']}>
                  <CatalogoVantagens />
                </RotaProtegida>
              }
            />
            <Route
              path="/minhas-vantagens"
              element={
                <RotaProtegida perfis={['EMPRESA_PARCEIRA']}>
                  <MinhasVantagens />
                </RotaProtegida>
              }
            />
            <Route
              path="/minhas-vantagens/nova"
              element={
                <RotaProtegida perfis={['EMPRESA_PARCEIRA']}>
                  <VantagemFormulario />
                </RotaProtegida>
              }
            />
            <Route path="*" element={<NaoEncontrada />} />
          </Routes>
        </Estrutura>
      </ProvedorAutenticacao>
      <EsperaComMoedas />
    </BrowserRouter>
  );
};

export default App;
