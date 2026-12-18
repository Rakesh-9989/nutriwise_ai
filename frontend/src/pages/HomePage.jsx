import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, FileText, Mail, Sparkles, UserCheck } from "lucide-react";
import grapesImg from "../assets/home/grapes.png";
import avocadoImg from "../assets/home/avocado.png";
import orangeImg from "../assets/home/orange.png";
import { useAuth } from "../context/AuthContext";
import { fetchSiteContent } from "../services/dietService";

function SparkleAccent({ className = "" }) {
  return (
    <svg
      className={`mindful-doodle ${className}`}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M28 10L30.8 18.2L39 21L30.8 23.8L28 32L25.2 23.8L17 21L25.2 18.2L28 10Z"
        fill="#3b8d2c"
      />
      <path
        d="M46 31L47.7 36.3L53 38L47.7 39.7L46 45L44.3 39.7L39 38L44.3 36.3L46 31Z"
        fill="#5aa844"
      />
    </svg>
  );
}

function MotionLines({ className = "" }) {
  return (
    <svg
      className={`mindful-motion ${className}`}
      viewBox="0 0 46 36"
      fill="none"
      aria-hidden="true"
    >
      <path d="M8 24C18 26 29 22 38 14" stroke="#4f993c" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M14 31C23 32 32 28 40 22" stroke="#6bb456" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function OliveBranchIllustration() {
  return (
    <svg
      className="mindful-branch"
      viewBox="0 0 300 220"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="leafDark" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#3c7a34" />
          <stop offset="100%" stopColor="#1e4620" />
        </linearGradient>
        <linearGradient id="leafFresh" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#65a844" />
          <stop offset="100%" stopColor="#2e6b29" />
        </linearGradient>
        <linearGradient id="leafLight" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#86c65f" />
          <stop offset="100%" stopColor="#468639" />
        </linearGradient>
      </defs>
      <path
        d="M298 205C245 170 190 135 128 84C98 60 72 42 42 26"
        stroke="#2c4f24"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M210 148C178 156 146 160 105 152"
        stroke="#365c2b"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <path
        d="M158 108C154 78 164 46 184 22"
        stroke="#365c2b"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <path d="M52 32C30 16 14 20 8 36C24 44 42 42 52 32Z" fill="url(#leafFresh)" />
      <path d="M78 52C64 26 42 18 28 28C42 46 62 56 78 52Z" fill="url(#leafDark)" />
      <path d="M84 56C66 70 46 72 34 62C48 48 68 46 84 56Z" fill="url(#leafLight)" />
      <path d="M114 76C106 48 88 32 72 38C82 60 98 76 114 76Z" fill="url(#leafFresh)" />
      <path d="M122 82C102 98 78 102 64 90C82 74 104 70 122 82Z" fill="url(#leafDark)" />
      <path d="M158 106C136 82 126 52 140 34C158 54 166 84 158 106Z" fill="url(#leafDark)" />
      <path d="M174 52C168 28 180 10 198 6C200 28 190 46 174 52Z" fill="url(#leafLight)" />
      <path d="M170 72C194 64 214 48 218 30C196 34 178 50 170 72Z" fill="url(#leafFresh)" />
      <path d="M152 148C136 126 112 120 94 130C110 148 134 156 152 148Z" fill="url(#leafFresh)" />
      <path d="M126 156C108 176 84 182 68 172C84 154 108 148 126 156Z" fill="url(#leafDark)" />
      <path d="M188 144C178 118 190 92 212 82C216 108 206 132 188 144Z" fill="url(#leafLight)" />
      <path d="M214 148C224 120 248 104 270 108C258 134 236 150 214 148Z" fill="url(#leafDark)" />
      <path d="M222 158C198 178 182 200 188 216C212 204 226 182 222 158Z" fill="url(#leafFresh)" />
      <path d="M254 174C236 192 228 210 236 220C256 210 264 192 254 174Z" fill="url(#leafDark)" />
      <path d="M258 164C274 142 290 132 300 138C294 158 278 168 258 164Z" fill="url(#leafLight)" />
    </svg>
  );
}

const DEFAULT_HERO_TITLE = "Personalized Diet Plans Built Around Your Health";

function HomePage() {
  const { isAuthenticated, user } = useAuth();
  const [content, setContent] = useState({
    hero_title: "Transform Your Health Through Mindful Nutrition",
    hero_subtitle:
      "Discover personalized nutrition solutions tailored to your health conditions, food allergies, and doctor prescriptions.",
    health_tip:
      "Always consult your physician or registered dietitian before making major dietary changes.",
  });

  useEffect(() => {
    fetchSiteContent()
      .then((res) => {
        if (res?.content) {
          setContent((prev) => ({
            ...prev,
            ...res.content,
            hero_title:
              res.content.hero_title &&
              res.content.hero_title !== DEFAULT_HERO_TITLE
                ? res.content.hero_title
                : prev.hero_title,
          }));
        }
      })
      .catch(() => {});
  }, []);

  const dietCtaPath = isAuthenticated
    ? user?.role === "admin"
      ? "/admin"
      : "/dashboard"
    : "/register";

  return (
    <main className="home-mindful-bg">
      <div className="home-mindful-shell">
        <section className="mindful-hero animate-fade-up">
          {/* Corner botanical produce & doodles */}
          <img
            src={grapesImg}
            alt=""
            aria-hidden="true"
            className="mindful-fruit mindful-fruit--grapes"
          />
          <MotionLines className="mindful-motion--grapes" />
          <SparkleAccent className="mindful-doodle--top-left" />

          <img
            src={avocadoImg}
            alt=""
            aria-hidden="true"
            className="mindful-fruit mindful-fruit--avocado"
          />
          <MotionLines className="mindful-motion--avocado" />
          <SparkleAccent className="mindful-doodle--top-right" />

          <img
            src={orangeImg}
            alt=""
            aria-hidden="true"
            className="mindful-fruit mindful-fruit--orange"
          />
          <MotionLines className="mindful-motion--orange" />
          <SparkleAccent className="mindful-doodle--bottom-left" />

          <OliveBranchIllustration />

          <div className="mindful-hero-center">
            <h1 className="mindful-title">{content.hero_title}</h1>
            <p className="mindful-subtitle">{content.hero_subtitle}</p>
            <div className="mindful-cta-group">
              <Link to={dietCtaPath} className="btn-mindful-cta">
                Get Your Diet Plan
              </Link>
              {!isAuthenticated && (
                <Link to="/login" className="mindful-login-link">
                  Already a member? Login
                </Link>
              )}
            </div>
          </div>
        </section>

        <section
          id="features"
          className="mindful-cards-grid animate-fade-up-delay"
        >
          <article className="mindful-card">
            <div className="mindful-card-icon">
              <UserCheck size={28} strokeWidth={1.75} />
            </div>
            <h3>Personalized Nutrition Planning</h3>
            <p>
              Creating custom 7, 14, and 30-day meal plans and strategies
              tailored to your unique health conditions, allergies, and goals.
            </p>
          </article>

          <article className="mindful-card">
            <div className="mindful-card-icon">
              <FileText size={28} strokeWidth={1.75} />
            </div>
            <h3>OCR Prescription Analysis</h3>
            <p>
              Upload your doctor&apos;s prescription in PDF, JPG, or PNG to
              extract, verify, and confirm medical guidance safely.
            </p>
          </article>

          <article className="mindful-card">
            <div className="mindful-card-icon">
              <Activity size={28} strokeWidth={1.75} />
            </div>
            <h3>Medical Safety &amp; Daily Tracking</h3>
            <p>
              Automatic drug-food and allergy safety checks, daily adherence
              check-ins, serving nutrition calculator, and AI guidance.
            </p>
          </article>
        </section>

        <div className="mindful-footer-strip animate-fade-up-delay">
          {content.health_tip && (
            <div className="mindful-note">
              <Sparkles size={16} />
              <span>
                <strong>Healthcare Note:</strong> {content.health_tip}
              </span>
            </div>
          )}

          <div id="contact" className="mindful-contact-bar">
            <span className="nw-contact-item">
              <Mail size={15} />
              <span>
                Contact:{" "}
                <a
                  href="https://mail.google.com/mail/?view=cm&fs=1&to=nutriwise893@gmail.com&su=NutriWise%20Inquiry"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="nw-contact-link"
                  title="Open Gmail to send an email to NutriWise"
                >
                  nutriwise893@gmail.com
                </a>
              </span>
            </span>
            <Link to="/about" className="nw-about-more">
              Learn more &amp; medical safety &rarr;
            </Link>
          </div>
        </div>
      </div>
    </main>
  );
}

export default HomePage;
