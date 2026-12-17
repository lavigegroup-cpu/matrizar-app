import { redirect } from "next/navigation";

export default function Home() {
  // Fase 1: sem autenticacao real. Entrada direta no painel.
  redirect("/dashboard");
}
