import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";

export const dynamic = "force-dynamic";

export default async function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) notFound();
  const { data: profile } = await supabase
    .from("profiles")
    .select("is_admin")
    .eq("id", user.id)
    .maybeSingle();
  if (!profile?.is_admin) notFound();

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <p className="mb-4 text-xs font-medium uppercase tracking-wide text-terracota">
        Área interna · calibração
      </p>
      {children}
    </div>
  );
}
