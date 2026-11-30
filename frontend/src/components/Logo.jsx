import { Link } from "react-router-dom";

export function PaletteMark({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <path d="M32 6C17 6 6 17 6 31c0 14 10 24 23 24 4 0 5-3 3-6-2-4 0-8 5-8h8c6 0 11-4 11-10C56 17 46 6 32 6z" fill="#f2b544" />
      <circle cx="20" cy="26" r="4" fill="#e11d48" /><circle cx="32" cy="18" r="4" fill="#2563eb" />
      <circle cx="44" cy="24" r="4" fill="#16a34a" /><circle cx="18" cy="40" r="4" fill="#7c3aed" />
    </svg>
  );
}

export default function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2" aria-label="ArtMind home">
      <PaletteMark />
      <span className="font-serif text-2xl font-semibold">ArtMind</span>
    </Link>
  );
}
