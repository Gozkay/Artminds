import { Route, Routes, useLocation } from "react-router-dom";
import { useEffect } from "react";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import ArtworkDetail from "./pages/ArtworkDetail";
import Assistant from "./pages/Assistant";
import Dashboard from "./pages/Dashboard";
import Gallery from "./pages/Gallery";
import Home from "./pages/Home";
import Insights from "./pages/Insights";
import { Login, Register } from "./pages/AuthPages";
import NotFound from "./pages/NotFound";
import Recognition from "./pages/Recognition";
import SearchResults from "./pages/SearchResults";
import { Navigate, useParams } from "react-router-dom";

function CategoryRedirect() {
  const { slug } = useParams();
  return <Navigate to={`/gallery?category=${slug}`} replace />;
}

export default function App() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  const bare = pathname === "/login" || pathname === "/register";
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-gold focus:px-3 focus:py-2 focus:text-gold-ink">Skip to content</a>
      {!bare && <Navbar />}
      <main id="main" className="flex-1">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/gallery" element={<Gallery />} />
          <Route path="/category/:slug" element={<CategoryRedirect />} />
          <Route path="/artwork/:id" element={<ArtworkDetail />} />
          <Route path="/search" element={<SearchResults />} />
          <Route path="/recognition" element={<Recognition />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="/insights" element={<Insights />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      {!bare && <Footer />}
    </div>
  );
}
