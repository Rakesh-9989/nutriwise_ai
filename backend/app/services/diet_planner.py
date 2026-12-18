import hashlib
from io import BytesIO
from typing import Any, Dict, List, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MEDICAL_DISCLAIMER = (
    "IMPORTANT: This AI-generated diet plan provides general informational nutrition "
    "suggestions only and is NOT a medical prescription or diagnosis. Never stop or "
    "change prescribed medications. Consult a doctor or registered dietitian before "
    "starting any restrictive diet for a medical condition."
)

MEAL_CATALOG: Dict[str, List[Dict[str, Any]]] = {
    "breakfast": [
        {
            "food_name": "Oats porridge with chia seeds and berries",
            "quantity": "1 bowl (50g dry oats + 1 tbsp chia)",
            "nutrition": "310 kcal | 11g protein | 48g carbs | 8g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["oats", "chia", "berries"],
            "tags": ["diabetes", "cholesterol", "heart", "high_fiber"],
        },
        {
            "food_name": "Steamed idli with mixed vegetable sambar",
            "quantity": "3 idlis + 1 cup sambar",
            "nutrition": "320 kcal | 10g protein | 58g carbs | 4g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "lentils", "vegetables"],
            "tags": ["low_fat", "digestive", "heart"],
        },
        {
            "food_name": "Moong dal chilla with mint coriander chutney",
            "quantity": "2 medium chillas (120g)",
            "nutrition": "290 kcal | 15g protein | 38g carbs | 7g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong dal", "lentils", "coriander"],
            "tags": ["diabetes", "thyroid", "pcos", "high_protein"],
        },
        {
            "food_name": "Vegetable poha with roasted flaxseeds",
            "quantity": "1 medium plate (180g)",
            "nutrition": "275 kcal | 7g protein | 46g carbs | 6g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["flattened rice", "peas", "flaxseeds"],
            "tags": ["low_fat", "heart"],
        },
        {
            "food_name": "Vegetable besan cheela with grated lauki",
            "quantity": "2 cheelas (130g)",
            "nutrition": "285 kcal | 13g protein | 36g carbs | 8g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpea flour", "bottle gourd", "spices"],
            "tags": ["diabetes", "pcos", "gluten_free"],
        },
        {
            "food_name": "Whole-wheat vegetable upma with curry leaves",
            "quantity": "1 bowl (180g)",
            "nutrition": "295 kcal | 9g protein | 49g carbs | 6g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["wheat", "carrots", "beans"],
            "tags": ["high_fiber", "diabetes"],
        },
        {
            "food_name": "Boiled egg whites with whole-grain toast and spinach",
            "quantity": "3 egg whites + 2 slices toast",
            "nutrition": "300 kcal | 19g protein | 34g carbs | 6g fats | 5g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "wheat", "spinach"],
            "tags": ["high_protein", "pcos", "thyroid"],
        },
        {
            "food_name": "Ragi malt porridge with crushed almonds",
            "quantity": "1 cup (250ml)",
            "nutrition": "265 kcal | 8g protein | 42g carbs | 7g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["ragi", "almonds"],
            "tags": ["anemia", "diabetes", "gluten_free"],
        },
        {
            "food_name": "Greek yogurt parfait with pumpkin seeds and figs",
            "quantity": "1 bowl (180g yogurt + 1 tbsp seeds)",
            "nutrition": "315 kcal | 17g protein | 32g carbs | 11g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["yogurt", "pumpkin seeds", "figs"],
            "tags": ["hair_fall", "gut", "pcos", "high_protein"],
        },
        {
            "food_name": "Spinach & herb scrambled eggs with multigrain sourdough",
            "quantity": "2 whole eggs + 1 slice toast + spinach",
            "nutrition": "325 kcal | 18g protein | 24g carbs | 16g fats | 4g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "spinach", "wheat"],
            "tags": ["hair_fall", "high_protein", "anemia", "weight_loss"],
        },
        {
            "food_name": "Grilled chicken & avocado protein omelette wrap",
            "quantity": "1 whole-grain wrap (200g)",
            "nutrition": "365 kcal | 28g protein | 28g carbs | 15g fats | 6g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "egg", "avocado", "wheat"],
            "tags": ["high_protein", "muscle_gain", "hair_fall", "low_carb"],
        },
        {
            "food_name": "Tofu bhurji with flaxseed millet toast",
            "quantity": "120g tofu + 2 millet toasts",
            "nutrition": "305 kcal | 17g protein | 30g carbs | 12g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["tofu", "flaxseeds", "millet"],
            "tags": ["vegan", "high_protein", "pcos", "thyroid", "hair_fall"],
        },
        {
            "food_name": "Turmeric ginger chicken & vegetable quinoa bowl",
            "quantity": "100g shredded chicken + 1 cup quinoa",
            "nutrition": "345 kcal | 25g protein | 36g carbs | 10g fats | 5g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "quinoa", "turmeric", "ginger"],
            "tags": ["immunity", "recovery", "high_protein", "anti_inflammatory", "gluten_free"],
        },
        {
            "food_name": "Soft-boiled eggs with avocado multigrain toast & lemon",
            "quantity": "2 eggs + 2 slices toast + avocado",
            "nutrition": "350 kcal | 17g protein | 30g carbs | 18g fats | 7g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "avocado", "wheat", "lemon"],
            "tags": ["immunity", "hair_fall", "heart", "recovery"],
        },
        {
            "food_name": "Warm moong dal & ginger soup with roasted fox nuts",
            "quantity": "1 large bowl soup + 20g makhana",
            "nutrition": "260 kcal | 13g protein | 40g carbs | 4g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong dal", "ginger", "fox nuts"],
            "tags": ["immunity", "recovery", "digestive", "gut", "low_fat", "gluten_free"],
        },
        {
            "food_name": "Herbed grilled fish & sweet pepper breakfast skillet",
            "quantity": "110g fish + peppers + 1 millet toast",
            "nutrition": "320 kcal | 26g protein | 26g carbs | 11g fats | 4g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "bell pepper", "millet"],
            "tags": ["anti_inflammatory", "immunity", "heart", "high_protein", "thyroid"],
        },
        {
            "food_name": "Apple cinnamon buckwheat porridge with flaxseeds",
            "quantity": "1 bowl (55g buckwheat + 1/2 apple)",
            "nutrition": "285 kcal | 8g protein | 50g carbs | 5g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["buckwheat", "apple", "flaxseeds"],
            "tags": ["renal", "liver_care", "uric_acid", "skin_glow", "gluten_free"],
        },
        {
            "food_name": "Methi & bottle gourd thepla with low-fat yogurt",
            "quantity": "2 medium theplas + 1/2 cup plain curd",
            "nutrition": "310 kcal | 11g protein | 44g carbs | 9g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["fenugreek", "bottle gourd", "wheat", "yogurt"],
            "tags": ["diabetes", "pcos", "migraine_calm", "bone_joint"],
        },
        {
            "food_name": "Amla berry & turmeric spiced millet smoothie bowl",
            "quantity": "1 bowl (220g) with pumpkin seeds",
            "nutrition": "270 kcal | 9g protein | 42g carbs | 7g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["berries", "millet", "turmeric", "pumpkin seeds"],
            "tags": ["respiratory", "skin_glow", "liver_care", "uric_acid", "anemia"],
        },
        {
            "food_name": "Banana peanut-oat smoothie with roasted almonds",
            "quantity": "1 tall glass (320ml)",
            "nutrition": "420 kcal | 16g protein | 56g carbs | 15g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["banana", "oats", "almonds", "peanut"],
            "tags": ["weight_gain", "muscle_gain", "bone_joint"],
        },
    ],
    "lunch": [
        {
            "food_name": "Whole-wheat roti, yellow dal tadka, and sauteed greens",
            "quantity": "2 rotis + 1 cup dal + 1 cup vegetables",
            "nutrition": "460 kcal | 18g protein | 70g carbs | 10g fats | 11g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["wheat", "lentils", "spinach", "vegetables"],
            "tags": ["diabetes", "heart", "high_fiber"],
        },
        {
            "food_name": "Brown rice, rajma curry, and cucumber tomato salad",
            "quantity": "1 cup brown rice + 1 cup rajma + salad",
            "nutrition": "480 kcal | 17g protein | 78g carbs | 8g fats | 12g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "kidney beans", "cucumber", "tomato"],
            "tags": ["diabetes", "cholesterol", "high_fiber"],
        },
        {
            "food_name": "Quinoa vegetable pulao with roasted chickpeas",
            "quantity": "1.5 cups (260g)",
            "nutrition": "440 kcal | 16g protein | 64g carbs | 11g fats | 10g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["quinoa", "chickpeas", "vegetables"],
            "tags": ["diabetes", "pcos", "gluten_free"],
        },
        {
            "food_name": "Millet bhakri with palak tofu/paneer and carrot salad",
            "quantity": "2 bhakri + 1 cup curry",
            "nutrition": "470 kcal | 20g protein | 60g carbs | 14g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["millet", "spinach", "tofu", "carrot"],
            "tags": ["anemia", "gluten_free", "diabetes"],
        },
        {
            "food_name": "Grilled chicken breast with quinoa and steamed broccoli",
            "quantity": "130g chicken + 1 cup quinoa + broccoli",
            "nutrition": "465 kcal | 36g protein | 42g carbs | 12g fats | 8g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "quinoa", "broccoli"],
            "tags": ["high_protein", "diabetes", "pcos"],
        },
        {
            "food_name": "Baked salmon/rohu fish with herbed sweet potato and greens",
            "quantity": "130g fish + 150g sweet potato",
            "nutrition": "455 kcal | 30g protein | 40g carbs | 16g fats | 7g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "sweet potato", "greens"],
            "tags": ["heart", "cholesterol", "thyroid"],
        },
        {
            "food_name": "Chana masala with 2 multigrain phulkas and cabbage slaw",
            "quantity": "1 cup chana + 2 phulkas",
            "nutrition": "450 kcal | 16g protein | 68g carbs | 9g fats | 12g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpeas", "wheat", "cabbage"],
            "tags": ["diabetes", "cholesterol", "high_fiber"],
        },
        {
            "food_name": "Egg curry with brown rice and steamed green beans",
            "quantity": "2 boiled eggs + 1 cup brown rice",
            "nutrition": "475 kcal | 22g protein | 56g carbs | 15g fats | 7g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "rice", "green beans"],
            "tags": ["high_protein", "thyroid", "hair_fall"],
        },
        {
            "food_name": "Tandoori grilled chicken bowl with brown rice and cucumber raita",
            "quantity": "140g chicken + 1 cup brown rice + raita",
            "nutrition": "490 kcal | 38g protein | 48g carbs | 13g fats | 6g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "rice", "yogurt", "cucumber"],
            "tags": ["high_protein", "muscle_gain", "hair_fall", "weight_loss"],
        },
        {
            "food_name": "Lemon-garlic grilled fish with quinoa and spinach salad",
            "quantity": "140g fish + 1 cup quinoa + greens",
            "nutrition": "445 kcal | 32g protein | 38g carbs | 15g fats | 7g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "quinoa", "spinach"],
            "tags": ["heart", "cholesterol", "hair_fall", "thyroid", "anemia"],
        },
        {
            "food_name": "Paneer tikka masala (light) with 2 multigrain rotis and kachumber",
            "quantity": "100g paneer + 2 rotis + salad",
            "nutrition": "485 kcal | 21g protein | 58g carbs | 17g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["paneer", "wheat", "cucumber", "tomato"],
            "tags": ["high_protein", "hair_fall", "weight_gain"],
        },
        {
            "food_name": "Mediterranean chickpea & spinach millet bowl with sesame seeds",
            "quantity": "1.5 cups (270g)",
            "nutrition": "440 kcal | 17g protein | 62g carbs | 13g fats | 12g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpeas", "spinach", "millet", "sesame"],
            "tags": ["vegan", "anemia", "heart", "pcos", "hair_fall", "anti_inflammatory"],
        },
        {
            "food_name": "Turmeric pepper chicken & moong dal khichdi bowl",
            "quantity": "110g chicken + 1.5 cups soft khichdi",
            "nutrition": "460 kcal | 31g protein | 52g carbs | 11g fats | 7g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "rice", "moong dal", "turmeric"],
            "tags": ["immunity", "recovery", "digestive", "high_protein"],
        },
        {
            "food_name": "Grilled fish curry with steamed rice & sauteed carrots",
            "quantity": "130g fish + 1 cup rice + carrots",
            "nutrition": "450 kcal | 29g protein | 48g carbs | 13g fats | 5g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "rice", "carrot", "turmeric"],
            "tags": ["immunity", "anti_inflammatory", "recovery", "heart"],
        },
        {
            "food_name": "Anti-inflammatory broccoli, tofu & turmeric quinoa bowl",
            "quantity": "1.5 cups (280g)",
            "nutrition": "430 kcal | 19g protein | 54g carbs | 14g fats | 10g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["broccoli", "tofu", "quinoa", "turmeric"],
            "tags": ["immunity", "anti_inflammatory", "vegan", "heart", "diabetes"],
        },
        {
            "food_name": "Low-potassium herbed cauliflower rice with bell pepper tofu",
            "quantity": "1.5 cups (260g) + 1 phulka",
            "nutrition": "365 kcal | 16g protein | 48g carbs | 11g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["cauliflower", "bell pepper", "tofu", "rice"],
            "tags": ["renal", "uric_acid", "liver_care", "respiratory"],
        },
        {
            "food_name": "Garlic-ginger roasted chicken breast with sesame barley & greens",
            "quantity": "120g chicken + 1 cup barley + green beans",
            "nutrition": "455 kcal | 34g protein | 46g carbs | 13g fats | 8g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "barley", "beans", "garlic"],
            "tags": ["thyroid", "bone_joint", "respiratory", "weight_gain", "anemia"],
        },
        {
            "food_name": "Sauteed beetroot, spinach & ragi ball with moong rasam",
            "quantity": "2 ragi balls + 1 cup rasam + greens",
            "nutrition": "415 kcal | 15g protein | 68g carbs | 7g fats | 11g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["ragi", "spinach", "moong dal", "beetroot"],
            "tags": ["anemia", "bone_joint", "migraine_calm", "skin_glow"],
        },
        {
            "food_name": "Grilled omega-rich mackerel/salmon with sweet potato & fennel salad",
            "quantity": "130g fish + roasted sweet potato + salad",
            "nutrition": "465 kcal | 31g protein | 42g carbs | 18g fats | 6g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["salmon", "fish", "sweet potato", "fennel"],
            "tags": ["bone_joint", "migraine_calm", "skin_glow", "heart", "respiratory"],
        },
    ],
    "dinner": [
        {
            "food_name": "Vegetable moong dal khichdi with bottle gourd",
            "quantity": "1.5 bowls (250g)",
            "nutrition": "350 kcal | 13g protein | 58g carbs | 5g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "moong dal", "bottle gourd"],
            "tags": ["digestive", "low_fat", "diabetes"],
        },
        {
            "food_name": "Stir-fried mixed vegetables with grilled tofu and clear soup",
            "quantity": "250g veggies + 100g tofu",
            "nutrition": "330 kcal | 18g protein | 30g carbs | 13g fats | 8g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["tofu", "broccoli", "bell pepper", "carrot"],
            "tags": ["diabetes", "pcos", "low_sodium"],
        },
        {
            "food_name": "Oats vegetable soup with whole-grain multigrain roti",
            "quantity": "1 large bowl soup + 1 roti",
            "nutrition": "315 kcal | 11g protein | 50g carbs | 6g fats | 8g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["oats", "wheat", "carrots", "peas"],
            "tags": ["heart", "cholesterol", "low_fat"],
        },
        {
            "food_name": "Lauki chana dal sabzi with 2 jowar rotis",
            "quantity": "1 cup sabzi + 2 jowar rotis",
            "nutrition": "370 kcal | 13g protein | 60g carbs | 7g fats | 10g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["bottle gourd", "chana dal", "jowar"],
            "tags": ["diabetes", "gluten_free", "high_fiber"],
        },
        {
            "food_name": "Moong sprout salad bowl with lemon and roasted pumpkin seeds",
            "quantity": "1 large bowl (220g)",
            "nutrition": "310 kcal | 17g protein | 40g carbs | 8g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong sprouts", "pumpkin seeds", "cucumber"],
            "tags": ["pcos", "diabetes", "anemia"],
        },
        {
            "food_name": "Herb-baked chicken soup with zucchini and carrots",
            "quantity": "1 large bowl (300ml)",
            "nutrition": "340 kcal | 29g protein | 22g carbs | 11g fats | 5g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "zucchini", "carrot"],
            "tags": ["high_protein", "low_carb", "digestive"],
        },
        {
            "food_name": "Masoor dal soup with sauteed okra and 1 millet roti",
            "quantity": "1 cup soup + 1 roti",
            "nutrition": "345 kcal | 15g protein | 54g carbs | 6g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["red lentils", "okra", "millet"],
            "tags": ["diabetes", "anemia", "heart"],
        },
        {
            "food_name": "Grilled herb chicken breast with sauteed green beans and carrot soup",
            "quantity": "130g chicken + 1 cup veggies + soup",
            "nutrition": "355 kcal | 32g protein | 24g carbs | 12g fats | 6g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "green beans", "carrot"],
            "tags": ["high_protein", "weight_loss", "hair_fall", "diabetes", "low_carb"],
        },
        {
            "food_name": "Steamed masala fish fillet with bottle gourd and brown rice",
            "quantity": "130g fish + 1/2 cup brown rice + veggies",
            "nutrition": "365 kcal | 28g protein | 36g carbs | 11g fats | 5g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "bottle gourd", "rice"],
            "tags": ["heart", "thyroid", "hair_fall", "low_fat", "cholesterol"],
        },
        {
            "food_name": "Egg bhurji with 2 jowar rotis and tomato-cucumber salad",
            "quantity": "2 eggs + 2 jowar rotis + salad",
            "nutrition": "360 kcal | 18g protein | 44g carbs | 11g fats | 7g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "jowar", "tomato", "cucumber"],
            "tags": ["high_protein", "hair_fall", "eggetarian", "gluten_free"],
        },
        {
            "food_name": "Palak paneer with 1 bajra roti and cucumber salad",
            "quantity": "1 cup palak paneer + 1 bajra roti",
            "nutrition": "375 kcal | 17g protein | 38g carbs | 16g fats | 8g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["spinach", "paneer", "millet", "cucumber"],
            "tags": ["anemia", "hair_fall", "pcos", "gluten_free"],
        },
        {
            "food_name": "Warm ginger-turmeric chicken & sweet potato stew",
            "quantity": "1 large bowl (320ml)",
            "nutrition": "360 kcal | 28g protein | 34g carbs | 11g fats | 6g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "sweet potato", "ginger", "turmeric"],
            "tags": ["immunity", "recovery", "anti_inflammatory", "high_protein", "digestive"],
        },
        {
            "food_name": "Baked herbed salmon/fish with steamed broccoli & quinoa",
            "quantity": "120g fish + 1/2 cup quinoa + broccoli",
            "nutrition": "370 kcal | 29g protein | 28g carbs | 14g fats | 6g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "broccoli", "quinoa"],
            "tags": ["anti_inflammatory", "immunity", "heart", "thyroid", "hair_fall"],
        },
        {
            "food_name": "Light moong dal & carrot ginger soup with 1 jowar bhakri",
            "quantity": "1 large bowl soup + 1 bhakri",
            "nutrition": "315 kcal | 14g protein | 50g carbs | 5g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong dal", "carrot", "ginger", "jowar"],
            "tags": ["immunity", "recovery", "digestive", "gut", "anti_inflammatory", "gluten_free"],
        },
        {
            "food_name": "Steamed ridge gourd & rice congee with coriander & cumin",
            "quantity": "1.5 bowls (260g)",
            "nutrition": "295 kcal | 9g protein | 54g carbs | 4g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "gourd", "coriander", "cumin"],
            "tags": ["renal", "liver_care", "uric_acid", "soothing", "digestive"],
        },
        {
            "food_name": "Warm tulsi-garlic vegetable & paneer clear broth with millet toast",
            "quantity": "1 bowl broth + 80g paneer + 1 toast",
            "nutrition": "345 kcal | 20g protein | 34g carbs | 14g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["paneer", "garlic", "millet", "vegetables"],
            "tags": ["respiratory", "bone_joint", "weight_gain", "skin_glow"],
        },
        {
            "food_name": "Poached egg & spinach miso vegetable soup with brown rice",
            "quantity": "2 eggs + 1 bowl soup + 1/2 cup rice",
            "nutrition": "340 kcal | 19g protein | 38g carbs | 11g fats | 5g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "spinach", "rice", "vegetables"],
            "tags": ["thyroid", "migraine_calm", "hair_fall", "anemia"],
        },
        {
            "food_name": "Pepper-grilled chicken & bell pepper zucchini noodles",
            "quantity": "120g chicken + 1.5 cups zoodles",
            "nutrition": "310 kcal | 31g protein | 14g carbs | 13g fats | 4g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "bell pepper", "zucchini"],
            "tags": ["weight_loss", "pcos", "diabetes", "uric_acid", "skin_glow"],
        },
    ],
    "snack": [
        {
            "food_name": "Roasted makhana (fox nuts) lightly spiced",
            "quantity": "1 cup (30g)",
            "nutrition": "110 kcal | 3g protein | 20g carbs | 1g fats | 2g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["fox nuts"],
            "tags": ["diabetes", "low_fat"],
        },
        {
            "food_name": "Fresh guava slices with a pinch of black pepper",
            "quantity": "1 medium guava (120g)",
            "nutrition": "82 kcal | 3g protein | 17g carbs | 1g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["guava"],
            "tags": ["diabetes", "high_fiber", "anemia"],
        },
        {
            "food_name": "Roasted chana (chickpeas) with cucumber sticks",
            "quantity": "30g chana + 1/2 cup cucumber",
            "nutrition": "125 kcal | 6g protein | 19g carbs | 2g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpeas", "cucumber"],
            "tags": ["diabetes", "pcos", "high_fiber"],
        },
        {
            "food_name": "Soaked walnuts and pumpkin seeds",
            "quantity": "4 walnut halves + 1 tbsp seeds",
            "nutrition": "155 kcal | 5g protein | 4g carbs | 14g fats | 2g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["walnuts", "pumpkin seeds"],
            "tags": ["heart", "cholesterol", "thyroid"],
        },
        {
            "food_name": "Apple slices with cinnamon",
            "quantity": "1 medium apple (150g)",
            "nutrition": "80 kcal | 0.4g protein | 21g carbs | 0.2g fats | 4g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["apple", "cinnamon"],
            "tags": ["diabetes", "heart"],
        },
        {
            "food_name": "Steamed sweet corn & bell pepper cup",
            "quantity": "1 small cup (100g)",
            "nutrition": "105 kcal | 3.5g protein | 21g carbs | 1.5g fats | 3g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["corn", "bell pepper"],
            "tags": ["low_fat"],
        },
        {
            "food_name": "Boiled egg whites with black pepper and carrot sticks",
            "quantity": "3 egg whites + 1 small carrot",
            "nutrition": "90 kcal | 11g protein | 7g carbs | 0.5g fats | 2g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "carrot"],
            "tags": ["high_protein", "weight_loss", "hair_fall", "low_carb"],
        },
        {
            "food_name": "Biotin seed & nut mix (almonds, pumpkin seeds & walnuts)",
            "quantity": "1 small handful (25g)",
            "nutrition": "150 kcal | 5g protein | 5g carbs | 13g fats | 2.5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["almonds", "pumpkin seeds", "walnuts"],
            "tags": ["hair_fall", "thyroid", "anemia", "high_protein"],
        },
        {
            "food_name": "Spiced buttermilk (chaas) with roasted flaxseed powder",
            "quantity": "1 tall glass (250ml)",
            "nutrition": "85 kcal | 4g protein | 7g carbs | 4g fats | 2g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["buttermilk", "yogurt", "flaxseeds"],
            "tags": ["digestive", "gut", "low_fat", "heart", "weight_loss"],
        },
        {
            "food_name": "Boiled moong & chickpea sprouts chaat with lemon",
            "quantity": "1 cup (120g)",
            "nutrition": "135 kcal | 8g protein | 22g carbs | 1.5g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong sprouts", "chickpeas", "lemon"],
            "tags": ["vegan", "high_protein", "pcos", "diabetes", "immunity"],
        },
        {
            "food_name": "Grilled pepper-lemon chicken strips with cucumber slices",
            "quantity": "80g lean chicken + 1/2 cup cucumber",
            "nutrition": "130 kcal | 22g protein | 3g carbs | 3g fats | 1g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "lemon", "cucumber"],
            "tags": ["high_protein", "muscle_gain", "weight_loss", "immunity", "low_carb"],
        },
        {
            "food_name": "Warm turmeric spiced chicken clear broth",
            "quantity": "1 mug (250ml)",
            "nutrition": "95 kcal | 14g protein | 4g carbs | 2.5g fats | 1g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "turmeric", "ginger"],
            "tags": ["immunity", "recovery", "digestive", "anti_inflammatory", "low_fat"],
        },
        {
            "food_name": "Fresh pomegranate & kiwi cup with chia seeds",
            "quantity": "1 cup (140g)",
            "nutrition": "120 kcal | 2.5g protein | 24g carbs | 2g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["pomegranate", "kiwi", "chia"],
            "tags": ["immunity", "anemia", "anti_inflammatory", "recovery", "heart"],
        },
        {
            "food_name": "Crisp cucumber & red bell pepper sticks with herb hummus",
            "quantity": "1 cup veggies + 2 tbsp hummus",
            "nutrition": "135 kcal | 5g protein | 16g carbs | 5g fats | 4g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["cucumber", "bell pepper", "chickpeas"],
            "tags": ["renal", "liver_care", "uric_acid", "skin_glow"],
        },
        {
            "food_name": "Warm tulsi ginger herbal infusion with 4 soaked almonds",
            "quantity": "1 cup tea + 4 soaked almonds",
            "nutrition": "65 kcal | 2g protein | 3g carbs | 5g fats | 1.5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["ginger", "almonds"],
            "tags": ["respiratory", "migraine_calm", "liver_care", "digestive"],
        },
        {
            "food_name": "Low-fat probiotic curd bowl with flaxseeds & pumpkin seeds",
            "quantity": "150g curd + 1 tbsp seeds",
            "nutrition": "155 kcal | 11g protein | 8g carbs | 8g fats | 3g fiber",
            "diet_types": ["Vegetarian", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["yogurt", "curd", "flaxseeds", "pumpkin seeds"],
            "tags": ["bone_joint", "uric_acid", "gut", "migraine_calm"],
        },
        {
            "food_name": "Banana date oat energy bites (2 pcs)",
            "quantity": "2 bites (60g)",
            "nutrition": "210 kcal | 5g protein | 36g carbs | 6g fats | 4g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["banana", "oats"],
            "tags": ["weight_gain", "muscle_gain"],
        },
    ],
}


def _normalize_list(items: List[str]) -> List[str]:
    return [i.strip().lower() for i in items if isinstance(i, str) and i.strip()]


def evaluate_medical_risks(
    conditions: List[str],
    allergies: List[str],
    medications: List[str],
    diagnosis: str,
) -> List[str]:
    """Identify medical risks and drug-food interactions requiring clinical review."""
    combined_cond = " ".join(_normalize_list(conditions) + [diagnosis.lower()])
    combined_meds = " ".join(_normalize_list(medications))
    flags: List[str] = []

    if allergies:
        flags.append(
            f"Recorded allergies ({', '.join(allergies)}): Verify all packaged ingredients and cross-contamination risks before eating."
        )

    serious_keywords = {
        "kidney": "Kidney / renal conditions require strict potassium, phosphorus, protein, and fluid limits set by a nephrologist.",
        "renal": "Kidney / renal conditions require strict potassium, phosphorus, protein, and fluid limits set by a nephrologist.",
        "heart": "Cardiac conditions require clinician-approved sodium and saturated-fat targets.",
        "liver": "Liver conditions require individualized protein and sodium guidance from a physician.",
        "pregnant": "Pregnancy nutrition requires obstetrician-approved calorie, iron, and folate targets.",
        "pregnancy": "Pregnancy nutrition requires obstetrician-approved calorie, iron, and folate targets.",
        "type 1": "Type 1 diabetes requires coordinated carbohydrate-to-insulin matching with your endocrinologist.",
        "cancer": "Oncology nutrition requires supervision from a clinical oncology dietitian.",
    }
    for kw, message in serious_keywords.items():
        if kw in combined_cond and message not in flags:
            flags.append(message)

    if "diabetes" in combined_cond or "metformin" in combined_meds or "insulin" in combined_meds:
        flags.append(
            "Diabetes / glucose-lowering medication detected: Do not skip meals or adjust medication doses without consulting your doctor."
        )
    if "warfarin" in combined_meds:
        flags.append(
            "Warfarin interaction risk: Keep Vitamin K intake (e.g., spinach, leafy greens) consistent and review with your physician."
        )
    if any(m in combined_meds for m in ("atorvastatin", "rosuvastatin", "simvastatin", "amlodipine")):
        flags.append(
            "Medication interaction risk: Avoid grapefruit and grapefruit juice while taking statins or calcium-channel blockers."
        )
    if any(m in combined_meds for m in ("levothyroxine", "thyronorm")):
        flags.append(
            "Thyroid medication timing: Take thyroid medication on an empty stomach and separate calcium, iron, or soy foods by at least 4 hours."
        )

    return flags


_NON_VEG_TERMS = (
    "chicken",
    "fish",
    "salmon",
    "rohu",
    "tuna",
    "mutton",
    "lamb",
    "pork",
    "beef",
    "prawn",
    "shrimp",
    "meat",
)
_EGG_TERMS = ("egg", "eggs", "omelette", "bhurji")
_DAIRY_TERMS = ("milk", "paneer", "curd", "yogurt", "cheese", "butter", "ghee", "buttermilk", "chaas", "raita")


_ALLERGEN_FAMILIES = {
    "peanut": ("peanut", "groundnut"),
    "dairy": ("milk", "paneer", "curd", "yogurt", "cheese", "butter", "ghee", "buttermilk", "chaas", "raita"),
    "milk": ("milk", "paneer", "curd", "yogurt", "cheese", "butter", "ghee", "buttermilk", "chaas", "raita"),
    "nut": ("almond", "walnut", "cashew", "pistachio", "pecan", "hazelnut", "nut"),
    "soy": ("soy", "tofu", "edamame", "soya"),
    "gluten": ("wheat", "roti", "phulka", "sourdough", "barley", "upma", "toast"),
    "wheat": ("wheat", "roti", "phulka", "sourdough", "upma", "toast"),
    "shellfish": ("shrimp", "prawn", "crab", "lobster", "shellfish"),
    "fish": ("fish", "salmon", "rohu", "tuna"),
    "egg": ("egg", "omelette", "bhurji"),
}


def _expand_exclusion_term(term: str) -> List[str]:
    """Expand an allergen or avoided-food term to singular/plural and synonym keywords."""
    cleaned = (term or "").strip().lower()
    if not cleaned:
        return []
    variants = [cleaned]
    if cleaned.endswith("es") and len(cleaned) > 4:
        variants.append(cleaned[:-2])
    if cleaned.endswith("s") and len(cleaned) > 3:
        variants.append(cleaned[:-1])
    for key, synonyms in _ALLERGEN_FAMILIES.items():
        if key in cleaned:
            variants.extend(synonyms)
    return list(dict.fromkeys(v for v in variants if v))


def is_text_safe_for_profile(
    text: str,
    dietary_preference: str,
    excluded_terms: List[str],
) -> bool:
    """Deterministically validate free-form meal/food text against allergies, exclusions, and diet preference."""
    low = (text or "").lower()
    if not low.strip():
        return False

    for term in excluded_terms:
        for needle in _expand_exclusion_term(term):
            if needle in low:
                return False

    pref = (dietary_preference or "Vegetarian").strip().lower()
    if pref == "vegetarian":
        if any(w in low for w in _NON_VEG_TERMS + _EGG_TERMS):
            return False
    elif pref == "vegan":
        if any(w in low for w in _NON_VEG_TERMS + _EGG_TERMS + _DAIRY_TERMS) or "honey" in low:
            return False
    elif pref == "eggetarian":
        if any(w in low for w in _NON_VEG_TERMS):
            return False

    return True


def _is_meal_safe(
    meal: Dict[str, Any],
    dietary_preference: str,
    excluded_terms: List[str],
) -> bool:
    if dietary_preference not in meal["diet_types"]:
        return False

    haystack = (
        meal["food_name"].lower() + " " + " ".join(meal["ingredients"]).lower()
    )
    return is_text_safe_for_profile(haystack, dietary_preference, excluded_terms)


_CONDITION_TAG_MAP = {
    "hair": ["hair_fall", "biotin_iron", "high_protein", "anemia"],
    "alopecia": ["hair_fall", "biotin_iron", "high_protein", "anemia"],
    "skin": ["skin_glow", "antioxidant", "gut"],
    "acne": ["skin_glow", "antioxidant", "gut", "low_gi"],
    "eczema": ["skin_glow", "anti_inflammatory", "gut"],
    "psoriasis": ["skin_glow", "anti_inflammatory"],
    "diabet": ["diabetes", "low_gi", "high_fiber", "low_carb"],
    "sugar": ["diabetes", "low_gi", "high_fiber", "low_carb"],
    "glucose": ["diabetes", "low_gi", "high_fiber", "low_carb"],
    "insulin": ["diabetes", "low_gi", "pcos"],
    "pcos": ["pcos", "hormone_balance", "low_gi", "high_protein"],
    "pcod": ["pcos", "hormone_balance", "low_gi", "high_protein"],
    "thyroid": ["thyroid", "selenium_zinc", "high_protein"],
    "hypothyroid": ["thyroid", "selenium_zinc", "high_protein"],
    "hyperthyroid": ["thyroid", "selenium_zinc"],
    "weight loss": ["weight_loss", "low_calorie", "high_protein", "low_carb"],
    "fat loss": ["weight_loss", "low_calorie", "high_protein", "low_carb"],
    "slim": ["weight_loss", "low_calorie", "high_protein"],
    "obes": ["weight_loss", "low_calorie", "high_fiber"],
    "weight gain": ["weight_gain", "muscle_gain", "calorie_dense"],
    "underweight": ["weight_gain", "muscle_gain", "calorie_dense"],
    "muscle": ["muscle_gain", "weight_gain", "high_protein"],
    "anemi": ["anemia", "iron_rich", "vitamin_c"],
    "iron": ["anemia", "iron_rich", "vitamin_c"],
    "hemoglobin": ["anemia", "iron_rich"],
    "heart": ["heart", "cholesterol", "low_fat", "high_fiber"],
    "cardiac": ["heart", "cholesterol", "low_fat", "low_sodium"],
    "cholesterol": ["cholesterol", "heart", "low_fat", "high_fiber"],
    "bp": ["heart", "low_sodium", "high_fiber"],
    "hypertension": ["heart", "low_sodium", "high_fiber"],
    "acidity": ["digestive", "gut", "soothing"],
    "gastritis": ["digestive", "gut", "soothing"],
    "ulcer": ["digestive", "gut", "soothing"],
    "digestion": ["digestive", "gut", "high_fiber"],
    "constipat": ["gut", "high_fiber", "digestive"],
    "bloating": ["digestive", "gut", "soothing"],
    "gut": ["gut", "digestive", "high_fiber"],
    "hiv": ["immunity", "high_protein", "recovery", "anti_inflammatory"],
    "aids": ["immunity", "high_protein", "recovery", "anti_inflammatory"],
    "immun": ["immunity", "recovery", "anti_inflammatory"],
    "infect": ["immunity", "recovery", "anti_inflammatory"],
    "typhoid": ["recovery", "digestive", "soothing", "hydration_soft"],
    "dengue": ["recovery", "immunity", "vitamin_c", "anemia"],
    "malaria": ["recovery", "immunity", "anemia"],
    "fever": ["recovery", "immunity", "soothing", "hydration_soft"],
    "cold": ["respiratory", "immunity", "anti_inflammatory"],
    "cough": ["respiratory", "immunity", "soothing"],
    "flu": ["respiratory", "immunity", "recovery"],
    "asthma": ["respiratory", "anti_inflammatory", "vitamin_c"],
    "sinus": ["respiratory", "anti_inflammatory", "vitamin_c"],
    "lung": ["respiratory", "anti_inflammatory"],
    "breath": ["respiratory", "anti_inflammatory"],
    "fatigue": ["anemia", "iron_rich", "recovery"],
    "weakness": ["recovery", "anemia", "high_protein"],
    "joint": ["bone_joint", "calcium", "anti_inflammatory"],
    "arthritis": ["bone_joint", "calcium", "anti_inflammatory"],
    "bone": ["bone_joint", "calcium", "high_protein"],
    "osteopor": ["bone_joint", "calcium", "high_protein"],
    "pain": ["bone_joint", "anti_inflammatory"],
    "migraine": ["migraine_calm", "magnesium", "anti_inflammatory"],
    "headache": ["migraine_calm", "magnesium"],
    "liver": ["liver_care", "low_fat", "antioxidant"],
    "jaundice": ["liver_care", "low_fat", "soothing"],
    "hepatit": ["liver_care", "low_fat", "antioxidant"],
    "kidney": ["renal", "low_potassium", "low_sodium"],
    "renal": ["renal", "low_potassium", "low_sodium"],
    "uric": ["uric_acid", "low_purine", "vitamin_c"],
    "gout": ["uric_acid", "low_purine", "vitamin_c"],
    "stress": ["migraine_calm", "gut", "magnesium"],
    "insomnia": ["migraine_calm", "gut", "magnesium"],
    "sleep": ["migraine_calm", "gut"],
    "gluten": ["gluten_free"],
}


def extract_profile_goal_tags(
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]] = None,
    user_requirement: str = "",
) -> List[str]:
    """Derive nutrition ranking tags from a user's health profile, prescription, and goals."""
    combined = " ".join(
        _normalize_list(profile.get("health_conditions", []))
        + [
            str(profile.get("health_concerns") or "").lower(),
            str(profile.get("other_notes") or "").lower(),
            str((prescription or {}).get("diagnosis") or "").lower(),
            (user_requirement or "").lower(),
        ]
    )
    tags: List[str] = []
    for kw, mapped in _CONDITION_TAG_MAP.items():
        if kw in combined:
            tags.extend(mapped)
    pref = (profile.get("dietary_preference") or "").strip().lower()
    if pref == "vegan":
        tags.append("vegan")
    elif pref == "eggetarian":
        tags.append("eggetarian")
    return list(dict.fromkeys(tags))


def compute_profile_variation_seed(
    profile: Dict[str, Any],
    user_requirement: str = "",
    plan_variant: int = 0,
) -> int:
    """Compute a deterministic per-user, per-profile integer seed for meal personalization."""
    raw = "|".join(
        [
            str(profile.get("user_id") or ""),
            str(profile.get("dietary_preference") or "Vegetarian"),
            ",".join(sorted(_normalize_list(profile.get("health_conditions", [])))),
            str(profile.get("health_concerns") or "").strip().lower(),
            str(profile.get("age") or ""),
            str(profile.get("gender") or ""),
            (user_requirement or "").strip().lower(),
            str(plan_variant),
        ]
    )
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def score_meal_for_profile(
    meal: Dict[str, Any],
    dietary_preference: str,
    goal_tags: List[str],
    avoid_repeat_names: Optional[set[str]] = None,
) -> int:
    """Rank safe meals prioritizing disease-specific tags over generic diet preference."""
    score = 0
    pref = (dietary_preference or "Vegetarian").strip()
    diet_types = meal.get("diet_types", [])
    ingredients = " ".join(meal.get("ingredients", [])).lower()
    tags = set(meal.get("tags", []))

    # Small preference tie-breaker so condition specificity determines meal choice first
    if pref == "Non-Vegetarian":
        if diet_types == ["Non-Vegetarian"]:
            score += 2
        elif "Non-Vegetarian" in diet_types and "Vegetarian" not in diet_types:
            score += 1
    elif pref == "Eggetarian":
        if "egg" in ingredients or diet_types == ["Eggetarian", "Non-Vegetarian"]:
            score += 2
    elif pref == "Vegan":
        if "vegan" in tags or any(w in ingredients for w in ("tofu", "quinoa", "chickpeas", "moong")):
            score += 2

    for idx, tag in enumerate(goal_tags):
        if tag in tags:
            # Earlier/primary condition tags carry extra weight over broad secondary tags
            score += 14 if idx == 0 else 10

    if avoid_repeat_names and meal.get("food_name", "").strip().lower() in avoid_repeat_names:
        score -= 30

    return score


def _score_db_food(food: Dict[str, Any], goal_tags: List[str], variation_seed: int) -> tuple[int, int]:
    """Score a db.foods record against condition tags for tailored recommended foods."""
    name = (food.get("food_name") or "").lower()
    nut = food.get("nutrition_per_100g", {})
    fiber = float(nut.get("fiber") or 0)
    protein = float(nut.get("protein") or 0)
    calories = float(nut.get("calories") or 0)
    fats = float(nut.get("fats") or 0)
    score = 0
    tag_set = set(goal_tags)

    if {"diabetes", "low_gi"} & tag_set and (fiber >= 5 or any(w in name for w in ("oats", "moong", "guava", "ragi", "chia"))):
        score += 12
    if {"renal", "low_potassium"} & tag_set and any(w in name for w in ("apple", "bell pepper", "bottle gourd", "cucumber", "poha")):
        score += 14
    if {"uric_acid", "low_purine"} & tag_set and any(w in name for w in ("apple", "cucumber", "bell pepper", "yogurt", "oats", "blueberries")):
        score += 14
    if {"liver_care"} & tag_set and any(w in name for w in ("papaya", "bottle gourd", "oats", "broccoli", "moong", "carrot")):
        score += 14
    if {"respiratory", "immunity"} & tag_set and any(w in name for w in ("orange", "guava", "bell pepper", "broccoli", "blueberries", "pomegranate", "chicken")):
        score += 12
    if {"bone_joint", "calcium"} & tag_set and any(w in name for w in ("ragi", "yogurt", "salmon", "walnuts", "spinach", "chia", "broccoli")):
        score += 14
    if {"hair_fall", "anemia"} & tag_set and any(w in name for w in ("spinach", "egg", "pomegranate", "ragi", "almonds", "chicken", "rajma")):
        score += 13
    if {"heart", "cholesterol"} & tag_set and (fiber >= 6 or any(w in name for w in ("oats", "walnuts", "flax", "salmon", "apple"))):
        score += 12
    if {"thyroid", "pcos"} & tag_set and (protein >= 12 or any(w in name for w in ("salmon", "egg", "quinoa", "walnuts", "chickpeas"))):
        score += 12
    if {"weight_gain"} & tag_set and (calories >= 250 or any(w in name for w in ("banana", "sweet potato", "paneer", "almonds", "peanut"))):
        score += 14
    if {"weight_loss"} & tag_set and (calories <= 160 and (protein >= 2.5 or fiber >= 2.4) or "chicken" in name):
        score += 12
    if {"digestive", "gut", "soothing"} & tag_set and any(w in name for w in ("bottle gourd", "papaya", "oats", "moong", "yogurt", "cucumber")):
        score += 12
    if fats <= 5 and fiber >= 3:
        score += 2
    return (score, _tie_break_rank(name, "db", variation_seed))


def _tie_break_rank(food_name: str, slot: str, variation_seed: int) -> int:
    token = f"{variation_seed}:{slot}:{food_name}".encode("utf-8")
    return int(hashlib.sha256(token).hexdigest()[:8], 16)


def _pick_pool(
    slot: str,
    dietary_preference: str,
    excluded_terms: List[str],
) -> List[Dict[str, Any]]:
    safe = [
        m
        for m in MEAL_CATALOG[slot]
        if _is_meal_safe(m, dietary_preference, excluded_terms)
    ]
    if safe:
        return safe
    # Safe fallback: filter only by diet preference if custom avoidance filtered everything
    fallback = [
        m for m in MEAL_CATALOG[slot] if dietary_preference in m["diet_types"]
    ]
    return fallback or MEAL_CATALOG[slot]


def build_single_day_meals(
    day_number: int,
    dietary_preference: str,
    excluded_terms: List[str],
    previous_day: Optional[Dict[str, Any]] = None,
    scorer=None,
    variation_seed: int = 0,
) -> Dict[str, Any]:
    """Build one personalized, non-repeating day entry for Breakfast, Lunch, Dinner, and Snack."""
    b_pool = _pick_pool("breakfast", dietary_preference, excluded_terms)
    l_pool = _pick_pool("lunch", dietary_preference, excluded_terms)
    d_pool = _pick_pool("dinner", dietary_preference, excluded_terms)
    s_pool = _pick_pool("snack", dietary_preference, excluded_terms)

    def _rank_pool(pool: List[Dict[str, Any]], slot: str) -> List[Dict[str, Any]]:
        if scorer is None:
            return sorted(
                pool,
                key=lambda m: _tie_break_rank(m["food_name"], slot, variation_seed),
                reverse=True,
            )
        scored = [(m, scorer(m)) for m in pool]
        # Quantize scores into tight 3-point tiers so disease-specific dishes stay cleanly ahead
        return [
            m
            for m, _ in sorted(
                scored,
                key=lambda pair: (
                    pair[1] // 3,
                    _tie_break_rank(pair[0]["food_name"], slot, variation_seed),
                ),
                reverse=True,
            )
        ]

    b_pool = _rank_pool(b_pool, "breakfast")
    l_pool = _rank_pool(l_pool, "lunch")
    d_pool = _rank_pool(d_pool, "dinner")
    s_pool = _rank_pool(s_pool, "snack")

    offset = max(0, day_number - 1)

    def _pick_distinct(pool: List[Dict[str, Any]], slot: str) -> Dict[str, Any]:
        rotated = pool[offset % len(pool) :] + pool[: offset % len(pool)]
        if previous_day and previous_day.get(slot):
            prev_name = previous_day[slot].get("food_name")
            for candidate in rotated:
                if candidate["food_name"] != prev_name:
                    return candidate
        return rotated[0]

    b = _pick_distinct(b_pool, "breakfast")
    l = _pick_distinct(l_pool, "lunch")
    d = _pick_distinct(d_pool, "dinner")
    s = _pick_distinct(s_pool, "snack")

    return {
        "day": day_number,
        "checkin_status": "pending",
        "checkin_note": "",
        "breakfast": {
            "food_name": b["food_name"],
            "quantity": b["quantity"],
            "nutrition": b["nutrition"],
        },
        "lunch": {
            "food_name": l["food_name"],
            "quantity": l["quantity"],
            "nutrition": l["nutrition"],
        },
        "dinner": {
            "food_name": d["food_name"],
            "quantity": d["quantity"],
            "nutrition": d["nutrition"],
        },
        "snack": {
            "food_name": s["food_name"],
            "quantity": s["quantity"],
            "nutrition": s["nutrition"],
        },
    }


def generate_diet_plan_data(
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    duration_days: int,
    db_foods: List[Dict[str, Any]],
    user_requirement: str = "",
    plan_variant: int = 0,
    avoid_repeat_names: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Build Day 1 of a personalized diet plan; subsequent days generate from daily check-ins."""
    conditions = profile.get("health_conditions", [])
    allergies = profile.get("allergies", [])
    avoided_foods = profile.get("avoided_foods", [])
    dietary_preference = profile.get("dietary_preference", "Vegetarian")

    rx_diagnosis = ""
    rx_meds: List[str] = []
    rx_restrictions: List[str] = []
    if prescription:
        rx_diagnosis = prescription.get("diagnosis", "")
        rx_meds = prescription.get("medications", [])
        rx_restrictions = prescription.get("dietary_restrictions", [])

    # Extract allergen/avoid keywords from allergies, avoided foods, and prescription restrictions
    excluded_terms = _normalize_list(allergies + avoided_foods)
    restriction_text = " ".join(_normalize_list(rx_restrictions))
    if "no dairy" in restriction_text or "avoid milk" in restriction_text:
        excluded_terms.extend(["paneer", "milk", "yogurt", "curd"])
    if "gluten" in restriction_text:
        excluded_terms.extend(["wheat", "roti", "phulka", "toast", "upma"])

    goal_tags = extract_profile_goal_tags(profile, prescription, user_requirement)
    variation_seed = compute_profile_variation_seed(profile, user_requirement, plan_variant)
    repeat_set = {n.strip().lower() for n in (avoid_repeat_names or []) if isinstance(n, str) and n.strip()}
    profile_scorer = lambda m: score_meal_for_profile(m, dietary_preference, goal_tags, repeat_set)

    day_one = build_single_day_meals(
        day_number=1,
        dietary_preference=dietary_preference,
        excluded_terms=excluded_terms,
        scorer=profile_scorer,
        variation_seed=variation_seed,
    )
    schedule: List[Dict[str, Any]] = [day_one]

    # Recommended foods reflect the personalized Day 1 meals + disease-scored items from MongoDB db.foods
    recommended_foods = [
        day_one["breakfast"]["food_name"],
        day_one["lunch"]["food_name"],
        day_one["dinner"]["food_name"],
        day_one["snack"]["food_name"],
    ]
    sorted_db_foods = sorted(
        db_foods,
        key=lambda f: _score_db_food(f, goal_tags, variation_seed),
        reverse=True,
    )
    for food in sorted_db_foods:
        fname = food.get("food_name", "")
        f_allergens = _normalize_list(food.get("allergens", []))
        if fname and not any(a in excluded_terms for a in f_allergens):
            if fname.lower() not in " ".join(recommended_foods).lower():
                recommended_foods.append(f"{fname} ({food.get('food_category', 'Whole Food')})")
        if len(recommended_foods) >= 8:
            break

    cond_limits = []
    cond_text = " ".join(_normalize_list(conditions) + [rx_diagnosis.lower()])
    if any(k in cond_text for k in ("diabet", "sugar", "glucose")):
        cond_limits.append("Added sugars, refined maida, sweetened beverages, and large white-rice portions")
    if any(k in cond_text for k in ("kidney", "renal")):
        cond_limits.append("High-sodium pickles, processed canned foods, and unmonitored high-potassium loads")
    if any(k in cond_text for k in ("uric", "gout")):
        cond_limits.append("Organ meats, shellfish, alcohol, high-fructose corn syrup, and heavy purine gravies")
    if any(k in cond_text for k in ("liver", "jaundice", "fatty")):
        cond_limits.append("Deep-fried snacks, alcohol, saturated butter/ghee excess, and sugary packaged foods")
    if any(k in cond_text for k in ("heart", "cholesterol", "bp", "hypertension")):
        cond_limits.append("Excess table salt, trans fats, hydrogenated oils, and processed savory snacks")
    if any(k in cond_text for k in ("acidity", "gastritis", "ulcer")):
        cond_limits.append("Very spicy chilies, late-night fried meals, carbonated drinks, and excess caffeine")
    if not cond_limits:
        cond_limits = [
            "Sugary drinks, refined sweets, and deep-fried snacks",
            "Excessive sodium / packaged ultra-processed foods",
        ]

    foods_to_limit = list(
        dict.fromkeys(
            [f"Allergen: {a}" for a in allergies]
            + [f"Avoided: {f}" for f in avoided_foods]
            + rx_restrictions
            + cond_limits
        )
    )
    if "kidney" in cond_text or "renal" in cond_text:
        water_guidance = "Follow your nephrologist's individualized daily fluid limit rather than a general water target."
    else:
        water_guidance = "Aim for 2.0–2.5 liters (8–10 glasses) of plain water spread evenly through the day, unless your doctor advises otherwise."

    risk_flags = evaluate_medical_risks(conditions, allergies, rx_meds, rx_diagnosis)

    return {
        "duration_days": duration_days,
        "dietary_preference": dietary_preference,
        "health_conditions": conditions,
        "allergies": allergies,
        "avoided_foods": avoided_foods,
        "confirmed_prescription_diagnosis": rx_diagnosis,
        "recommended_foods": recommended_foods,
        "foods_to_limit": foods_to_limit,
        "water_intake_guidance": water_guidance,
        "medical_risk_flags": risk_flags,
        "requires_professional_review": bool(risk_flags or conditions or rx_diagnosis),
        "safety_disclaimer": MEDICAL_DISCLAIMER,
        "schedule": schedule,
    }


def generate_diet_plan_pdf(plan: Dict[str, Any], user_name: str) -> bytes:
    """Render a diet plan document into a downloadable PDF byte stream."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NutriTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#0f766e"),
    )
    elements: List[Any] = [
        Paragraph("NutriWise Personalized Diet Plan", title_style),
        Paragraph(
            f"<b>Prepared for:</b> {user_name} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Duration:</b> {plan.get('duration_days')} Days &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Preference:</b> {plan.get('dietary_preference')}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>AI Agent Duration Rationale:</b> {plan.get('duration_reason', 'Tailored to user profile.')}",
            styles["Normal"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Medical Safety Notice:</b> {plan.get('safety_disclaimer', MEDICAL_DISCLAIMER)}",
            styles["Normal"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Water Intake Guidance:</b> {plan.get('water_intake_guidance', '')}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    if plan.get("medical_risk_flags"):
        elements.append(Paragraph("<b>Medical Review Flags:</b>", styles["Heading3"]))
        for flag in plan["medical_risk_flags"]:
            elements.append(Paragraph(f"- {flag}", styles["Normal"]))
        elements.append(Spacer(1, 10))

    table_data = [["Day", "Breakfast (Morning)", "Lunch (Afternoon)", "Dinner (Night)", "Healthy Snack"]]
    for item in plan.get("schedule", []):
        table_data.append(
            [
                f"Day {item['day']}",
                Paragraph(
                    f"<b>{item['breakfast']['food_name']}</b><br/>{item['breakfast']['quantity']}<br/><i>{item['breakfast']['nutrition']}</i>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{item['lunch']['food_name']}</b><br/>{item['lunch']['quantity']}<br/><i>{item['lunch']['nutrition']}</i>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{item['dinner']['food_name']}</b><br/>{item['dinner']['quantity']}<br/><i>{item['dinner']['nutrition']}</i>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{item['snack']['food_name']}</b><br/>{item['snack']['quantity']}",
                    styles["Normal"],
                ),
            ]
        )

    table = Table(table_data, colWidths=[42, 130, 130, 130, 108], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdfa")]),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buffer.getvalue()
