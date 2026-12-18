import { useState } from "react";
import {
  Activity,
  Award,
  BellRing,
  Check,
  Droplets,
  Flame,
  Footprints,
  Plus,
  PlusCircle,
  Scale,
  Timer,
  Trash2,
  TrendingDown,
} from "lucide-react";
import { getMealImage } from "../../utils/mealImages";
import { BarTrendChart, RingGauge, WeightTrendChart } from "./SaaSCharts";

const WORKOUT_TYPES = [
  "Walking",
  "Running",
  "Cycling",
  "Yoga",
  "Strength Training",
  "Swimming",
  "HIIT / Cardio",
];

function MacroProgressRow({ label, consumed, target, color, unit = "g" }) {
  const safeTarget = Math.max(1, Number(target) || 1);
  const safeVal = Math.max(0, Number(consumed) || 0);
  const pct = Math.min(100, Math.round((safeVal / safeTarget) * 100));
  return (
    <div className="saas-macro-row">
      <div className="saas-macro-head">
        <span>{label}</span>
        <strong>
          {safeVal}
          {unit} / {safeTarget}
          {unit} <em>({pct}%)</em>
        </strong>
      </div>
      <div className="saas-progress-track">
        <div
          className="saas-progress-fill"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  );
}

export function MacronutrientTrackerView({
  macros,
  foods,
  intakeEntries,
  intakeForm,
  setIntakeForm,
  onLogIntake,
  onDeleteIntake,
  savingIntake,
  intakeMsg,
  intakeErr,
  activePlan,
}) {
  const todayStr = new Date().toISOString().slice(0, 10);
  const todayEntries = (intakeEntries || []).filter((e) => e.intake_date === todayStr);
  const breakdown = macros?.meal_breakdown || {};
  const todaySchedule = activePlan?.schedule?.[0] || {};

  const slots = [
    { key: "breakfast", label: "Breakfast", planned: todaySchedule?.breakfast?.food_name || "Oats porridge with berries" },
    { key: "lunch", label: "Lunch", planned: todaySchedule?.lunch?.food_name || "Roti, yellow dal & greens" },
    { key: "dinner", label: "Dinner", planned: todaySchedule?.dinner?.food_name || "Vegetable moong dal khichdi" },
    { key: "snack", label: "Healthy Snacks", planned: todaySchedule?.snack?.food_name || "Roasted makhana & almonds" },
  ];

  const remaining = macros?.remaining_calories ?? 0;

  return (
    <div className="saas-module-stack">
      <div className="saas-kpi-grid">
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-green">
            <Flame size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Calories Consumed</span>
            <strong className="saas-kpi-value">{macros?.calories ?? 0} kcal</strong>
            <small className="saas-kpi-sub">Target {macros?.calorie_goal ?? 2000} kcal</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-emerald">
            <Activity size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Protein Today</span>
            <strong className="saas-kpi-value">{macros?.protein_g ?? 0} g</strong>
            <small className="saas-kpi-sub">Target {macros?.protein_goal_g ?? 120} g</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-lime">
            <Award size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Carbs &amp; Fiber</span>
            <strong className="saas-kpi-value">
              {macros?.carbohydrates_g ?? 0}g / {macros?.fiber_g ?? 0}g
            </strong>
            <small className="saas-kpi-sub">
              Goal {macros?.carbs_goal_g ?? 240}g C · {macros?.fiber_goal_g ?? 30}g Fiber
            </small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-teal">
            <Scale size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Remaining Budget</span>
            <strong className="saas-kpi-value">
              {remaining >= 0 ? `${remaining} kcal left` : `${Math.abs(remaining)} over`}
            </strong>
            <small className="saas-kpi-sub">Fats: {macros?.fats_g ?? 0} / {macros?.fats_goal_g ?? 62} g</small>
          </div>
        </div>
      </div>

      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Daily Calorie &amp; Macronutrient Progress</h3>
              <p className="muted">Live consumed vs target breakdown synced with your intake log.</p>
            </div>
            <span className="saas-pill saas-pill-green">Today</span>
          </div>

          <div className="saas-macro-layout">
            <RingGauge
              value={macros?.calories ?? 0}
              max={macros?.calorie_goal ?? 2000}
              size={162}
              strokeWidth={14}
              color="#16a34a"
              centerTitle={`${Math.round(macros?.calories ?? 0)}`}
              centerSubtitle={`/ ${macros?.calorie_goal ?? 2000} kcal`}
            />
            <div className="saas-macro-bars">
              <MacroProgressRow
                label="Protein"
                consumed={macros?.protein_g ?? 0}
                target={macros?.protein_goal_g ?? 120}
                color="#16a34a"
              />
              <MacroProgressRow
                label="Carbohydrates"
                consumed={macros?.carbohydrates_g ?? 0}
                target={macros?.carbs_goal_g ?? 240}
                color="#0d9488"
              />
              <MacroProgressRow
                label="Healthy Fats"
                consumed={macros?.fats_g ?? 0}
                target={macros?.fats_goal_g ?? 62}
                color="#84cc16"
              />
              <MacroProgressRow
                label="Dietary Fiber"
                consumed={macros?.fiber_g ?? 0}
                target={macros?.fiber_goal_g ?? 30}
                color="#059669"
              />
            </div>
          </div>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Quick Log Food &amp; Macros</h3>
              <p className="muted">Select any food from the NutriWise database to calculate &amp; log macros.</p>
            </div>
          </div>
          {intakeMsg && <div className="alert alert-success">{intakeMsg}</div>}
          {intakeErr && <div className="alert alert-error">{intakeErr}</div>}

          <form onSubmit={onLogIntake} className="saas-form-grid">
            <label className="field full-span">
              <span>Food Item</span>
              <select
                value={intakeForm.food_id}
                onChange={(e) => setIntakeForm({ ...intakeForm, food_id: e.target.value })}
              >
                {(foods || []).map((f) => (
                  <option key={f._id} value={f._id}>
                    {f.food_name} ({f.nutrition_per_100g?.calories ?? 0} kcal / 100g)
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Meal Slot</span>
              <select
                value={intakeForm.meal_type}
                onChange={(e) => setIntakeForm({ ...intakeForm, meal_type: e.target.value })}
              >
                <option value="breakfast">Breakfast</option>
                <option value="lunch">Lunch</option>
                <option value="dinner">Dinner</option>
                <option value="snack">Healthy Snack</option>
              </select>
            </label>
            <label className="field">
              <span>Serving Weight (grams)</span>
              <input
                type="number"
                min="1"
                max="5000"
                step="any"
                value={intakeForm.quantity_grams}
                onChange={(e) => setIntakeForm({ ...intakeForm, quantity_grams: e.target.value })}
                required
              />
            </label>
            <div className="full-span">
              <button type="submit" className="btn btn-primary" disabled={savingIntake}>
                <PlusCircle size={16} />
                <span>{savingIntake ? "Logging..." : "Add Meal to Macro Tracker"}</span>
              </button>
            </div>
          </form>
        </section>
      </div>

      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>Meal Slot Distribution</h3>
            <p className="muted">Calories and protein logged per meal today alongside suggested plan items.</p>
          </div>
        </div>
        <div className="saas-slot-grid">
          {slots.map((s) => {
            const info = breakdown[s.key] || { calories: 0, protein_g: 0, carbohydrates_g: 0, fats_g: 0, count: 0 };
            return (
              <div key={s.key} className="saas-slot-card">
                <img
                  src={getMealImage(s.planned, s.key)}
                  alt={s.label}
                  className="saas-slot-thumb"
                />
                <div className="saas-slot-body">
                  <div className="saas-slot-top">
                    <strong>{s.label}</strong>
                    <span className="saas-pill saas-pill-soft">{info.calories} kcal</span>
                  </div>
                  <small className="muted">Suggested: {s.planned}</small>
                  <div className="saas-slot-macros">
                    <span>{info.protein_g}g P</span>
                    <span>{info.carbohydrates_g}g C</span>
                    <span>{info.fats_g}g F</span>
                    <span>{info.count} logged</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {todayEntries.length > 0 && (
          <div className="table-scroll" style={{ marginTop: "18px" }}>
            <table className="users-table">
              <thead>
                <tr>
                  <th>Meal</th>
                  <th>Food</th>
                  <th>Portion</th>
                  <th>Calories</th>
                  <th>Protein</th>
                  <th>Carbs</th>
                  <th>Fats</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {todayEntries.map((entry) => (
                  <tr key={entry.id}>
                    <td style={{ textTransform: "capitalize" }}>{entry.meal_type}</td>
                    <td><strong>{entry.food_name}</strong></td>
                    <td>{entry.quantity_grams} g</td>
                    <td>{entry.calories_consumed} kcal</td>
                    <td>{entry.protein_g} g</td>
                    <td>{entry.carbohydrates_g} g</td>
                    <td>{entry.fats_g} g</td>
                    <td>
                      <button
                        type="button"
                        className="btn-icon btn-danger"
                        title="Remove entry"
                        onClick={() => onDeleteIntake(entry.id)}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export function WaterIntakeView({
  water,
  analytics7d,
  onAdjustWater,
  busyWater,
  waterMsg,
}) {
  const [customGoal, setCustomGoal] = useState(water?.goal_ml || 2500);
  const ml = water?.ml_consumed ?? 0;
  const goal = water?.goal_ml ?? 2500;
  const glassSize = water?.glass_size_ml ?? 250;
  const glassesGoal = Math.max(8, water?.glasses_goal ?? 10);
  const filledGlasses = Math.floor(ml / Math.max(1, glassSize));
  const pct = Math.min(100, Math.round((ml / Math.max(1, goal)) * 100));

  const chartData = (analytics7d || []).map((d) => ({
    label: d.label,
    date: d.date,
    value: d.water_ml,
  }));

  return (
    <div className="saas-module-stack">
      <div className="saas-kpi-grid">
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-teal">
            <Droplets size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Water Consumed Today</span>
            <strong className="saas-kpi-value">{ml} ml</strong>
            <small className="saas-kpi-sub">{water?.glasses_consumed ?? 0} glasses ({glassSize}ml each)</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-green">
            <Award size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Daily Hydration Goal</span>
            <strong className="saas-kpi-value">{goal} ml</strong>
            <small className="saas-kpi-sub">{Math.max(0, goal - ml)} ml remaining</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-emerald">
            <BellRing size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Smart Water Reminders</span>
            <strong className="saas-kpi-value">
              {water?.reminders_enabled ? `Every ${water?.reminder_interval_min || 90} mins` : "Paused"}
            </strong>
            <small className="saas-kpi-sub">Click toggle below to customize</small>
          </div>
        </div>
      </div>

      {waterMsg && <div className="alert alert-success">{waterMsg}</div>}

      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Interactive Hydration Vessel &amp; Glass Counter</h3>
              <p className="muted">Tap a glass or quick-log hydration increments in real time.</p>
            </div>
            <span className="saas-pill saas-pill-green">{pct}% Complete</span>
          </div>

          <div className="water-hero-row">
            <div className="water-cup-visual" aria-label={`Hydration ${pct}%`}>
              <div className="water-wave-fill" style={{ height: `${pct}%` }} />
              <div className="water-cup-overlay">
                <Droplets size={24} />
                <strong>{pct}%</strong>
                <span>{ml} ml</span>
              </div>
            </div>

            <div className="water-controls-col">
              <div className="water-glasses-grid">
                {Array.from({ length: Math.min(12, glassesGoal) }).map((_, idx) => {
                  const filled = idx < filledGlasses;
                  return (
                    <button
                      key={idx}
                      type="button"
                      disabled={busyWater}
                      className={`water-glass-tile ${filled ? "filled" : ""}`}
                      onClick={() =>
                        onAdjustWater({
                          ml_delta: filled ? -glassSize : glassSize,
                          note: `Glass #${idx + 1}`,
                        })
                      }
                      title={filled ? "Remove 1 glass" : "Log 1 glass (250ml)"}
                    >
                      <Droplets size={18} />
                      <span>#{idx + 1}</span>
                    </button>
                  );
                })}
              </div>

              <div className="row-actions" style={{ marginTop: "12px" }}>
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={busyWater}
                  onClick={() => onAdjustWater({ ml_delta: 250, note: "1 Glass (+250 ml)" })}
                >
                  <Plus size={15} /> +250 ml Glass
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busyWater}
                  onClick={() => onAdjustWater({ ml_delta: 500, note: "Bottle (+500 ml)" })}
                >
                  <Plus size={15} /> +500 ml Bottle
                </button>
                <button
                  type="button"
                  className="btn btn-outline-dark"
                  disabled={busyWater || ml <= 0}
                  onClick={() => onAdjustWater({ ml_delta: -250, note: "Removed 250 ml" })}
                >
                  -250 ml
                </button>
              </div>
            </div>
          </div>

          <div className="water-goal-bar">
            <div className="water-goal-inputs">
              <label className="field" style={{ maxWidth: "170px" }}>
                <span>Daily Goal (ml)</span>
                <input
                  type="number"
                  min="500"
                  max="8000"
                  step="100"
                  value={customGoal}
                  onChange={(e) => setCustomGoal(e.target.value)}
                />
              </label>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={busyWater}
                onClick={() => onAdjustWater({ ml_delta: 0, goal_ml: Number(customGoal) })}
              >
                Update Water Goal
              </button>
            </div>
            <label className="saas-switch-pill">
              <input
                type="checkbox"
                checked={Boolean(water?.reminders_enabled)}
                onChange={(e) =>
                  onAdjustWater({ ml_delta: 0, reminders_enabled: e.target.checked })
                }
              />
              <span>Enable Hydration Reminders</span>
            </label>
          </div>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>7-Day Hydration Trend</h3>
              <p className="muted">Daily milliliters consumed against your {goal} ml target.</p>
            </div>
          </div>
          <BarTrendChart
            data={chartData}
            valueKey="value"
            goalValue={goal}
            unit="ml"
            barColor="#0d9488"
            height={210}
          />
          <div style={{ marginTop: "14px" }}>
            <h4 className="saas-mini-title">Recent Hydration Logs</h4>
            {(water?.logs || []).length === 0 ? (
              <p className="muted">Tap +250 ml Glass to record your first hydration entry today.</p>
            ) : (
              <div className="saas-timeline-list">
                {(water?.logs || []).slice(0, 5).map((item, idx) => (
                  <div key={idx} className="saas-timeline-item">
                    <span className="saas-dot-badge" />
                    <div>
                      <strong>
                        {item.amount_ml > 0 ? `+${item.amount_ml}` : item.amount_ml} ml
                      </strong>
                      <small className="muted"> · {item.note}</small>
                    </div>
                    <span className="saas-time-tag">{item.time}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

export function FitnessActivityView({
  fitness,
  analytics7d,
  onLogActivity,
  onDeleteActivity,
  busyActivity,
  activityMsg,
  activityErr,
}) {
  const [form, setForm] = useState({
    workout_type: "Walking",
    duration_minutes: "30",
    steps: "3500",
    calories_burned: "",
    distance_km: "",
    notes: "",
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await onLogActivity({
      workout_type: form.workout_type,
      duration_minutes: Number(form.duration_minutes),
      steps: Number(form.steps || 0),
      calories_burned: form.calories_burned ? Number(form.calories_burned) : null,
      distance_km: form.distance_km ? Number(form.distance_km) : null,
      notes: form.notes,
    });
    if (ok) {
      setForm((prev) => ({ ...prev, calories_burned: "", distance_km: "", notes: "" }));
    }
  };

  const chartData = (analytics7d || []).map((d) => ({
    label: d.label,
    date: d.date,
    value: d.calories_burned,
  }));

  return (
    <div className="saas-module-stack">
      <div className="saas-kpi-grid">
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-green">
            <Footprints size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Daily Steps</span>
            <strong className="saas-kpi-value">{(fitness?.steps ?? 0).toLocaleString()}</strong>
            <small className="saas-kpi-sub">Goal {(fitness?.steps_goal ?? 8000).toLocaleString()} steps</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-emerald">
            <Flame size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Calories Burned</span>
            <strong className="saas-kpi-value">{fitness?.calories_burned ?? 0} kcal</strong>
            <small className="saas-kpi-sub">Estimated from exercise logs</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-teal">
            <Timer size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Active Duration</span>
            <strong className="saas-kpi-value">{fitness?.active_minutes ?? 0} mins</strong>
            <small className="saas-kpi-sub">Distance: {fitness?.distance_km ?? 0} km</small>
          </div>
        </div>
      </div>

      {activityMsg && <div className="alert alert-success">{activityMsg}</div>}
      {activityErr && <div className="alert alert-error">{activityErr}</div>}

      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Step Goal Completion &amp; Workout Logger</h3>
              <p className="muted">Log movement sessions; burned calories auto-compute if left blank.</p>
            </div>
          </div>

          <div className="saas-activity-ring-row">
            <RingGauge
              value={fitness?.steps ?? 0}
              max={fitness?.steps_goal ?? 8000}
              size={146}
              strokeWidth={13}
              color="#15803d"
              centerTitle={`${(fitness?.steps ?? 0).toLocaleString()}`}
              centerSubtitle={`/ ${(fitness?.steps_goal ?? 8000).toLocaleString()} steps`}
            />

            <form onSubmit={handleSubmit} className="saas-form-grid" style={{ flex: 1 }}>
              <label className="field">
                <span>Activity Type</span>
                <select
                  value={form.workout_type}
                  onChange={(e) => setForm({ ...form, workout_type: e.target.value })}
                >
                  {WORKOUT_TYPES.map((w) => (
                    <option key={w} value={w}>{w}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span>Duration (mins)</span>
                <input
                  type="number"
                  min="1"
                  max="720"
                  value={form.duration_minutes}
                  onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
                  required
                />
              </label>
              <label className="field">
                <span>Steps</span>
                <input
                  type="number"
                  min="0"
                  max="100000"
                  value={form.steps}
                  onChange={(e) => setForm({ ...form, steps: e.target.value })}
                />
              </label>
              <label className="field">
                <span>Calories Burned (Optional)</span>
                <input
                  type="number"
                  min="0"
                  max="5000"
                  placeholder="Auto-calculated"
                  value={form.calories_burned}
                  onChange={(e) => setForm({ ...form, calories_burned: e.target.value })}
                />
              </label>
              <div className="full-span">
                <button type="submit" className="btn btn-primary" disabled={busyActivity}>
                  <PlusCircle size={16} />
                  <span>{busyActivity ? "Logging..." : "Log Workout Session"}</span>
                </button>
              </div>
            </form>
          </div>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>7-Day Active Calories Burned</h3>
              <p className="muted">Daily energy expenditure from your recorded activity sessions.</p>
            </div>
          </div>
          <BarTrendChart
            data={chartData}
            valueKey="value"
            goalValue={400}
            unit="kcal"
            barColor="#16a34a"
            height={220}
          />
        </section>
      </div>

      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>Workout &amp; Activity History</h3>
            <p className="muted">Recorded movement sessions across the past week.</p>
          </div>
        </div>
        {(fitness?.entries || []).length === 0 ? (
          <p className="muted">No workouts logged yet. Add a Walking, Yoga, or Cardio session above.</p>
        ) : (
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Workout</th>
                  <th>Duration</th>
                  <th>Steps</th>
                  <th>Distance</th>
                  <th>Calories Burned</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {(fitness?.entries || []).map((item) => (
                  <tr key={item.id}>
                    <td>{item.activity_date}</td>
                    <td><strong>{item.workout_type}</strong></td>
                    <td>{item.duration_minutes} min</td>
                    <td>{item.steps.toLocaleString()}</td>
                    <td>{item.distance_km} km</td>
                    <td><span className="saas-pill saas-pill-green">{item.calories_burned} kcal</span></td>
                    <td>
                      <button
                        type="button"
                        className="btn-icon btn-danger"
                        title="Delete workout"
                        onClick={() => onDeleteActivity(item.id)}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export function WeightManagementView({
  weight,
  onLogWeight,
  onDeleteWeight,
  busyWeight,
  weightMsg,
  weightErr,
}) {
  const [form, setForm] = useState({
    weight_kg: weight?.current_weight_kg || "",
    target_weight_kg: weight?.target_weight_kg || "",
    height_cm: weight?.height_cm || "",
    note: "",
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await onLogWeight({
      weight_kg: Number(form.weight_kg),
      target_weight_kg: form.target_weight_kg ? Number(form.target_weight_kg) : null,
      height_cm: form.height_cm ? Number(form.height_cm) : null,
      note: form.note,
    });
    if (ok) setForm((p) => ({ ...p, note: "" }));
  };

  const curr = weight?.current_weight_kg;
  const target = weight?.target_weight_kg;
  const diff = curr && target ? (curr - target).toFixed(1) : null;
  const bmi = weight?.bmi;
  const bmiMarkerPct = bmi ? Math.min(96, Math.max(4, ((bmi - 14) / 24) * 100)) : 50;

  return (
    <div className="saas-module-stack">
      <div className="saas-kpi-grid">
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-green">
            <Scale size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Current Weight</span>
            <strong className="saas-kpi-value">{curr ? `${curr} kg` : "-"}</strong>
            <small className="saas-kpi-sub">
              Weekly change: {weight?.weekly_change_kg > 0 ? `+${weight.weekly_change_kg}` : weight?.weekly_change_kg ?? 0} kg
            </small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-emerald">
            <TrendingDown size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Target Weight</span>
            <strong className="saas-kpi-value">{target ? `${target} kg` : "-"}</strong>
            <small className="saas-kpi-sub">
              {diff !== null
                ? Number(diff) === 0
                  ? "At target weight!"
                  : `${Math.abs(Number(diff))} kg ${Number(diff) > 0 ? "to lose" : "to gain"}`
                : "Set target below"}
            </small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-teal">
            <Check size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Body Mass Index (BMI)</span>
            <strong className="saas-kpi-value">{bmi ?? "-"}</strong>
            <small className="saas-kpi-sub">{weight?.bmi_category || "Enter height & weight"}</small>
          </div>
        </div>
      </div>

      {weightMsg && <div className="alert alert-success">{weightMsg}</div>}
      {weightErr && <div className="alert alert-error">{weightErr}</div>}

      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Log Weight Check-In &amp; BMI Spectrum</h3>
              <p className="muted">Track your weight trajectory and update your BMI automatically.</p>
            </div>
          </div>

          <div className="bmi-scale-box">
            <div className="bmi-scale-labels">
              <span>Underweight (&lt;18.5)</span>
              <span>Healthy (18.5-24.9)</span>
              <span>Overweight (25-29.9)</span>
              <span>Obese (30+)</span>
            </div>
            <div className="bmi-scale-bar">
              <div className="bmi-zone zone-under" />
              <div className="bmi-zone zone-normal" />
              <div className="bmi-zone zone-over" />
              <div className="bmi-zone zone-obese" />
              {bmi && (
                <div className="bmi-pin" style={{ left: `${bmiMarkerPct}%` }} title={`BMI ${bmi}`}>
                  <span>{bmi}</span>
                </div>
              )}
            </div>
          </div>

          <form onSubmit={handleSubmit} className="saas-form-grid" style={{ marginTop: "14px" }}>
            <label className="field">
              <span>Current Weight (kg)</span>
              <input
                type="number"
                step="0.1"
                min="20"
                max="350"
                value={form.weight_kg}
                onChange={(e) => setForm({ ...form, weight_kg: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Target Weight (kg)</span>
              <input
                type="number"
                step="0.1"
                min="20"
                max="350"
                value={form.target_weight_kg}
                onChange={(e) => setForm({ ...form, target_weight_kg: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Height (cm)</span>
              <input
                type="number"
                step="0.1"
                min="80"
                max="260"
                value={form.height_cm}
                onChange={(e) => setForm({ ...form, height_cm: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Check-in Note</span>
              <input
                type="text"
                placeholder="e.g., Morning fasted weigh-in"
                value={form.note}
                onChange={(e) => setForm({ ...form, note: e.target.value })}
              />
            </label>
            <div className="full-span">
              <button type="submit" className="btn btn-primary" disabled={busyWeight}>
                <Scale size={16} />
                <span>{busyWeight ? "Saving..." : "Record Weight Check-In"}</span>
              </button>
            </div>
          </form>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Weight Progress Chart</h3>
              <p className="muted">Recorded weigh-ins against your {target ? `${target} kg` : ""} target goal line.</p>
            </div>
          </div>
          {(weight?.history || []).length === 0 ? (
            <p className="muted">Log at least one weight check-in on the left to plot your progress curve.</p>
          ) : (
            <WeightTrendChart
              entries={weight?.history || []}
              targetWeight={target}
              height={220}
            />
          )}
        </section>
      </div>

      {(weight?.history || []).length > 0 && (
        <section className="saas-card">
          <div className="saas-card-head">
            <h3>Weight Check-In Log</h3>
          </div>
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Weight (kg)</th>
                  <th>BMI</th>
                  <th>Note</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {[...(weight?.history || [])].reverse().map((w) => (
                  <tr key={w.id}>
                    <td>{w.recorded_date}</td>
                    <td><strong>{w.weight_kg} kg</strong></td>
                    <td>{w.bmi ?? "-"}</td>
                    <td>{w.note || "Standard check-in"}</td>
                    <td>
                      <button
                        type="button"
                        className="btn-icon btn-danger"
                        title="Delete entry"
                        onClick={() => onDeleteWeight(w.id)}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
