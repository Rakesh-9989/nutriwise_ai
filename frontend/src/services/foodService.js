import api from "./api";

export const searchFoods = async (search = "") => {
  const response = await api.get("/foods/", {
    params: search.trim() ? { search: search.trim() } : {},
  });
  return response.data;
};

export const createFood = async (payload) => {
  const response = await api.post("/foods/", payload);
  return response.data;
};
