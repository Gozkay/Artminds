import { useState } from "react";
import Icon from "./Icon";

export default function ThemeToggle() {
  const [theme, setTheme] = useState(document.documentElement.getAttribute("data-theme") || "light");
  function flip() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("artmind_theme", next); } catch { /* storage unavailable */ }
    setTheme(next);
  }
  return (
    <button onClick={flip} className="grid h-10 w-10 place-items-center rounded-full border border-line bg-surface hover:border-gold"
      aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}>
      <Icon name={theme === "dark" ? "sun" : "moon"} size={18} />
    </button>
  );
}
