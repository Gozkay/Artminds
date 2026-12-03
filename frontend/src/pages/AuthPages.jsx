import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../api";
import { useAuth } from "../AuthContext";
import Icon from "../components/Icon";
import Logo from "../components/Logo";
import { ErrorBanner } from "../components/ui";
import { useGet, useTitle } from "../hooks";

function Shell({ title, subtitle, children }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden lg:block">
        <img src="/auth.jpg" alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/70 to-black/10" />
        <div className="absolute bottom-10 left-10 right-10 text-white"><p className="font-serif text-4xl">Discover art with AI intelligence.</p><p className="mt-2 opacity-80">Explore. Learn. Be inspired.</p></div>
      </div>
      <div className="flex flex-col justify-center px-6 py-10 sm:px-16">
        <div className="mx-auto w-full max-w-md">
          <Logo />
          <h1 className="mt-8 text-3xl">{title}</h1>
          <p className="mt-1 text-sm text-muted">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>
      </div>
    </div>
  );
}

function Field({ label, id, type, ...props }) {
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">{label}</label>
      <div className={isPassword ? "relative" : undefined}>
        <input id={id} type={isPassword && visible ? "text" : type}
          className={`input ${isPassword ? "pr-12" : ""}`} {...props} />
        {isPassword && (
          <button type="button" className="absolute inset-y-0 right-2 my-auto grid h-9 w-9 place-items-center rounded-lg text-muted hover:text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-gold"
            onClick={() => setVisible((value) => !value)}
            aria-label={visible ? "Hide password" : "Show password"}
            aria-pressed={visible} aria-controls={id}>
            <Icon name={visible ? "eyeOff" : "eye"} size={19} />
          </button>
        )}
      </div>
    </div>
  );
}

export function Login() {
  useTitle("Sign in");
  const { login } = useAuth();
  const navigate = useNavigate();
  const { state } = useLocation();
  const [form, setForm] = useState({ identifier: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError("");
    try { await login(form.identifier, form.password); navigate(state?.from || "/dashboard", { replace: true }); }
    catch (err) { setError(errorMessage(err, "Could not sign in.")); } finally { setBusy(false); }
  }
  return (
    <Shell title="Welcome back" subtitle="Sign in to see your favourites and recommendations.">
      {state?.notice && <p className="mb-4 rounded-xl bg-gold-soft px-4 py-3 text-sm text-gold">{state.notice}</p>}
      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
      <form onSubmit={submit} className="space-y-4">
        <Field id="identifier" label="Username or email" value={form.identifier} onChange={(e) => setForm({ ...form, identifier: e.target.value })} autoComplete="username" required />
        <Field id="password" label="Password" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="current-password" required />
        <button className="btn btn-gold w-full" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</button>
      </form>
      <p className="mt-5 text-sm text-muted">New to ArtMind? <Link to="/register" state={state} className="font-semibold text-gold hover:underline">Create an account</Link></p>
      <p className="mt-2 text-sm"><Link to="/" className="text-muted hover:text-gold">Continue as a guest</Link></p>
    </Shell>
  );
}

function strength(pw) {
  let s = 0;
  if (pw.length >= 8) s++;
  if (pw.length >= 12) s++;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) s++;
  if (/\d/.test(pw) && /[^A-Za-z0-9]/.test(pw)) s++;
  return s;
}

export function Register() {
  useTitle("Create account");
  const { register } = useAuth();
  const navigate = useNavigate();
  const { state } = useLocation();
  const cats = useGet("/categories/");
  const [form, setForm] = useState({ username: "", email: "", password: "", confirm: "" });
  const [picked, setPicked] = useState([]);
  const [terms, setTerms] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const score = strength(form.password);

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirm) return setError("Passwords do not match.");
    if (!terms) return setError("Please accept the terms to continue.");
    setBusy(true);
    try {
      await register({ username: form.username, email: form.email, password: form.password, preferred_categories: picked });
      navigate(state?.from || "/dashboard", { replace: true });
    } catch (err) { setError(errorMessage(err, "Could not create the account.")); } finally { setBusy(false); }
  }
  return (
    <Shell title="Create your account" subtitle="Save favourites and get personalised recommendations.">
      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
      <form onSubmit={submit} className="space-y-4">
        <Field id="username" label="Username" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} minLength={3} maxLength={30} autoComplete="username" required />
        <Field id="email" label="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} autoComplete="email" required />
        <div>
          <Field id="password" label="Password" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="new-password" minLength={8} required />
          <div className="mt-2 flex gap-1" aria-hidden="true">{[0, 1, 2, 3].map((i) => <span key={i} className={`h-1.5 flex-1 rounded-full ${i < score ? (score < 2 ? "bg-danger" : score < 4 ? "bg-gold" : "bg-ok") : "bg-surface-2"}`} />)}</div>
          <p className="mt-1 text-xs text-muted">Use at least 8 characters. Mix upper and lower case, numbers and symbols.</p>
        </div>
        <Field id="confirm" label="Confirm password" type="password" value={form.confirm} onChange={(e) => setForm({ ...form, confirm: e.target.value })} autoComplete="new-password" required />
        <fieldset>
          <legend className="mb-2 text-sm font-medium">Favourite categories (optional)</legend>
          <div className="flex flex-wrap gap-2">
            {(cats.data || []).map((c) => (
              <button type="button" key={c.slug} aria-pressed={picked.includes(c.slug)} onClick={() => setPicked((p) => (p.includes(c.slug) ? p.filter((x) => x !== c.slug) : [...p, c.slug]))}
                className={`chip !px-3 !py-1.5 ${picked.includes(c.slug) ? "chip-gold !border-gold" : ""}`}>{c.name}</button>
            ))}
          </div>
        </fieldset>
        <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1 accent-[var(--gold)]" checked={terms} onChange={(e) => setTerms(e.target.checked)} /> I agree to the terms of use of this demo gallery.</label>
        <button className="btn btn-gold w-full" disabled={busy}>{busy ? "Creating account..." : "Create account"}</button>
      </form>
      <p className="mt-5 text-sm text-muted">Already have an account? <Link to="/login" state={state} className="font-semibold text-gold hover:underline">Sign in</Link></p>
    </Shell>
  );
}
