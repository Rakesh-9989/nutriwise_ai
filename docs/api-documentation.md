# NutriWise API Documentation

Base URL: `http://localhost:8000/api/v1`

## Implemented Foundation Endpoints
- `GET /` — Service welcome banner
- `GET /health` — Health check
- `GET /api/v1/foods/?search=` — Search active food records (returns up to 20 records)
- `POST /api/v1/recommendations/generate` — Run the LangGraph recommendation pipeline for a `user_id`

## Planned Module Endpoints
- Auth: `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me`
- Profile: `/profiles/me` (`GET`, `PUT`)
- Foods: `/foods`, `/foods/{id}`, `/foods/search`
- Nutrition: `/nutrition/{food_id}`
- Recommendations: `/recommendations/generate`, `/recommendations`
- Organ Health: `/organ-health`
- Meal Plans: `/meal-plans` (`GET`, `POST`, `DELETE /meal-plans/{id}`)
- Food Intake: `/food-intake` (`GET`, `POST`)
- Dashboard: `/dashboard`
- Admin: `/admin/foods`, `/admin/foods/{id}`, `/admin/users`, `/admin/audit-logs`
