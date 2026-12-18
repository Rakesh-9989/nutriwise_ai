import mealChickenBowl from "../assets/meals/meal-chicken-bowl.jpg";
import mealEggsAvocado from "../assets/meals/meal-eggs-avocado.jpg";
import mealFishPlate from "../assets/meals/meal-fish-plate.jpg";
import mealGrainBowl from "../assets/meals/meal-grain-bowl.jpg";
import mealIdli from "../assets/meals/meal-idli.jpg";
import mealKhichdi from "../assets/meals/meal-khichdi.jpg";
import mealOats from "../assets/meals/meal-oats.jpg";
import mealRotiDal from "../assets/meals/meal-roti-dal.jpg";
import mealSnack from "../assets/meals/meal-snack.jpg";

const ALL_MEAL_IMAGES = [
  mealOats,
  mealRotiDal,
  mealChickenBowl,
  mealKhichdi,
  mealSnack,
  mealEggsAvocado,
  mealFishPlate,
  mealGrainBowl,
  mealIdli,
];

function rankedCandidates(foodName = "", slot = "breakfast") {
  const name = foodName.toLowerCase();
  const candidates = [];

  // Specific protein / dish matches checked BEFORE generic base ingredients (like khichdi/dal)
  if (/(chicken|tandoori|poultry|broth)/.test(name)) candidates.push(mealChickenBowl);
  if (/(fish|salmon|mackerel|rohu|seafood)/.test(name)) candidates.push(mealFishPlate);
  if (/(egg|omelette|poached|scrambled)/.test(name)) candidates.push(mealEggsAvocado);
  if (/(oats|porridge|ragi|buckwheat|smoothie|parfait|yogurt|curd|berry|berries|amla)/.test(name)) {
    candidates.push(mealOats);
  }
  if (/(idli|sambar|chilla|cheela|poha|upma|thepla|dosa)/.test(name)) candidates.push(mealIdli);
  if (/(roti|phulka|bhakri|dal tadka|rajma|chana masala|paneer)/.test(name)) {
    candidates.push(mealRotiDal);
  }
  if (/(khichdi|congee|soup|lauki|bottle gourd|ridge gourd|masoor|moong)/.test(name)) {
    candidates.push(mealKhichdi);
  }
  if (/(quinoa|brown rice|tofu|broccoli|chickpea|sprout|salad|zoodles|barley|bowl)/.test(name)) {
    candidates.push(mealGrainBowl);
  }
  if (/(makhana|fox nut|walnut|almond|seed|guava|apple|pomegranate|kiwi|cucumber|hummus|chaas|buttermilk|bite|corn)/.test(name)) {
    candidates.push(mealSnack);
  }

  // Slot defaults follow keyword matches
  const slotDefaults = {
    breakfast: [mealOats, mealEggsAvocado, mealIdli, mealSnack],
    lunch: [mealChickenBowl, mealRotiDal, mealFishPlate, mealGrainBowl],
    dinner: [mealKhichdi, mealFishPlate, mealGrainBowl, mealRotiDal],
    snack: [mealSnack, mealOats, mealGrainBowl, mealEggsAvocado],
  };

  for (const fallback of slotDefaults[slot] || ALL_MEAL_IMAGES) {
    if (!candidates.includes(fallback)) candidates.push(fallback);
  }
  for (const img of ALL_MEAL_IMAGES) {
    if (!candidates.includes(img)) candidates.push(img);
  }
  return candidates;
}

export function getMealImage(foodName = "", slot = "breakfast", excludeImages = []) {
  const excluded = new Set(excludeImages || []);
  const candidates = rankedCandidates(foodName, slot);
  return candidates.find((img) => !excluded.has(img)) || candidates[0];
}

export function getDayMealImages(day = {}) {
  const used = [];
  const images = {};
  for (const slot of ["breakfast", "lunch", "dinner", "snack"]) {
    const foodName = day?.[slot]?.food_name || "";
    const chosen = getMealImage(foodName, slot, used);
    images[slot] = chosen;
    used.push(chosen);
  }
  return images;
}

export { ALL_MEAL_IMAGES };
