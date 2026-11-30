import { useCallback, useEffect, useRef, useState } from "react";
import api, { errorMessage } from "./api";

/** GET helper: returns { data, loading, error, reload }. Re-fetches when url/params change. */
export function useGet(url, params, enabled = true) {
  const [state, setState] = useState({ data: null, loading: enabled, error: null });
  const key = JSON.stringify([url, params]);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    setState((s) => ({ ...s, loading: true, error: null }));
    api
      .get(url, { params, paramsSerializer: { indexes: null } })
      .then((r) => !cancelled && setState({ data: r.data, loading: false, error: null }))
      .catch((e) => !cancelled && setState({ data: null, loading: false, error: errorMessage(e) }));
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, enabled, tick]);
  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { ...state, reload };
}

export function useTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | ArtMind` : "ArtMind: Discover Art with AI";
  }, [title]);
}

export function useOnce(fn, cond) {
  const done = useRef(false);
  useEffect(() => {
    if (cond && !done.current) {
      done.current = true;
      fn();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cond]);
}
