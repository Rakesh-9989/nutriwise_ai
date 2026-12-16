# NutriWise Testing Plan

## Test Layers
1. **Unit tests (`pytest`)**: Individual services, deterministic safety/allergy filters, and nutrition calculations.
2. **API tests (`pytest` + `httpx`)**: Endpoint contracts, validation, and status codes.
3. **Frontend tests (`vitest`)**: Components, pages, and API integration mocks.
4. **Integration & AI evaluation tests**: End-to-end flows and allergy-conflict safety verification.
