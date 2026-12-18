import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Cpu, Database, Shield } from "lucide-react";
import MindfulPageShell from "../components/layout/MindfulPageShell";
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
    <MindfulPageShell>
      <main className="mindful-inner-page animate-fade-up">
        <section className="mindful-hero mindful-hero--compact">
          <div className="mindful-hero-center">
            <h1 className="mindful-title">About NutriWise</h1>
            <p className="mindful-subtitle">{aboutSummary}</p>
            <div className="mindful-cta-group" style={{ flexDirection: "row", flexWrap: "wrap", justifyContent: "center" }}>
              <Link to="/register" className="btn-mindful-cta">
                Get Your Diet Plan
              </Link>
              <Link to="/login" className="btn btn-secondary">
                Go to Login
              </Link>
            </div>
          </div>
        </section>

        <section className="mindful-cards-grid animate-fade-up-delay" style={{ marginTop: "4px" }}>
          <article className="mindful-card">
            <div className="mindful-card-icon">
              <Shield size={28} strokeWidth={1.75} />
            </div>
            <h3>Medical Safety Controls</h3>
            <p>
              Users explicitly confirm OCR-extracted prescription details, and
              medication-food interactions are flagged for clinician review.
            </p>
          </article>
          <article className="mindful-card">
            <div className="mindful-card-icon">
              <Database size={28} strokeWidth={1.75} />
            </div>
            <h3>Protected MongoDB Storage</h3>
            <p>
              User profiles, health conditions, prescription summaries, and diet
              plans are stored securely with strict role-based access control.
            </p>
          </article>
          <article className="mindful-card">
            <div className="mindful-card-icon">
              <Cpu size={28} strokeWidth={1.75} />
            </div>
            <h3>Personalized Meal Schedules</h3>
            <p>
              Generates 7, 14, or 30-day Breakfast, Lunch, Dinner, and snack
              schedules with PDF export and daily adherence tracking.
            </p>
          </article>
        </section>

        <section className="mindful-checklist-panel animate-fade-up-delay">
          <h2>Core Platform Modules</h2>
          <ul className="mindful-checklist-grid">
            <li>
              <CheckCircle2 size={17} /> Health profile management (conditions,
              allergies, avoided foods, dietary preference)
            </li>
            <li>
              <CheckCircle2 size={17} /> Doctor prescription upload (PDF/JPG/PNG)
              with OCR &amp; user correction
            </li>
            <li>
              <CheckCircle2 size={17} /> 12-module wellness tracking, macro analysis,
              smart groceries, and PDF/CSV reports
            </li>
            <li>
              <CheckCircle2 size={17} /> Admin portal for user inspection, nutrition
              records, prescription error monitoring, and content
            </li>
          </ul>
        </section>
      </main>
    </MindfulPageShell>
  );
}

export default AboutPage;
