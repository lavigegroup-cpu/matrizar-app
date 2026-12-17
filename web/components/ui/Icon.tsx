/** Ícones de linha em SVG inline — traço ~1.9px, cantos arredondados. Sempre com texto na UI. */
import { cn } from "@/lib/cn";

type IconProps = { className?: string };
const base = "inline-block shrink-0";

function S({
  children,
  className,
  w = 24,
  sw = 1.9,
}: {
  children: React.ReactNode;
  className?: string;
  w?: number;
  sw?: number;
}) {
  return (
    <svg
      viewBox={`0 0 ${w} ${w}`}
      fill="none"
      stroke="currentColor"
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={cn(base, "h-5 w-5", className)}
      aria-hidden
    >
      {children}
    </svg>
  );
}

export const IconPlus = ({ className }: IconProps) => (
  <S className={className} sw={2.2}>
    <path d="M12 5v14M5 12h14" />
  </S>
);
export const IconArrowLeft = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M19 12H5M12 19l-7-7 7-7" />
  </S>
);
export const IconArrowRight = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M5 12h14M12 5l7 7-7 7" />
  </S>
);
export const IconCheck = ({ className }: IconProps) => (
  <S className={className} sw={2.4}>
    <path d="M20 6L9 17l-5-5" />
  </S>
);
export const IconCamera = ({ className }: IconProps) => (
  <S className={cn("h-6 w-6", className)} sw={2}>
    <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
    <circle cx="12" cy="13" r="4" />
  </S>
);
export const IconHeart = ({
  className,
  filled,
}: IconProps & { filled?: boolean }) => (
  <svg
    viewBox="0 0 24 24"
    fill={filled ? "currentColor" : "none"}
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    className={cn(base, "h-5 w-5", className)}
    aria-hidden
  >
    <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1L12 21l7.7-7.6 1.1-1a5.5 5.5 0 0 0 0-7.8z" />
  </svg>
);
export const IconSearch = ({ className }: IconProps) => (
  <S className={className} sw={2}>
    <circle cx="11" cy="11" r="7" />
    <path d="M21 21l-4.3-4.3" />
  </S>
);
export const IconDownload = ({ className }: IconProps) => (
  <S className={className} sw={2}>
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3" />
  </S>
);
export const IconWarning = ({ className }: IconProps) => (
  <S className={className} sw={2}>
    <path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />
    <path d="M12 9v4M12 17h.01" />
  </S>
);

/* ---- navegação ---- */
export const IconHome = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M3 10.5 12 3l9 7.5" />
    <path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5" />
  </S>
);
export const IconFolder = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
  </S>
);
export const IconMachine = ({ className }: IconProps) => (
  <S className={className}>
    <rect x="3" y="7" width="18" height="10" rx="2" />
    <path d="M7 7V5h6v2M17 12h.01M8 21v-4M14 21v-4" />
  </S>
);
export const IconUser = ({ className }: IconProps) => (
  <S className={className}>
    <circle cx="12" cy="8" r="3.5" />
    <path d="M5 20c1.2-3.6 4-5 7-5s5.8 1.4 7 5" />
  </S>
);

/* ---- etapas / ações ---- */
export const IconArt = ({ className }: IconProps) => (
  <S className={className}>
    <rect x="3" y="4" width="18" height="14" rx="2" />
    <path d="M3 15l5-4 3 2 4-4 6 5" />
    <circle cx="8.5" cy="8.5" r="1.4" />
  </S>
);
export const IconFabric = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M4 5h16v14H4z" />
    <path d="M4 9h16M4 13h16M4 17h16M8 5v14M12 5v14M16 5v14" opacity="0.5" />
  </S>
);
export const IconRuler = ({ className }: IconProps) => (
  <S className={className}>
    <rect x="3" y="8" width="18" height="8" rx="1.5" />
    <path d="M7 8v3M11 8v4M15 8v3M19 8v4" />
  </S>
);
export const IconStyle = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M4 7h16M4 12h16M4 17h10" />
    <circle cx="19" cy="17" r="2" />
  </S>
);
export const IconEye = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z" />
    <circle cx="12" cy="12" r="3" />
  </S>
);
export const IconPlay = ({ className }: IconProps) => (
  <svg
    viewBox="0 0 24 24"
    fill="currentColor"
    className={cn(base, "h-5 w-5", className)}
    aria-hidden
  >
    <path d="M8 5.5v13a1 1 0 0 0 1.5.87l11-6.5a1 1 0 0 0 0-1.74l-11-6.5A1 1 0 0 0 8 5.5z" />
  </svg>
);
export const IconZoom = ({ className }: IconProps) => (
  <S className={className} sw={2}>
    <circle cx="11" cy="11" r="7" />
    <path d="M21 21l-4.3-4.3M11 8v6M8 11h6" />
  </S>
);
export const IconEdit = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M12 20h9" />
    <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" />
  </S>
);
export const IconSpark = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8" />
  </S>
);
export const IconThread = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M3 18c5 1 7-7 12-6" />
    <circle cx="17" cy="7" r="1.6" fill="currentColor" />
    <circle cx="17" cy="12" r="1.6" fill="currentColor" />
    <circle cx="17" cy="17" r="1.6" fill="currentColor" />
  </S>
);
export const IconChevron = ({ className }: IconProps) => (
  <S className={className}>
    <path d="M9 6l6 6-6 6" />
  </S>
);
export const IconWhatsApp = ({ className }: IconProps) => (
  <svg
    viewBox="0 0 24 24"
    fill="currentColor"
    className={cn(base, "h-5 w-5", className)}
    aria-hidden
  >
    <path d="M17.5 14.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.64.07-.3-.15-1.25-.46-2.38-1.47-.88-.79-1.47-1.76-1.64-2.06-.17-.3-.02-.46.13-.61.13-.13.3-.35.44-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.87 1.22 3.07.15.2 2.1 3.2 5.08 4.49.71.31 1.26.49 1.69.63.71.22 1.36.19 1.87.12.57-.09 1.76-.72 2-1.42.25-.7.25-1.29.17-1.42-.07-.13-.27-.2-.57-.35zM12 2.5C6.76 2.5 2.5 6.76 2.5 12c0 1.67.44 3.3 1.27 4.74L2.5 21.5l4.9-1.28A9.46 9.46 0 0 0 12 21.5c5.24 0 9.5-4.26 9.5-9.5S17.24 2.5 12 2.5z" />
  </svg>
);
