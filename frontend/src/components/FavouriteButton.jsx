import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import api from "../api";
import { useAuth } from "../AuthContext";
import Icon from "./Icon";

export default function FavouriteButton({ artwork, onChange, className = "" }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [on, setOn] = useState(!!artwork.is_favourite);
  const [busy, setBusy] = useState(false);

  async function toggle(e) {
    e.preventDefault();
    e.stopPropagation();
    if (!user) return navigate("/login", { state: { from: location.pathname + location.search, notice: "Sign in to save favourites." } });
    if (busy) return;
    setBusy(true);
    const next = !on;
    setOn(next);
    try {
      if (next) await api.post(`/favourites/${artwork.id}/`);
      else await api.delete(`/favourites/${artwork.id}/`);
      onChange?.(next);
    } catch {
      setOn(!next);
    } finally {
      setBusy(false);
    }
  }

  return (
    <button onClick={toggle} aria-pressed={on} aria-label={on ? `Remove ${artwork.title} from favourites` : `Save ${artwork.title} to favourites`}
      className={`grid h-9 w-9 place-items-center rounded-full bg-white/90 text-neutral-700 shadow transition hover:scale-105 ${on ? "!text-red-500" : ""} ${className}`}>
      <Icon name="heart" size={18} fill={on ? "currentColor" : "none"} />
    </button>
  );
}
