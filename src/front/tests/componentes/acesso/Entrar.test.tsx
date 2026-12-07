// @vitest-environment jsdom
// Testes da troca de perfil na tela de login.
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { afterEach, describe, expect, it } from 'vitest';
import { ProvedorAutenticacao } from '../../../src/contextos/ProvedorAutenticacao';
import { Entrar } from '../../../src/paginas/publicas/Entrar';

afterEach(cleanup);

const Endereco = () => <span data-testid="endereco">{useLocation().pathname}</span>;

describe('Entrar', () => {
  it('troca de perfil sem mudar o endereço e sem apagar o que foi digitado', () => {
    render(
      <MemoryRouter initialEntries={['/entrar']}>
        <ProvedorAutenticacao>
          <Entrar />
          <Endereco />
        </ProvedorAutenticacao>
      </MemoryRouter>,
    );
    const login = screen.getByLabelText(/Login/) as HTMLInputElement;
    fireEvent.change(login, { target: { value: 'prof.carlos' } });

    fireEvent.click(screen.getByRole('button', { name: 'Professor' }));

    expect(screen.getByTestId('endereco').textContent).toBe('/entrar');
    expect(screen.getByRole('button', { name: 'Professor' }).getAttribute('aria-pressed')).toBe(
      'true',
    );
    expect(login.value).toBe('prof.carlos');
    expect(login.placeholder).toBe('prof.nome');
    expect(document.title).toBe('Entrar como professor · Moeda Estudantil');
  });
});

describe('Entrar do administrador', () => {
  it('não mostra o seletor de perfil nem os links de cadastro', () => {
    render(
      <MemoryRouter initialEntries={['/entrar/administrador']}>
        <ProvedorAutenticacao>
          <Entrar perfil="administrador" />
        </ProvedorAutenticacao>
      </MemoryRouter>,
    );

    expect(screen.getByText('Acesso restrito ao administrador do sistema.')).toBeTruthy();
    expect(screen.queryByRole('group', { name: 'Tipo de acesso' })).toBeNull();
    expect(screen.queryByText('Sou aluno')).toBeNull();
    expect(document.title).toBe('Entrar como administrador · Moeda Estudantil');
  });

  it('oferece o caminho de volta para a entrada comum', () => {
    render(
      <MemoryRouter initialEntries={['/entrar/administrador']}>
        <ProvedorAutenticacao>
          <Entrar perfil="administrador" />
        </ProvedorAutenticacao>
      </MemoryRouter>,
    );

    const voltar = screen.getByRole('link', {
      name: 'Voltar para a entrada de alunos, professores e empresas',
    });
    expect(voltar.getAttribute('href')).toBe('/entrar');
    expect(screen.queryByRole('link', { name: 'Acesso do administrador' })).toBeNull();
  });
});

describe('Atalho para o administrador', () => {
  it('aparece na entrada comum e leva à entrada do administrador', () => {
    render(
      <MemoryRouter initialEntries={['/entrar']}>
        <ProvedorAutenticacao>
          <Entrar />
        </ProvedorAutenticacao>
      </MemoryRouter>,
    );

    const atalho = screen.getByRole('link', { name: 'Acesso do administrador' });
    expect(atalho.getAttribute('href')).toBe('/entrar/administrador');
  });
});
