import api from "./api";

export const searchFoods = async (search = "", category = "") => {
  const params = {};
  if (search.trim()) params.search = search.trim();
  if (category.trim()) params.category = category.trim();
  const response = await api.get("/foods/", { params });
  return response.data;
};

export const createFood = async (payload) => {
  const response = await api.post("/foods/", payload);
  return response.data;
};
