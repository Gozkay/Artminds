import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api";
import ArtworkCard from "../components/ArtworkCard";
import Icon from "../components/Icon";
import { CardGridSkeleton, EmptyState, ErrorBanner, Spinner } from "../components/ui";
import { useGet, useTitle } from "../hooks";

const MULTI = ["category", "style", "color", "medium", "surface"];
const LABELS = { category: "Category", style: "Style", color: "Colour", medium: "Medium", surface: "Surface" };
const SWATCH = { red: "#dc2626", orange: "#ea580c", yellow: "#eab308", green: "#16a34a", teal: "#0d9488", blue: "#2563eb", purple: "#7c3aed", pink: "#ec4899", brown: "#92400e", neutral: "#6b7280" };
const EXAMPLES = ["Find blue abstract paintings on canvas", "Watercolor landscape paintings", "Something peaceful for a quiet morning"];

export default function Gallery() {
  useTitle("Gallery");
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const facets = useGet("/filters/");
  const [nl, setNl] = useState("");
  const [layout, setLayout] = useState("grid");
  const [showFilters, setShowFilters] = useState(false);
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [status, setStatus] = useState({ loading: true, error: null });
  const filterKey = params.toString();
  const [pg, setPg] = useState({ key: filterKey, page: 1 });
  const page = pg.key === filterKey ? pg.page : 1;

  const selected = useMemo(() => Object.fromEntries(MULTI.map((k) => [k, params.getAll(k)])), [filterKey]); // eslint-disable-line
  const sort = params.get("sort") || "popular";

  useEffect(() => {
    let cancelled = false;
    setStatus({ loading: true, error: null });
    api.get("/artworks/", { params: { ...selected, sort, page, page_size: 12 }, paramsSerializer: { indexes: null } })
      .then((r) => {
        if (cancelled) return;
        setItems((prev) => (page === 1 ? r.data.results : [...prev, ...r.data.results]));
        setCount(r.data.count);
        setHasMore(!!r.data.next);
        setStatus({ loading: false, error: null });
      })
      .catch((e) => !cancelled && setStatus({ loading: false, error: errorMessage(e) }));
    return () => { cancelled = true; };
  }, [filterKey, page]); // eslint-disable-line

  function toggle(key, value) {
    const next = new URLSearchParams(params);
    const cur = next.getAll(key);
    next.delete(key);
    (cur.includes(value) ? cur.filter((v) => v !== value) : [...cur, value]).forEach((v) => next.append(key, v));
    setParams(next, { replace: true });
  }
  function setSort(value) {
    const next = new URLSearchParams(params);
    next.set("sort", value);
    setParams(next, { replace: true });
  }
  const activeChips = MULTI.flatMap((k) => selected[k].map((v) => ({ key: k, value: v })));
  const labelFor = (k, v) => (k === "category" ? facets.data?.categories.find((c) => c.value === v)?.label || v : v);

  function interpret(e, text = nl) {
    e?.preventDefault();
    if (text.trim()) navigate(`/search?q=${encodeURIComponent(text.trim())}`);
  }

  function FacetList({ k, options }) {
    return (
      <fieldset className="mb-5">
        <legend className="mb-2 text-sm font-semibold">{LABELS[k]}</legend>
        <div className="space-y-1.5">
          {options.map((o) => (
            <label key={o.value} className="flex cursor-pointer items-center gap-2 text-sm">
              <input type="checkbox" className="accent-[var(--gold)]" checked={selected[k].includes(o.value)} onChange={() => toggle(k, o.value)} />
              <span className="flex-1">{o.label || o.value}</span><span className="text-xs text-muted">{o.count}</span>
            </label>
          ))}
        </div>
      </fieldset>
    );
  }

  const sidebar = facets.data && (
    <div>
      <FacetList k="category" options={facets.data.categories} />
      <FacetList k="style" options={facets.data.styles} />
      <fieldset className="mb-5">
        <legend className="mb-2 text-sm font-semibold">Colour</legend>
        <div className="flex flex-wrap gap-2">
          {facets.data.colors.map((c) => (
            <button key={c.value} type="button" onClick={() => toggle("color", c.value)} aria-pressed={selected.color.includes(c.value)} aria-label={`${c.value} (${c.count})`} title={`${c.value} (${c.count})`}
              className={`h-7 w-7 rounded-full border-2 ${selected.color.includes(c.value) ? "border-gold ring-2 ring-gold/40" : "border-line"}`} style={{ background: SWATCH[c.value] || "#999" }} />
          ))}
        </div>
      </fieldset>
      <FacetList k="medium" options={facets.data.mediums} />
      <FacetList k="surface" options={facets.data.surfaces} />
      <fieldset>
        <legend className="mb-2 text-sm font-semibold">Sort by</legend>
        {facets.data.sorts.map((s) => (
          <label key={s.value} className="mb-1.5 flex cursor-pointer items-center gap-2 text-sm">
            <input type="radio" name="sort" className="accent-[var(--gold)]" checked={sort === s.value} onChange={() => setSort(s.value)} />{s.label}
          </label>
        ))}
      </fieldset>
    </div>
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-4xl font-semibold sm:text-5xl">Explore the <span className="text-gold">Gallery</span></h1>
      <p className="mt-2 text-muted">Search in plain language or filter by style, colour, medium and surface.</p>
      <form onSubmit={interpret} className="mt-6 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Icon name="sparkle" className="absolute left-3 top-1/2 -translate-y-1/2 text-ai-from" size={18} />
          <input className="input !pl-10" value={nl} onChange={(e) => setNl(e.target.value)} aria-label="Describe the paintings you want" placeholder="Try: Find blue abstract paintings on canvas" />
        </div>
        <button className="btn btn-ai">Interpret query</button>
      </form>
      <div className="mt-3 flex flex-wrap gap-2">
        {EXAMPLES.map((ex) => <button key={ex} type="button" className="chip chip-ai hover:opacity-80" onClick={() => interpret(null, ex)}>{ex}</button>)}
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-[230px_minmax(0,1fr)]">
        <aside aria-label="Filters">
          <button className="btn btn-outline mb-4 w-full lg:hidden" onClick={() => setShowFilters((s) => !s)} aria-expanded={showFilters}><Icon name="filter" size={16} /> Filters{activeChips.length ? ` (${activeChips.length})` : ""}</button>
          <div className={`${showFilters ? "block" : "hidden"} card p-4 lg:block`}>
            {facets.loading ? <Spinner /> : facets.error ? <ErrorBanner message={facets.error} onRetry={facets.reload} /> : sidebar}
          </div>
        </aside>
        <section aria-live="polite">
          <div className="mb-5 flex flex-wrap items-center gap-2">
            {activeChips.length > 0 && <span className="text-sm text-muted">Showing:</span>}
            {activeChips.map(({ key, value }) => (
              <button key={key + value} className="chip chip-gold" onClick={() => toggle(key, value)} aria-label={`Remove filter ${LABELS[key]} ${value}`}>
                {LABELS[key]} = {labelFor(key, value)} <Icon name="close" size={12} />
              </button>
            ))}
            {activeChips.length > 0 && <button className="ml-auto text-sm font-semibold text-gold hover:underline" onClick={() => setParams(new URLSearchParams(sort !== "popular" ? { sort } : {}), { replace: true })}>Clear all</button>}
          </div>
          <div className="mb-4 flex items-center justify-between">
            <p className="text-sm text-muted">{status.loading && page === 1 ? "Loading..." : `Showing ${items.length} of ${count} painting${count === 1 ? "" : "s"}`}</p>
            <div className="flex gap-1" role="group" aria-label="Layout">
              {[["grid", "grid"], ["list", "list"]].map(([name, icon]) => (
                <button key={name} onClick={() => setLayout(name)} aria-pressed={layout === name} aria-label={`${name} view`} className={`grid h-9 w-9 place-items-center rounded-lg border ${layout === name ? "border-gold bg-gold-soft text-gold" : "border-line"}`}><Icon name={icon} size={16} /></button>
              ))}
            </div>
          </div>
          {status.error ? <ErrorBanner message={status.error} onRetry={() => setPg({ key: filterKey, page })} /> : status.loading && page === 1 ? <CardGridSkeleton count={8} /> : items.length === 0 ? (
            <EmptyState title="No paintings match these filters" text="Try removing a filter, or describe what you are looking for in the search box above." action={<button className="btn btn-gold" onClick={() => setParams(new URLSearchParams(), { replace: true })}>Clear filters</button>} />
          ) : (
            <>
              <div className={layout === "grid" ? "grid gap-5 sm:grid-cols-2 xl:grid-cols-3" : "space-y-3"}>
                {items.map((a) => <ArtworkCard key={a.id} artwork={a} layout={layout} />)}
              </div>
              {hasMore && (
                <div className="mt-8 text-center">
                  <button className="btn btn-outline" disabled={status.loading} onClick={() => setPg({ key: filterKey, page: page + 1 })}>{status.loading ? "Loading..." : "Load more paintings"}</button>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
