"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/cn";
import { NAV_ITEMS } from "./nav-items";

/** Navegação principal no mobile. Botão central "Criar" com destaque. */
export function BottomNav() {
  const path = usePathname();
  return (
    <nav className="sticky bottom-0 z-30 border-t border-line bg-bg/95 backdrop-blur lg:hidden">
      <ul className="container-app flex items-stretch">
        {NAV_ITEMS.map(({ href, label, Icon, primary }) => {
          const active = path === href || path.startsWith(href + "/");
          if (primary) {
            return (
              <li key={href} className="flex flex-1 justify-center">
                <Link
                  href={href}
                  aria-label={label}
                  className="-mt-5 flex h-14 w-14 flex-col items-center justify-center rounded-full bg-red text-white shadow-primary"
                >
                  <Icon className="h-6 w-6" />
                  <span className="mt-0.5 text-[10px] font-bold">{label}</span>
                </Link>
              </li>
            );
          }
          return (
            <li key={href} className="flex-1">
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex flex-col items-center gap-0.5 py-2.5 font-display text-[11px] font-semibold",
                  active ? "text-red" : "text-ink-muted",
                )}
              >
                <Icon className="h-[22px] w-[22px]" />
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
      <div className="h-[env(safe-area-inset-bottom)]" />
    </nav>
  );
}

/** Navegação lateral no desktop. */
export function SideNav() {
  const path = usePathname();
  return (
    <nav className="hidden shrink-0 lg:block lg:w-56">
      <ul className="sticky top-20 space-y-1">
        {NAV_ITEMS.map(({ href, label, Icon, primary }) => {
          const active = path === href || path.startsWith(href + "/");
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex items-center gap-3 rounded-btn px-3 py-2.5 font-display text-[15px] font-bold transition-colors",
                  primary
                    ? "bg-red text-white shadow-primary hover:bg-red-dark"
                    : active
                      ? "bg-red-tint text-red"
                      : "text-body hover:bg-sand",
                )}
              >
                <Icon className="h-5 w-5" />
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
