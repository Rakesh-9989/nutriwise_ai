import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  CalendarDays,
  CheckCircle2,
  Download,
  Droplets,
  FileUp,
  HeartPulse,
  History,
  LogOut,
  MessageCircleQuestion,
  Save,
  Search,
  Sparkles,
  User,
  X,
} from "lucide-react";
import NutritionChatBox from "../../components/nutrition/NutritionChatBox";
import { useAuth } from "../../context/AuthContext";
import { updateMyProfile } from "../../services/authService";
import {
  confirmPrescriptionDetails,
  downloadDietPlanPdf,
  fetchMyDietPlans,
  fetchMyHealthProfile,
  fetchMyPrescriptions,
  generateDietPlan,
  saveMyHealthProfile,
  uploadPrescriptionFile,
} from "../../services/dietService";
import { searchFoods } from "../../services/foodService";

const toList = (text) =>
  text
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

const fromList = (arr) => (Array.isArray(arr) ? arr.join(", ") : "");

function UserDashboard() {
  const { user, logout, updateUserState } = useAuth();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState("planner");

  // Account profile state
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || "",
    email: user?.email || "",
    mobile_number: user?.mobile_number || "",
    username: user?.username || "",
    age: user?.age || "",
    gender: user?.gender || "prefer_not_to_say",
  });
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMsg, setProfileMsg] = useState("");
  const [profileErr, setProfileErr] = useState("");

  // Health info state
  const [healthForm, setHealthForm] = useState({
    age: user?.age || "",
    gender: user?.gender || "prefer_not_to_say",
    health_conditions_text: "",
    allergies_text: "",
    avoided_foods_text: "",
    dietary_preference: "Vegetarian",
    health_concerns: "",
    other_notes: "",
  });
  const [savingHealth, setSavingHealth] = useState(false);
  const [healthMsg, setHealthMsg] = useState("");
  const [healthErr, setHealthErr] = useState("");

  // Prescription upload & OCR confirmation state
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadingRx, setUploadingRx] = useState(false);
  const [prescriptions, setPrescriptions] = useState([]);
  const [activeRx, setActiveRx] = useState(null);
  const [rxForm, setRxForm] = useState({
    diagnosis: "",
    medications_text: "",
    medical_instructions: "",
    dietary_restrictions_text: "",
  });
  const [confirmingRx, setConfirmingRx] = useState(false);
  const [rxMsg, setRxMsg] = useState("");
  const [rxErr, setRxErr] = useState("");

  // Diet plan generation & history state
  const [durationMode, setDurationMode] = useState("auto");
  const [durationDays, setDurationDays] = useState(14);
  const [userRequirement, setUserRequirement] = useState("");
  const [selectedConfirmedRxId, setSelectedConfirmedRxId] = useState("");
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [planErr, setPlanErr] = useState("");
  const [plans, setPlans] = useState([]);
  const [activePlan, setActivePlan] = useState(null);
  const [viewMode, setViewMode] = useState("cards");

  // Food search state
  const [foods, setFoods] = useState([]);
  const [search, setSearch] = useState("");
  const [loadingFoods, setLoadingFoods] = useState(false);
  const [chatDrawerOpen, setChatDrawerOpen] = useState(false);

  useEffect(() => {
    if (user) {
      setProfileForm({
        full_name: user.full_name || "",
        email: user.email || "",
        mobile_number: user.mobile_number || "",
        username: user.username || "",
        age: user.age ?? "",
        gender: user.gender || "prefer_not_to_say",
      });
    }
  }, [user]);

  const populateRxForm = (rx) => {
    setActiveRx(rx);
    setRxForm({
      diagnosis: rx?.diagnosis || "",
      medications_text: fromList(rx?.medications),
      medical_instructions: rx?.medical_instructions || "",
      dietary_restrictions_text: fromList(rx?.dietary_restrictions),
    });
  };

  useEffect(() => {
    const loadInitial = async () => {
      try {
        const [hpRes, rxRes, planRes, foodRes] = await Promise.all([
          fetchMyHealthProfile(),
          fetchMyPrescriptions(),
          fetchMyDietPlans(),
          searchFoods(""),
        ]);

        const hp = hpRes?.profile;
        if (hp) {
          setHealthForm({
            age: hp.age ?? "",
            gender: hp.gender || "prefer_not_to_say",
            health_conditions_text: fromList(hp.health_conditions),
            allergies_text: fromList(hp.allergies),
            avoided_foods_text: fromList(hp.avoided_foods),
            dietary_preference: hp.dietary_preference || "Vegetarian",
            health_concerns: hp.health_concerns || "",
            other_notes: hp.other_notes || "",
          });
        }

        const rxList = rxRes?.prescriptions || [];
        setPrescriptions(rxList);
        if (rxList.length > 0) {
          populateRxForm(rxList[0]);
          const confirmed = rxList.find((r) => r.confirmed);
          if (confirmed) setSelectedConfirmedRxId(confirmed.id);
        }

        const planList = planRes?.plans || [];
        setPlans(planList);
        if (planList.length > 0) {
          setActivePlan(planList[0]);
        }

        setFoods(foodRes?.foods || []);
      } catch {
        // Individual actions report errors cleanly if backend is unavailable
      }
    };
    loadInitial();
  }, []);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setProfileMsg("");
    setProfileErr("");
    try {
      setSavingProfile(true);
      const res = await updateMyProfile({
        full_name: profileForm.full_name.trim(),
        email: profileForm.email.trim(),
        mobile_number: profileForm.mobile_number.trim(),
        username: profileForm.username.trim(),
        age: profileForm.age ? Number(profileForm.age) : null,
        gender: profileForm.gender,
      });
      updateUserState(res.user);
      setProfileMsg(res.message || "Profile updated successfully.");
    } catch (err) {
      const detail = err.response?.data?.detail;
      setProfileErr(
        Array.isArray(detail)
          ? detail[0]?.msg || "Failed to update profile."
          : detail || "Failed to update profile."
      );
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSaveHealth = async (e) => {
    e.preventDefault();
    setHealthMsg("");
    setHealthErr("");
    try {
      setSavingHealth(true);
      const res = await saveMyHealthProfile({
        age: healthForm.age ? Number(healthForm.age) : null,
        gender: healthForm.gender,
        health_conditions: toList(healthForm.health_conditions_text),
        allergies: toList(healthForm.allergies_text),
        avoided_foods: toList(healthForm.avoided_foods_text),
        dietary_preference: healthForm.dietary_preference,
        health_concerns: healthForm.health_concerns,
        other_notes: healthForm.other_notes,
      });
      setHealthMsg(res.message || "Health information saved.");
    } catch (err) {
      setHealthErr(
        err.response?.data?.detail || "Unable to save health information."
      );
    } finally {
      setSavingHealth(false);
    }
  };

  const handleUploadPrescription = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setRxErr("Please select a PDF, JPG, or PNG prescription file.");
      return;
    }
    setRxErr("");
    setRxMsg("");
    try {
      setUploadingRx(true);
      const res = await uploadPrescriptionFile(selectedFile);
      const uploaded = res.prescription;
      setPrescriptions((prev) => [uploaded, ...prev]);
      populateRxForm(uploaded);
      setRxMsg(res.message);
      setSelectedFile(null);
    } catch (err) {
      setRxErr(
        err.response?.data?.detail || "Failed to process prescription file."
      );
    } finally {
      setUploadingRx(false);
    }
  };

  const handleConfirmPrescription = async (e) => {
    e.preventDefault();
    if (!activeRx) return;
    setRxErr("");
    setRxMsg("");
    try {
      setConfirmingRx(true);
      const res = await confirmPrescriptionDetails(activeRx.id, {
        diagnosis: rxForm.diagnosis,
        medications: toList(rxForm.medications_text),
        medical_instructions: rxForm.medical_instructions,
        dietary_restrictions: toList(rxForm.dietary_restrictions_text),
      });
      const updated = res.prescription;
      setPrescriptions((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
      populateRxForm(updated);
      setSelectedConfirmedRxId(updated.id);
      setRxMsg(res.message);
    } catch (err) {
      setRxErr(
        err.response?.data?.detail || "Failed to confirm prescription details."
      );
    } finally {
      setConfirmingRx(false);
    }
  };

  const handleGeneratePlan = async () => {
    setPlanErr("");
    if (durationMode === "custom") {
      const daysNum = Number(durationDays);
      if (!daysNum || daysNum < 1 || daysNum > 90) {
        setPlanErr("Please enter a custom duration between 1 and 90 days.");
        return;
      }
    }
    try {
      setGeneratingPlan(true);
      const res = await generateDietPlan({
        duration_mode: durationMode,
        duration_days: durationMode === "custom" ? Number(durationDays) : null,
        user_requirement: userRequirement.trim(),
        prescription_id: selectedConfirmedRxId || null,
      });
      const newPlan = res.plan;
      setPlans((prev) => [newPlan, ...prev]);
      setActivePlan(newPlan);
    } catch (err) {
      setPlanErr(
        err.response?.data?.detail || "Unable to generate diet plan."
      );
    } finally {
      setGeneratingPlan(false);
    }
  };

  const handleFoodSearch = async (e) => {
    e.preventDefault();
    try {
      setLoadingFoods(true);
      const res = await searchFoods(search);
      setFoods(res?.foods || []);
    } catch {
      setFoods([]);
    } finally {
      setLoadingFoods(false);
    }
  };

  const confirmedPrescriptions = prescriptions.filter((r) => r.confirmed);

  return (
    <main className="page-shell animate-fade-up">
      <section className="dashboard-banner">
        <div>
          <span className="role-pill">Health &amp; Diet Dashboard</span>
          <h1>Welcome, {user?.full_name || user?.username}!</h1>
          <p>
            Enter your health information, upload &amp; confirm your doctor
            prescription, and generate a personalized 7, 14, or 30-day meal plan.
          </p>
        </div>
        <button type="button" className="btn btn-outline-light" onClick={handleLogout}>
          <LogOut size={16} />
          <span>Logout</span>
        </button>
      </section>

      <div className="safety-banner">
        <AlertTriangle size={18} />
        <span>
          <strong>Medical Safety Notice:</strong> AI-generated diet plans are
          informational suggestions only, not medical prescriptions. Never stop
          or alter prescribed medicines without consulting your physician or
          registered dietitian.
        </span>
      </div>

      <div className="dashboard-tabs">
        <button
          type="button"
          className={`dash-tab ${activeTab === "planner" ? "active" : ""}`}
          onClick={() => setActiveTab("planner")}
        >
          <HeartPulse size={16} />
          <span>Health &amp; Diet Planner</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "history" ? "active" : ""}`}
          onClick={() => setActiveTab("history")}
        >
          <History size={16} />
          <span>Previous Diet Plans ({plans.length})</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "foods" ? "active" : ""}`}
          onClick={() => setActiveTab("foods")}
        >
          <Search size={16} />
          <span>Food Database</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "chat" ? "active" : ""}`}
          onClick={() => setActiveTab("chat")}
        >
          <MessageCircleQuestion size={16} />
          <span>AI Doubt Chat</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "profile" ? "active" : ""}`}
          onClick={() => setActiveTab("profile")}
        >
          <User size={16} />
          <span>Account Profile</span>
        </button>
      </div>

      {activeTab === "planner" && (
        <>
          {/* Step A: Health Information */}
          <section className="panel-card">
            <div className="step-heading">
              <span className="step-num">1</span>
              <div>
                <h2>Health Information</h2>
                <p className="muted">
                  Tell us about your health problems, allergies, avoided foods, and
                  dietary preference.
                </p>
              </div>
            </div>

            {healthMsg && <div className="alert alert-success">{healthMsg}</div>}
            {healthErr && <div className="alert alert-error">{healthErr}</div>}

            <form onSubmit={handleSaveHealth} className="auth-form-grid">
              <label className="field">
                <span>Age</span>
                <input
                  type="number"
                  min="1"
                  max="120"
                  placeholder="e.g., 32"
                  value={healthForm.age}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, age: e.target.value })
                  }
                />
              </label>

              <label className="field">
                <span>Gender</span>
                <select
                  value={healthForm.gender}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, gender: e.target.value })
                  }
                >
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                  <option value="prefer_not_to_say">Prefer not to say</option>
                </select>
              </label>

              <label className="field">
                <span>Health Problems or Diseases (comma-separated)</span>
                <input
                  type="text"
                  placeholder="e.g., Diabetes, Hypertension, Thyroid"
                  value={healthForm.health_conditions_text}
                  onChange={(e) =>
                    setHealthForm({
                      ...healthForm,
                      health_conditions_text: e.target.value,
                    })
                  }
                />
              </label>

              <label className="field">
                <span>Dietary Preference</span>
                <select
                  value={healthForm.dietary_preference}
                  onChange={(e) =>
                    setHealthForm({
                      ...healthForm,
                      dietary_preference: e.target.value,
                    })
                  }
                >
                  <option value="Vegetarian">Vegetarian</option>
                  <option value="Non-Vegetarian">Non-Vegetarian</option>
                  <option value="Vegan">Vegan</option>
                  <option value="Eggetarian">Eggetarian</option>
                </select>
              </label>

              <label className="field">
                <span>Food Allergies (comma-separated)</span>
                <input
                  type="text"
                  placeholder="e.g., Peanuts, Dairy, Gluten"
                  value={healthForm.allergies_text}
                  onChange={(e) =>
                    setHealthForm({
                      ...healthForm,
                      allergies_text: e.target.value,
                    })
                  }
                />
              </label>

              <label className="field">
                <span>Foods You Cannot Eat (comma-separated)</span>
                <input
                  type="text"
                  placeholder="e.g., Eggplant, Spinach, Shellfish"
                  value={healthForm.avoided_foods_text}
                  onChange={(e) =>
                    setHealthForm({
                      ...healthForm,
                      avoided_foods_text: e.target.value,
                    })
                  }
                />
              </label>

              <label className="field">
                <span>Current Health Concerns</span>
                <input
                  type="text"
                  placeholder="e.g., Fatigue after meals, acidity"
                  value={healthForm.health_concerns}
                  onChange={(e) =>
                    setHealthForm({
                      ...healthForm,
                      health_concerns: e.target.value,
                    })
                  }
                />
              </label>

              <label className="field">
                <span>Any Other Relevant Information</span>
                <input
                  type="text"
                  placeholder="e.g., Light evening walk daily"
                  value={healthForm.other_notes}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, other_notes: e.target.value })
                  }
                />
              </label>

              <div className="full-span">
                <button type="submit" className="btn btn-primary" disabled={savingHealth}>
                  <Save size={16} />
                  <span>{savingHealth ? "Saving..." : "Save Health Information"}</span>
                </button>
              </div>
            </form>
          </section>

          {/* Step B: Doctor Prescription Upload & Confirmation */}
          <section className="panel-card">
            <div className="step-heading">
              <span className="step-num">2</span>
              <div>
                <h2>Doctor Prescription Upload &amp; OCR Confirmation</h2>
                <p className="muted">
                  Upload a prescription in PDF, JPG, or PNG. Review and correct
                  the OCR output before confirming.
                </p>
              </div>
            </div>

            {rxMsg && <div className="alert alert-success">{rxMsg}</div>}
            {rxErr && <div className="alert alert-error">{rxErr}</div>}

            <form onSubmit={handleUploadPrescription} className="upload-row">
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              />
              <button type="submit" className="btn btn-primary" disabled={uploadingRx}>
                <FileUp size={16} />
                <span>{uploadingRx ? "Running OCR..." : "Upload & Extract"}</span>
              </button>
            </form>

            {activeRx && (
              <div className="ocr-review-box">
                <div className="ocr-review-header">
                  <strong>
                    File: {activeRx.file_name} (
                    {activeRx.confirmed ? "Confirmed" : "Needs Confirmation"})
                  </strong>
                  {activeRx.confirmed && (
                    <span className="badge badge-user">
                      <CheckCircle2 size={13} /> Confirmed
                    </span>
                  )}
                </div>

                {activeRx.confidence_note && (
                  <p className="ocr-note">{activeRx.confidence_note}</p>
                )}

                {activeRx.raw_text && (
                  <details className="raw-ocr-details">
                    <summary>View Raw Extracted OCR Text</summary>
                    <pre>{activeRx.raw_text}</pre>
                  </details>
                )}

                <form onSubmit={handleConfirmPrescription} className="auth-form-grid">
                  <label className="field">
                    <span>Extracted / Confirmed Diagnosis</span>
                    <input
                      type="text"
                      placeholder="e.g., Type 2 Diabetes"
                      value={rxForm.diagnosis}
                      onChange={(e) =>
                        setRxForm({ ...rxForm, diagnosis: e.target.value })
                      }
                    />
                  </label>

                  <label className="field">
                    <span>Prescribed Medicines (comma-separated)</span>
                    <input
                      type="text"
                      placeholder="e.g., Metformin 500mg"
                      value={rxForm.medications_text}
                      onChange={(e) =>
                        setRxForm({ ...rxForm, medications_text: e.target.value })
                      }
                    />
                  </label>

                  <label className="field">
                    <span>Dietary Restrictions (comma-separated)</span>
                    <input
                      type="text"
                      placeholder="e.g., Low sugar, Low salt"
                      value={rxForm.dietary_restrictions_text}
                      onChange={(e) =>
                        setRxForm({
                          ...rxForm,
                          dietary_restrictions_text: e.target.value,
                        })
                      }
                    />
                  </label>

                  <label className="field">
                    <span>Medical Instructions</span>
                    <input
                      type="text"
                      placeholder="e.g., Take after breakfast"
                      value={rxForm.medical_instructions}
                      onChange={(e) =>
                        setRxForm({
                          ...rxForm,
                          medical_instructions: e.target.value,
                        })
                      }
                    />
                  </label>

                  <div className="full-span">
                    <button
                      type="submit"
                      className="btn btn-primary"
                      disabled={confirmingRx}
                    >
                      <CheckCircle2 size={16} />
                      <span>
                        {confirmingRx
                          ? "Confirming..."
                          : "Confirm & Save Prescription Details"}
                      </span>
                    </button>
                  </div>
                </form>
              </div>
            )}
          </section>

          {/* Step C: Diet Plan Duration & Generate */}
          <section className="panel-card">
            <div className="step-heading">
              <span className="step-num">3</span>
              <div>
                <h2>Select Diet Plan Duration (AI Agent Assisted)</h2>
                <p className="muted">
                  Describe your diet requirement and let the AI Agent select the
                  best duration, or pick a preset / custom number of days (1–90).
                </p>
              </div>
            </div>

            {planErr && <div className="alert alert-error">{planErr}</div>}

            <div className="auth-form" style={{ marginBottom: "16px" }}>
              <label className="field">
                <span>Your Diet Goal / Requirement</span>
                <input
                  type="text"
                  placeholder="e.g., Manage blood sugar steadily, 10-day digestive reset, or 3-week weight balance"
                  value={userRequirement}
                  onChange={(e) => setUserRequirement(e.target.value)}
                />
              </label>
            </div>

            <div className="duration-controls">
              <div>
                <span className="control-label">Diet Duration</span>
                <div className="duration-pills">
                  <button
                    type="button"
                    className={`duration-pill ${durationMode === "auto" ? "active" : ""}`}
                    onClick={() => setDurationMode("auto")}
                  >
                    <Sparkles size={15} />
                    <span>Auto (AI Agent)</span>
                  </button>
                  {[7, 14, 30].map((days) => (
                    <button
                      key={days}
                      type="button"
                      className={`duration-pill ${
                        durationMode === "custom" && Number(durationDays) === days
                          ? "active"
                          : ""
                      }`}
                      onClick={() => {
                        setDurationMode("custom");
                        setDurationDays(days);
                      }}
                    >
                      <CalendarDays size={15} />
                      <span>{days} Days</span>
                    </button>
                  ))}
                  <div className="custom-days-wrap">
                    <input
                      type="number"
                      min="1"
                      max="90"
                      aria-label="Custom duration in days"
                      placeholder="Custom"
                      value={durationMode === "custom" ? durationDays : ""}
                      onFocus={() => setDurationMode("custom")}
                      onChange={(e) => {
                        setDurationMode("custom");
                        setDurationDays(e.target.value);
                      }}
                    />
                    <span>days</span>
                  </div>
                </div>
              </div>

              <label className="field rx-select">
                <span>Include Confirmed Prescription (Optional)</span>
                <select
                  value={selectedConfirmedRxId}
                  onChange={(e) => setSelectedConfirmedRxId(e.target.value)}
                >
                  <option value="">None (Use Health Info only)</option>
                  {confirmedPrescriptions.map((rx) => (
                    <option key={rx.id} value={rx.id}>
                      {rx.file_name} — {rx.diagnosis || "Confirmed Rx"}
                    </option>
                  ))}
                </select>
              </label>

              <button
                type="button"
                className="btn btn-primary"
                onClick={handleGeneratePlan}
                disabled={generatingPlan}
              >
                <Sparkles size={16} />
                <span>
                  {generatingPlan
                    ? "AI Agent Planning..."
                    : durationMode === "auto"
                      ? "Let AI Agent Choose & Generate"
                      : `Generate ${durationDays || ""}-Day Diet Plan`}
                </span>
              </button>
            </div>
          </section>

          {/* Step D: Diet Plan Results */}
          {activePlan && (
            <section className="panel-card">
              <div className="panel-header">
                <div>
                  <h2>
                    Your {activePlan.duration_days}-Day Diet Plan (
                    {activePlan.dietary_preference})
                  </h2>
                  <p className="muted">
                    Generated{" "}
                    {activePlan.created_at
                      ? new Date(activePlan.created_at).toLocaleString()
                      : "just now"}
                  </p>
                  {activePlan.duration_reason && (
                    <p className="agent-rationale">
                      <Sparkles size={14} />
                      <span>{activePlan.duration_reason}</span>
                    </p>
                  )}
                </div>

                <div className="admin-toolbar">
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() =>
                      setViewMode((prev) => (prev === "cards" ? "table" : "cards"))
                    }
                  >
                    <span>{viewMode === "cards" ? "Table View" : "Card View"}</span>
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() =>
                      downloadDietPlanPdf(activePlan.id, activePlan.duration_days)
                    }
                  >
                    <Download size={16} />
                    <span>Download PDF</span>
                  </button>
                </div>
              </div>

              {activePlan.medical_risk_flags?.length > 0 && (
                <div className="risk-box">
                  <h3>
                    <AlertTriangle size={17} /> Medical Review &amp; Interaction Flags
                  </h3>
                  <ul>
                    {activePlan.medical_risk_flags.map((flag, i) => (
                      <li key={i}>{flag}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="guidance-grid">
                <div className="guidance-card">
                  <h3>Recommended Foods</h3>
                  <ul>
                    {(activePlan.recommended_foods || []).map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>

                <div className="guidance-card">
                  <h3>Foods to Limit or Avoid</h3>
                  <ul>
                    {(activePlan.foods_to_limit || []).map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>

                <div className="guidance-card">
                  <h3>
                    <Droplets size={16} /> Daily Water Guidance
                  </h3>
                  <p>{activePlan.water_intake_guidance}</p>
                </div>
              </div>

              {viewMode === "table" ? (
                <div className="table-scroll">
                  <table className="users-table">
                    <thead>
                      <tr>
                        <th>Day</th>
                        <th>Breakfast (Morning)</th>
                        <th>Lunch (Afternoon)</th>
                        <th>Dinner (Night)</th>
                        <th>Healthy Snack</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(activePlan.schedule || []).map((day) => (
                        <tr key={day.day}>
                          <td>
                            <strong>Day {day.day}</strong>
                          </td>
                          <td className="meal-cell">
                            <strong>{day.breakfast.food_name}</strong>
                            <span>{day.breakfast.quantity}</span>
                            <small>{day.breakfast.nutrition}</small>
                          </td>
                          <td className="meal-cell">
                            <strong>{day.lunch.food_name}</strong>
                            <span>{day.lunch.quantity}</span>
                            <small>{day.lunch.nutrition}</small>
                          </td>
                          <td className="meal-cell">
                            <strong>{day.dinner.food_name}</strong>
                            <span>{day.dinner.quantity}</span>
                            <small>{day.dinner.nutrition}</small>
                          </td>
                          <td className="meal-cell">
                            <strong>{day.snack.food_name}</strong>
                            <span>{day.snack.quantity}</span>
                            <small>{day.snack.nutrition}</small>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="days-grid">
                  {(activePlan.schedule || []).map((day) => (
                    <article key={day.day} className="day-card">
                      <div className="day-card-header">Day {day.day}</div>
                      <div className="meal-block">
                        <span className="meal-tag">Breakfast (Morning)</span>
                        <strong>{day.breakfast.food_name}</strong>
                        <p>{day.breakfast.quantity}</p>
                        <small>{day.breakfast.nutrition}</small>
                      </div>
                      <div className="meal-block">
                        <span className="meal-tag">Lunch (Afternoon)</span>
                        <strong>{day.lunch.food_name}</strong>
                        <p>{day.lunch.quantity}</p>
                        <small>{day.lunch.nutrition}</small>
                      </div>
                      <div className="meal-block">
                        <span className="meal-tag">Dinner (Night)</span>
                        <strong>{day.dinner.food_name}</strong>
                        <p>{day.dinner.quantity}</p>
                        <small>{day.dinner.nutrition}</small>
                      </div>
                      <div className="meal-block">
                        <span className="meal-tag">Healthy Snack</span>
                        <strong>{day.snack.food_name}</strong>
                        <p>{day.snack.quantity}</p>
                        <small>{day.snack.nutrition}</small>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}
        </>
      )}

      {activeTab === "history" && (
        <section className="panel-card">
          <h2>Previous Diet Plans</h2>
          {plans.length === 0 ? (
            <p className="muted">
              No diet plans generated yet. Use the Health &amp; Diet Planner tab
              to create your first plan.
            </p>
          ) : (
            <div className="grid">
              {plans.map((p) => (
                <div key={p.id} className="card">
                  <h3>{p.duration_days}-Day Diet Plan</h3>
                  <p className="category">{p.dietary_preference}</p>
                  <p className="macros">
                    Created: {new Date(p.created_at).toLocaleString()}
                  </p>
                  <div className="row-actions" style={{ marginTop: "12px" }}>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => {
                        setActivePlan(p);
                        setActiveTab("planner");
                      }}
                    >
                      View Plan
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => downloadDietPlanPdf(p.id, p.duration_days)}
                    >
                      <Download size={15} /> PDF
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {activeTab === "foods" && (
        <section className="panel-card">
          <div className="panel-header">
            <h2>Food &amp; Nutrition Database</h2>
            <form onSubmit={handleFoodSearch} className="search-form">
              <input
                type="text"
                placeholder="Search foods (e.g., Oats)..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <button type="submit" className="btn btn-primary" disabled={loadingFoods}>
                <Search size={16} />
                <span>{loadingFoods ? "Searching..." : "Search"}</span>
              </button>
            </form>
          </div>

          {loadingFoods ? (
            <p className="muted">Loading foods...</p>
          ) : foods.length === 0 ? (
            <p className="muted">No food records found.</p>
          ) : (
            <div className="grid">
              {foods.map((food) => (
                <div key={food._id} className="card">
                  <h3>{food.food_name}</h3>
                  <p className="category">{food.food_category}</p>
                  {food.nutrition_per_100g && (
                    <p className="macros">
                      {food.nutrition_per_100g.calories ?? "-"} kcal |{" "}
                      {food.nutrition_per_100g.protein ?? "-"}g protein |{" "}
                      {food.nutrition_per_100g.carbohydrates ?? "-"}g carbs |{" "}
                      {food.nutrition_per_100g.fats ?? "-"}g fats |{" "}
                      {food.nutrition_per_100g.fiber ?? "-"}g fiber
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {activeTab === "chat" && (
        <section className="panel-card">
          <NutritionChatBox />
        </section>
      )}

      {activeTab === "profile" && (
        <section className="panel-card">
          <h2>Update Account Profile</h2>
          {profileMsg && <div className="alert alert-success">{profileMsg}</div>}
          {profileErr && <div className="alert alert-error">{profileErr}</div>}

          <form onSubmit={handleProfileSave} className="auth-form-grid">
            <label className="field">
              <span>Full Name</span>
              <input
                type="text"
                value={profileForm.full_name}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, full_name: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>Username</span>
              <input
                type="text"
                value={profileForm.username}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, username: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>Email Address</span>
              <input
                type="email"
                value={profileForm.email}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, email: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>Phone Number</span>
              <input
                type="tel"
                value={profileForm.mobile_number}
                onChange={(e) =>
                  setProfileForm({
                    ...profileForm,
                    mobile_number: e.target.value,
                  })
                }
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
                onChange={(e) =>
                  setProfileForm({ ...profileForm, age: e.target.value })
                }
              />
            </label>
            <label className="field">
              <span>Gender</span>
              <select
                value={profileForm.gender}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, gender: e.target.value })
                }
              >
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
                <option value="prefer_not_to_say">Prefer not to say</option>
              </select>
            </label>
            <div className="full-span">
              <button type="submit" className="btn btn-primary" disabled={savingProfile}>
                <Save size={16} />
                <span>{savingProfile ? "Saving..." : "Save Profile Changes"}</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {activeTab !== "chat" && (
        <div className="floating-chat-launcher">
          {chatDrawerOpen && (
            <div className="floating-chat-panel animate-fade-up">
              <button
                type="button"
                className="floating-chat-close"
                aria-label="Close AI doubt chat"
                onClick={() => setChatDrawerOpen(false)}
              >
                <X size={18} />
              </button>
              <NutritionChatBox compact />
            </div>
          )}
          <button
            type="button"
            className="btn btn-primary floating-chat-btn"
            onClick={() => setChatDrawerOpen((prev) => !prev)}
          >
            <MessageCircleQuestion size={18} />
            <span>{chatDrawerOpen ? "Hide AI Chat" : "Ask AI Doubt"}</span>
          </button>
        </div>
      )}
    </main>
  );
}

export default UserDashboard;
