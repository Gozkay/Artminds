export default function Mascot({ size = 150 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 160 160" role="img" aria-label="ArtMind painter robot">
      <ellipse cx="80" cy="150" rx="42" ry="6" fill="#000" opacity=".15" />
      <rect x="30" y="52" width="100" height="78" rx="38" fill="#f4f6ff" stroke="#c9d0ee" strokeWidth="3" />
      <rect x="42" y="64" width="76" height="46" rx="23" fill="#101a3f" />
      <ellipse cx="64" cy="86" rx="8" ry="10" fill="#38d0ff" /><ellipse cx="96" cy="86" rx="8" ry="10" fill="#38d0ff" />
      <path d="M70 102q10 7 20 0" stroke="#38d0ff" strokeWidth="3" fill="none" strokeLinecap="round" />
      <rect x="20" y="76" width="14" height="26" rx="7" fill="#c9d0ee" /><rect x="126" y="76" width="14" height="26" rx="7" fill="#c9d0ee" />
      <line x1="80" y1="52" x2="80" y2="36" stroke="#c9d0ee" strokeWidth="4" strokeLinecap="round" /><circle cx="80" cy="32" r="6" fill="#f2b544" />
      <ellipse cx="116" cy="132" rx="26" ry="15" fill="#e8b878" stroke="#b9854a" strokeWidth="2" transform="rotate(-18 116 132)" />
      <circle cx="104" cy="130" r="4" fill="#e11d48" /><circle cx="116" cy="124" r="4" fill="#2563eb" /><circle cx="128" cy="132" r="4" fill="#16a34a" /><circle cx="112" cy="140" r="4" fill="#f2b544" />
      <line x1="136" y1="110" x2="150" y2="64" stroke="#8a5a2b" strokeWidth="5" strokeLinecap="round" /><path d="M150 64l4-14-9 9z" fill="#222" />
    </svg>
  );
}
