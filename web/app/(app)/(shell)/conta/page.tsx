import Link from "next/link";
import { Card, CardBody } from "@/components/ui/Card";
import { PageHeader } from "@/components/ui/PageHeader";
import { IconChevron } from "@/components/ui/Icon";
import { getPerfil } from "@/lib/data";
import { sair } from "@/app/(auth)/actions";

const LINKS = [
  { href: "/plano", label: "Plano e uso" },
  { href: "/minha-maquina", label: "Minha máquina" },
  { href: "/ajuda", label: "Ajuda" },
];

export default async function ContaPage() {
  const perfil = await getPerfil();

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <PageHeader eyebrow="Você" title="Sua conta" />

      <Card>
        <CardBody className="flex items-center gap-4">
          <span className="flex h-12 w-12 items-center justify-center rounded-full bg-red-tint font-display text-lg font-bold text-red">
            {(perfil?.nome ?? "V").trim().charAt(0).toUpperCase()}
          </span>
          <div className="min-w-0">
            <p className="truncate font-display font-bold text-ink">
              {perfil?.nome || "—"}
            </p>
            <p className="truncate text-sm text-ink-muted">
              {perfil?.email || ""}
            </p>
          </div>
        </CardBody>
      </Card>

      <Card>
        <ul className="divide-y divide-line">
          {LINKS.map((l) => (
            <li key={l.href}>
              <Link
                href={l.href}
                className="flex items-center justify-between px-5 py-4 font-medium text-ink hover:bg-sand"
              >
                {l.label}
                <IconChevron className="h-4 w-4 text-ink-muted" />
              </Link>
            </li>
          ))}
        </ul>
      </Card>

      <form action={sair}>
        <button
          type="submit"
          className="w-full rounded-btn border border-red/40 px-6 py-3 font-display font-bold text-red hover:bg-red-tint"
        >
          Sair da conta
        </button>
      </form>

      <p className="text-center text-xs text-ink-muted">
        <a href="https://example.com/termos.html" className="underline">
          Termos
        </a>{" "}
        ·{" "}
        <a
          href="https://example.com/privacidade.html"
          className="underline"
        >
          Privacidade
        </a>
      </p>
    </div>
  );
}
