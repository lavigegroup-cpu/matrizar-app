import Link from "next/link";
import { cn } from "@/lib/cn";

type Variant = "primary" | "secondary" | "ghost" | "danger" | "wa";
type Size = "lg" | "md" | "sm";

const variants: Record<Variant, string> = {
  primary:
    "bg-red text-white border-transparent shadow-primary hover:bg-red-dark active:bg-red-dark",
  secondary:
    "bg-card text-ink border-line hover:bg-sand active:bg-sand",
  ghost:
    "bg-transparent text-red border-red hover:bg-red-tint active:bg-red-tint",
  danger:
    "bg-transparent text-red border-red/40 hover:bg-red-tint",
  wa: "bg-wa text-white border-transparent hover:bg-wa-dark",
};

const sizes: Record<Size, string> = {
  lg: "min-h-[3.375rem] px-6 text-[1.0625rem]",
  md: "min-h-[2.75rem] px-4 text-[0.95rem]",
  sm: "min-h-[2.25rem] px-3.5 text-sm",
};

type CommonProps = {
  variant?: Variant;
  size?: Size;
  block?: boolean;
  className?: string;
  children: React.ReactNode;
};

function classesFor({
  variant = "primary",
  size = "lg",
  block = true,
  className,
}: Omit<CommonProps, "children">) {
  return cn(
    "inline-flex items-center justify-center gap-2 rounded-btn border font-display font-bold",
    "transition-colors duration-150 disabled:opacity-50 disabled:pointer-events-none",
    variants[variant],
    sizes[size],
    block && "w-full",
    className,
  );
}

type ButtonProps = CommonProps & React.ButtonHTMLAttributes<HTMLButtonElement>;

export function Button({
  variant,
  size,
  block,
  className,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button className={classesFor({ variant, size, block, className })} {...rest}>
      {children}
    </button>
  );
}

type ButtonLinkProps = CommonProps &
  Omit<React.ComponentProps<typeof Link>, "className" | "children"> & {
    /**
     * Força navegação de página inteira (`<a>` puro) em vez do client-side
     * `<Link>`. Necessário quando o destino é uma rota ESTÁTICA e o href só
     * difere por querystring: o App Router (Next 14.2) serve o RSC estático
     * já em cache e a navegação client-side não "commita" a search param.
     */
    hard?: boolean;
  };

export function ButtonLink({
  variant,
  size,
  block,
  className,
  children,
  hard,
  ...rest
}: ButtonLinkProps) {
  const cls = classesFor({ variant, size, block, className });

  if (hard) {
    const { href, prefetch, replace, scroll, shallow, locale, ...anchorRest } =
      rest as Record<string, unknown>;
    return (
      <a href={typeof href === "string" ? href : "#"} className={cls} {...anchorRest}>
        {children}
      </a>
    );
  }

  return (
    <Link className={cls} {...rest}>
      {children}
    </Link>
  );
}
