"use client";

import { createContext, useContext } from "react";
import type { Catalogo } from "@/lib/types";

const CatalogoContext = createContext<Catalogo | null>(null);

export function CatalogProvider({
  value,
  children,
}: {
  value: Catalogo;
  children: React.ReactNode;
}) {
  return (
    <CatalogoContext.Provider value={value}>{children}</CatalogoContext.Provider>
  );
}

export function useCatalogo(): Catalogo {
  const ctx = useContext(CatalogoContext);
  if (!ctx) throw new Error("useCatalogo precisa estar dentro de <CatalogProvider>");
  return ctx;
}
