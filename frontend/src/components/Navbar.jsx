import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const nav = useNavigate();

  return (
    <nav className="bg-indigo-600 text-white px-6 py-3 flex flex-wrap items-center justify-between gap-2">
      <Link to="/" className="font-bold text-lg">🎟️ EventBook</Link>
      <div className="flex items-center gap-4 text-sm">
        {user ? (
          <>
            <Link to="/">Events</Link>
            <Link to="/my-bookings">My Bookings</Link>
            {user.role === "admin" && <Link to="/admin">Admin</Link>}
            <span className="opacity-80">Hi, {user.name}</span>
            <button
              onClick={() => { logout(); nav("/login"); }}
              className="bg-white text-indigo-600 px-3 py-1 rounded"
            >
              Logout
            </button>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/register">Register</Link>
          </>
        )}
      </div>
    </nav>
  );
}
