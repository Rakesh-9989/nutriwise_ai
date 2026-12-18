import api from "./api";

export const registerUser = async (payload) => {
  const response = await api.post("/auth/register", payload);
  return response.data;
};

export const loginUser = async (payload) => {
  const response = await api.post("/auth/login", payload);
  return response.data;
};

export const forgotPassword = async (payload) => {
  const response = await api.post("/auth/forgot-password", payload);
  return response.data;
};

export const verifyRegistrationOtp = async (payload) => {
  const response = await api.post("/auth/verify-otp", payload);
  return response.data;
};

export const resendVerificationOtp = async (payload) => {
  const response = await api.post("/auth/resend-otp", payload);
  return response.data;
};

export const requestForgotPasswordOtp = async (payload) => {
  const response = await api.post("/auth/forgot-password/request-otp", payload);
  return response.data;
};

export const resetPasswordWithOtp = async (payload) => {
  const response = await api.post("/auth/forgot-password/reset", payload);
  return response.data;
};

export const fetchCurrentUser = async () => {
  const response = await api.get("/auth/me");
  return response.data;
};

export const updateMyProfile = async (payload) => {
  const response = await api.put("/users/me", payload);
  return response.data;
};

export const fetchAllUsers = async () => {
  const response = await api.get("/admin/users");
  return response.data;
};

export const fetchUserDetail = async (userId) => {
  const response = await api.get(`/admin/users/${userId}`);
  return response.data;
};

export const updateAdminUser = async (userId, payload) => {
  const response = await api.put(`/admin/users/${userId}`, payload);
  return response.data;
};

export const deleteAdminUser = async (userId) => {
  const response = await api.delete(`/admin/users/${userId}`);
  return response.data;
};

export const fetchAdminDietPlans = async () => {
  const response = await api.get("/admin/diet-plans");
  return response.data;
};

export const fetchAdminPrescriptionErrors = async () => {
  const response = await api.get("/admin/prescription-errors");
  return response.data;
};

export const fetchAdminFoods = async () => {
  const response = await api.get("/admin/foods");
  return response.data;
};

export const createAdminFood = async (payload) => {
  const response = await api.post("/admin/foods", payload);
  return response.data;
};

export const updateAdminFood = async (foodId, payload) => {
  const response = await api.put(`/admin/foods/${foodId}`, payload);
  return response.data;
};

export const deleteAdminFood = async (foodId) => {
  const response = await api.delete(`/admin/foods/${foodId}`);
  return response.data;
};

export const updateAdminSiteContent = async (payload) => {
  const response = await api.put("/admin/content", payload);
  return response.data;
};

export const adminSendUserDailyAlertEmail = async (userId) => {
  const response = await api.post(`/admin/users/${userId}/send-daily-alert-email`);
  return response.data;
};

export const adminSendUserLatestDietPlanEmail = async (userId) => {
  const response = await api.post(`/admin/users/${userId}/send-diet-plan-email`);
  return response.data;
};

export const adminSendDietPlanEmail = async (planId) => {
  const response = await api.post(`/admin/diet-plans/${planId}/send-email`);
  return response.data;
};
