import api from "./api";

export const fetchSiteContent = async () => {
  const response = await api.get("/content/");
  return response.data;
};

export const fetchMyHealthProfile = async () => {
  const response = await api.get("/profiles/me");
  return response.data;
};

export const saveMyHealthProfile = async (payload) => {
  const response = await api.put("/profiles/me", payload);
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
