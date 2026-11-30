import { Link } from "react-router-dom";
import ArtworkCard from "../components/ArtworkCard";
import { ErrorBanner, Skeleton } from "../components/ui";
import { useGet, useTitle } from "../hooks";

export default function Insights() {
  useTitle("Style Insights");
  const { data, loading, error, reload } = useGet("/analytics/overview/");
  if (loading) return <div className="mx-auto max-w-7xl space-y-4 px-4 py-10"><Skeleton className="h-12 w-1/2" /><Skeleton className="h-40" /><Skeleton className="h-64" /></div>;
  if (error) return <div className="mx-auto max-w-3xl px-4 py-16"><ErrorBanner message={error} onRetry={reload} /></div>;
  const maxDay = Math.max(1, ...data.daily_views.map((d) => d.views));
  const maxCat = Math.max(1, ...data.category_views.map((c) => c.views));
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-4xl font-semibold sm:text-5xl">Style <span className="text-gold">Insights</span></h1>
      <p className="mt-2 text-muted">What visitors are exploring across the gallery. Method: {data.method}.</p>
      <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {Object.entries(data.totals).map(([k, v]) => <div key={k} className="card p-5"><p className="text-xs capitalize text-muted">{k}</p><p className="font-serif text-4xl">{v}</p></div>)}
      </div>
      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <section className="card p-5" aria-label="Views per day">
          <h2 className="text-xl">Views, last 14 days</h2>
          <div className="mt-5 flex h-44 items-end gap-1.5">
            {data.daily_views.map((d) => (
              <div key={d.date} className="flex flex-1 flex-col items-center gap-1" title={`${d.date}: ${d.views} views`}>
                <div className="w-full rounded-t bg-gold" style={{ height: `${(d.views / maxDay) * 100}%`, minHeight: d.views ? 4 : 1 }} />
                <span className="text-[10px] text-muted">{d.date.slice(8)}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="card p-5">
          <h2 className="text-xl">Most viewed categories (30 days)</h2>
          <div className="mt-4 space-y-3">
            {data.category_views.length === 0 && <p className="text-sm text-muted">No views recorded yet.</p>}
            {data.category_views.map((c) => (
              <div key={c.slug}><div className="mb-1 flex justify-between text-sm"><Link to={`/gallery?category=${c.slug}`} className="hover:text-gold">{c.name}</Link><span className="text-muted">{c.views}</span></div>
                <div className="h-2 rounded-full bg-surface-2"><div className="h-2 rounded-full bg-gold" style={{ width: `${(c.views / maxCat) * 100}%` }} /></div></div>
            ))}
          </div>
        </section>
      </div>
      <section className="card mt-6 p-5">
        <h2 className="text-xl">Style trends (this week vs last week)</h2>
        <ul className="mt-3 divide-y divide-line">
          {data.style_trends.length === 0 && <li className="py-3 text-sm text-muted">Not enough activity yet.</li>}
          {data.style_trends.map((t) => (
            <li key={t.style} className="flex items-center justify-between py-3 text-sm"><Link to={`/gallery?style=${encodeURIComponent(t.style)}`} className="font-medium hover:text-gold">{t.style}</Link>
              <span className="text-muted">{t.views} views {t.change_pct === null ? "(new)" : <b className={t.change_pct >= 0 ? "text-ok" : "text-danger"}>{t.change_pct >= 0 ? "+" : ""}{t.change_pct}%</b>}</span></li>
          ))}
        </ul>
      </section>
      <section className="mt-10"><h2 className="mb-4 text-2xl">Most popular paintings</h2><div className="grid grid-cols-2 gap-4 md:grid-cols-5">{data.popular.map((a) => <ArtworkCard key={a.id} artwork={a} />)}</div></section>
    </div>
  );
}
