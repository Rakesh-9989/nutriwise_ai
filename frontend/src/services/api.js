import axios from "axios";

const defaultBaseUrl = import.meta.env.PROD
  ? "/api/v1"
  : "http://localhost:8000/api/v1";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || defaultBaseUrl,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("nutriwise_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default api;
