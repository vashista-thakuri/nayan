export function Spinner({ className = '' }: { className?: string }) {
  return (
    <div
      className={`inline-block h-4 w-4 animate-spin rounded-full border-2 border-surface-4 border-t-text-primary ${className}`}
      role="status"
      aria-label="Loading"
    />
  );
}
