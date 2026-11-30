import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api";
import { useAuth } from "../AuthContext";
import ArtworkCard from "../components/ArtworkCard";
import Icon from "../components/Icon";
import { CardGridSkeleton, EmptyState, ErrorBanner, SectionHeader, Skeleton } from "../components/ui";
import { useGet, useTitle } from "../hooks";

const TABS = [["overview", "Overview"], ["favourites", "Favourites"], ["recent", "Recently viewed"], ["recommended", "Recommendations"], ["profile", "Profile and preferences"]];

function Grid({ res, empty, cols = "md:grid-cols-4" }) {
  if (res.loading) return <CardGridSkeleton count={4} />;
  if (res.error) return <ErrorBanner message={res.error} onRetry={res.reload} />;
  const list = Array.isArray(res.data) ? res.data : res.data?.results || [];
  if (!list.length) return empty;
  return <div className={`grid grid-cols-2 gap-4 ${cols}`}>{list.map((a) => <ArtworkCard key={a.id} artwork={a} onFavouriteChange={res.reload} />)}</div>;
}

function Overview() {
  const { user } = useAuth();
  const ins = useGet("/analytics/insights/");
  const recs = useGet("/recommendations/", { limit: 4 });
  const hist = useGet("/history/", { limit: 4 });
  const cols = useGet("/recommendations/collections/");
  const stats = ins.data?.stats;
  const cards = stats && [["Favourites", stats.favourites], ["Viewed this week", stats.viewed_this_week], ["Top style", stats.top_style || "None yet"], ["Top category", (stats.top_category || "None yet").replace(/^./, (c) => c.toUpperCase())]];
  return (
    <div className="space-y-12">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {ins.loading ? Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24" />) : ins.error ? <div className="col-span-full"><ErrorBanner message={ins.error} onRetry={ins.reload} /></div> : cards.map(([k, v]) => <div key={k} className="card p-5"><p className="text-xs text-muted">{k}</p><p className="mt-1 font-serif text-2xl">{v}</p></div>)}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-5"><h2 className="flex items-center gap-2 text-xl"><Icon name="sparkle" className="text-gold" size={18} /> Your insights</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">{(ins.data?.insights || []).map((t) => <li key={t}>{t}</li>)}</ul>
          <p className="mt-3 text-xs text-muted">{ins.data?.method}</p></section>
        <section className="card p-5"><h2 className="text-xl">Category affinity</h2>
          <div className="mt-3 space-y-3">{(ins.data?.affinity || []).map((a) => <div key={a.name}><div className="mb-1 flex justify-between text-sm"><span>{a.name}</span><span className="text-muted">{a.pct}%</span></div><div className="h-2 rounded-full bg-surface-2"><div className="h-2 rounded-full bg-gold" style={{ width: `${a.pct}%` }} /></div></div>)}
            {ins.data && !ins.data.affinity.length && <p className="text-sm text-muted">No views in the last 30 days.</p>}</div></section>
      </div>
      <section><SectionHeader title="Recommended for you" to="/dashboard?tab=recommended" /><Grid res={recs} empty={<EmptyState title="No recommendations yet" text="Browse a few paintings to get started." />} /></section>
      <section><SectionHeader title="Recently viewed" to="/dashboard?tab=recent" />
        <Grid res={hist} empty={<EmptyState title="Nothing viewed yet" text={`Welcome, ${user.username}. Open a painting and it will appear here.`} action={<Link to="/gallery" className="btn btn-gold">Explore the gallery</Link>} />} /></section>
      <section><h2 className="mb-2 text-2xl">AI-curated collections</h2><p className="mb-5 text-sm text-muted">{cols.data?.personalized ? "Built from your activity" : "Built from gallery trends"} ({cols.data?.method}).</p>
        {cols.loading ? <Skeleton className="h-48" /> : cols.error ? <ErrorBanner message={cols.error} onRetry={cols.reload} /> : (
          <div className="grid gap-4 md:grid-cols-2">{cols.data.collections.map((c) => (
            <div key={c.title} className="card p-4"><h3 className="text-lg">{c.title}</h3><p className="mb-3 text-xs text-muted">{c.description}</p>
              <div className="flex gap-2 overflow-x-auto">{c.artworks.map((a) => <Link key={a.id} to={`/artwork/${a.id}`} className="h-24 w-20 shrink-0 overflow-hidden rounded-lg border border-line"><img src={a.image} alt={a.title} loading="lazy" className="h-full w-full object-cover" /></Link>)}</div></div>
          ))}</div>
        )}</section>
    </div>
  );
}

function Profile() {
  const { user, setUser } = useAuth();
  const facets = useGet("/filters/");
  const [bio, setBio] = useState(user.bio || "");
  const [cats, setCats] = useState(user.preferred_categories || []);
  const [styles, setStyles] = useState(user.preferred_styles || []);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const flip = (list, set, v) => set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);

  async function save(e) {
    e.preventDefault(); setBusy(true); setMsg(null);
    try { const r = await api.patch("/auth/me/", { bio, preferred_categories: cats, preferred_styles: styles }); setUser(r.data); setMsg({ ok: true, text: "Preferences saved. Your recommendations will reflect them." }); }
    catch (err) { setMsg({ ok: false, text: errorMessage(err) }); } finally { setBusy(false); }
  }
  return (
    <form onSubmit={save} className="card max-w-2xl space-y-6 p-6">
      <div><p className="text-sm text-muted">Signed in as</p><p className="font-serif text-2xl">{user.username}</p><p className="text-sm text-muted">{user.email}</p>{user.is_staff && <a className="mt-2 inline-block text-sm text-gold underline" href={(import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api").replace(/\/api\/?$/, "") + "/admin/"}>Open admin site</a>}</div>
      <div><label htmlFor="bio" className="mb-1 block text-sm font-medium">About you</label><textarea id="bio" className="input" rows={3} maxLength={500} value={bio} onChange={(e) => setBio(e.target.value)} /></div>
      <fieldset><legend className="mb-2 text-sm font-medium">Preferred categories</legend><div className="flex flex-wrap gap-2">
        {(facets.data?.categories || []).map((c) => <button type="button" key={c.value} aria-pressed={cats.includes(c.value)} onClick={() => flip(cats, setCats, c.value)} className={`chip !px-3 !py-1.5 ${cats.includes(c.value) ? "chip-gold !border-gold" : ""}`}>{c.label}</button>)}</div></fieldset>
      <fieldset><legend className="mb-2 text-sm font-medium">Preferred styles</legend><div className="flex flex-wrap gap-2">
        {(facets.data?.styles || []).map((s) => <button type="button" key={s.value} aria-pressed={styles.includes(s.value)} onClick={() => flip(styles, setStyles, s.value)} className={`chip !px-3 !py-1.5 ${styles.includes(s.value) ? "chip-gold !border-gold" : ""}`}>{s.value}</button>)}</div></fieldset>
      {msg && <p role="status" className={`rounded-xl px-4 py-3 text-sm ${msg.ok ? "bg-ok/10 text-ok" : "bg-danger/10 text-danger"}`}>{msg.text}</p>}
      <button className="btn btn-gold" disabled={busy}>{busy ? "Saving..." : "Save preferences"}</button>
    </form>
  );
}

export default function Dashboard() {
  useTitle("Dashboard");
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const tab = TABS.some(([k]) => k === params.get("tab")) ? params.get("tab") : "overview";
  const favs = useGet("/favourites/", undefined, tab === "favourites");
  const recent = useGet("/history/", { limit: 24 }, tab === "recent");
  const recs = useGet("/recommendations/", { limit: 12 }, tab === "recommended");
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-4xl font-semibold">Welcome back, <span className="text-gold">{user.username}</span></h1>
      <div role="tablist" aria-label="Dashboard sections" className="mt-6 flex gap-2 overflow-x-auto border-b border-line pb-px">
        {TABS.map(([k, label]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setParams(k === "overview" ? {} : { tab: k })} className={`whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-medium ${tab === k ? "border-gold text-gold" : "border-transparent text-muted hover:text-ink"}`}>{label}</button>)}
      </div>
      <div className="mt-8" role="tabpanel">
        {tab === "overview" && <Overview />}
        {tab === "favourites" && <Grid res={favs} cols="md:grid-cols-4" empty={<EmptyState title="No favourites yet" text="Tap the heart on any painting to save it here." action={<Link to="/gallery" className="btn btn-gold">Explore the gallery</Link>} />} />}
        {tab === "recent" && <Grid res={recent} empty={<EmptyState title="Nothing viewed yet" text="Paintings you open will appear here." />} />}
        {tab === "recommended" && <div><p className="mb-4 text-sm text-muted">{recs.data?.personalized ? "Ranked from your favourites, views and preferences." : "Popular paintings. Favourite a few to personalise this list."} Method: {recs.data?.method || "rule-based content scoring"}.</p><Grid res={recs} empty={<EmptyState title="No recommendations yet" />} /></div>}
        {tab === "profile" && <Profile />}
      </div>
    </div>
  );
}
