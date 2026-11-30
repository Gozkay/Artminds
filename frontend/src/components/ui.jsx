import { Link } from "react-router-dom";
import Icon from "./Icon";

export const Skeleton = ({ className = "" }) => <div className={`skeleton ${className}`} aria-hidden="true" />;

export function CardGridSkeleton({ count = 8, className = "" }) {
  return (
    <div className={`grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 ${className}`} aria-busy="true" aria-label="Loading paintings">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i}><Skeleton className="aspect-[4/5] w-full" /><Skeleton className="mt-3 h-4 w-3/4" /><Skeleton className="mt-2 h-3 w-1/2" /></div>
      ))}
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
      <span>{message}</span>
      {onRetry && <button className="btn btn-outline !py-1.5" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function EmptyState({ title, text, action }) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-14 text-center">
      <div className="grid h-12 w-12 place-items-center rounded-full bg-gold-soft text-gold"><Icon name="image" size={24} /></div>
      <h3 className="text-xl">{title}</h3>
      {text && <p className="max-w-md text-sm text-muted">{text}</p>}
      {action}
    </div>
  );
}

export function SectionHeader({ title, to, linkText = "View all" }) {
  return (
    <div className="mb-5 flex items-end justify-between gap-4">
      <h2 className="text-2xl sm:text-3xl">{title}</h2>
      {to && <Link to={to} className="flex items-center gap-1 text-sm font-semibold text-gold hover:underline">{linkText}<Icon name="arrow" size={16} /></Link>}
    </div>
  );
}

export function Palette({ colors = [], size = "h-8 w-8" }) {
  return (
    <div className="flex flex-wrap gap-2">
      {colors.map((c) => (
        <div key={c.hex} className="text-center">
          <div className={`${size} rounded-full border border-line`} style={{ background: c.hex }} title={`${c.hex} (${c.pct}%)`} />
        </div>
      ))}
    </div>
  );
}

export function Spinner({ label = "Loading" }) {
  return <div role="status" aria-label={label} className="h-5 w-5 animate-spin rounded-full border-2 border-line border-t-gold" />;
}
