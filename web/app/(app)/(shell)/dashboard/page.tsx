import { getPerfil, listarMatrizes } from "@/lib/data";
import { DashboardList } from "./DashboardList";

export default async function DashboardPage() {
  const [perfil, matrizes] = await Promise.all([getPerfil(), listarMatrizes()]);
  return <DashboardList nome={perfil?.nome ?? ""} matrizes={matrizes} />;
}
