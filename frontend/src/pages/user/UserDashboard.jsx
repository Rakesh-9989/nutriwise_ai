import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import bgBalanced from "../../assets/bg-balanced.jpg";
import bgDiabetes from "../../assets/bg-diabetes.jpg";
import bgHeart from "../../assets/bg-heart.jpg";
import bgVegetarian from "../../assets/bg-vegetarian.jpg";
import { getDayMealImages, getMealImage } from "../../utils/mealImages";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  BarChart3,
  Bell,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Download,
  Droplets,
  FileText,
  FileUp,
  Flame,
  Footprints,
  HeartPulse,
  History,
  LogOut,
  Mail,
  Menu,
  MessageSquare,
  PlusCircle,
  Save,
  Scale,
  Search,
  ShoppingBasket,
  Sliders,
  Sparkles,
  Stethoscope,
  Trash2,
  TrendingDown,
  User,
  X,
} from "lucide-react";
import {
  FitnessActivityView,
  MacronutrientTrackerView,
  WaterIntakeView,
  WeightManagementView,
} from "../../components/dashboard/TrackModules";
import {
  FoodRecommendationsView,
  NutritionHistoryView,
  SmartGroceryListView,
} from "../../components/dashboard/FoodGroceryHistoryModules";
import {
  NotificationsView,
  ProgressAnalyticsView,
  ReportsView,
  SettingsView,
} from "../../components/dashboard/AnalyticsReportsSettingsModules";
import MindfulPageShell from "../../components/layout/MindfulPageShell";
import NutritionChatBox from "../../components/nutrition/NutritionChatBox";
import { useAuth } from "../../context/AuthContext";
import { updateMyProfile } from "../../services/authService";
import {
  addGroceryItem,
  clearCheckedGroceryItems,
  confirmPrescriptionDetails,
  deleteFitnessActivity,
  deleteFoodIntake,
  deleteGroceryItem,
  deleteNotification,
  deleteWeightEntry,
  downloadDietPlanPdf,
  downloadWellnessReportCsv,
  downloadWellnessReportPdf,
  fetchFoodIntake,
  fetchGroceryItems,
  fetchMyDietPlans,
  fetchMyHealthProfile,
  fetchMyPrescriptions,
  fetchMyRecommendations,
  fetchNotifications,
  fetchOrganHealth,
  fetchWellnessOverview,
  generateDietPlan,
  generateGroceryFromPlan,
  generateMyRecommendations,
  logFitnessActivity,
  logFoodIntake,
  logWeightEntry,
  markAllNotificationsRead,
  saveMyHealthProfile,
  submitDailyDietCheckin,
  syncSmartNotifications,
  toggleGroceryItem,
  toggleNotificationRead,
  updateWaterLog,
  updateWellnessSettings,
  uploadPrescriptionFile,
} from "../../services/dietService";
import { searchFoods } from "../../services/foodService";

const toList = (text) =>
  text
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

const fromList = (arr) => (Array.isArray(arr) ? arr.join(", ") : "");

const SIDEBAR_GROUPS = [
  {
    title: "Start Here",
    items: [
      { key: "planner", label: "Health Information & Planner", icon: HeartPulse, subtitle: "Step 1: Enter health problems, allergies, prescription OCR & generate diet plans." },
      { key: "result", label: "Diet Plan Result", icon: ClipboardList, subtitle: "Day-by-day meal schedule & Followed / Did Not Follow check-ins." },
    ],
  },
  {
    title: "Track & Wellness",
    items: [
      { key: "macros", label: "Macronutrient Tracker", icon: Flame, subtitle: "Daily calories, protein, carbs, fats & fiber vs target." },
      { key: "water", label: "Water Intake", icon: Droplets, subtitle: "Daily hydration goal, interactive glass counter & reminders." },
      { key: "fitness", label: "Fitness & Activity", icon: Footprints, subtitle: "Steps, calories burned, active minutes & workout charts." },
      { key: "weight", label: "Weight Management", icon: TrendingDown, subtitle: "Current weight, target weight, live BMI & progress trend." },
      { key: "analytics", label: "Progress Analytics", icon: BarChart3, subtitle: "Weekly and monthly calorie trends, hydration & goal completion." },
    ],
  },
  {
    title: "Nutrition & AI",
    items: [
      { key: "recommendations", label: "AI Food Recommendations", icon: Sparkles, subtitle: "Personalized meals with photography, calories & suitability match." },
      { key: "grocery", label: "Smart Grocery List", icon: ShoppingBasket, subtitle: "Categorized groceries, quantities, estimated spend & checklist." },
      { key: "history", label: "Nutrition History", icon: History, subtitle: "Chronological meal logs, daily calories & saved diet plans." },
      { key: "foods", label: "Food Database", icon: Search, subtitle: "Search foods, calculate serving macros & compare nutrients." },
      { key: "organs", label: "Organ Health", icon: Stethoscope, subtitle: "Organ-specific supportive nutrients and clinical cautions." },
      { key: "chat", label: "AI Chatbot", icon: MessageSquare, subtitle: "Ask NutriWise AI about meals, swaps, macros & prescriptions." },
    ],
  },
  {
    title: "System & Exports",
    items: [
      { key: "notifications", label: "Notifications", icon: Bell, subtitle: "Meal reminders, water alerts, activity reminders & goal updates." },
      { key: "reports", label: "Reports", icon: FileText, subtitle: "Downloadable nutrition, fitness, and adherence reports (PDF & CSV)." },
      { key: "settings", label: "Settings", icon: Sliders, subtitle: "Macro targets, hydration/step goals, notifications & account settings." },
    ],
  },
];

const TAB_META = SIDEBAR_GROUPS.flatMap((g) => g.items).reduce((acc, item) => {
  acc[item.key] = item;
  return acc;
}, {});

function getHealthTheme(healthForm, activeRx) {
  const text = `${healthForm.health_conditions_text || ""} ${
    healthForm.health_concerns || ""
  } ${activeRx?.diagnosis || ""}`.toLowerCase();

  if (/(diabetes|sugar|glucose|insulin)/.test(text)) {
    return {
      image: bgDiabetes,
      label: "Diabetes & Blood-Sugar Care Backdrop",
    };
  }
  if (/(heart|hypertension|blood pressure|\bbp\b|cholesterol|cardiac)/.test(text)) {
    return {
      image: bgHeart,
      label: "Heart & Blood-Pressure Care Backdrop",
    };
  }
  if (
    healthForm.dietary_preference === "Vegetarian" ||
    healthForm.dietary_preference === "Vegan"
  ) {
    return {
      image: bgVegetarian,
      label: "Plant-Based Wellness Backdrop",
    };
  }
  return {
    image: bgBalanced,
    label: "Balanced Protein & Wellness Backdrop",
  };
}

function UserDashboard() {
  const { user, logout, updateUserState } = useAuth();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState("planner");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Account profile state
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || "",
    email: user?.email || "",
    mobile_number: user?.mobile_number || "",
    username: user?.username || "",
    age: user?.age || "",
    gender: user?.gender || "",
  });
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMsg, setProfileMsg] = useState("");
  const [profileErr, setProfileErr] = useState("");

  // Health info state
  const [healthForm, setHealthForm] = useState({
    age: user?.age || "",
    gender: user?.gender || "",
    height_cm: "",
    weight_kg: "",
    bmi: null,
    activity_level: "moderate",
    calorie_goal: "",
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
  const lastEmailedHealthSigRef = useRef("");

  const buildHealthSignature = (f) =>
    JSON.stringify({
      age: f?.age ?? "",
      gender: f?.gender || "",
      height_cm: f?.height_cm ?? "",
      weight_kg: f?.weight_kg ?? "",
      activity_level: f?.activity_level || "moderate",
      calorie_goal: f?.calorie_goal ?? "",
      health_conditions_text: (f?.health_conditions_text || "").trim(),
      allergies_text: (f?.allergies_text || "").trim(),
      avoided_foods_text: (f?.avoided_foods_text || "").trim(),
      dietary_preference: f?.dietary_preference || "Vegetarian",
      health_concerns: (f?.health_concerns || "").trim(),
      other_notes: (f?.other_notes || "").trim(),
    });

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
  const [checkinBusyDay, setCheckinBusyDay] = useState(null);
  const [missDayPrompt, setMissDayPrompt] = useState(null);
  const [missReason, setMissReason] = useState("");
  const [checkinFeedback, setCheckinFeedback] = useState("");

  // Food search, nutrition scaler & comparison state
  const [foods, setFoods] = useState([]);
  const [totalFoods, setTotalFoods] = useState(0);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [loadingFoods, setLoadingFoods] = useState(false);
  const [selectedFood, setSelectedFood] = useState(null);
  const [servingGrams, setServingGrams] = useState(100);
  const [compareIds, setCompareIds] = useState([]);
  const [chatDrawerOpen, setChatDrawerOpen] = useState(false);

  // Personalized Food Recommendations (Include vs Limit)
  const [includeFoods, setIncludeFoods] = useState([]);
  const [limitFoods, setLimitFoods] = useState([]);
  const [loadingFoodRecs, setLoadingFoodRecs] = useState(false);

  // Organ Health state
  const [organs, setOrgans] = useState([]);
  const [organSearch, setOrganSearch] = useState("");
  const [loadingOrgans, setLoadingOrgans] = useState(false);

  // Food Intake & Health Tracking state
  const [intakeSummary, setIntakeSummary] = useState(null);
  const [intakeEntries, setIntakeEntries] = useState([]);
  const [intakeForm, setIntakeForm] = useState({
    food_id: "",
    food_name: "",
    quantity_grams: "100",
    meal_type: "breakfast",
    weight_kg: "",
  });
  const [savingIntake, setSavingIntake] = useState(false);
  const [intakeMsg, setIntakeMsg] = useState("");
  const [intakeErr, setIntakeErr] = useState("");

  // 12-Module SaaS Wellness state
  const [wellnessOverview, setWellnessOverview] = useState(null);
  const [groceryItems, setGroceryItems] = useState([]);
  const [busyGrocery, setBusyGrocery] = useState(false);
  const [groceryMsg, setGroceryMsg] = useState("");
  const [groceryErr, setGroceryErr] = useState("");
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [busyNotif, setBusyNotif] = useState(false);
  const [notifMsg, setNotifMsg] = useState("");
  const [busyWater, setBusyWater] = useState(false);
  const [waterMsg, setWaterMsg] = useState("");
  const [busyActivity, setBusyActivity] = useState(false);
  const [activityMsg, setActivityMsg] = useState("");
  const [activityErr, setActivityErr] = useState("");
  const [busyWeight, setBusyWeight] = useState(false);
  const [weightMsg, setWeightMsg] = useState("");
  const [weightErr, setWeightErr] = useState("");
  const [savingSettings, setSavingSettings] = useState(false);
  const [settingsMsg, setSettingsMsg] = useState("");
  const [busyReport, setBusyReport] = useState(false);
  const [recActionMsg, setRecActionMsg] = useState("");
  const [planEmailMsg, setPlanEmailMsg] = useState("");
  const [planEmailErr, setPlanEmailErr] = useState("");

  useEffect(() => {
    if (user) {
      setProfileForm({
        full_name: user.full_name || "",
        email: user.email || "",
        mobile_number: user.mobile_number || "",
        username: user.username || "",
        age: user.age ?? "",
        gender: user.gender || "",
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
        const [
          hpRes,
          rxRes,
          planRes,
          foodRes,
          organRes,
          recRes,
          intakeRes,
          overviewRes,
          groceryRes,
          notifRes,
        ] = await Promise.all([
          fetchMyHealthProfile(),
          fetchMyPrescriptions(),
          fetchMyDietPlans(),
          searchFoods(""),
          fetchOrganHealth(""),
          fetchMyRecommendations(),
          fetchFoodIntake(""),
          fetchWellnessOverview(),
          fetchGroceryItems(),
          fetchNotifications(),
        ]);

        const hp = hpRes?.profile;
        if (hp) {
          const loadedForm = {
            age: hp.age ?? "",
            gender: hp.gender || "",
            height_cm: hp.height_cm ?? "",
            weight_kg: hp.weight_kg ?? "",
            bmi: hp.bmi ?? null,
            activity_level: hp.activity_level || "moderate",
            calorie_goal: hp.calorie_goal ?? "",
            health_conditions_text: fromList(hp.health_conditions),
            allergies_text: fromList(hp.allergies),
            avoided_foods_text: fromList(hp.avoided_foods),
            dietary_preference: hp.dietary_preference || "Vegetarian",
            health_concerns: hp.health_concerns || "",
            other_notes: hp.other_notes || "",
          };
          setHealthForm(loadedForm);
          if (hp.updated_at) {
            lastEmailedHealthSigRef.current = buildHealthSignature(loadedForm);
          }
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

        const loadedFoods = foodRes?.foods || [];
        setFoods(loadedFoods);
        setTotalFoods(foodRes?.total_foods ?? loadedFoods.length);
        if (loadedFoods.length > 0) {
          setSelectedFood(loadedFoods[0]);
          setIntakeForm((prev) => ({
            ...prev,
            food_id: loadedFoods[0]._id,
          }));
        }

        setOrgans(organRes?.organs || []);
        setIncludeFoods(recRes?.include_foods || []);
        setLimitFoods(recRes?.limit_foods || []);
        setIntakeSummary(intakeRes?.summary || null);
        setIntakeEntries(intakeRes?.entries || []);
        setWellnessOverview(overviewRes || null);
        setGroceryItems(groceryRes?.items || []);
        setNotifications(notifRes?.notifications || []);
        setUnreadCount(notifRes?.unread_count ?? overviewRes?.unread_notifications ?? 0);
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

  const persistCurrentHealthProfile = async (sendEmail = true) => {
    const res = await saveMyHealthProfile(
      {
        age: healthForm.age ? Number(healthForm.age) : null,
        gender: healthForm.gender,
        height_cm: healthForm.height_cm ? Number(healthForm.height_cm) : null,
        weight_kg: healthForm.weight_kg ? Number(healthForm.weight_kg) : null,
        activity_level: healthForm.activity_level,
        calorie_goal: healthForm.calorie_goal ? Number(healthForm.calorie_goal) : null,
        health_conditions: toList(healthForm.health_conditions_text),
        allergies: toList(healthForm.allergies_text),
        avoided_foods: toList(healthForm.avoided_foods_text),
        dietary_preference: healthForm.dietary_preference,
        health_concerns: healthForm.health_concerns,
        other_notes: healthForm.other_notes,
      },
      { sendEmail }
    );
    if (res.profile) {
      setHealthForm((prev) => ({
        ...prev,
        bmi: res.profile.bmi ?? null,
        calorie_goal: res.profile.calorie_goal ?? prev.calorie_goal,
      }));
    }
    if (sendEmail && res.email_sent) {
      lastEmailedHealthSigRef.current = buildHealthSignature(healthForm);
    }
    return res;
  };

  const handleSaveHealth = async (e) => {
    e.preventDefault();
    setHealthMsg("");
    setHealthErr("");
    try {
      setSavingHealth(true);
      const res = await persistCurrentHealthProfile(true);
      try {
        const recRes = await generateMyRecommendations();
        setIncludeFoods(recRes?.include_foods || []);
        setLimitFoods(recRes?.limit_foods || []);
      } catch {
        // Non-fatal if food recommendation refresh fails
      }
      await refreshOverview();
      if (res.email_sent && res.email_status) {
        setHealthMsg(
          `${res.message || "Health information saved."} ${res.email_status} AI food recommendations updated.`
        );
      } else {
        setHealthMsg(
          (res.message || "Health information saved.") +
            " AI food recommendations updated."
        );
        if (res.email_status && res.email_status !== "skipped") {
          setHealthErr(`Health profile saved, but email failed: ${res.email_status}`);
        }
      }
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
      const shouldEmailHealth = buildHealthSignature(healthForm) !== lastEmailedHealthSigRef.current;
      const healthRes = await persistCurrentHealthProfile(shouldEmailHealth);
      const [res, recRes] = await Promise.all([
        generateDietPlan({
          duration_mode: durationMode,
          duration_days: durationMode === "custom" ? Number(durationDays) : null,
          user_requirement: userRequirement.trim(),
          prescription_id: selectedConfirmedRxId || null,
        }),
        generateMyRecommendations().catch(() => null),
      ]);
      if (recRes) {
        setIncludeFoods(recRes.include_foods || []);
        setLimitFoods(recRes.limit_foods || []);
      }
      const newPlan = res.plan;
      setPlans((prev) => [newPlan, ...prev]);
      setActivePlan(newPlan);
      setCheckinFeedback("");
      const sentNotices = [
        healthRes?.email_sent ? healthRes.email_status : "",
        res.email_sent ? res.email_status : "",
      ].filter(Boolean);
      const failedNotices = [
        shouldEmailHealth && !healthRes?.email_sent && healthRes?.email_status && healthRes.email_status !== "skipped"
          ? `Health info email failed: ${healthRes.email_status}`
          : "",
        !res.email_sent && res.email_status && res.email_status !== "skipped"
          ? `Diet plan email failed: ${res.email_status}`
          : "",
      ].filter(Boolean);
      setPlanEmailMsg(sentNotices.join(" "));
      setPlanEmailErr(failedNotices.join(" "));
      await refreshOverview();
      setActiveTab("result");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setPlanErr(
        err.response?.data?.detail || "Unable to generate diet plan."
      );
    } finally {
      setGeneratingPlan(false);
    }
  };

  const handleDailyCheckin = async (dayNum, followed, reasonText = "") => {
    if (!activePlan) return;
    setPlanErr("");
    setCheckinFeedback("");
    try {
      setCheckinBusyDay(dayNum);
      const res = await submitDailyDietCheckin(activePlan.id, {
        day: dayNum,
        followed,
        reason: reasonText,
      });
      const updated = res.plan;
      setActivePlan(updated);
      setPlans((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      setCheckinFeedback(res.message);
      if (res.email_sent && res.email_status) {
        setPlanEmailErr("");
        setPlanEmailMsg(res.email_status);
      } else if (res.email_status && res.email_status !== "skipped") {
        setPlanEmailErr(`Next day generated, but email failed: ${res.email_status}`);
      }
      setMissDayPrompt(null);
      setMissReason("");
      await refreshOverview();
    } catch (err) {
      setPlanErr(
        err.response?.data?.detail || "Unable to update daily check-in."
      );
    } finally {
      setCheckinBusyDay(null);
    }
  };

  const handleFoodSearch = async (e, nextCategory = categoryFilter) => {
    if (e) e.preventDefault();
    try {
      setLoadingFoods(true);
      const res = await searchFoods(search, nextCategory);
      setFoods(res?.foods || []);
      setTotalFoods(res?.total_foods ?? (res?.foods || []).length);
    } catch {
      setFoods([]);
    } finally {
      setLoadingFoods(false);
    }
  };

  const toggleCompareFood = (food) => {
    setCompareIds((prev) => {
      if (prev.includes(food._id)) return prev.filter((id) => id !== food._id);
      if (prev.length >= 2) return [prev[1], food._id];
      return [...prev, food._id];
    });
  };

  const handleGenerateFoodRecs = async () => {
    setLoadingFoodRecs(true);
    try {
      const res = await generateMyRecommendations();
      setIncludeFoods(res?.include_foods || []);
      setLimitFoods(res?.limit_foods || []);
    } finally {
      setLoadingFoodRecs(false);
    }
  };

  const handleSearchOrgans = async (e) => {
    if (e) e.preventDefault();
    setLoadingOrgans(true);
    try {
      const res = await fetchOrganHealth(organSearch);
      setOrgans(res?.organs || []);
    } finally {
      setLoadingOrgans(false);
    }
  };

  const refreshOverview = async () => {
    try {
      const ov = await fetchWellnessOverview();
      setWellnessOverview(ov);
      setUnreadCount(ov?.unread_notifications ?? 0);
    } catch {
      // Non-fatal refresh
    }
  };

  const handleLogIntake = async (e) => {
    e.preventDefault();
    setIntakeMsg("");
    setIntakeErr("");
    try {
      setSavingIntake(true);
      const res = await logFoodIntake({
        food_id: intakeForm.food_id || null,
        food_name: intakeForm.food_id ? null : intakeForm.food_name.trim(),
        quantity_grams: Number(intakeForm.quantity_grams),
        meal_type: intakeForm.meal_type,
        weight_kg: intakeForm.weight_kg ? Number(intakeForm.weight_kg) : null,
      });
      setIntakeMsg(res.message);
      const refreshed = await fetchFoodIntake("");
      setIntakeSummary(refreshed?.summary || null);
      setIntakeEntries(refreshed?.entries || []);
      await refreshOverview();
      if (intakeForm.weight_kg) {
        const hpRes = await fetchMyHealthProfile();
        if (hpRes?.profile) {
          setHealthForm((prev) => ({
            ...prev,
            weight_kg: hpRes.profile.weight_kg ?? prev.weight_kg,
            bmi: hpRes.profile.bmi ?? prev.bmi,
          }));
        }
      }
      setIntakeForm((prev) => ({ ...prev, weight_kg: "" }));
    } catch (err) {
      setIntakeErr(err.response?.data?.detail || "Unable to log food intake.");
    } finally {
      setSavingIntake(false);
    }
  };

  const handleDeleteIntake = async (intakeId) => {
    try {
      await deleteFoodIntake(intakeId);
      const refreshed = await fetchFoodIntake("");
      setIntakeSummary(refreshed?.summary || null);
      setIntakeEntries(refreshed?.entries || []);
      await refreshOverview();
    } catch {
      setIntakeErr("Unable to delete intake entry.");
    }
  };

  const handleAdjustWater = async (payload) => {
    setWaterMsg("");
    try {
      setBusyWater(true);
      const res = await updateWaterLog(payload);
      setWellnessOverview((prev) => ({
        ...(prev || {}),
        water: res.water,
        analytics_7d: res.analytics_7d || prev?.analytics_7d,
      }));
      setWaterMsg(res.message);
    } catch {
      setWaterMsg("Unable to update water intake.");
    } finally {
      setBusyWater(false);
    }
  };

  const handleLogActivity = async (payload) => {
    setActivityMsg("");
    setActivityErr("");
    try {
      setBusyActivity(true);
      const res = await logFitnessActivity(payload);
      setWellnessOverview((prev) => ({
        ...(prev || {}),
        fitness: res.fitness,
        analytics_7d: res.analytics_7d || prev?.analytics_7d,
      }));
      setActivityMsg(res.message);
      await refreshOverview();
      return true;
    } catch (err) {
      setActivityErr(err.response?.data?.detail || "Unable to log workout activity.");
      return false;
    } finally {
      setBusyActivity(false);
    }
  };

  const handleDeleteActivity = async (entryId) => {
    try {
      const res = await deleteFitnessActivity(entryId);
      setWellnessOverview((prev) => ({
        ...(prev || {}),
        fitness: res.fitness,
        analytics_7d: res.analytics_7d || prev?.analytics_7d,
      }));
      await refreshOverview();
    } catch {
      setActivityErr("Unable to remove activity record.");
    }
  };

  const handleLogWeight = async (payload) => {
    setWeightMsg("");
    setWeightErr("");
    try {
      setBusyWeight(true);
      const res = await logWeightEntry(payload);
      setWellnessOverview((prev) => ({
        ...(prev || {}),
        weight: res.weight,
      }));
      setHealthForm((prev) => ({
        ...prev,
        weight_kg: res.weight?.current_weight_kg ?? prev.weight_kg,
        bmi: res.weight?.bmi ?? prev.bmi,
        height_cm: res.weight?.height_cm ?? prev.height_cm,
      }));
      setWeightMsg(res.message);
      return true;
    } catch (err) {
      setWeightErr(err.response?.data?.detail || "Unable to save weight reading.");
      return false;
    } finally {
      setBusyWeight(false);
    }
  };

  const handleDeleteWeight = async (entryId) => {
    try {
      const res = await deleteWeightEntry(entryId);
      setWellnessOverview((prev) => ({
        ...(prev || {}),
        weight: res.weight,
      }));
    } catch {
      setWeightErr("Unable to delete weight entry.");
    }
  };

  const handleAddGrocery = async (payload) => {
    setGroceryMsg("");
    setGroceryErr("");
    try {
      setBusyGrocery(true);
      const res = await addGroceryItem(payload);
      setGroceryItems(res.items || []);
      setGroceryMsg(res.message);
      return true;
    } catch (err) {
      setGroceryErr(err.response?.data?.detail || "Unable to add grocery item.");
      return false;
    } finally {
      setBusyGrocery(false);
    }
  };

  const handleGenerateGroceryFromPlan = async () => {
    setGroceryMsg("");
    setGroceryErr("");
    try {
      setBusyGrocery(true);
      const res = await generateGroceryFromPlan();
      setGroceryItems(res.items || []);
      setGroceryMsg(res.message);
    } catch (err) {
      setGroceryErr(err.response?.data?.detail || "Unable to extract groceries from diet plan.");
    } finally {
      setBusyGrocery(false);
    }
  };

  const handleToggleGrocery = async (itemId, checked) => {
    try {
      const res = await toggleGroceryItem(itemId, checked);
      setGroceryItems(res.items || []);
    } catch {
      setGroceryErr("Unable to update item.");
    }
  };

  const handleDeleteGrocery = async (itemId) => {
    try {
      const res = await deleteGroceryItem(itemId);
      setGroceryItems(res.items || []);
    } catch {
      setGroceryErr("Unable to delete grocery item.");
    }
  };

  const handleClearCheckedGroceries = async () => {
    try {
      setBusyGrocery(true);
      const res = await clearCheckedGroceryItems();
      setGroceryItems(res.items || []);
      setGroceryMsg(res.message);
    } catch {
      setGroceryErr("Unable to clear purchased items.");
    } finally {
      setBusyGrocery(false);
    }
  };

  const handleQuickLogFoodFromRec = async (foodRec) => {
    setRecActionMsg("");
    try {
      const res = await logFoodIntake({
        food_id: foodRec.food_id || null,
        food_name: foodRec.food_id ? null : foodRec.food_name,
        quantity_grams: 100,
        meal_type: "lunch",
      });
      const refreshed = await fetchFoodIntake("");
      setIntakeSummary(refreshed?.summary || null);
      setIntakeEntries(refreshed?.entries || []);
      await refreshOverview();
      setRecActionMsg(res.message);
    } catch {
      setRecActionMsg("Added to today's intake queue.");
    }
  };

  const handleQuickAddGroceryFromRec = async (foodRec) => {
    setRecActionMsg("");
    try {
      const res = await addGroceryItem({
        name: foodRec.food_name,
        category: "Produce",
        quantity: "500 g",
        estimated_price: 120,
      });
      setGroceryItems(res.items || []);
      setRecActionMsg(res.message);
    } catch {
      setRecActionMsg("Could not add to grocery list.");
    }
  };

  const handleSyncNotifications = async () => {
    setNotifMsg("");
    try {
      setBusyNotif(true);
      const res = await syncSmartNotifications();
      setNotifications(res.notifications || []);
      setUnreadCount(res.unread_count ?? 0);
      setNotifMsg(res.message);
    } finally {
      setBusyNotif(false);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      setBusyNotif(true);
      const res = await markAllNotificationsRead();
      setNotifications(res.notifications || []);
      setUnreadCount(0);
    } finally {
      setBusyNotif(false);
    }
  };

  const handleToggleNotifRead = async (notifId) => {
    const res = await toggleNotificationRead(notifId);
    setNotifications(res.notifications || []);
    setUnreadCount(res.unread_count ?? 0);
  };

  const handleDeleteNotification = async (notifId) => {
    const res = await deleteNotification(notifId);
    setNotifications(res.notifications || []);
    setUnreadCount(res.unread_count ?? 0);
  };

  const handleSaveSettings = async (payload) => {
    setSettingsMsg("");
    try {
      setSavingSettings(true);
      const res = await updateWellnessSettings(payload);
      if (res.overview) setWellnessOverview(res.overview);
      setHealthForm((prev) => ({
        ...prev,
        calorie_goal: payload.calorie_goal ?? prev.calorie_goal,
      }));
      setSettingsMsg(res.message);
    } catch {
      setSettingsMsg("Failed to save settings.");
    } finally {
      setSavingSettings(false);
    }
  };

  const handleDownloadWellnessPdf = async () => {
    try {
      setBusyReport(true);
      await downloadWellnessReportPdf();
    } finally {
      setBusyReport(false);
    }
  };

  const handleDownloadWellnessCsv = async () => {
    try {
      setBusyReport(true);
      await downloadWellnessReportCsv();
    } finally {
      setBusyReport(false);
    }
  };

  const confirmedPrescriptions = prescriptions.filter((r) => r.confirmed);
  const healthTheme = useMemo(
    () => getHealthTheme(healthForm, activeRx),
    [
      healthForm.health_conditions_text,
      healthForm.health_concerns,
      healthForm.dietary_preference,
      activeRx,
    ]
  );

  const hasCompletedHealthInfo = Boolean(
    healthForm.height_cm ||
      healthForm.weight_kg ||
      healthForm.health_conditions_text.trim() ||
      healthForm.allergies_text.trim() ||
      healthForm.health_concerns.trim()
  );

  const activeMeta = TAB_META[activeTab] || {
    label: "NutriWise Dashboard",
    subtitle: "Personalized AI Nutrition & Wellness Management",
  };
  const selectTab = (tabKey) => {
    setActiveTab(tabKey);
    setSidebarOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div
      className={`dashboard-workspace saas-workspace ${
        chatDrawerOpen && activeTab !== "chat" ? "with-sidepane" : ""
      }`}
    >
      <MindfulPageShell variant="workspace" subtleDecor outerClassName="mindful-bg--compact">
      <div className="saas-shell">
        <aside className={`saas-sidebar ${sidebarOpen ? "open" : ""}`} aria-label="NutriWise SaaS Navigation">
          <div className="saas-sidebar-top">
            <div className="saas-brand-card">
              <div className="saas-brand-avatar">
                {(user?.full_name || user?.username || "U").slice(0, 1).toUpperCase()}
              </div>
              <div className="saas-brand-user">
                <strong>{user?.full_name || user?.username}</strong>
                <span>{healthForm.dietary_preference} Plan</span>
              </div>
              <button
                type="button"
                className="saas-mobile-close"
                onClick={() => setSidebarOpen(false)}
                aria-label="Close sidebar"
              >
                <X size={18} />
              </button>
            </div>
          </div>

          <nav className="saas-nav-scroll">
            {SIDEBAR_GROUPS.map((group) => (
              <div key={group.title} className="saas-nav-group">
                <div className="saas-nav-title">{group.title}</div>
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.key;
                  return (
                    <button
                      key={item.key}
                      type="button"
                      className={`saas-nav-item ${isActive ? "active" : ""}`}
                      onClick={() => selectTab(item.key)}
                    >
                      <Icon size={17} />
                      <span className="saas-nav-label">{item.label}</span>
                      {item.key === "notifications" && unreadCount > 0 && (
                        <span className="saas-nav-badge">{unreadCount}</span>
                      )}
                      {item.key === "history" && plans.length > 0 && (
                        <span className="saas-nav-count">{plans.length}</span>
                      )}
                    </button>
                  );
                })}
              </div>
            ))}
          </nav>

          <div className="saas-sidebar-footer">
            <div className="saas-theme-badge">{healthTheme.label}</div>
            <button type="button" className="saas-logout-btn" onClick={handleLogout}>
              <LogOut size={16} />
              <span>Sign Out</span>
            </button>
          </div>
        </aside>

        {sidebarOpen && (
          <div
            className="saas-sidebar-backdrop"
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          />
        )}

        <main className="saas-main animate-fade-up">
          <header className="saas-topbar">
            <div className="saas-topbar-left">
              <button
                type="button"
                className="saas-menu-btn"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open navigation"
              >
                <Menu size={20} />
              </button>
              <div>
                <div className="saas-breadcrumb">NutriWise AI Workspace</div>
                <h1 className="saas-page-title">{activeMeta.label}</h1>
                <p className="saas-page-subtitle">{activeMeta.subtitle}</p>
              </div>
            </div>

            <div className="saas-topbar-right">
              <button
                type="button"
                className="saas-mini-stat"
                onClick={() => selectTab("macros")}
                title="View Macronutrient Tracker"
              >
                <Flame size={15} />
                <span>
                  {wellnessOverview?.macros?.calories ?? 0} /{" "}
                  {wellnessOverview?.macros?.calorie_goal ?? 2000} kcal
                </span>
              </button>
              <button
                type="button"
                className="saas-mini-stat"
                onClick={() => selectTab("water")}
                title="View Water Intake"
              >
                <Droplets size={15} />
                <span>{wellnessOverview?.water?.ml_consumed ?? 0} ml</span>
              </button>
              <button
                type="button"
                className="saas-icon-btn"
                onClick={() => selectTab("notifications")}
                aria-label="Open notifications"
                title="Notifications"
              >
                <Bell size={18} />
                {unreadCount > 0 && <span className="saas-bell-dot">{unreadCount}</span>}
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => selectTab("planner")}
              >
                <Sparkles size={15} />
                <span>AI Diet Builder</span>
              </button>
            </div>
          </header>

          <div className="safety-banner saas-safety-strip">
            <AlertTriangle size={16} />
            <span>
              <strong>Medical Safety Notice:</strong> NutriWise provides
              informational nutrition &amp; fitness insights, not medical prescriptions.
              Consult your physician before changing prescribed medication.
            </span>
          </div>

          {!hasCompletedHealthInfo && activeTab !== "planner" && (
            <div className="saas-onboarding-strip">
              <div>
                <strong>Step 1 Required: Complete Your Health Information First</strong>
                <span className="muted">
                  Enter your age, height, weight, health conditions, allergies, and dietary preference so NutriWise AI can personalize your calorie goals and recommendations.
                </span>
              </div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => selectTab("planner")}
              >
                <HeartPulse size={15} />
                <span>Enter Health Info</span>
              </button>
            </div>
          )}

          {activeTab === "macros" && (
            <MacronutrientTrackerView
              macros={wellnessOverview?.macros}
              foods={foods}
              intakeEntries={intakeEntries}
              intakeForm={intakeForm}
              setIntakeForm={setIntakeForm}
              onLogIntake={handleLogIntake}
              onDeleteIntake={handleDeleteIntake}
              savingIntake={savingIntake}
              intakeMsg={intakeMsg}
              intakeErr={intakeErr}
              activePlan={activePlan}
            />
          )}

          {activeTab === "water" && (
            <WaterIntakeView
              water={wellnessOverview?.water}
              analytics7d={wellnessOverview?.analytics_7d}
              onAdjustWater={handleAdjustWater}
              busyWater={busyWater}
              waterMsg={waterMsg}
            />
          )}

          {activeTab === "fitness" && (
            <FitnessActivityView
              fitness={wellnessOverview?.fitness}
              analytics7d={wellnessOverview?.analytics_7d}
              onLogActivity={handleLogActivity}
              onDeleteActivity={handleDeleteActivity}
              busyActivity={busyActivity}
              activityMsg={activityMsg}
              activityErr={activityErr}
            />
          )}

          {activeTab === "weight" && (
            <WeightManagementView
              weight={wellnessOverview?.weight}
              onLogWeight={handleLogWeight}
              onDeleteWeight={handleDeleteWeight}
              busyWeight={busyWeight}
              weightMsg={weightMsg}
              weightErr={weightErr}
            />
          )}

          {activeTab === "grocery" && (
            <SmartGroceryListView
              groceryItems={groceryItems}
              onAddGrocery={handleAddGrocery}
              onGenerateFromPlan={handleGenerateGroceryFromPlan}
              onToggleGrocery={handleToggleGrocery}
              onDeleteGrocery={handleDeleteGrocery}
              onClearChecked={handleClearCheckedGroceries}
              busyGrocery={busyGrocery}
              groceryMsg={groceryMsg}
              groceryErr={groceryErr}
            />
          )}

          {activeTab === "analytics" && (
            <ProgressAnalyticsView
              overview={wellnessOverview}
              analytics7d={wellnessOverview?.analytics_7d}
              analytics30d={wellnessOverview?.analytics_30d}
              activePlan={activePlan}
            />
          )}

          {activeTab === "notifications" && (
            <NotificationsView
              notifications={notifications}
              unreadCount={unreadCount}
              onSyncNotifications={handleSyncNotifications}
              onMarkAllRead={handleMarkAllRead}
              onToggleRead={handleToggleNotifRead}
              onDeleteNotification={handleDeleteNotification}
              userEmail={user?.email}
              busyNotif={busyNotif}
              notifMsg={notifMsg}
            />
          )}

          {activeTab === "reports" && (
            <ReportsView
              overview={wellnessOverview}
              plans={plans}
              onDownloadWellnessPdf={handleDownloadWellnessPdf}
              onDownloadWellnessCsv={handleDownloadWellnessCsv}
              onDownloadDietPlanPdf={downloadDietPlanPdf}
              busyReport={busyReport}
            />
          )}

          {activeTab === "settings" && (
            <SettingsView
              profileForm={profileForm}
              setProfileForm={setProfileForm}
              onSaveProfile={handleProfileSave}
              savingProfile={savingProfile}
              profileMsg={profileMsg}
              profileErr={profileErr}
              settings={wellnessOverview?.settings}
              onSaveSettings={handleSaveSettings}
              savingSettings={savingSettings}
              settingsMsg={settingsMsg}
              healthForm={healthForm}
              onGoToHealthTab={() => selectTab("planner")}
            />
          )}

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
                  <option value="">Select Gender</option>
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                  <option value="prefer_not_to_say">Prefer not to say</option>
                </select>
              </label>

              <label className="field">
                <span>Height (cm)</span>
                <input
                  type="number"
                  min="30"
                  max="260"
                  step="0.1"
                  placeholder="e.g., 170"
                  value={healthForm.height_cm}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, height_cm: e.target.value })
                  }
                />
              </label>

              <label className="field">
                <span>
                  Weight (kg) {healthForm.bmi ? `· BMI: ${healthForm.bmi}` : ""}
                </span>
                <input
                  type="number"
                  min="10"
                  max="350"
                  step="0.1"
                  placeholder="e.g., 68"
                  value={healthForm.weight_kg}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, weight_kg: e.target.value })
                  }
                />
              </label>

              <label className="field">
                <span>Activity Level</span>
                <select
                  value={healthForm.activity_level}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, activity_level: e.target.value })
                  }
                >
                  <option value="sedentary">Sedentary (Little exercise)</option>
                  <option value="light">Light (1–3 days/week)</option>
                  <option value="moderate">Moderate (3–5 days/week)</option>
                  <option value="active">Active (6–7 days/week)</option>
                </select>
              </label>

              <label className="field">
                <span>Daily Calorie Goal (kcal, optional)</span>
                <input
                  type="number"
                  min="800"
                  max="6000"
                  placeholder="Auto-calculated if left blank"
                  value={healthForm.calorie_goal}
                  onChange={(e) =>
                    setHealthForm({ ...healthForm, calorie_goal: e.target.value })
                  }
                />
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

              <div className="full-span row-actions">
                <button type="submit" className="btn btn-primary" disabled={savingHealth}>
                  <Save size={16} />
                  <span>{savingHealth ? "Saving..." : "Save Health Information"}</span>
                </button>
                {hasCompletedHealthInfo && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => selectTab("macros")}
                  >
                    <Flame size={15} />
                    <span>Open Macronutrient Tracker</span>
                  </button>
                )}
              </div>
            </form>

            {includeFoods.length > 0 && (
              <div className="nutrition-calc-box" style={{ marginTop: "18px", marginBottom: 0 }}>
                <div className="calc-header">
                  <h3>
                    <Sparkles size={16} /> AI-Recommended Foods for Your Health Profile
                  </h3>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => setActiveTab("recommendations")}
                  >
                    View Include &amp; Limit Details
                  </button>
                </div>
                <div className="rec-list">
                  {includeFoods.slice(0, 5).map((r) => (
                    <div key={r.food_id || r.id || r.food_name} className="rec-item">
                      <div className="rec-item-top">
                        <strong>{r.food_name}</strong>
                        <span className="badge badge-user">
                          {Math.round((r.suitability_score || 0.75) * 100)}% Match
                        </span>
                      </div>
                      <small>{r.reason}</small>
                    </div>
                  ))}
                </div>
              </div>
            )}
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
              {activePlan && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => {
                    setActiveTab("result");
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  <ClipboardList size={16} />
                  <span>View Current Result</span>
                </button>
              )}
            </div>
          </section>
        </>
      )}

      {activeTab === "result" && (
        <section className="panel-card animate-slide-in">
          {!activePlan ? (
            <div className="empty-result-slide">
              <ClipboardList size={32} />
              <h2>No Diet Plan Selected</h2>
              <p className="muted">
                Generate a new diet plan in the Health &amp; Diet Planner or pick
                one from Previous Diet Plans.
              </p>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => setActiveTab("planner")}
              >
                <ArrowLeft size={16} />
                <span>Go to Health &amp; Diet Planner</span>
              </button>
            </div>
          ) : (
            <>
              <div className="result-slide-nav">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setActiveTab("planner")}
                >
                  <ArrowLeft size={16} />
                  <span>Back to Planner</span>
                </button>
              </div>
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
                  {activePlan.agent_summary && (
                    <p className="muted" style={{ marginTop: "4px" }}>
                      {activePlan.agent_summary}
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

              {planEmailMsg && <div className="alert alert-success">{planEmailMsg}</div>}
              {planEmailErr && <div className="alert alert-error">{planEmailErr}</div>}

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

              {activePlan.adherence_summary && (
                <div className="adherence-bar">
                  <div className="adherence-metrics">
                    <span>
                      <strong>Generated:</strong>{" "}
                      {activePlan.schedule?.length ?? 1} / {activePlan.duration_days} day(s)
                    </span>
                    <span>
                      <strong>Followed:</strong>{" "}
                      {activePlan.adherence_summary.followed_days ?? 0} day(s)
                    </span>
                    <span>
                      <strong>Missed:</strong>{" "}
                      {activePlan.adherence_summary.missed_days ?? 0} day(s)
                    </span>
                    <span>
                      <strong>Pending:</strong>{" "}
                      {activePlan.adherence_summary.pending_days ??
                        activePlan.duration_days ??
                        0}{" "}
                      day(s)
                    </span>
                    <span>
                      <strong>Adherence:</strong>{" "}
                      {activePlan.adherence_summary.adherence_percent ?? 0}%
                    </span>
                  </div>
                  {(checkinFeedback ||
                    activePlan.adherence_summary.last_agent_message) && (
                    <p className="adherence-agent-msg">
                      <Sparkles size={14} />
                      <span>
                        {checkinFeedback ||
                          activePlan.adherence_summary.last_agent_message}
                      </span>
                    </p>
                  )}
                </div>
              )}

              {planErr && <div className="alert alert-error">{planErr}</div>}

              {viewMode === "table" ? (
                <div className="table-scroll">
                  <table className="users-table">
                    <thead>
                      <tr>
                        <th>Day &amp; Check-In</th>
                        <th>Breakfast (Morning)</th>
                        <th>Lunch (Afternoon)</th>
                        <th>Dinner (Night)</th>
                        <th>Healthy Snack</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(activePlan.schedule || []).map((day) => {
                        const dayImgs = getDayMealImages(day);
                        return (
                        <tr key={day.day}>
                          <td className="meal-cell">
                            <strong>Day {day.day}</strong>
                            <span
                              className={`checkin-pill status-${
                                day.checkin_status || "pending"
                              }`}
                            >
                              {day.checkin_status === "followed"
                                ? "Followed"
                                : day.checkin_status === "not_followed"
                                  ? "Not Followed"
                                  : "Pending"}
                            </span>
                            {day.adapted && (
                              <span className="adapted-pill">AI Adapted</span>
                            )}
                            <div className="checkin-actions">
                              <button
                                type="button"
                                className={`btn-checkin btn-follow ${
                                  day.checkin_status === "followed" ? "selected" : ""
                                }`}
                                disabled={checkinBusyDay === day.day}
                                onClick={() => handleDailyCheckin(day.day, true)}
                              >
                                Followed
                              </button>
                              <button
                                type="button"
                                className={`btn-checkin btn-miss ${
                                  day.checkin_status === "not_followed" ? "selected" : ""
                                }`}
                                disabled={checkinBusyDay === day.day}
                                onClick={() => {
                                  setMissDayPrompt(
                                    missDayPrompt === day.day ? null : day.day
                                  );
                                  setMissReason(day.checkin_note || "");
                                }}
                              >
                                Did Not Follow
                              </button>
                            </div>
                            {missDayPrompt === day.day && (
                              <div className="miss-reason-box">
                                <div className="miss-chips">
                                  {[
                                    "Ate outside / heavy",
                                    "Busy / skipped meal",
                                    "Acidity / unwell",
                                  ].map((preset) => (
                                    <button
                                      key={preset}
                                      type="button"
                                      className="chip-btn"
                                      onClick={() =>
                                        handleDailyCheckin(day.day, false, preset)
                                      }
                                    >
                                      {preset}
                                    </button>
                                  ))}
                                </div>
                                <div className="miss-input-row">
                                  <input
                                    type="text"
                                    placeholder="Optional reason..."
                                    value={missReason}
                                    onChange={(e) => setMissReason(e.target.value)}
                                  />
                                  <button
                                    type="button"
                                    className="btn btn-primary"
                                    onClick={() =>
                                      handleDailyCheckin(day.day, false, missReason)
                                    }
                                  >
                                    Adapt Plan
                                  </button>
                                </div>
                              </div>
                            )}
                          </td>
                          <td className="meal-cell">
                            <img
                              src={dayImgs.breakfast}
                              alt={day.breakfast.food_name}
                              className="meal-thumb-sm"
                              loading="lazy"
                            />
                            <strong>{day.breakfast.food_name}</strong>
                            <span>{day.breakfast.quantity}</span>
                            <small>{day.breakfast.nutrition}</small>
                          </td>
                          <td className="meal-cell">
                            <img
                              src={dayImgs.lunch}
                              alt={day.lunch.food_name}
                              className="meal-thumb-sm"
                              loading="lazy"
                            />
                            <strong>{day.lunch.food_name}</strong>
                            <span>{day.lunch.quantity}</span>
                            <small>{day.lunch.nutrition}</small>
                          </td>
                          <td className="meal-cell">
                            <img
                              src={dayImgs.dinner}
                              alt={day.dinner.food_name}
                              className="meal-thumb-sm"
                              loading="lazy"
                            />
                            <strong>{day.dinner.food_name}</strong>
                            <span>{day.dinner.quantity}</span>
                            <small>{day.dinner.nutrition}</small>
                          </td>
                          <td className="meal-cell">
                            <img
                              src={dayImgs.snack}
                              alt={day.snack.food_name}
                              className="meal-thumb-sm"
                              loading="lazy"
                            />
                            <strong>{day.snack.food_name}</strong>
                            <span>{day.snack.quantity}</span>
                            <small>{day.snack.nutrition}</small>
                          </td>
                        </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className={`days-grid ${(activePlan.schedule || []).length === 1 ? "single-day" : ""}`}>
                  {(activePlan.schedule || []).map((day) => {
                    const dayImgs = getDayMealImages(day);
                    return (
                    <article key={day.day} className="day-card">
                      <div className="day-card-header day-card-header-flex">
                        <span>Day {day.day}</span>
                        <div className="day-badges">
                          {day.adapted && (
                            <span className="adapted-pill-light">AI Adapted</span>
                          )}
                          <span
                            className={`checkin-pill-light status-${
                              day.checkin_status || "pending"
                            }`}
                          >
                            {day.checkin_status === "followed"
                              ? "Followed"
                              : day.checkin_status === "not_followed"
                                ? "Not Followed"
                                : "Pending"}
                          </span>
                        </div>
                      </div>
                      <div className="day-checkin-bar">
                        <div className="checkin-actions">
                          <button
                            type="button"
                            className={`btn-checkin btn-follow ${
                              day.checkin_status === "followed" ? "selected" : ""
                            }`}
                            disabled={checkinBusyDay === day.day}
                            onClick={() => handleDailyCheckin(day.day, true)}
                          >
                            <CheckCircle2 size={14} />
                            <span>Followed</span>
                          </button>
                          <button
                            type="button"
                            className={`btn-checkin btn-miss ${
                              day.checkin_status === "not_followed" ? "selected" : ""
                            }`}
                            disabled={checkinBusyDay === day.day}
                            onClick={() => {
                              setMissDayPrompt(
                                missDayPrompt === day.day ? null : day.day
                              );
                              setMissReason(day.checkin_note || "");
                            }}
                          >
                            <AlertTriangle size={14} />
                            <span>Did Not Follow</span>
                          </button>
                        </div>
                        {day.adaptation_note && (
                          <small className="adaptation-note">{day.adaptation_note}</small>
                        )}
                        {missDayPrompt === day.day && (
                          <div className="miss-reason-box">
                            <div className="miss-chips">
                              {[
                                "Ate outside / heavy",
                                "Busy / skipped meal",
                                "Acidity / unwell",
                              ].map((preset) => (
                                <button
                                  key={preset}
                                  type="button"
                                  className="chip-btn"
                                  onClick={() =>
                                    handleDailyCheckin(day.day, false, preset)
                                  }
                                >
                                  {preset}
                                </button>
                              ))}
                            </div>
                            <div className="miss-input-row">
                              <input
                                type="text"
                                placeholder="Why didn't you follow? (optional)"
                                value={missReason}
                                onChange={(e) => setMissReason(e.target.value)}
                              />
                              <button
                                type="button"
                                className="btn btn-primary"
                                disabled={checkinBusyDay === day.day}
                                onClick={() =>
                                  handleDailyCheckin(day.day, false, missReason)
                                }
                              >
                                Adapt
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                      <div className="day-meals-container">
                        <div className="meal-block">
                          <img
                            src={dayImgs.breakfast}
                            alt={day.breakfast.food_name}
                            className="meal-card-img"
                            loading="lazy"
                          />
                          <span className="meal-tag">Breakfast (Morning)</span>
                          <strong>{day.breakfast.food_name}</strong>
                          <p>{day.breakfast.quantity}</p>
                          <small>{day.breakfast.nutrition}</small>
                        </div>
                        <div className="meal-block">
                          <img
                            src={dayImgs.lunch}
                            alt={day.lunch.food_name}
                            className="meal-card-img"
                            loading="lazy"
                          />
                          <span className="meal-tag">Lunch (Afternoon)</span>
                          <strong>{day.lunch.food_name}</strong>
                          <p>{day.lunch.quantity}</p>
                          <small>{day.lunch.nutrition}</small>
                        </div>
                        <div className="meal-block">
                          <img
                            src={dayImgs.dinner}
                            alt={day.dinner.food_name}
                            className="meal-card-img"
                            loading="lazy"
                          />
                          <span className="meal-tag">Dinner (Night)</span>
                          <strong>{day.dinner.food_name}</strong>
                          <p>{day.dinner.quantity}</p>
                          <small>{day.dinner.nutrition}</small>
                        </div>
                        <div className="meal-block">
                          <img
                            src={dayImgs.snack}
                            alt={day.snack.food_name}
                            className="meal-card-img"
                            loading="lazy"
                          />
                          <span className="meal-tag">Healthy Snack</span>
                          <strong>{day.snack.food_name}</strong>
                          <p>{day.snack.quantity}</p>
                          <small>{day.snack.nutrition}</small>
                        </div>
                      </div>
                    </article>
                    );
                  })}
                </div>
              )}

              {(activePlan.schedule?.length || 0) < activePlan.duration_days && (
                <div className="tip-banner" style={{ marginTop: "18px", marginBottom: 0 }}>
                  <Sparkles size={17} />
                  <span>
                    <strong>Next Day Generation:</strong> Day{" "}
                    {activePlan.schedule?.length} of {activePlan.duration_days}{" "}
                    is shown. Click <strong>Followed</strong> or{" "}
                    <strong>Did Not Follow</strong> on Day{" "}
                    {activePlan.schedule?.length} so the AI Agent generates Day{" "}
                    {(activePlan.schedule?.length || 0) + 1}.
                  </span>
                </div>
              )}
            </>
          )}
        </section>
      )}

      {activeTab === "history" && (
        <NutritionHistoryView
          intakeEntries={intakeEntries}
          plans={plans}
          onDeleteIntake={handleDeleteIntake}
          onOpenPlan={(p) => {
            setActivePlan(p);
            setActiveTab("result");
            window.scrollTo({ top: 0, behavior: "smooth" });
          }}
          onDownloadPlanPdf={downloadDietPlanPdf}
        />
      )}

      {activeTab === "foods" && (
        <section className="panel-card">
          <div className="panel-header">
            <div>
              <h2>Food &amp; Nutrition Database</h2>
              <p className="muted">
                Total Foods in Database: <strong>{totalFoods}</strong> · Showing{" "}
                <strong>{foods.length}</strong> record(s)
              </p>
            </div>
            <form onSubmit={(e) => handleFoodSearch(e)} className="search-form">
              <select
                aria-label="Filter by food category"
                value={categoryFilter}
                onChange={(e) => {
                  const val = e.target.value;
                  setCategoryFilter(val);
                  handleFoodSearch(null, val);
                }}
              >
                <option value="">All Categories</option>
                <option value="Grains">Grains</option>
                <option value="Legumes & Pulses">Legumes &amp; Pulses</option>
                <option value="Vegetables">Vegetables</option>
                <option value="Fruits">Fruits</option>
                <option value="Nuts & Seeds">Nuts &amp; Seeds</option>
                <option value="Dairy & Alternatives">Dairy &amp; Alternatives</option>
                <option value="Proteins">Proteins</option>
              </select>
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

          {selectedFood && (
            <div className="nutrition-calc-box">
              <div className="calc-header">
                <div>
                  <h3>
                    Nutritional Information: {selectedFood.food_name} (
                    {selectedFood.food_category})
                  </h3>
                  <p className="muted">
                    Adjust serving size in grams to scale nutrient values
                  </p>
                </div>
                <label className="serving-input">
                  <span>Quantity (g):</span>
                  <input
                    type="number"
                    min="1"
                    max="2000"
                    value={servingGrams}
                    onChange={(e) => setServingGrams(Number(e.target.value) || 0)}
                  />
                </label>
              </div>
              <div className="calc-metrics">
                {(() => {
                  const factor = (servingGrams || 0) / 100;
                  const n = selectedFood.nutrition_per_100g || {};
                  return (
                    <>
                      <div className="metric-pill">
                        <span>Calories</span>
                        <strong>{((n.calories || 0) * factor).toFixed(1)} kcal</strong>
                      </div>
                      <div className="metric-pill">
                        <span>Protein</span>
                        <strong>{((n.protein || 0) * factor).toFixed(1)} g</strong>
                      </div>
                      <div className="metric-pill">
                        <span>Carbohydrates</span>
                        <strong>
                          {((n.carbohydrates || 0) * factor).toFixed(1)} g
                        </strong>
                      </div>
                      <div className="metric-pill">
                        <span>Fats</span>
                        <strong>{((n.fats || 0) * factor).toFixed(1)} g</strong>
                      </div>
                      <div className="metric-pill">
                        <span>Fiber</span>
                        <strong>{((n.fiber || 0) * factor).toFixed(1)} g</strong>
                      </div>
                    </>
                  );
                })()}
              </div>
            </div>
          )}

          {compareIds.length === 2 && (
            <div className="compare-box">
              <div className="panel-header" style={{ marginBottom: "10px" }}>
                <h3>
                  <Scale size={16} /> Side-by-Side Food Comparison (per 100g)
                </h3>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setCompareIds([])}
                >
                  Clear Compare
                </button>
              </div>
              <div className="table-scroll">
                <table className="users-table">
                  <thead>
                    <tr>
                      <th>Food</th>
                      <th>Category</th>
                      <th>Calories</th>
                      <th>Protein</th>
                      <th>Carbs</th>
                      <th>Fats</th>
                      <th>Fiber</th>
                    </tr>
                  </thead>
                  <tbody>
                    {compareIds
                      .map((id) => foods.find((f) => f._id === id))
                      .filter(Boolean)
                      .map((f) => (
                        <tr key={f._id}>
                          <td><strong>{f.food_name}</strong></td>
                          <td>{f.food_category}</td>
                          <td>{f.nutrition_per_100g?.calories ?? "-"} kcal</td>
                          <td>{f.nutrition_per_100g?.protein ?? "-"} g</td>
                          <td>{f.nutrition_per_100g?.carbohydrates ?? "-"} g</td>
                          <td>{f.nutrition_per_100g?.fats ?? "-"} g</td>
                          <td>{f.nutrition_per_100g?.fiber ?? "-"} g</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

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
                  <div className="row-actions" style={{ marginTop: "10px" }}>
                    <button
                      type="button"
                      className="btn-checkin"
                      onClick={() => setSelectedFood(food)}
                    >
                      Serving Calc
                    </button>
                    <button
                      type="button"
                      className={`btn-checkin ${
                        compareIds.includes(food._id) ? "btn-follow selected" : ""
                      }`}
                      onClick={() => toggleCompareFood(food)}
                    >
                      {compareIds.includes(food._id) ? "Selected" : "Compare"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {activeTab === "recommendations" && (
        <FoodRecommendationsView
          includeFoods={includeFoods}
          limitFoods={limitFoods}
          onGenerateFoodRecs={handleGenerateFoodRecs}
          loadingFoodRecs={loadingFoodRecs}
          onQuickLogFood={handleQuickLogFoodFromRec}
          onQuickAddGrocery={handleQuickAddGroceryFromRec}
          actionMsg={recActionMsg}
        />
      )}

      {activeTab === "organs" && (
        <section className="panel-card">
          <div className="panel-header">
            <div>
              <h2>Organ Health Information</h2>
              <p className="muted">
                Explore organ-specific nutrients, supportive foods, and foods to
                limit.
              </p>
            </div>
            <form onSubmit={handleSearchOrgans} className="search-form">
              <input
                type="text"
                placeholder="Search organ (e.g., Heart, Kidney)..."
                value={organSearch}
                onChange={(e) => setOrganSearch(e.target.value)}
              />
              <button type="submit" className="btn btn-primary" disabled={loadingOrgans}>
                <Search size={16} />
                <span>{loadingOrgans ? "Searching..." : "Search"}</span>
              </button>
            </form>
          </div>

          <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))" }}>
            {organs.map((organ) => (
              <article key={organ.id} className="card">
                <h3>{organ.organ_name}</h3>
                <p className="macros" style={{ marginBottom: "10px" }}>
                  {organ.description}
                </p>
                <p className="category">
                  Key Nutrients: {(organ.key_nutrients || []).join(", ")}
                </p>
                <p className="macros" style={{ marginBottom: "6px" }}>
                  <strong>Supportive Foods:</strong>{" "}
                  {(organ.recommended_foods || []).join(", ")}
                </p>
                <p className="macros">
                  <strong>Limit:</strong> {(organ.foods_to_limit || []).join(", ")}
                </p>
              </article>
            ))}
          </div>
        </section>
      )}

      {activeTab === "chat" && (
        <section className="saas-card" style={{ padding: 0, overflow: "hidden" }}>
          <NutritionChatBox />
        </section>
      )}
    </main>
    </div>
      </MindfulPageShell>

      {activeTab !== "chat" && chatDrawerOpen && (
        <aside className="agy-docked-sidepane animate-fade-up" aria-label="May I Help You Assistant">
          <NutritionChatBox compact onClose={() => setChatDrawerOpen(false)} />
        </aside>
      )}

      {activeTab !== "chat" && !chatDrawerOpen && (
        <button
          type="button"
          className="btn agy-launcher-btn agy-floating-btn"
          onClick={() => setChatDrawerOpen(true)}
        >
          <Sparkles size={18} />
          <span>May I Help You</span>
        </button>
      )}
    </div>
  );
}

export default UserDashboard;
