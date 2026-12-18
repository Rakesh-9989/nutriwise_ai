import { useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { LogOut, Menu, ShieldCheck, User, UserPlus, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

function NutriWiseLogo() {
  return (
    <svg viewBox="0 0 40 40" width="34" height="34" fill="none" aria-hidden="true">
      <path
        d="M19 6C10.5 6 5 11.8 5 20.2C5 28.5 11.2 34.5 19.6 34.5C27.4 34.5 34.5 28.2 35 17.5C35.2 12.2 35 7.5 35 5.5C30.8 6.8 25.4 6 19 6Z"
        fill="#399e26"
      />
      <path
        d="M10.5 13.5C7.2 16.4 6.5 21.8 9 27.5C8 20.2 10.6 15.2 15.5 12.2C13.5 12.2 11.8 12.6 10.5 13.5Z"
        fill="#7fd152"
      />
      <path
        d="M19.8 11.5V29.5M17 11.8V17.6C17 19.2 18.2 20.4 19.8 20.4C21.4 20.4 22.6 19.2 22.6 17.6V11.8M19.8 11.5V17.5"
        stroke="#ffffff"
        strokeWidth="1.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function Navbar() {
  const { isAuthenticated, user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate("/login");
  };

  const closeMenu = () => setMenuOpen(false);

  const handleSectionLink = (sectionId) => (e) => {
    e.preventDefault();
    closeMenu();
    if (location.pathname !== "/") {
      navigate(`/#${sectionId}`);
      setTimeout(() => {
        document.getElementById(sectionId)?.scrollIntoView({ behavior: "smooth" });
      }, 120);
      return;
    }
    document.getElementById(sectionId)?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand" onClick={closeMenu}>
          <span className="brand-logo-custom">
            <NutriWiseLogo />
          </span>
          <span className="brand-stack">
            <span className="brand-text">
              Nutri<span>Wise</span>
            </span>
            <span className="brand-tagline">Eat Smart &bull; Live Healthy</span>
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
          <div className="nav-center-group">
            <NavLink to="/" end className="nav-center-link" onClick={closeMenu}>
              Home
            </NavLink>
            <NavLink to="/about" className="nav-center-link" onClick={closeMenu}>
              About
            </NavLink>
            <a
              href="/#features"
              className="nav-center-link"
              onClick={handleSectionLink("features")}
            >
              Features
            </a>
            <a
              href="/#contact"
              className="nav-center-link"
              onClick={handleSectionLink("contact")}
            >
              Contact
            </a>
          </div>

          <div className="nav-auth-group">
            {!isAuthenticated ? (
              <>
                <NavLink to="/login" className="nav-pill-login" onClick={closeMenu}>
                  <User size={15} />
                  <span>Login</span>
                </NavLink>
                <NavLink to="/register" className="nav-pill-register" onClick={closeMenu}>
                  <UserPlus size={15} />
                  <span>Register</span>
                </NavLink>
              </>
            ) : (
              <>
                <NavLink
                  to={user?.role === "admin" ? "/admin" : "/dashboard"}
                  className="nav-pill-register"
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
          </div>
        </nav>
      </div>
    </header>
  );
}

export default Navbar;
