import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CalendarDays,
  FileText,
  HeartPulse,
  Leaf,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { fetchSiteContent } from "../services/dietService";

function HomePage() {
  const { isAuthenticated, user } = useAuth();
  const [content, setContent] = useState({
    hero_badge: "NutriWise · AI Health & Diet Recommendation System",
    hero_title: "Personalized Diet Plans Built Around Your Health",
    hero_subtitle:
      "Enter your health problems and food allergies, upload your doctor's prescription for OCR review and confirmation, and receive a tailored 7, 14, or 30-day meal plan.",
    health_tip:
      "Always consult your physician or registered dietitian before making major dietary changes.",
  });

  useEffect(() => {
    fetchSiteContent()
      .then((res) => {
        if (res?.content) setContent((prev) => ({ ...prev, ...res.content }));
      })
      .catch(() => {});
  }, []);

  const dietCtaPath = isAuthenticated
    ? user?.role === "admin"
      ? "/admin"
      : "/dashboard"
    : "/register";

  return (
    <main className="page-shell">
      <section className="hero-banner animate-fade-up">
        <div className="hero-copy">
          <div className="hero-pill">
            <Leaf size={15} />
            <span>{content.hero_badge}</span>
          </div>
          <h1>
            {content.hero_title}
          </h1>
          <p className="hero-subtitle">{content.hero_subtitle}</p>

          <div className="hero-actions">
            <Link to={dietCtaPath} className="btn btn-primary btn-hero-cta">
              <span>Get Your Diet Plan</span>
              <ArrowRight size={17} />
            </Link>
            {!isAuthenticated && (
              <Link to="/login" className="btn btn-outline-light">
                <span>Login</span>
              </Link>
            )}
          </div>
        </div>

        <div className="hero-visual">
          <div className="floating-card">
            <div className="floating-card-header">
              <HeartPulse size={20} />
              <span>How NutriWise Works</span>
            </div>
            <ul className="highlight-list">
              <li>
                <HeartPulse size={16} />
                <span>1. Enter health issues, allergies &amp; food preferences</span>
              </li>
              <li>
                <FileText size={16} />
                <span>2. Upload &amp; confirm doctor prescription (PDF/JPG/PNG)</span>
              </li>
              <li>
                <CalendarDays size={16} />
                <span>3. Pick 7, 14, or 30-day structured 3-time meal plans</span>
              </li>
              <li>
                <ShieldAlert size={16} />
                <span>4. Automatic medical-risk &amp; drug-food safety flags</span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      {content.health_tip && (
        <div className="tip-banner animate-fade-up">
          <Sparkles size={17} />
          <span>
            <strong>Healthcare Note:</strong> {content.health_tip}
          </span>
        </div>
      )}

      <section className="features-grid animate-fade-up-delay">
        <article className="feature-card">
          <div className="feature-icon">
            <FileText size={22} />
          </div>
          <h3>OCR Prescription Reader</h3>
          <p>
            Upload a doctor&apos;s prescription in PDF, JPG, or PNG. Review, edit,
            and confirm extracted diagnosis, medicines, and dietary limits before
            any meal plan is created.
          </p>
        </article>

        <article className="feature-card">
          <div className="feature-icon">
            <CalendarDays size={22} />
          </div>
          <h3>7, 14 &amp; 30-Day Meal Plans</h3>
          <p>
            Receive varied Breakfast, Lunch, Dinner, and healthy snack plans with
            serving quantities, nutrition details, hydration guidance, and PDF
            download.
          </p>
        </article>

        <article className="feature-card">
          <div className="feature-icon">
            <ShieldAlert size={22} />
          </div>
          <h3>Medical Safety First</h3>
          <p>
            Informational diet plans never replace prescribed medicines and flag
            allergies, medication-food interactions, and clinical risks for doctor
            or dietitian review.
          </p>
        </article>
      </section>
    </main>
  );
}

export default HomePage;
