import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Leaf, LogOut, Menu, ShieldCheck, User, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

function Navbar() {
  const { isAuthenticated, user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate("/login");
  };

  const closeMenu = () => setMenuOpen(false);

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand" onClick={closeMenu}>
          <span className="brand-logo">
            <Leaf size={20} />
          </span>
          <span className="brand-text">
            Nutri<span>Wise</span>
          </span>
        </Link>

        <button
          type="button"
          className="menu-toggle"
          aria-label="Toggle navigation menu"
          onClick={() => setMenuOpen((prev) => !prev)}
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>

        <nav className={`nav-links ${menuOpen ? "open" : ""}`}>
          <NavLink to="/" end onClick={closeMenu}>
            Home
          </NavLink>
          <NavLink to="/about" onClick={closeMenu}>
            About
          </NavLink>

          {!isAuthenticated ? (
            <>
              <NavLink to="/login" onClick={closeMenu}>
                Login
              </NavLink>
              <NavLink to="/register" className="nav-cta" onClick={closeMenu}>
                Register
              </NavLink>
            </>
          ) : (
            <>
              <NavLink
                to={user?.role === "admin" ? "/admin" : "/dashboard"}
                onClick={closeMenu}
              >
                {user?.role === "admin" ? (
                  <span className="inline-icon">
                    <ShieldCheck size={16} /> Admin Dashboard
                  </span>
                ) : (
                  <span className="inline-icon">
                    <User size={16} /> Dashboard
                  </span>
                )}
              </NavLink>
              <button type="button" className="btn-logout-nav" onClick={handleLogout}>
                <LogOut size={16} />
                <span>Logout</span>
              </button>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}

export default Navbar;
