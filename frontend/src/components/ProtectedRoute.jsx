import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { Spinner } from "./ui";

export default function ProtectedRoute({ children }) {
  const { user, ready } = useAuth();
  const location = useLocation();
  if (!ready) return <div className="grid min-h-[50vh] place-items-center"><Spinner /></div>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search, notice: "Please sign in to continue." }} />;
  return children;
}
