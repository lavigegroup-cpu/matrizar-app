/** Tipos de dominio compartilhados pela UI. */

export type Formato = "PES" | "DST" | "JEF" | "VP3" | "EXP" | "XXX" | "PEC";
export type TipoArte = "nome" | "logo" | "desenho" | "ilustracao" | "outro";
export type Estilo =
  | "automatico"
  | "tradicional"
  | "contorno"
  | "aplique"
  | "minimalista";
export type StatusMatriz = "rascunho" | "processando" | "pronta" | "erro";

export interface Bastidor {
  largura: number; // cm
  altura: number; // cm
  rotulo: string;
}

export interface MarcaMaquina {
  id: string;
  nome: string;
}

export interface ModeloMaquina {
  id: string;
  marcaId: string;
  nome: string;
  verificado: boolean;
  formatos: Formato[];
  bastidores: Bastidor[];
}

export interface Tecido {
  id: string;
  nome: string;
  emoji: string;
  notaInterna: string;
}

export interface EstiloOpcao {
  id: Estilo;
  titulo: string;
  descricao: string;
}

export interface Recomendacao {
  id: string;
  titulo: string;
  corpo: string;
  severidade: "info" | "atencao";
}

export interface Catalogo {
  marcas: MarcaMaquina[];
  modelos: ModeloMaquina[];
  tecidos: Tecido[];
  estilos: EstiloOpcao[];
}

export interface PerfilUsuaria {
  id: string;
  nome: string;
  email: string;
  onboardingConcluido: boolean;
  formatoPreferido: Formato;
  maquinaPadrao: MaquinaUsuaria | null;
}

export interface MaquinaUsuaria {
  id: string;
  marca: string;
  modelo: string;
  modeloId: string | null;
  formato: Formato;
  bastidores: Bastidor[];
}

export interface Matriz {
  id: string;
  nome: string;
  criadaEm: string;
  largura: number; // cm
  altura: number; // cm
  formato: Formato;
  status: StatusMatriz;
  favorita: boolean;
  tecidoId: string | null;
  estilo: string;
  tipoArte: TipoArte | null;
  totalPontos: number;
  qtdCores: number;
  tempoEstimadoSegundos: number;
  versao: number;
  origemId: string | null;
  bastidorRotulo: string | null;
  emojiCapa: string;
}
