import {
  IconHome,
  IconFolder,
  IconPlus,
  IconMachine,
  IconUser,
} from "./Icon";

type NavItem = {
  href: string;
  label: string;
  Icon: (props: { className?: string }) => JSX.Element;
  primary?: boolean;
};

export const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Início", Icon: IconHome },
  { href: "/projetos", label: "Projetos", Icon: IconFolder },
  { href: "/nova-matriz", label: "Criar", Icon: IconPlus, primary: true },
  { href: "/minha-maquina", label: "Máquina", Icon: IconMachine },
  { href: "/conta", label: "Conta", Icon: IconUser },
];
