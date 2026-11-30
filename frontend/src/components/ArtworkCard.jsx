import { Link } from "react-router-dom";
import FavouriteButton from "./FavouriteButton";

export default function ArtworkCard({ artwork, layout = "grid", onFavouriteChange }) {
  const a = artwork;
  if (layout === "list") {
    return (
      <Link to={`/artwork/${a.id}`} className="card group flex gap-4 overflow-hidden p-3 transition hover:border-gold">
        <div className="relative h-28 w-24 shrink-0 overflow-hidden rounded-lg sm:h-36 sm:w-32">
          <img src={a.image} alt={`${a.title} by ${a.artist_name}`} loading="lazy" className="h-full w-full object-cover" />
        </div>
        <div className="min-w-0 flex-1 py-1">
          <h3 className="truncate text-lg">{a.title}</h3>
          <p className="text-sm text-muted">{a.artist_name}</p>
          <div className="mt-2 flex flex-wrap gap-1.5"><span className="chip chip-gold">{a.category_name}</span><span className="chip">{a.style}</span><span className="chip">{a.medium} on {a.surface.toLowerCase()}</span></div>
          {a.reason && <p className="mt-2 text-xs text-muted">{a.reason}</p>}
        </div>
        <FavouriteButton artwork={a} onChange={onFavouriteChange} className="!bg-surface-2 self-start" />
      </Link>
    );
  }
  return (
    <Link to={`/artwork/${a.id}`} className="group block">
      <div className="relative aspect-[4/5] overflow-hidden rounded-xl border border-line bg-surface-2">
        <img src={a.image} alt={`${a.title} by ${a.artist_name}`} loading="lazy" className="h-full w-full object-cover transition duration-300 group-hover:scale-105" />
        <FavouriteButton artwork={a} onChange={onFavouriteChange} className="absolute right-2 top-2" />
        <span className="absolute inset-x-0 bottom-0 translate-y-full bg-gradient-to-t from-black/70 to-transparent p-3 text-sm font-semibold text-white transition group-hover:translate-y-0 group-focus-visible:translate-y-0">View details</span>
      </div>
      <h3 className="mt-3 truncate font-serif text-lg">{a.title}</h3>
      <p className="truncate text-sm text-muted">{a.artist_name}</p>
      <div className="mt-1.5 flex flex-wrap items-center gap-1.5"><span className="chip chip-gold">{a.category_name}</span>{a.tags?.[0] && <span className="chip">{a.tags[0]}</span>}</div>
      {a.reason && <p className="mt-1.5 text-xs text-muted">{a.reason}</p>}
    </Link>
  );
}
