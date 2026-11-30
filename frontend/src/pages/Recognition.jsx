import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api";
import ArtworkCard from "../components/ArtworkCard";
import Icon from "../components/Icon";
import { ErrorBanner, Palette } from "../components/ui";
import { useTitle } from "../hooks";

const TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX = 10 * 1024 * 1024;
const STEPS = ["Preprocessing image", "Extracting dominant colours", "Estimating style and category"];

export default function Recognition() {
  useTitle("Painting Recognition");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [phase, setPhase] = useState("idle"); // idle | analysing | done
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [drag, setDrag] = useState(false);
  const input = useRef(null);

  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview]);
  useEffect(() => {
    if (phase !== "analysing") return;
    const t = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 900);
    return () => clearInterval(t);
  }, [phase]);

  function pick(f) {
    setError(""); setResult(null); setPhase("idle");
    if (!f) return;
    if (!TYPES.includes(f.type)) return setError("Unsupported file type. Upload a JPG, PNG or WEBP image.");
    if (f.size > MAX) return setError("That image is larger than 10 MB. Choose a smaller file.");
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  async function analyse() {
    if (!file) return;
    setPhase("analysing"); setStep(0); setError("");
    const form = new FormData();
    form.append("image", file);
    try {
      const r = await api.post("/recognition/analyze/", form);
      setResult(r.data);
      setPhase("done");
    } catch (e) {
      setError(errorMessage(e, "The analysis failed. Please try again."));
      setPhase("idle");
    }
  }
  function reset() { setFile(null); setPreview(null); setResult(null); setPhase("idle"); setError(""); if (input.current) input.current.value = ""; }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <h1 className="text-4xl font-semibold sm:text-5xl">Painting <span className="text-gold">Recognition</span></h1>
      <p className="mt-2 max-w-2xl text-muted">Upload a photo of a painting to see its dominant colours, an estimated style and category, and similar paintings from the gallery.</p>

      {error && <div className="mt-6"><ErrorBanner message={error} /></div>}

      {!preview && (
        <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]); }}
          className={`mt-8 grid place-items-center rounded-2xl border-2 border-dashed px-6 py-20 text-center transition ${drag ? "border-gold bg-gold-soft" : "border-line bg-surface"}`}>
          <div className="grid h-14 w-14 place-items-center rounded-full bg-gold-soft text-gold"><Icon name="upload" size={26} /></div>
          <p className="mt-4 font-serif text-xl">Drag and drop a painting image</p>
          <p className="mt-1 text-sm text-muted">or</p>
          <button className="btn btn-gold mt-3" onClick={() => input.current?.click()}>Browse files</button>
          <input ref={input} type="file" accept={TYPES.join(",")} className="sr-only" aria-label="Choose an image to analyse" onChange={(e) => pick(e.target.files?.[0])} />
          <p className="mt-4 text-xs text-muted">JPG, PNG or WEBP, up to 10 MB</p>
        </div>
      )}

      {preview && (
        <div className="mt-8 grid gap-8 lg:grid-cols-2">
          <div>
            <div className="relative overflow-hidden rounded-2xl border border-line bg-surface-2">
              <img src={preview} alt="Your uploaded painting" className="max-h-[560px] w-full object-contain" />
              {phase === "analysing" && <div className="scan" aria-hidden="true" />}
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              {phase !== "done" && <button className="btn btn-ai" disabled={phase === "analysing"} onClick={analyse}><Icon name="sparkle" size={16} /> {phase === "analysing" ? "Analysing..." : "Analyse painting"}</button>}
              <button className="btn btn-outline" disabled={phase === "analysing"} onClick={reset}>{phase === "done" ? "Analyse another" : "Choose a different image"}</button>
            </div>
          </div>
          <div>
            {phase === "analysing" && (
              <ol className="card space-y-3 p-5" aria-live="polite">
                {STEPS.map((s, i) => (
                  <li key={s} className={`flex items-center gap-3 text-sm ${i <= step ? "text-ink" : "text-muted"}`}>
                    <span className={`grid h-6 w-6 place-items-center rounded-full ${i < step ? "bg-ok text-white" : i === step ? "bg-gold text-gold-ink" : "bg-surface-2"}`}>{i < step ? <Icon name="check" size={14} /> : i + 1}</span>{s}
                  </li>
                ))}
              </ol>
            )}
            {phase === "idle" && <div className="card p-5 text-sm text-muted">Ready when you are. Press <b>Analyse painting</b>.</div>}
            {phase === "done" && result && (
              <div className="space-y-4" aria-live="polite">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="card p-4"><p className="text-xs text-muted">Estimated style</p><p className="font-serif text-2xl">{result.style || "Unknown"}</p></div>
                  <div className="card p-4"><p className="text-xs text-muted">Estimated category</p><p className="font-serif text-2xl">{result.category?.name || "Unknown"}</p></div>
                </div>
                <div className="card p-4">
                  <p className="mb-2 text-sm font-semibold">Dominant colours <span className="chip ml-1">{result.color_family}</span></p>
                  <Palette colors={result.dominant_colors} size="h-10 w-10" />
                  <ul className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-muted">{result.dominant_colors.map((c) => <li key={c.hex} className="flex justify-between"><span>{c.hex}</span><span>{c.pct}%</span></li>)}</ul>
                </div>
                {result.confidence != null && (
                  <div className="card p-4">
                    <div className="flex justify-between text-sm"><span className="font-semibold">Confidence</span><span>{Math.round(result.confidence * 100)}%</span></div>
                    <div className="mt-2 h-2 rounded-full bg-surface-2"><div className="h-2 rounded-full bg-gold" style={{ width: `${Math.round(result.confidence * 100)}%` }} /></div>
                  </div>
                )}
                <div className="rounded-xl bg-ai-from/5 p-4 text-xs text-muted"><p><b className="text-ink">Method:</b> {result.method}</p><p className="mt-1">{result.note}</p></div>
              </div>
            )}
          </div>
        </div>
      )}

      {phase === "done" && result && (
        <section className="mt-12">
          <h2 className="text-2xl">Similar paintings in the gallery</h2>
          {result.similar.length === 0 ? <p className="mt-3 text-sm text-muted">No similar paintings yet. <Link to="/gallery" className="text-gold underline">Browse the gallery</Link>.</p> : (
            <div className="mt-5 grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">{result.similar.map((a) => <ArtworkCard key={a.id} artwork={a} />)}</div>
          )}
        </section>
      )}
    </div>
  );
}
