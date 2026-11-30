import { useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import api, { API, errorMessage } from "../api";
import { useAuth } from "../AuthContext";
import ArtworkCard from "../components/ArtworkCard";
import Icon from "../components/Icon";
import { EmptyState, ErrorBanner, Palette, SectionHeader, Skeleton } from "../components/ui";
import { useGet, useTitle } from "../hooks";

export default function ArtworkDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const art = useGet(`/artworks/${id}/`);
  const similar = useGet(`/recommendations/similar/${id}/`, { limit: 4 });
  const [fav, setFav] = useState(null);
  const [summary, setSummary] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const a = art.data;
  useTitle(a?.title);
  const isFav = fav ?? a?.is_favourite ?? false;

  async function toggleFav() {
    if (!user) return navigate("/login", { state: { from: location.pathname, notice: "Sign in to save favourites." } });
    const next = !isFav;
    setFav(next);
    try { await (next ? api.post(`/favourites/${id}/`) : api.delete(`/favourites/${id}/`)); } catch (e) { setFav(!next); setMsg(errorMessage(e)); }
  }
  async function regenerate() {
    setBusy(true); setMsg("");
    try { setSummary((await api.post(`/artworks/${id}/summary/`)).data); } catch (e) { setMsg(errorMessage(e)); } finally { setBusy(false); }
  }

  if (art.loading) return <div className="mx-auto grid max-w-7xl gap-8 px-4 py-10 sm:px-6 lg:grid-cols-2"><Skeleton className="aspect-[4/5]" /><div className="space-y-4"><Skeleton className="h-10 w-2/3" /><Skeleton className="h-5 w-1/3" /><Skeleton className="h-40" /></div></div>;
  if (art.error) {
    const notFound = /not found/i.test(art.error);
    return <div className="mx-auto max-w-3xl px-4 py-16">{notFound ? <EmptyState title="Painting not found" text="It may have been removed." action={<Link to="/gallery" className="btn btn-gold">Back to gallery</Link>} /> : <ErrorBanner message={art.error} onRetry={art.reload} />}</div>;
  }
  const s = summary || { ai_summary: a.ai_summary, ai_summary_source: a.ai_summary_source };
  const rows = [["Artist", a.artist.name], ["Category", a.category_name], ["Style", a.style], ["Surface type", a.surface], ["Colour medium", a.medium], ["Dominant tone", a.color_family]];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <nav aria-label="Breadcrumb" className="mb-5 text-sm text-muted"><Link to="/gallery" className="hover:text-gold">Gallery</Link> / <Link to={`/gallery?category=${a.category_slug}`} className="hover:text-gold">{a.category_name}</Link> / <span className="text-ink">{a.title}</span></nav>
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="overflow-hidden rounded-2xl border-4 border-gold/60 bg-surface-2 shadow-lg"><img src={a.image} alt={`${a.title} by ${a.artist.name}`} className="w-full object-cover" /></div>
        <div>
          <h1 className="text-4xl font-semibold">{a.title}</h1>
          <p className="mt-1 text-lg text-muted">by {a.artist.name}{a.artist.country ? `, ${a.artist.country}` : ""}</p>
          <div className="mt-4 flex flex-wrap gap-2">
            <button onClick={toggleFav} aria-pressed={isFav} className={`btn ${isFav ? "btn-gold" : "btn-outline"}`}><Icon name="heart" size={16} fill={isFav ? "currentColor" : "none"} />{isFav ? "Saved to favourites" : "Save to favourites"}</button>
            <a className="btn btn-outline" href={`${API}/artworks/${a.id}/export/?type=pdf`}><Icon name="download" size={16} /> Download PDF</a>
            <a className="btn btn-outline" href={`${API}/artworks/${a.id}/export/?type=docx`}><Icon name="download" size={16} /> Download Word</a>
          </div>
          {msg && <div className="mt-3"><ErrorBanner message={msg} /></div>}
          <dl className="card mt-6 divide-y divide-line">
            {rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 px-4 py-2.5 text-sm"><dt className="text-muted">{k}</dt><dd className="text-right font-medium">{v}</dd></div>)}
          </dl>
          <div className="mt-5"><p className="mb-2 text-sm font-semibold">Colour palette</p><Palette colors={a.dominant_colors} size="h-9 w-9" /></div>
          <h2 className="mt-6 text-xl">Description</h2>
          <p className="mt-1 leading-relaxed text-muted">{a.description || "No description available."}</p>
          <div className="mt-6 rounded-2xl border border-ai-from/30 bg-ai-from/5 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-lg"><Icon name="sparkle" className="text-ai-from" size={18} /> {s.ai_summary_source === "llm" ? "AI-generated summary" : "Auto-generated summary"}</h2>
              <span className="chip chip-ai">{s.ai_summary_source === "llm" ? "Written by a language model" : "Template from metadata"}</span>
            </div>
            <p className="mt-2 leading-relaxed">{s.ai_summary}</p>
            {user && <button className="btn btn-outline mt-3 !py-1.5 text-xs" disabled={busy} onClick={regenerate}>{busy ? "Regenerating..." : "Regenerate summary"}</button>}
          </div>
          <div className="mt-4 flex flex-wrap gap-1.5">{a.tags.map((t) => <Link key={t} to={`/search?q=${encodeURIComponent(t)}`} className="chip hover:border-gold">#{t}</Link>)}</div>
        </div>
      </div>
      <section className="mt-16">
        <SectionHeader title="Similar artworks" />
        {similar.loading ? <Skeleton className="h-64" /> : similar.error ? <ErrorBanner message={similar.error} onRetry={similar.reload} /> : (
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">{similar.data.map((x) => <ArtworkCard key={x.id} artwork={x} />)}</div>
        )}
      </section>
    </div>
  );
}
