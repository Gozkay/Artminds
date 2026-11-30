import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import ArtworkCard from "../components/ArtworkCard";
import Icon from "../components/Icon";
import { CardGridSkeleton, EmptyState, ErrorBanner } from "../components/ui";
import { useGet, useTitle } from "../hooks";

const LABEL = { category: "Category", style: "Style", color: "Colour", surface: "Surface", medium: "Medium", keywords: "Theme" };

export default function SearchResults() {
  const [params] = useSearchParams();
  const q = (params.get("q") || "").trim();
  const navigate = useNavigate();
  const [text, setText] = useState(q);
  const res = useGet("/search/", { q }, !!q);
  useTitle(q ? `Search: ${q}` : "Search");
  const d = res.data;
  const chips = d ? Object.entries(d.interpreted).flatMap(([k, vs]) => vs.map((v) => [k, v])) : [];

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-4xl font-semibold">Search results</h1>
      <form onSubmit={(e) => { e.preventDefault(); if (text.trim()) navigate(`/search?q=${encodeURIComponent(text.trim())}`); }} className="mt-5 flex gap-3">
        <div className="relative flex-1"><Icon name="search" className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={18} /><input className="input !pl-10" value={text} onChange={(e) => setText(e.target.value)} aria-label="Search" placeholder="Describe the paintings you want to see" /></div>
        <button className="btn btn-gold">Search</button>
      </form>
      {!q ? <div className="mt-8"><EmptyState title="Search the gallery" text="Try 'watercolor landscape paintings' or 'modern abstract paintings on canvas'." /></div> : res.loading ? <div className="mt-8"><CardGridSkeleton /></div> : res.error ? <div className="mt-8"><ErrorBanner message={res.error} onRetry={res.reload} /></div> : (
        <>
          <div className="mt-6 flex flex-wrap items-center gap-2">
            <span className="text-sm text-muted">Understood as:</span>
            {chips.length === 0 && <span className="text-sm text-muted">no specific filters</span>}
            {chips.map(([k, v]) => <span key={k + v} className="chip chip-gold">{LABEL[k]}: {v}</span>)}
            <span className="chip chip-ai ml-auto" title="Whether a language model or the built-in rule-based parser interpreted your query"><Icon name="sparkle" size={12} /> {d.source === "llm" ? "Interpreted by AI model" : "Interpreted by rule-based parser"}</span>
          </div>
          {d.relaxed.length > 0 && d.count > 0 && <p className="mt-3 rounded-xl bg-gold-soft px-4 py-3 text-sm text-gold">No exact match, so these results ignore: {d.relaxed.join(", ")}.</p>}
          <p className="mt-5 text-sm text-muted" aria-live="polite">{d.count === 0 && d.related.length > 0 ? "No exact matches for those filters. Showing paintings related by meaning." : `${d.count} painting${d.count === 1 ? "" : "s"} found`}</p>
          {d.count === 0 ? (d.related.length === 0 && <div className="mt-4"><EmptyState title="No paintings found" text="Try fewer words, or browse by category." action={<Link to="/gallery" className="btn btn-gold">Browse the gallery</Link>} /></div>) : (
            <div className="mt-4 grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{d.results.map((a) => <ArtworkCard key={a.id} artwork={a} />)}</div>
          )}
          {d.related.length > 0 && (
            <section className="mt-12" aria-labelledby="related-h">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <h2 id="related-h" className="text-2xl">{d.count === 0 ? "Paintings that fit the feeling of your search" : "Also related by meaning"}</h2>
                <span className="chip chip-ai" title="Ranked by similarity of meaning, not by exact words"><Icon name="sparkle" size={12} /> {d.semantic_backend.label}</span>
              </div>
              <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                {d.related.slice(0, 8).map((a) => (
                  <div key={a.id}><ArtworkCard artwork={a} /><p className="mt-1 text-xs text-muted" title="Relative similarity score for ranking, not a probability">Similarity {Math.round(a.score * 100)}%</p></div>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
