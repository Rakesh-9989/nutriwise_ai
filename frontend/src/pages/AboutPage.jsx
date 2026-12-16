import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Cpu, Database, Shield } from "lucide-react";
import { fetchSiteContent } from "../services/dietService";

function AboutPage() {
  const [aboutSummary, setAboutSummary] = useState(
    "NutriWise is a health-based diet recommendation platform combining React, FastAPI, MongoDB, OCR prescription processing, and safety-first meal planning."
  );

  useEffect(() => {
    fetchSiteContent()
      .then((res) => {
        if (res?.content?.about_summary) {
          setAboutSummary(res.content.about_summary);
        }
      })
      .catch(() => {});
  }, []);

  return (
    <main className="page-shell animate-fade-up">
      <section className="panel-card about-hero">
        <h1>About NutriWise</h1>
        <p className="lead-text">{aboutSummary}</p>

        <div className="about-grid">
          <div className="about-item">
            <Shield size={22} />
            <h3>Medical Safety Controls</h3>
            <p>
              Users explicitly confirm OCR-extracted prescription details, and
              medication-food interactions are flagged for clinician review.
            </p>
          </div>
          <div className="about-item">
            <Database size={22} />
            <h3>Protected MongoDB Storage</h3>
            <p>
              User profiles, health conditions, prescription summaries, and diet
              plans are stored securely with strict role-based access control.
            </p>
          </div>
          <div className="about-item">
            <Cpu size={22} />
            <h3>Personalized Meal Schedules</h3>
            <p>
              Generates 7, 14, or 30-day Breakfast, Lunch, Dinner, and snack
              schedules with PDF export and history tracking.
            </p>
          </div>
        </div>

        <div className="about-checklist">
          <h3>Core Platform Modules</h3>
          <ul>
            <li>
              <CheckCircle2 size={16} /> Health profile management (conditions,
              allergies, avoided foods, dietary preference)
            </li>
            <li>
              <CheckCircle2 size={16} /> Doctor prescription upload (PDF/JPG/PNG)
              with OCR &amp; user correction
            </li>
            <li>
              <CheckCircle2 size={16} /> 7, 14, and 30-day varied meal schedule
              with PDF export
            </li>
            <li>
              <CheckCircle2 size={16} /> Admin portal for users, nutrition
              records, prescription error monitoring, and content
            </li>
          </ul>
        </div>

        <div className="hero-actions">
          <Link to="/register" className="btn btn-primary">
            Get Your Diet Plan
          </Link>
          <Link to="/login" className="btn btn-secondary">
            Go to Login
          </Link>
        </div>
      </section>
    </main>
  );
}

export default AboutPage;
