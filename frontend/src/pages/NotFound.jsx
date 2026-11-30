import { Link } from "react-router-dom";
import { EmptyState } from "../components/ui";
import { useTitle } from "../hooks";

export default function NotFound() {
  useTitle("Page not found");
  return <div className="mx-auto max-w-2xl px-4 py-20"><EmptyState title="Page not found" text="The page you are looking for does not exist." action={<Link to="/" className="btn btn-gold">Go home</Link>} /></div>;
}
