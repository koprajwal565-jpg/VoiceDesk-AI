# VoiceDesk AI Architecture Overview

## 1. Architecture overview
VoiceDesk AI follows a modular, multi-tenant SaaS architecture with a React frontend and a FastAPI backend. Each business is treated as a tenant with isolated business records, agent configuration, appointments, customers, and call artifacts.

### Frontend layer
- React + TypeScript + Vite powers the customer-facing website and authenticated business dashboard.
- The UI is organized into reusable components, pages, layouts, hooks, and services.
- State is managed with React Query and route-level guards for authenticated access.

### Backend layer
- FastAPI exposes REST APIs and WebSocket endpoints for agent sessions and real-time actions.
- SQLAlchemy models provide normalized database access with tenant-aware filters.
- Services handle authentication, appointment logic, AI orchestration, knowledge retrieval, and audit logging.

### Data layer
- PostgreSQL stores business state, customer records, appointments, calls, and knowledge documents.
- Redis is used for temporary session state, rate limiting, and optional caching.
- Row-level authorization ensures every business-owned record is access-controlled.

### AI / voice layer
- Speech-to-text converts audio to text.
- Gemini handles conversation logic and instructions.
- TTS turns LLM responses into natural speech.
- LiveKit manages real-time room connections and browser audio sessions.

## 2. Technology choices and reasons
- React + TypeScript: strong ecosystem, predictable frontend development, clear component architecture.
- Vite: fast local development and minimal configuration.
- FastAPI: clear API contracts, built-in OpenAPI documentation, high performance for async application workflows.
- PostgreSQL: robust relational integrity for multi-tenant business models and appointment constraints.
- Redis: fast cache layer and ephemeral session management.
- SQLAlchemy: flexible ORM for normalized data and migration-ready schema work.
- Gemini + LiveKit: modern AI and real-time voice infrastructure aligned with the product goal.

## 3. High-level system diagram
```mermaid
flowchart LR
  User[Customer or Business Owner] --> Web[React Frontend]
  Web --> API[FastAPI API]
  API --> DB[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> AI[Gemini / AI Services]
  Web --> Voice[Browser Mic + LiveKit]
  Voice --> STT[Speech-to-Text]
  STT --> AI
  AI --> TTS[Text-to-Speech]
  TTS --> Voice
```

## 4. Security model
- Password hashing with Argon2 or bcrypt.
- JWT-based authentication with refresh token rotation.
- Role checks and tenant isolation on every route.
- Strict validation of request payloads and file uploads.
- Audit logs for administrative and operational changes.

## 5. Implementation plan
Phase 1 covers the foundation only. Later phases will add landing pages, dashboards, customers, appointments, AI orchestration, voice interactions, analytics, and deployment tooling.

## 6. Phase discipline
The repository is intentionally kept modular to allow each phase to be implemented, tested, and documented before moving on to the next milestone.
