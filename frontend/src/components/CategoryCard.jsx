import { Link } from "react-router-dom";

export default function CategoryCard({ category }) {
  return (
    <Link to={`/gallery?category=${category.slug}`} className="group relative block aspect-[4/3] overflow-hidden rounded-xl border border-line bg-surface-2">
      {category.cover_image && <img src={category.cover_image} alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover transition duration-300 group-hover:scale-105" />}
      <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/10 to-transparent" />
      <div className="absolute inset-x-0 bottom-0 p-3 text-white">
        <p className="font-serif text-lg leading-tight">{category.name}</p>
        <p className="text-xs opacity-80">{category.artwork_count} {category.artwork_count === 1 ? "work" : "works"}</p>
      </div>
    </Link>
  );
}
