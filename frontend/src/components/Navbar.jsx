import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { useGet } from "../hooks";
import Icon from "./Icon";
import Logo from "./Logo";
import ThemeToggle from "./ThemeToggle";

const linkCls = ({ isActive }) =>
  `relative whitespace-nowrap py-1 text-sm font-medium transition hover:text-gold ${isActive ? "text-gold after:absolute after:inset-x-0 after:-bottom-1 after:h-0.5 after:bg-gold" : "text-ink"}`;

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { data: cats } = useGet("/categories/");
  const [open, setOpen] = useState(false);
  const [catOpen, setCatOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [q, setQ] = useState("");
  const catRef = useRef(null);
  const menuRef = useRef(null);

  useEffect(() => { setOpen(false); setCatOpen(false); setMenuOpen(false); }, [location.pathname, location.search]);
  useEffect(() => {
    const close = (e) => {
      if (catRef.current && !catRef.current.contains(e.target)) setCatOpen(false);
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  function submit(e) {
    e.preventDefault();
    if (q.trim()) navigate(`/search?q=${encodeURIComponent(q.trim())}`);
  }

  const searchBox = (
    <form onSubmit={submit} role="search" className="flex w-full items-center gap-2 rounded-full border border-line bg-surface px-4 py-2 focus-within:border-gold">
      <Icon name="search" size={18} className="text-muted" />
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search paintings, artists, styles..." aria-label="Search paintings"
        className="w-full bg-transparent text-sm outline-none placeholder:text-muted" />
    </form>
  );

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-bg/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3 sm:px-6">
        <Logo />
        <nav className="ml-4 hidden items-center gap-6 lg:flex" aria-label="Main">
          <NavLink to="/" end className={linkCls}>Home</NavLink>
          <NavLink to="/gallery" className={linkCls}>Gallery</NavLink>
          <div className="relative" ref={catRef}>
            <button className="flex items-center gap-1 py-1 text-sm font-medium hover:text-gold" aria-expanded={catOpen} aria-haspopup="menu" onClick={() => setCatOpen((o) => !o)}>
              Categories <Icon name="chevron" size={14} />
            </button>
            {catOpen && (
              <div role="menu" className="card absolute left-0 top-9 z-50 w-48 p-2 shadow-xl">
                {(cats || []).map((c) => (
                  <Link key={c.slug} role="menuitem" to={`/gallery?category=${c.slug}`} className="block rounded-lg px-3 py-2 text-sm hover:bg-surface-2">{c.name}</Link>
                ))}
              </div>
            )}
          </div>
          <NavLink to="/assistant" className={linkCls}>AI Assistant</NavLink>
          <NavLink to="/recognition" className={linkCls}>Recognition</NavLink>
          <NavLink to="/dashboard" className={linkCls}>Dashboard</NavLink>
        </nav>
        <div className="ml-auto hidden w-full max-w-xs xl:block">{searchBox}</div>
        <div className="ml-auto flex items-center gap-2 xl:ml-0">
          <ThemeToggle />
          {user ? (
            <div className="relative" ref={menuRef}>
              <button onClick={() => setMenuOpen((o) => !o)} aria-expanded={menuOpen} aria-label="Account menu"
                className="grid h-10 w-10 place-items-center rounded-full bg-gold font-semibold uppercase text-gold-ink">{user.username[0]}</button>
              {menuOpen && (
                <div className="card absolute right-0 top-12 w-48 p-2 shadow-xl">
                  <p className="truncate px-3 py-1 text-xs text-muted">Signed in as {user.username}</p>
                  <Link to="/dashboard" className="block rounded-lg px-3 py-2 text-sm hover:bg-surface-2">Dashboard</Link>
                  <Link to="/dashboard?tab=favourites" className="block rounded-lg px-3 py-2 text-sm hover:bg-surface-2">Favourites</Link>
                  <button onClick={async () => { await logout(); navigate("/"); }} className="block w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-surface-2">Sign out</button>
                </div>
              )}
            </div>
          ) : (
            <div className="hidden items-center gap-2 sm:flex">
              <Link to="/login" className="btn btn-outline !py-2">Sign in</Link>
              <Link to="/register" className="btn btn-gold !py-2">Join free</Link>
            </div>
          )}
          <button className="grid h-10 w-10 place-items-center rounded-full border border-line lg:hidden" aria-label="Open menu" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
            <Icon name={open ? "close" : "menu"} size={20} />
          </button>
        </div>
      </div>
      {open && (
        <div className="border-t border-line bg-bg px-4 py-4 lg:hidden">
          <div className="mb-4">{searchBox}</div>
          <nav className="flex flex-col gap-1" aria-label="Mobile">
            {[["/", "Home"], ["/gallery", "Gallery"], ["/assistant", "AI Assistant"], ["/recognition", "Recognition"], ["/dashboard", "Dashboard"], ["/insights", "Insights"]].map(([to, label]) => (
              <NavLink key={to} to={to} end={to === "/"} className="rounded-lg px-3 py-2.5 text-sm font-medium hover:bg-surface-2">{label}</NavLink>
            ))}
            <p className="mt-2 px-3 text-xs text-muted">Categories</p>
            <div className="flex flex-wrap gap-2 px-3 pb-2">
              {(cats || []).map((c) => <Link key={c.slug} to={`/gallery?category=${c.slug}`} className="chip">{c.name}</Link>)}
            </div>
            {!user && (
              <div className="mt-2 flex gap-2 px-3"><Link to="/login" className="btn btn-outline flex-1">Sign in</Link><Link to="/register" className="btn btn-gold flex-1">Join free</Link></div>
            )}
          </nav>
        </div>
      )}
    </header>
  );
}
