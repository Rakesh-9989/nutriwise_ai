import api from "./api";

export const fetchSiteContent = async () => {
  const response = await api.get("/content/");
  return response.data;
};

export const fetchMyHealthProfile = async () => {
  const response = await api.get("/profiles/me");
  return response.data;
};

export const saveMyHealthProfile = async (payload, options = {}) => {
  const sendEmail = options.sendEmail ?? true;
  const response = await api.put("/profiles/me", payload, {
    params: { send_email: sendEmail },
  });
  return response.data;
};

export const fetchMyPrescriptions = async () => {
  const response = await api.get("/prescriptions/");
  return response.data;
};

export const uploadPrescriptionFile = async (file) => {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.post("/prescriptions/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
};

export const confirmPrescriptionDetails = async (prescriptionId, payload) => {
  const response = await api.put(`/prescriptions/${prescriptionId}/confirm`, payload);
  return response.data;
};

export const generateDietPlan = async (payload) => {
  const response = await api.post("/diet-plans/generate", payload);
  return response.data;
};

export const fetchMyDietPlans = async () => {
  const response = await api.get("/diet-plans/");
  return response.data;
};

export const downloadDietPlanPdf = async (planId, durationDays = 7) => {
  const response = await api.get(`/diet-plans/${planId}/pdf`, {
    responseType: "blob",
  });
  const url = window.URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", `nutriwise-diet-plan-${durationDays}days.pdf`);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};

export const fetchChatHistory = async () => {
  const response = await api.get("/chat/history");
  return response.data;
};

export const askNutritionDoubt = async (message) => {
  const response = await api.post("/chat/ask", { message });
  return response.data;
};

export const clearChatHistory = async () => {
  const response = await api.delete("/chat/history");
  return response.data;
};

export const submitDailyDietCheckin = async (planId, payload) => {
  const response = await api.post(`/diet-plans/${planId}/daily-checkin`, payload);
  return response.data;
};

export const fetchOrganHealth = async (search = "") => {
  const response = await api.get("/organ-health/", {
    params: search.trim() ? { search: search.trim() } : {},
  });
  return response.data;
};

export const generateMyRecommendations = async () => {
  const response = await api.post("/recommendations/generate-my");
  return response.data;
};

export const fetchMyRecommendations = async () => {
  const response = await api.get("/recommendations/");
  return response.data;
};

export const fetchFoodIntake = async (intakeDate = "") => {
  const response = await api.get("/food-intake/", {
    params: intakeDate ? { intake_date: intakeDate } : {},
  });
  return response.data;
};

export const logFoodIntake = async (payload) => {
  const response = await api.post("/food-intake/", payload);
  return response.data;
};

export const deleteFoodIntake = async (intakeId) => {
  const response = await api.delete(`/food-intake/${intakeId}`);
  return response.data;
};

export const fetchWellnessOverview = async () => {
  const response = await api.get("/wellness/overview");
  return response.data;
};

export const updateWaterLog = async (payload) => {
  const response = await api.post("/wellness/water/log", payload);
  return response.data;
};

export const logFitnessActivity = async (payload) => {
  const response = await api.post("/wellness/fitness", payload);
  return response.data;
};

export const deleteFitnessActivity = async (entryId) => {
  const response = await api.delete(`/wellness/fitness/${entryId}`);
  return response.data;
};

export const logWeightEntry = async (payload) => {
  const response = await api.post("/wellness/weight", payload);
  return response.data;
};

export const deleteWeightEntry = async (entryId) => {
  const response = await api.delete(`/wellness/weight/${entryId}`);
  return response.data;
};

export const fetchGroceryItems = async () => {
  const response = await api.get("/wellness/grocery");
  return response.data;
};

export const addGroceryItem = async (payload) => {
  const response = await api.post("/wellness/grocery", payload);
  return response.data;
};

export const generateGroceryFromPlan = async () => {
  const response = await api.post("/wellness/grocery/from-plan");
  return response.data;
};

export const toggleGroceryItem = async (itemId, checked = null) => {
  const response = await api.patch(`/wellness/grocery/${itemId}`, { checked });
  return response.data;
};

export const deleteGroceryItem = async (itemId) => {
  const response = await api.delete(`/wellness/grocery/${itemId}`);
  return response.data;
};

export const clearCheckedGroceryItems = async () => {
  const response = await api.delete("/wellness/grocery/clear-checked");
  return response.data;
};

export const fetchNotifications = async () => {
  const response = await api.get("/wellness/notifications");
  return response.data;
};

export const syncSmartNotifications = async () => {
  const response = await api.post("/wellness/notifications/sync");
  return response.data;
};

export const markAllNotificationsRead = async () => {
  const response = await api.post("/wellness/notifications/mark-all-read");
  return response.data;
};

export const toggleNotificationRead = async (notifId) => {
  const response = await api.patch(`/wellness/notifications/${notifId}`);
  return response.data;
};

export const deleteNotification = async (notifId) => {
  const response = await api.delete(`/wellness/notifications/${notifId}`);
  return response.data;
};

export const updateWellnessSettings = async (payload) => {
  const response = await api.put("/wellness/settings", payload);
  return response.data;
};

export const downloadWellnessReportPdf = async () => {
  const response = await api.get("/wellness/report/pdf", { responseType: "blob" });
  const url = window.URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", "nutriwise-wellness-report.pdf");
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};

export const downloadWellnessReportCsv = async () => {
  const response = await api.get("/wellness/report/csv", { responseType: "blob" });
  const url = window.URL.createObjectURL(new Blob([response.data], { type: "text/csv" }));
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", "nutriwise-progress-log.csv");
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};

export const sendDietPlanEmail = async (planId) => {
  const response = await api.post(`/diet-plans/${planId}/send-email`);
  return response.data;
};

export const sendDailyAlertEmail = async () => {
  const response = await api.post("/wellness/alerts/send-email");
  return response.data;
};
