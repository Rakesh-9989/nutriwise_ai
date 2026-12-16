import { useState } from "react";
import { createFood, searchFoods } from "../services/foodService";

function Foods() {
  const [search, setSearch] = useState("");
  const [foods, setFoods] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [saveMessage, setSaveMessage] = useState("");
  const [form, setForm] = useState({
    food_name: "",
    food_category: "",
    calories: "",
    protein: "0",
    carbohydrates: "0",
    fats: "0",
    fiber: "0",
  });

  const handleSearch = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await searchFoods(search);
      setFoods(data.foods || []);
    } catch (err) {
      console.error(err);
      setError("Unable to fetch foods. Check backend connection.");
    } finally {
      setLoading(false);
    }
  };

  const handleSaveFood = async (e) => {
    e.preventDefault();
    setError("");
    setSaveMessage("");
    try {
      const result = await createFood({
        food_name: form.food_name,
        food_category: form.food_category,
        nutrition_per_100g: {
          calories: Number(form.calories),
          protein: Number(form.protein || 0),
          carbohydrates: Number(form.carbohydrates || 0),
          fats: Number(form.fats || 0),
          fiber: Number(form.fiber || 0),
        },
      });
      setSaveMessage(result.message || "Food saved successfully");
      setForm({
        food_name: "",
        food_category: "",
        calories: "",
        protein: "0",
        carbohydrates: "0",
        fats: "0",
        fiber: "0",
      });
      await handleSearch();
    } catch (err) {
      console.error(err);
      setError("Unable to save food. Check backend and MongoDB connection.");
    }
  };

  return (
    <div>
      <h2>Add Food</h2>
      <form onSubmit={handleSaveFood}>
        <input
          type="text"
          placeholder="Food Name"
          value={form.food_name}
          onChange={(e) => setForm({ ...form, food_name: e.target.value })}
          required
        />
        <input
          type="text"
          placeholder="Category"
          value={form.food_category}
          onChange={(e) => setForm({ ...form, food_category: e.target.value })}
          required
        />
        <input
          type="number"
          placeholder="Calories (per 100g)"
          min="0"
          step="any"
          value={form.calories}
          onChange={(e) => setForm({ ...form, calories: e.target.value })}
          required
        />
        <button type="submit">Save Food</button>
      </form>
      {saveMessage && <p>{saveMessage}</p>}

      <h2>Search Foods</h2>
      <input
        type="text"
        placeholder="Enter food name..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      <button type="button" onClick={handleSearch}>
        Search
      </button>

      {loading && <p>Loading foods...</p>}
      {error && <p>{error}</p>}

      <h3>Food Results</h3>
      {foods.map((food) => (
        <div key={food._id}>
          <h4>{food.food_name}</h4>
          <p>Category: {food.food_category}</p>
          <p>Calories: {food.nutrition_per_100g?.calories}</p>
          <p>Protein: {food.nutrition_per_100g?.protein} g</p>
          <p>Carbohydrates: {food.nutrition_per_100g?.carbohydrates} g</p>
        </div>
      ))}
    </div>
  );
}

export default Foods;
