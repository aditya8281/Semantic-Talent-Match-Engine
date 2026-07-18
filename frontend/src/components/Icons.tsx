/**
 * Minimal SVG icon set — no deps, no icon library.
 * All icons are 16x16 viewBox, currentColor, stroke-based.
 */
import type { SVGAttributes } from "react";

type IconProps = SVGAttributes<SVGSVGElement> & { className?: string };

function Icon({ children, className = "w-4 h-4", ...rest }: IconProps) {
  return (
    <svg
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      viewBox="0 0 16 16"
      aria-hidden="true"
      {...rest}
    >
      {children}
    </svg>
  );
}

export function ClockIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="8" r="6.5" />
      <path d="M8 4.5V8l2.5 1.5" />
    </Icon>
  );
}

export function GraduationIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M1.5 6.5l6.5-3.5 6.5 3.5-6.5 3.5L1.5 6.5z" />
      <path d="M4.5 8.5v2.5c0 .8 1.6 2 3.5 2s3.5-1.2 3.5-2V8.5" />
    </Icon>
  );
}

export function ArrowRightIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2.5 8h11M9.5 4.5L14 8l-4.5 3.5" />
    </Icon>
  );
}

export function RefreshIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12.5 3.5A6 6 0 1013 10" />
      <path d="M12.5 1.5V4H10" />
    </Icon>
  );
}

export function SearchIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="6.5" cy="6.5" r="4" />
      <path d="M9.5 9.5L14 14" />
    </Icon>
  );
}

export function DocumentIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4.5 1.5h4.5l4 4V13a1 1 0 01-1 1h-7.5a1 1 0 01-1-1V2.5a1 1 0 011-1z" />
      <path d="M9 1.5V5h3.5" />
    </Icon>
  );
}

export function CheckIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2.5 8.5L6 12l7.5-8" />
    </Icon>
  );
}

export function CloseIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 3l10 10M13 3L3 13" />
    </Icon>
  );
}

export function AlertIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="8" r="6.5" />
      <path d="M8 4.5v4" />
      <circle cx="8" cy="11.5" r=".75" fill="currentColor" stroke="none" />
    </Icon>
  );
}

export function HeartIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 13.5l-5.5-5.5a3 3 0 015-2A3 3 0 0113.5 8L8 13.5z" />
    </Icon>
  );
}

export function StarIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 1.5l2 4 4.5.5-3.25 3.5L12 14l-4-2.5L4 14l.75-4.5L1.5 6 6 5.5l2-4z" />
    </Icon>
  );
}

export function DownloadIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 1.5v8M4.5 6L8 9.5 11.5 6" />
      <path d="M2 11v2a1 1 0 001 1h10a1 1 0 001-1v-2" />
    </Icon>
  );
}

// Utility: wrap icon in circle background for InfoChip-style use
export function IconCircle({
  icon: IconComponent,
  className = "text-silk-400",
  size = "w-5 h-5",
}: {
  icon: typeof ClockIcon;
  className?: string;
  size?: string;
}) {
  return (
    <span className={`inline-flex items-center justify-center w-6 h-6 rounded-full bg-silk-500/20 ${className}`}>
      <IconComponent className={size} />
    </span>
  );
}
