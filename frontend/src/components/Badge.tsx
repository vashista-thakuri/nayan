interface BadgeProps {
  children: string;
  variant?: 'default' | 'success' | 'warning' | 'info';
}

const variantStyles: Record<string, string> = {
  default: 'bg-surface-4 text-text-secondary',
  success: 'bg-emerald-950 text-emerald-400',
  warning: 'bg-amber-950 text-amber-400',
  info: 'bg-surface-4 text-text-primary',
};

export function Badge({ children, variant = 'default' }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-mono ${variantStyles[variant]}`}
    >
      {children}
    </span>
  );
}
