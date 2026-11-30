import { Link } from "react-router-dom";
import Logo from "./Logo";

const cols = [
  ["Explore", [["Gallery", "/gallery"], ["Popular", "/gallery?sort=popular"], ["Trending", "/gallery?sort=trending"], ["New arrivals", "/gallery?sort=newest"]]],
  ["Categories", [["Abstract", "/gallery?category=abstract"], ["Landscape", "/gallery?category=landscape"], ["Flower", "/gallery?category=flower"], ["Figurative", "/gallery?category=figurative"]]],
  ["AI tools", [["AI Assistant", "/assistant"], ["Painting recognition", "/recognition"], ["Style insights", "/insights"]]],
  ["Account", [["Dashboard", "/dashboard"], ["Saved favourites", "/dashboard?tab=favourites"], ["Preferences", "/dashboard?tab=profile"]]],
];

export default function Footer() {
  return (
    <footer className="mt-20 border-t border-line bg-surface">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-[1.3fr_repeat(4,1fr)]">
        <div><Logo /><p className="mt-3 max-w-xs text-sm text-muted">An AI-powered digital painting gallery for curious viewers.</p></div>
        {cols.map(([title, links]) => (
          <div key={title}>
            <h4 className="mb-3 text-sm font-semibold">{title}</h4>
            <ul className="space-y-2 text-sm text-muted">{links.map(([label, to]) => <li key={label}><Link to={to} className="hover:text-gold">{label}</Link></li>)}</ul>
          </div>
        ))}
      </div>
      <div className="border-t border-line py-5 text-center text-xs text-muted">© 2026 ArtMind Gallery. Aptech eProject.</div>
    </footer>
  );
}
