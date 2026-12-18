import { useState } from "react";
import {
  Award,
  BarChart3,
  Bell,
  BellRing,
  Check,
  CheckCheck,
  Download,
  Droplets,
  FileSpreadsheet,
  FileText,
  Flame,
  Footprints,
  Mail,
  RefreshCw,
  Save,
  Sliders,
  Trash2,
  User,
} from "lucide-react";
import { BarTrendChart, DualLineAreaChart, RingGauge } from "./SaaSCharts";

const NOTIF_CATEGORIES = [
  { key: "all", label: "All Updates" },
  { key: "meal", label: "Meal Reminders" },
  { key: "water", label: "Water Alerts" },
  { key: "activity", label: "Activity Reminders" },
  { key: "goal", label: "Goal Updates" },
];

export function ProgressAnalyticsView({
  overview,
  analytics7d,
  analytics30d,
  activePlan,
}) {
  const [period, setPeriod] = useState("7d");
  const series = period === "30d" ? analytics30d : analytics7d;

  const macros = overview?.macros || {};
  const water = overview?.water || {};
  const fitness = overview?.fitness || {};
  const adherencePct = activePlan?.adherence_summary?.adherence_percent ?? 0;

  const avgCaloriesIn = series?.length
    ? Math.round(series.reduce((s, d) => s + Number(d.calories_in || 0), 0) / series.length)
    : 0;
  const avgBurned = series?.length
    ? Math.round(series.reduce((s, d) => s + Number(d.calories_burned || 0), 0) / series.length)
    : 0;
  const avgWater = series?.length
    ? Math.round(series.reduce((s, d) => s + Number(d.water_ml || 0), 0) / series.length)
    : 0;
  const totalStepsPeriod = series?.reduce((s, d) => s + Number(d.steps || 0), 0) || 0;

  return (
    <div className="saas-module-stack">
      <div className="saas-card" style={{ padding: "14px 20px" }}>
        <div className="saas-card-head" style={{ marginBottom: 0 }}>
          <div>
            <h3>Progress Analytics &amp; Goal Completion</h3>
            <p className="muted">Switch between Weekly and Monthly performance trends across nutrition, hydration, and activity.</p>
          </div>
          <div className="saas-segmented">
            <button
              type="button"
              className={period === "7d" ? "active" : ""}
              onClick={() => setPeriod("7d")}
            >
              Weekly (7 Days)
            </button>
            <button
              type="button"
              className={period === "30d" ? "active" : ""}
              onClick={() => setPeriod("30d")}
            >
              Monthly (30 Days)
            </button>
          </div>
        </div>
      </div>

      <div className="saas-kpi-grid">
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-green">
            <Flame size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Avg Daily Calories In</span>
            <strong className="saas-kpi-value">{avgCaloriesIn} kcal</strong>
            <small className="saas-kpi-sub">Goal {macros.calorie_goal ?? 2000} kcal</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-emerald">
            <BarChart3 size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Avg Active Burn</span>
            <strong className="saas-kpi-value">{avgBurned} kcal/day</strong>
            <small className="saas-kpi-sub">Period total steps: {totalStepsPeriod.toLocaleString()}</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-teal">
            <Droplets size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Avg Daily Hydration</span>
            <strong className="saas-kpi-value">{avgWater} ml</strong>
            <small className="saas-kpi-sub">Target {water.goal_ml ?? 2500} ml</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-lime">
            <Award size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Diet Plan Adherence</span>
            <strong className="saas-kpi-value">{adherencePct}%</strong>
            <small className="saas-kpi-sub">
              {activePlan ? `${activePlan.duration_days}-day active plan` : "No active plan"}
            </small>
          </div>
        </div>
      </div>

      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Calorie Intake vs Calories Burned ({period === "30d" ? "30 Days" : "7 Days"})</h3>
              <p className="muted">Track daily energy intake alongside exercise expenditure.</p>
            </div>
          </div>
          <DualLineAreaChart
            data={series || []}
            primaryKey="calories_in"
            secondaryKey="calories_burned"
            primaryLabel="Calories Consumed"
            secondaryLabel="Calories Burned"
            height={230}
          />
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Step Volume Trend ({period === "30d" ? "30 Days" : "7 Days"})</h3>
              <p className="muted">Daily steps recorded against your {fitness.steps_goal ?? 8000} goal.</p>
            </div>
          </div>
          <BarTrendChart
            data={(series || []).map((d) => ({ label: d.label, date: d.date, value: d.steps }))}
            valueKey="value"
            goalValue={fitness.steps_goal ?? 8000}
            unit="steps"
            barColor="#15803d"
            height={230}
          />
        </section>
      </div>

      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>Today&apos;s Goal Completion Rings</h3>
            <p className="muted">Real-time completion percentage across Calories, Hydration, Steps, and Diet Plan Adherence.</p>
          </div>
        </div>
        <div className="analytics-rings-grid">
          <div className="analytics-ring-item">
            <RingGauge
              value={macros.calories ?? 0}
              max={macros.calorie_goal ?? 2000}
              size={124}
              strokeWidth={11}
              color="#16a34a"
              centerSubtitle="Calories"
            />
            <small>{macros.calories ?? 0} / {macros.calorie_goal ?? 2000} kcal</small>
          </div>
          <div className="analytics-ring-item">
            <RingGauge
              value={water.ml_consumed ?? 0}
              max={water.goal_ml ?? 2500}
              size={124}
              strokeWidth={11}
              color="#0d9488"
              centerSubtitle="Hydration"
            />
            <small>{water.ml_consumed ?? 0} / {water.goal_ml ?? 2500} ml</small>
          </div>
          <div className="analytics-ring-item">
            <RingGauge
              value={fitness.steps ?? 0}
              max={fitness.steps_goal ?? 8000}
              size={124}
              strokeWidth={11}
              color="#65a30d"
              centerSubtitle="Steps"
            />
            <small>{(fitness.steps ?? 0).toLocaleString()} / {(fitness.steps_goal ?? 8000).toLocaleString()}</small>
          </div>
          <div className="analytics-ring-item">
            <RingGauge
              value={adherencePct}
              max={100}
              size={124}
              strokeWidth={11}
              color="#15803d"
              centerSubtitle="Adherence"
            />
            <small>{adherencePct}% Plan Follow Rate</small>
          </div>
        </div>
      </section>
    </div>
  );
}

export function NotificationsView({
  notifications,
  unreadCount,
  onSyncNotifications,
  onMarkAllRead,
  onToggleRead,
  onDeleteNotification,
  userEmail,
  busyNotif,
  notifMsg,
}) {
  const [catFilter, setCatFilter] = useState("all");
  const filtered =
    catFilter === "all"
      ? notifications
      : notifications.filter((n) => n.category === catFilter);

  const badgeIcon = (cat) => {
    if (cat === "water") return <Droplets size={18} />;
    if (cat === "activity") return <Footprints size={18} />;
    if (cat === "meal") return <Flame size={18} />;
    return <Award size={18} />;
  };

  return (
    <div className="saas-module-stack">
      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>Notifications &amp; Smart Reminders</h3>
            <p className="muted">
              Meal reminders, hydration alerts, daily step updates, and automatic daily diet plan emails sent to {userEmail || "your inbox"} ({unreadCount} unread).
            </p>
          </div>
          <div className="row-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onSyncNotifications}
              disabled={busyNotif}
            >
              <RefreshCw size={15} /> Refresh Smart Alerts
            </button>
            <button
              type="button"
              className="btn btn-outline-dark"
              onClick={onMarkAllRead}
              disabled={busyNotif || unreadCount === 0}
            >
              <CheckCheck size={15} /> Mark All Read
            </button>
          </div>
        </div>

        {notifMsg && <div className="alert alert-success">{notifMsg}</div>}

        <div className="saas-chip-bar">
          {NOTIF_CATEGORIES.map((c) => (
            <button
              key={c.key}
              type="button"
              className={`saas-chip ${catFilter === c.key ? "active" : ""}`}
              onClick={() => setCatFilter(c.key)}
            >
              {c.label}
            </button>
          ))}
        </div>

        {filtered.length === 0 ? (
          <div className="saas-empty-state">
            <Bell size={24} />
            <p className="muted">No notifications in this category.</p>
          </div>
        ) : (
          <div className="notif-list">
            {filtered.map((n) => (
              <div key={n.id} className={`notif-card ${n.is_read ? "is-read" : "is-unread"}`}>
                <div className={`saas-kpi-icon ${n.category === "water" ? "kpi-teal" : "kpi-green"}`}>
                  {badgeIcon(n.category)}
                </div>
                <div className="notif-content">
                  <div className="notif-top">
                    <strong>{n.title}</strong>
                    <span className="saas-pill saas-pill-soft">{n.scheduled_time || "Today"}</span>
                  </div>
                  <p>{n.message}</p>
                </div>
                <div className="row-actions">
                  <button
                    type="button"
                    className="btn-icon"
                    title={n.is_read ? "Mark unread" : "Mark read"}
                    onClick={() => onToggleRead(n.id)}
                  >
                    <Check size={14} />
                  </button>
                  <button
                    type="button"
                    className="btn-icon btn-danger"
                    title="Dismiss alert"
                    onClick={() => onDeleteNotification(n.id)}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export function ReportsView({
  overview,
  plans,
  onDownloadWellnessPdf,
  onDownloadWellnessCsv,
  onDownloadDietPlanPdf,
  busyReport,
}) {
  const macros = overview?.macros || {};
  const water = overview?.water || {};
  const fitness = overview?.fitness || {};
  const weight = overview?.weight || {};

  return (
    <div className="saas-module-stack">
      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Nutrition &amp; Fitness Summary Reports</h3>
              <p className="muted">Export complete wellness metrics, 7-day trends, and adherence summaries.</p>
            </div>
            <span className="saas-pill saas-pill-green">PDF &amp; CSV Ready</span>
          </div>

          <div className="report-preview-box">
            <h4>Executive Snapshot Preview</h4>
            <div className="report-preview-rows">
              <div>
                <span>Today&apos;s Calories</span>
                <strong>{macros.calories ?? 0} / {macros.calorie_goal ?? 2000} kcal</strong>
              </div>
              <div>
                <span>Protein / Carbs / Fats</span>
                <strong>{macros.protein_g ?? 0}g / {macros.carbohydrates_g ?? 0}g / {macros.fats_g ?? 0}g</strong>
              </div>
              <div>
                <span>Water Consumed</span>
                <strong>{water.ml_consumed ?? 0} / {water.goal_ml ?? 2500} ml</strong>
              </div>
              <div>
                <span>Steps &amp; Energy Burned</span>
                <strong>{(fitness.steps ?? 0).toLocaleString()} steps ({fitness.calories_burned ?? 0} kcal)</strong>
              </div>
              <div>
                <span>Current Weight &amp; BMI</span>
                <strong>{weight.current_weight_kg ?? "-"} kg (BMI {weight.bmi ?? "-"})</strong>
              </div>
            </div>
          </div>

          <div className="row-actions" style={{ marginTop: "16px" }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={onDownloadWellnessPdf}
              disabled={busyReport}
            >
              <FileText size={16} /> Download Wellness Report (PDF)
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onDownloadWellnessCsv}
              disabled={busyReport}
            >
              <FileSpreadsheet size={16} /> Export 30-Day Data (CSV)
            </button>
          </div>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Personalized Diet Plan PDFs</h3>
              <p className="muted">Download formatted day-by-day meal schedules with safety disclaimers.</p>
            </div>
          </div>

          {plans.length === 0 ? (
            <p className="muted">No AI diet plans generated yet. Create a plan in Diet Planner &amp; Rx OCR.</p>
          ) : (
            <div className="report-plan-list">
              {plans.map((p) => (
                <div key={p.id} className="report-plan-row">
                  <div>
                    <strong>{p.duration_days}-Day {p.dietary_preference} Diet Plan</strong>
                    <small className="muted" style={{ display: "block" }}>
                      Adherence: {p.adherence_summary?.adherence_percent ?? 0}% ·{" "}
                      {p.created_at ? new Date(p.created_at).toLocaleDateString() : ""}
                    </small>
                  </div>
                  <div className="row-actions">
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => onDownloadDietPlanPdf(p.id, p.duration_days)}
                    >
                      <Download size={15} /> PDF
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export function SettingsView({
  profileForm,
  setProfileForm,
  onSaveProfile,
  savingProfile,
  profileMsg,
  profileErr,
  settings,
  onSaveSettings,
  savingSettings,
  settingsMsg,
  healthForm,
  onGoToHealthTab,
}) {
  const [goalForm, setGoalForm] = useState({
    calorie_goal: settings?.calorie_goal ?? 2000,
    protein_goal_g: settings?.protein_goal_g ?? 120,
    carbs_goal_g: settings?.carbs_goal_g ?? 240,
    fats_goal_g: settings?.fats_goal_g ?? 62,
    fiber_goal_g: settings?.fiber_goal_g ?? 30,
    water_goal_ml: settings?.water_goal_ml ?? 2500,
    steps_goal: settings?.steps_goal ?? 8000,
    target_weight_kg: settings?.target_weight_kg ?? "",
    meal_reminders: settings?.meal_reminders ?? true,
    water_alerts: settings?.water_alerts ?? true,
    activity_reminders: settings?.activity_reminders ?? true,
    goal_updates: settings?.goal_updates ?? true,
    reminder_frequency_min: settings?.reminder_frequency_min ?? 90,
    email_diet_plan_on_generate: settings?.email_diet_plan_on_generate ?? true,
    email_daily_alerts: settings?.email_daily_alerts ?? true,
    daily_alert_time: settings?.daily_alert_time ?? "08:00",
  });

  const handleSaveGoals = (e) => {
    e.preventDefault();
    onSaveSettings({
      calorie_goal: Number(goalForm.calorie_goal),
      protein_goal_g: Number(goalForm.protein_goal_g),
      carbs_goal_g: Number(goalForm.carbs_goal_g),
      fats_goal_g: Number(goalForm.fats_goal_g),
      fiber_goal_g: Number(goalForm.fiber_goal_g),
      water_goal_ml: Number(goalForm.water_goal_ml),
      steps_goal: Number(goalForm.steps_goal),
      target_weight_kg: goalForm.target_weight_kg ? Number(goalForm.target_weight_kg) : null,
      meal_reminders: goalForm.meal_reminders,
      water_alerts: goalForm.water_alerts,
      activity_reminders: goalForm.activity_reminders,
      goal_updates: goalForm.goal_updates,
      reminder_frequency_min: Number(goalForm.reminder_frequency_min),
      email_diet_plan_on_generate: goalForm.email_diet_plan_on_generate,
      email_daily_alerts: goalForm.email_daily_alerts,
      daily_alert_time: goalForm.daily_alert_time,
    });
  };

  return (
    <div className="saas-module-stack">
      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3><Sliders size={18} style={{ verticalAlign: "text-bottom", marginRight: "6px" }} />Nutrition, Hydration &amp; Notification Settings</h3>
              <p className="muted">Customize daily macro targets, hydration goals, and alert frequency.</p>
            </div>
          </div>

          {settingsMsg && <div className="alert alert-success">{settingsMsg}</div>}

          <form onSubmit={handleSaveGoals} className="saas-form-grid">
            <label className="field">
              <span>Daily Calorie Goal (kcal)</span>
              <input
                type="number"
                min="800"
                max="6000"
                value={goalForm.calorie_goal}
                onChange={(e) => setGoalForm({ ...goalForm, calorie_goal: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Protein Goal (g)</span>
              <input
                type="number"
                min="20"
                max="400"
                value={goalForm.protein_goal_g}
                onChange={(e) => setGoalForm({ ...goalForm, protein_goal_g: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Carbs Goal (g)</span>
              <input
                type="number"
                min="20"
                max="700"
                value={goalForm.carbs_goal_g}
                onChange={(e) => setGoalForm({ ...goalForm, carbs_goal_g: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Fats Goal (g)</span>
              <input
                type="number"
                min="10"
                max="300"
                value={goalForm.fats_goal_g}
                onChange={(e) => setGoalForm({ ...goalForm, fats_goal_g: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Water Goal (ml)</span>
              <input
                type="number"
                min="500"
                max="8000"
                step="100"
                value={goalForm.water_goal_ml}
                onChange={(e) => setGoalForm({ ...goalForm, water_goal_ml: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Daily Step Goal</span>
              <input
                type="number"
                min="1000"
                max="50000"
                step="500"
                value={goalForm.steps_goal}
                onChange={(e) => setGoalForm({ ...goalForm, steps_goal: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Target Weight (kg)</span>
              <input
                type="number"
                step="0.1"
                min="20"
                max="350"
                value={goalForm.target_weight_kg}
                onChange={(e) => setGoalForm({ ...goalForm, target_weight_kg: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Reminder Interval (mins)</span>
              <select
                value={goalForm.reminder_frequency_min}
                onChange={(e) => setGoalForm({ ...goalForm, reminder_frequency_min: e.target.value })}
              >
                <option value="45">Every 45 mins</option>
                <option value="60">Every 60 mins</option>
                <option value="90">Every 90 mins</option>
                <option value="120">Every 2 hours</option>
              </select>
            </label>

            <div className="full-span settings-toggle-grid">
              <label className="saas-switch-pill">
                <input
                  type="checkbox"
                  checked={goalForm.meal_reminders}
                  onChange={(e) => setGoalForm({ ...goalForm, meal_reminders: e.target.checked })}
                />
                <span><BellRing size={14} /> Meal Reminders</span>
              </label>
              <label className="saas-switch-pill">
                <input
                  type="checkbox"
                  checked={goalForm.water_alerts}
                  onChange={(e) => setGoalForm({ ...goalForm, water_alerts: e.target.checked })}
                />
                <span><Droplets size={14} /> Water Alerts</span>
              </label>
              <label className="saas-switch-pill">
                <input
                  type="checkbox"
                  checked={goalForm.activity_reminders}
                  onChange={(e) => setGoalForm({ ...goalForm, activity_reminders: e.target.checked })}
                />
                <span><Footprints size={14} /> Activity Reminders</span>
              </label>
              <label className="saas-switch-pill">
                <input
                  type="checkbox"
                  checked={goalForm.goal_updates}
                  onChange={(e) => setGoalForm({ ...goalForm, goal_updates: e.target.checked })}
                />
                <span><Award size={14} /> Goal Updates</span>
              </label>
              <label className="saas-switch-pill">
                <input
                  type="checkbox"
                  checked={goalForm.email_diet_plan_on_generate}
                  onChange={(e) =>
                    setGoalForm({ ...goalForm, email_diet_plan_on_generate: e.target.checked })
                  }
                />
                <span><Mail size={14} /> Email Diet Plan Auto</span>
              </label>
              <label className="saas-switch-pill">
                <input
                  type="checkbox"
                  checked={goalForm.email_daily_alerts}
                  onChange={(e) =>
                    setGoalForm({ ...goalForm, email_daily_alerts: e.target.checked })
                  }
                />
                <span><Mail size={14} /> Auto Daily Diet Plan Emails</span>
              </label>
            </div>

            <label className="field full-span">
              <span>Daily Diet Plan Email Time (24h HH:MM)</span>
              <select
                value={goalForm.daily_alert_time}
                onChange={(e) => setGoalForm({ ...goalForm, daily_alert_time: e.target.value })}
              >
                <option value="07:00">07:00 AM (Morning Start)</option>
                <option value="08:00">08:00 AM (Breakfast Window)</option>
                <option value="09:00">09:00 AM</option>
                <option value="13:00">01:00 PM (Midday Check-in)</option>
                <option value="19:00">07:00 PM (Evening Review)</option>
              </select>
            </label>

            <div className="full-span">
              <button type="submit" className="btn btn-primary" disabled={savingSettings}>
                <Save size={16} />
                <span>{savingSettings ? "Saving Goals..." : "Save Goals & Alert Settings"}</span>
              </button>
            </div>
          </form>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3><User size={18} style={{ verticalAlign: "text-bottom", marginRight: "6px" }} />Account Profile &amp; Health Preferences</h3>
              <p className="muted">Update personal contact details or jump to your clinical health profile.</p>
            </div>
          </div>

          <div className="settings-health-summary">
            <div>
              <small className="muted">Active Dietary Profile</small>
              <strong>{healthForm.dietary_preference} · {healthForm.activity_level} activity</strong>
              <span className="muted" style={{ display: "block", fontSize: "0.82rem" }}>
                Conditions: {healthForm.health_conditions_text || "None listed"} | Allergies: {healthForm.allergies_text || "None"}
              </span>
            </div>
            <button type="button" className="btn btn-secondary" onClick={onGoToHealthTab}>
              Edit Health Profile
            </button>
          </div>

          {profileMsg && <div className="alert alert-success">{profileMsg}</div>}
          {profileErr && <div className="alert alert-error">{profileErr}</div>}

          <form onSubmit={onSaveProfile} className="saas-form-grid">
            <label className="field">
              <span>Full Name</span>
              <input
                type="text"
                value={profileForm.full_name}
                onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Username</span>
              <input
                type="text"
                value={profileForm.username}
                onChange={(e) => setProfileForm({ ...profileForm, username: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Email Address</span>
              <input
                type="email"
                value={profileForm.email}
                onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Phone Number</span>
              <input
                type="tel"
                value={profileForm.mobile_number}
                onChange={(e) => setProfileForm({ ...profileForm, mobile_number: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Age</span>
              <input
                type="number"
                min="1"
                max="120"
                value={profileForm.age}
                onChange={(e) => setProfileForm({ ...profileForm, age: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Gender</span>
              <select
                value={profileForm.gender}
                onChange={(e) => setProfileForm({ ...profileForm, gender: e.target.value })}
              >
                <option value="">Select Gender</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
                <option value="prefer_not_to_say">Prefer not to say</option>
              </select>
            </label>
            <div className="full-span">
              <button type="submit" className="btn btn-primary" disabled={savingProfile}>
                <Save size={16} />
                <span>{savingProfile ? "Saving..." : "Save Account Profile"}</span>
              </button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
