import { useState } from "react";
import {
  CalendarDays,
  Check,
  CheckCircle2,
  ClipboardList,
  Download,
  Flame,
  Plus,
  ShoppingBasket,
  Sparkles,
  Trash2,
} from "lucide-react";
import { ALL_MEAL_IMAGES, getMealImage } from "../../utils/mealImages";

const GROCERY_CATEGORIES = [
  "All",
  "Produce",
  "Grains & Pulses",
  "Dairy & Protein",
  "Pantry & Nuts",
  "Beverages & Spices",
];

export function FoodRecommendationsView({
  includeFoods,
  limitFoods,
  onGenerateFoodRecs,
  loadingFoodRecs,
  onQuickLogFood,
  onQuickAddGrocery,
  actionMsg,
}) {
  const [filterTab, setFilterTab] = useState("include");
  const activeList = filterTab === "include" ? includeFoods : limitFoods;

  return (
    <div className="saas-module-stack">
      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>AI Food Recommendations</h3>
            <p className="muted">
              Foods evaluated against your health conditions, allergies, prescription advice, and dietary preferences.
            </p>
          </div>
          <div className="row-actions">
            <div className="saas-segmented">
              <button
                type="button"
                className={filterTab === "include" ? "active" : ""}
                onClick={() => setFilterTab("include")}
              >
                Recommended ({includeFoods.length})
              </button>
              <button
                type="button"
                className={filterTab === "limit" ? "active" : ""}
                onClick={() => setFilterTab("limit")}
              >
                Limit / Avoid ({limitFoods.length})
              </button>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={onGenerateFoodRecs}
              disabled={loadingFoodRecs}
            >
              <Sparkles size={16} />
              <span>{loadingFoodRecs ? "Analyzing..." : "Refresh AI Picks"}</span>
            </button>
          </div>
        </div>

        {actionMsg && <div className="alert alert-success">{actionMsg}</div>}

        {activeList.length === 0 ? (
          <div className="saas-empty-state">
            <Sparkles size={26} />
            <h4>No {filterTab === "include" ? "recommended" : "restricted"} items evaluated yet</h4>
            <p className="muted">Click &quot;Refresh AI Picks&quot; to evaluate all NutriWise foods for your profile.</p>
          </div>
        ) : (
          <div className="saas-photo-food-grid">
            {(() => {
              const recentUsed = [];
              return activeList.map((r, idx) => {
                const nut = r.nutrition_per_100g || {};
                const scorePct = Math.round((r.suitability_score || 0.78) * 100);
                const isInclude = filterTab === "include";
                const slotHint = idx % 3 === 0 ? "breakfast" : idx % 3 === 1 ? "lunch" : "dinner";
                if (recentUsed.length >= ALL_MEAL_IMAGES.length) {
                  recentUsed.splice(0, recentUsed.length - 1);
                }
                const photo = getMealImage(r.food_name, slotHint, recentUsed);
                recentUsed.push(photo);
                return (
                  <article key={r.food_id || r.id || r.food_name} className="saas-food-card">
                    <div className="saas-food-photo-wrap">
                      <img
                        src={photo}
                        alt={r.food_name}
                        className="saas-food-photo"
                      />
                      <span className={`saas-photo-badge ${isInclude ? "badge-match" : "badge-avoid"}`}>
                        {isInclude ? `${scorePct}% Match` : "Limit"}
                      </span>
                    </div>
                    <div className="saas-food-body">
                      <small className="saas-cat-label">{r.food_category || "Balanced Food"}</small>
                      <h4>{r.food_name}</h4>
                      <div className="saas-nutri-chips">
                        <span>{nut.calories ?? 0} kcal</span>
                        <span>{nut.protein ?? 0}g P</span>
                        <span>{nut.carbohydrates ?? 0}g C</span>
                        <span>{nut.fats ?? 0}g F</span>
                      </div>
                      <p className="saas-food-reason">{r.reason}</p>
                      {isInclude && (
                        <div className="saas-food-actions">
                          {r.food_id && (
                            <button
                              type="button"
                              className="btn btn-secondary"
                              onClick={() => onQuickLogFood(r)}
                            >
                              <Plus size={14} /> Log Intake
                            </button>
                          )}
                          <button
                            type="button"
                            className="btn btn-outline-dark"
                            onClick={() => onQuickAddGrocery(r)}
                          >
                            <ShoppingBasket size={14} /> + Grocery
                          </button>
                        </div>
                      )}
                    </div>
                  </article>
                );
              });
            })()}
          </div>
        )}
      </section>
    </div>
  );
}

export function SmartGroceryListView({
  groceryItems,
  onAddGrocery,
  onGenerateFromPlan,
  onToggleGrocery,
  onDeleteGrocery,
  onClearChecked,
  busyGrocery,
  groceryMsg,
  groceryErr,
}) {
  const [catFilter, setCatFilter] = useState("All");
  const [form, setForm] = useState({
    name: "",
    category: "Produce",
    quantity: "500 g",
    estimated_price: "120",
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    const ok = await onAddGrocery({
      name: form.name.trim(),
      category: form.category,
      quantity: form.quantity.trim() || "1 pack",
      estimated_price: Number(form.estimated_price || 0),
    });
    if (ok) {
      setForm((prev) => ({ ...prev, name: "" }));
    }
  };

  const filtered =
    catFilter === "All"
      ? groceryItems
      : groceryItems.filter((item) => item.category === catFilter);

  const totalCost = groceryItems.reduce((sum, item) => sum + Number(item.estimated_price || 0), 0);
  const checkedCount = groceryItems.filter((item) => item.checked).length;
  const checkedCost = groceryItems
    .filter((item) => item.checked)
    .reduce((sum, item) => sum + Number(item.estimated_price || 0), 0);
  const pct = groceryItems.length ? Math.round((checkedCount / groceryItems.length) * 100) : 0;

  return (
    <div className="saas-module-stack">
      <div className="saas-kpi-grid">
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-green">
            <ShoppingBasket size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Checklist Items</span>
            <strong className="saas-kpi-value">{groceryItems.length} items</strong>
            <small className="saas-kpi-sub">{checkedCount} purchased ({pct}%)</small>
          </div>
        </div>
        <div className="saas-kpi-card">
          <div className="saas-kpi-icon kpi-emerald">
            <CheckCircle2 size={20} />
          </div>
          <div>
            <span className="saas-kpi-label">Estimated Basket Cost</span>
            <strong className="saas-kpi-value">₹{totalCost.toFixed(0)}</strong>
            <small className="saas-kpi-sub">₹{checkedCost.toFixed(0)} checked in cart</small>
          </div>
        </div>
      </div>

      {groceryMsg && <div className="alert alert-success">{groceryMsg}</div>}
      {groceryErr && <div className="alert alert-error">{groceryErr}</div>}

      <div className="saas-two-col">
        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Add Grocery Item</h3>
              <p className="muted">Or auto-generate a categorized shopping list from your AI diet plan.</p>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={onGenerateFromPlan}
              disabled={busyGrocery}
            >
              <Sparkles size={16} />
              <span>Generate from Diet Plan</span>
            </button>
          </div>

          <form onSubmit={handleSubmit} className="saas-form-grid">
            <label className="field">
              <span>Ingredient / Item Name</span>
              <input
                type="text"
                placeholder="e.g., Fresh Spinach / Rolled Oats"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Category</span>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
              >
                {GROCERY_CATEGORIES.filter((c) => c !== "All").map((cat) => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Quantity</span>
              <input
                type="text"
                placeholder="e.g., 500 g, 2 packs"
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Estimated Price (₹)</span>
              <input
                type="number"
                min="0"
                step="5"
                value={form.estimated_price}
                onChange={(e) => setForm({ ...form, estimated_price: e.target.value })}
              />
            </label>
            <div className="full-span row-actions">
              <button type="submit" className="btn btn-primary" disabled={busyGrocery}>
                <Plus size={16} /> Add to Shopping List
              </button>
              {checkedCount > 0 && (
                <button
                  type="button"
                  className="btn btn-outline-dark"
                  onClick={onClearChecked}
                  disabled={busyGrocery}
                >
                  <Trash2 size={15} /> Clear Purchased ({checkedCount})
                </button>
              )}
            </div>
          </form>
        </section>

        <section className="saas-card">
          <div className="saas-card-head">
            <div>
              <h3>Categorized Shopping Checklist</h3>
              <p className="muted">Filter by aisle and check off groceries as you shop.</p>
            </div>
          </div>

          <div className="saas-chip-bar">
            {GROCERY_CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                className={`saas-chip ${catFilter === cat ? "active" : ""}`}
                onClick={() => setCatFilter(cat)}
              >
                {cat}
              </button>
            ))}
          </div>

          {filtered.length === 0 ? (
            <div className="saas-empty-state">
              <ShoppingBasket size={24} />
              <p className="muted">
                No items in this category yet. Click &quot;Generate from Diet Plan&quot; to populate smart groceries.
              </p>
            </div>
          ) : (
            <div className="grocery-checklist">
              {filtered.map((item) => (
                <div key={item.id} className={`grocery-row ${item.checked ? "checked" : ""}`}>
                  <button
                    type="button"
                    className={`grocery-checkbox ${item.checked ? "is-checked" : ""}`}
                    onClick={() => onToggleGrocery(item.id, !item.checked)}
                    aria-label={`Mark ${item.name} as ${item.checked ? "unpurchased" : "purchased"}`}
                  >
                    {item.checked && <Check size={14} />}
                  </button>
                  <div className="grocery-info">
                    <strong>{item.name}</strong>
                    <small className="muted">
                      {item.category} · {item.quantity} · <em>{item.source}</em>
                    </small>
                  </div>
                  <span className="grocery-price">₹{Number(item.estimated_price || 0).toFixed(0)}</span>
                  <button
                    type="button"
                    className="btn-icon btn-danger"
                    title="Delete item"
                    onClick={() => onDeleteGrocery(item.id)}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export function NutritionHistoryView({
  intakeEntries,
  plans,
  onDeleteIntake,
  onOpenPlan,
  onDownloadPlanPdf,
}) {
  const groupedByDate = (intakeEntries || []).reduce((acc, entry) => {
    const dt = entry.intake_date || "Recent";
    if (!acc[dt]) acc[dt] = [];
    acc[dt].push(entry);
    return acc;
  }, {});
  const dates = Object.keys(groupedByDate).sort((a, b) => (a < b ? 1 : -1));

  return (
    <div className="saas-module-stack">
      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>Daily Meal &amp; Calorie Timeline</h3>
            <p className="muted">Chronological record of meals consumed, calories, and macronutrients.</p>
          </div>
          <span className="saas-pill saas-pill-green">{intakeEntries.length} logged meals</span>
        </div>

        {dates.length === 0 ? (
          <p className="muted">
            No meal intake entries recorded yet. Log meals in the Macronutrient Tracker to build your nutrition timeline.
          </p>
        ) : (
          <div className="history-timeline">
            {dates.map((dt) => {
              const items = groupedByDate[dt];
              const dayCalories = Math.round(
                items.reduce((s, x) => s + Number(x.calories_consumed || 0), 0)
              );
              const dayProtein = items
                .reduce((s, x) => s + Number(x.protein_g || 0), 0)
                .toFixed(1);
              return (
                <div key={dt} className="history-day-group">
                  <div className="history-day-banner">
                    <span className="history-date-title">
                      <CalendarDays size={16} /> {dt}
                    </span>
                    <span className="saas-pill saas-pill-soft">
                      <Flame size={13} /> {dayCalories} kcal · {dayProtein}g protein
                    </span>
                  </div>
                  <div className="history-items-grid">
                    {items.map((entry) => (
                      <div key={entry.id} className="history-meal-card">
                        <img
                          src={getMealImage(entry.food_name, entry.meal_type)}
                          alt={entry.food_name}
                          className="history-meal-thumb"
                        />
                        <div className="history-meal-body">
                          <small style={{ textTransform: "capitalize" }}>{entry.meal_type}</small>
                          <strong>{entry.food_name}</strong>
                          <span>
                            {entry.quantity_grams}g · {entry.calories_consumed} kcal ({entry.protein_g}g P / {entry.carbohydrates_g}g C)
                          </span>
                        </div>
                        <button
                          type="button"
                          className="btn-icon btn-danger"
                          title="Delete record"
                          onClick={() => onDeleteIntake(entry.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <section className="saas-card">
        <div className="saas-card-head">
          <div>
            <h3>Generated AI Diet Plans Archive ({plans.length})</h3>
            <p className="muted">Review adherence metrics or export any saved plan to PDF.</p>
          </div>
        </div>
        {plans.length === 0 ? (
          <p className="muted">No AI diet plans created yet.</p>
        ) : (
          <div className="grid">
            {plans.map((p) => (
              <div key={p.id} className="card">
                <h3>{p.duration_days}-Day Diet Plan</h3>
                <p className="category">{p.dietary_preference}</p>
                <p className="macros">
                  Adherence: <strong>{p.adherence_summary?.adherence_percent ?? 0}%</strong> · Created{" "}
                  {p.created_at ? new Date(p.created_at).toLocaleDateString() : ""}
                </p>
                <div className="row-actions" style={{ marginTop: "12px" }}>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => onOpenPlan(p)}
                  >
                    <ClipboardList size={15} /> View Plan
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => onDownloadPlanPdf(p.id, p.duration_days)}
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
  );
}
