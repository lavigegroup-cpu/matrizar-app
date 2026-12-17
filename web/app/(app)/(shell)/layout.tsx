import { AppHeader } from "@/components/ui/AppHeader";
import { BottomNav, SideNav } from "@/components/ui/BottomNav";
import { getPerfil } from "@/lib/data";

export default async function ShellLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const perfil = await getPerfil();

  return (
    <div className="flex min-h-dvh flex-col">
      <AppHeader nome={perfil?.nome} />
      <div className="container-app flex flex-1 gap-10 py-6 lg:py-10">
        <SideNav />
        <main className="min-w-0 flex-1 pb-24 lg:pb-0">{children}</main>
      </div>
      <BottomNav />
    </div>
  );
}
