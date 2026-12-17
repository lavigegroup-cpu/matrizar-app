import { PageHeader } from "@/components/ui/PageHeader";
import { getCatalogo } from "@/lib/catalog";
import { listarMatrizes } from "@/lib/data";
import { ProjetosGrid } from "./ProjetosGrid";

export default async function ProjetosPage() {
  const [matrizes, catalogo] = await Promise.all([
    listarMatrizes(),
    getCatalogo(),
  ]);
  const tecidoNomePorId = Object.fromEntries(
    catalogo.tecidos.map((t) => [t.id, t.nome]),
  );

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Ateliê"
        title="Seus projetos"
        subtitle={`${matrizes.length} ${matrizes.length === 1 ? "matriz" : "matrizes"} no total.`}
      />
      <ProjetosGrid matrizes={matrizes} tecidoNomePorId={tecidoNomePorId} />
    </div>
  );
}
