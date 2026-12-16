# NutriWise Architecture

## Architectural Style
NutriWise follows a **modular monolith** architecture for v1:
- **Frontend**: Single React.js + Vite SPA (`frontend/`)
- **Backend**: Single FastAPI service (`backend/`) organized by endpoints, services, repositories, schemas, and agents
- **Database**: Single MongoDB database (`nutriwise`) accessed via PyMongo's `AsyncMongoClient`
- **AI Workflow**: LangGraph state machine (`backend/app/agents/`) where deterministic rules handle allergy and suitability checks and LLMs explain/organize verified results.
