import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import ArtworkCard from "../components/ArtworkCard";
import CategoryCard from "../components/CategoryCard";
import Icon from "../components/Icon";
import Mascot from "../components/Mascot";
import { CardGridSkeleton, ErrorBanner, SectionHeader, Skeleton } from "../components/ui";
import { useGet, useTitle } from "../hooks";

const STEPS = [
  ["compass", "Explore", "Browse curated paintings by category, style, colour, medium and surface."],
  ["chat", "Ask AI", "Describe what you want in plain language and get matching paintings."],
  ["scan", "Recognise", "Upload a painting to see its dominant colours, likely style and similar works."],
  ["heart", "Save and personalise", "Favourite paintings and get recommendations that learn from your activity."],
];

function Change({ pct }) {
  if (pct === null || pct === undefined) return <span className="chip chip-ai">New</span>;
  const up = pct >= 0;
  return <span className={`text-xs font-semibold ${up ? "text-ok" : "text-danger"}`}>{up ? "+" : ""}{pct}%</span>;
}

export default function Home() {
  useTitle("");
  const { user } = useAuth();
  const navigate = useNavigate();
  const [prompt, setPrompt] = useState("");
  const cats = useGet("/categories/");
  const popular = useGet("/recommendations/popular/", { limit: 4 });
  const overview = useGet("/analytics/overview/");
  const insights = useGet("/analytics/insights/", undefined, !!user);

  function ask(e) {
    e.preventDefault();
    navigate(prompt.trim() ? `/assistant?q=${encodeURIComponent(prompt.trim())}` : "/assistant");
  }

  return (
    <>
      <section className="relative overflow-hidden border-b border-line">
        <img src="/hero.jpg" alt="" className="absolute inset-0 h-full w-full object-cover opacity-80" />
        <div className="absolute inset-0 bg-gradient-to-r from-bg via-bg/90 to-bg/30" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-10 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
          <div>
            <span className="chip chip-ai mb-5"><Icon name="sparkle" size={14} /> Curated by ArtMind AI</span>
            <h1 className="text-4xl font-semibold leading-tight sm:text-6xl">Discover Art with <span className="text-gold">AI Intelligence</span></h1>
            <p className="mt-4 font-serif text-xl text-gold">Explore. Learn. Be Inspired.</p>
            <p className="mt-3 max-w-md text-muted">Your intelligent gateway to a world of paintings, powered by AI recommendations, natural-language search and image recognition.</p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link to="/gallery" className="btn btn-gold">Explore Gallery <Icon name="arrow" size={16} /></Link>
              <Link to="/assistant" className="btn btn-outline"><Icon name="chat" size={16} /> Try AI Assistant</Link>
            </div>
          </div>
          <div className="relative lg:justify-self-end">
            <form onSubmit={ask} className="card w-full max-w-md p-5 shadow-xl backdrop-blur">
              <div className="flex items-center gap-3">
                <div className="shrink-0"><Mascot size={72} /></div>
                <div><p className="font-serif text-lg">ArtMind Companion</p><p className="text-xs text-muted">Ask about paintings, styles and techniques</p></div>
              </div>
              <label htmlFor="hero-ask" className="sr-only">Ask ArtMind anything</label>
              <div className="mt-4 flex items-stretch gap-2">
                <input id="hero-ask" className="input" value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="e.g. Show me abstract paintings with blue tones" />
                <button className="btn btn-ai !px-3" aria-label="Ask"><Icon name="send" size={18} /></button>
              </div>
            </form>
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-7xl space-y-16 px-4 py-14 sm:px-6">
        <section aria-labelledby="cat-h">
          <SectionHeader title="Explore by Category" to="/gallery" />
          {cats.error ? <ErrorBanner message={cats.error} onRetry={cats.reload} /> : (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
              {cats.loading ? Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="aspect-[4/3]" />) : cats.data.map((c) => <CategoryCard key={c.slug} category={c} />)}
            </div>
          )}
        </section>

        <section className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
          <div className="card flex flex-col p-6">
            <div className="flex items-center gap-2"><Icon name="sparkle" className="text-gold" /><h2 className="text-xl">Your Personal Art Journey</h2></div>
            <p className="mt-1 text-sm text-muted">Tailored recommendations and insights shaped by the paintings you view and save.</p>
            {user && insights.data?.affinity?.length ? (
              <div className="mt-5 space-y-3" aria-label="Category affinity">
                <p className="text-xs font-semibold text-muted">Your most-viewed categories (last 30 days)</p>
                {insights.data.affinity.slice(0, 4).map((a) => (
                  <div key={a.name}>
                    <div className="mb-1 flex justify-between text-xs"><span>{a.name}</span><span className="text-muted">{a.pct}%</span></div>
                    <div className="h-2 rounded-full bg-surface-2"><div className="h-2 rounded-full bg-gold" style={{ width: `${a.pct}%` }} /></div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-5 rounded-xl bg-surface-2 p-4 text-sm text-muted">{user ? "View and favourite a few paintings and your category affinity will appear here." : "Create a free account to see your viewing history, favourite categories and recommendations."}</p>
            )}
            <Link to={user ? "/dashboard" : "/register"} className="btn btn-gold mt-auto self-start !mt-6">{user ? "View Dashboard" : "Create free account"} <Icon name="arrow" size={16} /></Link>
          </div>
          <div>
            <SectionHeader title="Popular Right Now" to="/gallery?sort=popular" />
            {popular.error ? <ErrorBanner message={popular.error} onRetry={popular.reload} /> : popular.loading ? <CardGridSkeleton count={4} /> : (
              <div className="grid grid-cols-2 gap-4 md:grid-cols-4">{popular.data.map((a) => <ArtworkCard key={a.id} artwork={a} />)}</div>
            )}
          </div>
        </section>

        <section>
          <h2 className="mb-5 text-2xl sm:text-3xl">How it works</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(([icon, title, text]) => (
              <div key={title} className="card p-5">
                <div className="mb-3 grid h-10 w-10 place-items-center rounded-lg bg-gold-soft text-gold"><Icon name={icon} /></div>
                <h3 className="text-lg">{title}</h3><p className="mt-1 text-sm text-muted">{text}</p>
              </div>
            ))}
          </div>
        </section>

        <section>
          <SectionHeader title="Trending Styles" to="/insights" linkText="See insights" />
          {overview.loading ? <Skeleton className="h-24" /> : overview.error ? <ErrorBanner message={overview.error} onRetry={overview.reload} /> : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {overview.data.style_trends.length === 0 && <p className="text-sm text-muted">Trends appear once people start viewing paintings.</p>}
              {overview.data.style_trends.slice(0, 4).map((t) => (
                <Link key={t.style} to={`/gallery?style=${encodeURIComponent(t.style)}`} className="card flex items-center justify-between p-4 hover:border-gold">
                  <div><p className="font-serif text-lg">{t.style}</p><p className="text-xs text-muted">{t.views} views this week</p></div>
                  <Change pct={t.change_pct} />
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </>
  );
}
