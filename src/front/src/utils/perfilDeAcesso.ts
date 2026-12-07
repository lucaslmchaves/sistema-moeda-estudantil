// Cada acesso aceita só os seus perfis: professor e administrador têm entrada própria,
// aluno e empresa ficam juntos na entrada padrão.
import type { TipoUsuario } from '../tipos/autenticacao';

export type AbaDeLogin = 'professor' | 'administrador';

// Levanta um erro, com a orientação para o usuário, quando o perfil não é o da aba.
export function conferirPerfilDaAba(tipo: TipoUsuario, aba?: AbaDeLogin): void {
  if (aba === 'administrador' && tipo !== 'ADMINISTRADOR') {
    throw new Error('Esta entrada é só para administradores.');
  }
  if (aba !== 'administrador' && tipo === 'ADMINISTRADOR') {
    throw new Error('Este login é de administrador. Use a entrada do administrador.');
  }
  const professor = tipo === 'PROFESSOR';
  if (aba === 'professor' && !professor) {
    throw new Error('Esta aba é só para professores. Entre pela aba "Aluno ou empresa".');
  }
  if (aba === undefined && professor) {
    throw new Error('Este login é de professor. Entre pela aba "Professor".');
  }
}
