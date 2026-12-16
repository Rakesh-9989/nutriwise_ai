# NutriWise Database Design (MongoDB)

Database name: `nutriwise`

## Core Collections
1. `users` — `full_name`, `email` (unique), `password_hash`, `role`, `created_at`
2. `health_profiles` — `user_id` (unique), `age`, `gender`, `health_conditions`, `allergies`, `dietary_preference`, `calorie_goal`, `profile_version`
3. `organ_health` — `organ_name`, `description`, `reference_foods`
4. `foods` — `food_name` (text index), `food_category`, `nutrition_per_100g`, `allergens`, `is_active`, `data_source`
5. `recommendations` — `user_id`, `food_id`, `reason`, `suitability_score`, `rule_version`, `review_status`, `created_at`
6. `meal_plans` — `user_id`, `plan_date`, `meal_type`, `food_items`
7. `food_intake` — `user_id`, `food_id`, `intake_date`, `quantity`, `calories`
8. `admins` — `admin_name`, `email`, `password_hash`

## Extended Operational Collections
- `audit_logs`
- `agent_runs`
- `nutrition_rules`
- `food_sources`
