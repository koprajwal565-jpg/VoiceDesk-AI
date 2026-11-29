# VoiceDesk AI diagrams

These diagrams reflect the checked-in application and SQLAlchemy models. Dotted nodes and edges are optional or planned integrations, not active product functionality. The database ER is split into two diagrams to keep every entity and column readable at normal browser widths; Business and Customer are repeated for context.

## System architecture

```mermaid
flowchart LR
  Owner[Business owner] --> Browser[Browser]
  Browser --> Web[React 19 and TypeScript]
  Web -->|REST; HTTPS in production| API[FastAPI]
  API --> Auth[JWT access and refresh-session authentication]
  Auth --> Tenant[Business derived from authenticated user]
  Tenant --> Modules[Business, customer, appointment, and FAQ APIs]
  Tenant --> Mock[Persisted text mock-session service]
  Modules --> DB[(PostgreSQL)]
  Mock --> DB
  API -->|Atomic auth rate limits| Redis[(Redis)]
  API -->|Local password-reset capture| Mail[Mailpit]
  Mock --> FAQ[Current business FAQs]
  Mock --> Booking[Appointment availability and booking services]
  API -. optional; disabled by default .-> LocalAI[LocalAI-compatible adapters]
  LocalAI -. requires selected models .-> Providers[STT / LLM / TTS interfaces]
  Phone[Telephony; planned] -. not connected .-> API
  Staff[Staff transfer; planned] -. not connected .-> API
```

## Application workflow

```mermaid
flowchart TD
  Visit[Visit public site] --> HasAccount{Existing account?}
  HasAccount -->|No| Register[Register account and business workspace]
  HasAccount -->|Yes| Login[Sign in]
  Register --> Workspace[Authenticated workspace]
  Login --> Workspace
  Workspace --> Profile[Manage business profile and operating hours]
  Workspace --> Receptionist[Configure receptionist preferences]
  Workspace --> Records[Manage customers, appointments, and FAQs]
  Workspace --> TextMock[Open text-only mock receptionist]
  TextMock --> History[Review persisted session and follow-up flag]
```

## Text mock receptionist workflow

```mermaid
flowchart TD
  Start[Start authenticated session] --> Type[Type a message]
  Type --> Validate[Validate user, tenant, and session]
  Validate --> Decide[Deterministic mock workflow]
  Decide --> FAQ[Match this business's saved FAQ]
  FAQ --> SafeReply[Return saved answer or request clarification]
  Decide --> Booking[Check booking request and availability]
  Booking --> Confirm{Explicit confirmation?}
  Confirm -->|No| Clarify[Ask for details; do not claim a booking]
  Confirm -->|Yes| Recheck[Recheck business hours and availability]
  Recheck -->|Available| Save[Save customer and appointment]
  Recheck -->|Unavailable| Clarify
  Decide --> FollowUp[Set persisted follow-up flag when appropriate]
  SafeReply --> Persist[Persist messages and session state]
  Save --> Persist
  Clarify --> Persist
  FollowUp --> Persist
  Persist --> History[Tenant-scoped session history]
  Mic[Microphone permission UI] -. no recording or upload .-> Type
  Audio[STT / TTS interfaces] -. no browser audio pipeline .-> Decide
  LLM[Optional LocalAI adapter] -. opt-in; no model connected by default .-> Decide
  Call[Telephony and live staff transfer] -. planned; not connected .-> Decide
```

## Database ER: identity and business data

```mermaid
erDiagram
  USERS ||--o| BUSINESSES : owns
  USERS ||--o{ REFRESH_SESSIONS : has
  USERS ||--o{ PASSWORD_RESET_TOKENS : has
  BUSINESSES ||--o| RECEPTIONIST_SETTINGS : configures
  BUSINESSES ||--o{ CUSTOMERS : contains
  BUSINESSES ||--o{ FAQS : contains

  USERS {
    uuid id PK
    string email UK
    string full_name
    string password_hash
    boolean is_active
    datetime created_at
  }
  BUSINESSES {
    uuid id PK
    uuid owner_user_id FK,UK
    string name
    string slug UK
    string industry
    text description
    string contact_phone
    string contact_email
    text address
    string timezone
    json working_hours
    datetime created_at
  }
  REFRESH_SESSIONS {
    string id PK
    uuid user_id FK
    datetime expires_at
    datetime revoked_at
    datetime created_at
  }
  PASSWORD_RESET_TOKENS {
    string id PK
    uuid user_id FK
    string token_hash UK
    datetime expires_at
    datetime used_at
    datetime created_at
  }
  RECEPTIONIST_SETTINGS {
    uuid id PK
    uuid business_id FK,UK
    string name
    string greeting_message
    string language
    string tone
    text instructions
    boolean is_available
    datetime updated_at
  }
  CUSTOMERS {
    uuid id PK
    uuid business_id FK
    string name
    string phone
    string email
    text notes
    datetime created_at
    datetime updated_at
  }
  FAQS {
    uuid id PK
    uuid business_id FK
    string question
    text answer
    datetime created_at
    datetime updated_at
  }
```

## Database ER: appointments and mock sessions

Business and Customer repeat the first ER diagram for context. `APPOINTMENTS(customer_id, business_id)` references `CUSTOMERS(id, business_id)`. `VOICE_MESSAGES(session_id, business_id)` references `VOICE_SESSIONS(id, business_id)`. The optional `VOICE_SESSIONS.customer_id` is a foreign key to customers; its tenant ownership is validated by application logic rather than a composite database constraint.

```mermaid
erDiagram
  BUSINESSES ||--o{ APPOINTMENTS : contains
  CUSTOMERS ||--o{ APPOINTMENTS : books
  BUSINESSES ||--o{ VOICE_SESSIONS : contains
  CUSTOMERS o|--o{ VOICE_SESSIONS : may_associate
  VOICE_SESSIONS ||--o{ VOICE_MESSAGES : stores

  BUSINESSES {
    uuid id PK
    uuid owner_user_id FK,UK
    string name
    string slug UK
    string industry
    text description
    string contact_phone
    string contact_email
    text address
    string timezone
    json working_hours
    datetime created_at
  }
  CUSTOMERS {
    uuid id PK
    uuid business_id FK
    string name
    string phone
    string email
    text notes
    datetime created_at
    datetime updated_at
  }
  APPOINTMENTS {
    uuid id PK
    uuid business_id FK
    uuid customer_id FK
    string service
    datetime starts_at
    datetime ends_at
    string status
    text notes
    datetime created_at
    datetime updated_at
  }
  VOICE_SESSIONS {
    uuid id PK
    uuid business_id FK
    uuid customer_id FK
    string status
    text summary
    json workflow_state
    datetime started_at
    datetime ended_at
    datetime created_at
    datetime updated_at
  }
  VOICE_MESSAGES {
    uuid id PK
    uuid session_id FK
    uuid business_id FK
    string role
    text content
    datetime created_at
  }
```

## Local deployment architecture

```mermaid
flowchart LR
  Browser[Browser] --> Vite[React/Vite development server]
  Vite -->|HTTP in local development| API[Separately run FastAPI process]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> Mailpit[Mailpit local SMTP capture]
  subgraph Compose[Docker Compose supporting services]
    PG
    Redis
    Mailpit
  end
  API -. optional endpoint; disabled by default .-> LocalAI[Self-hosted LocalAI-compatible service]
  LocalAI -. model-specific .-> Models[STT / LLM / TTS models]
  Prod[Production host and TLS edge; not configured] -. planned .-> API
  Phone[Telephony provider; not configured] -. planned .-> API
  SMTP[Production SMTP; not configured] -. planned .-> API
```

The Compose file does not run the frontend or API. TLS termination, production hosting, secret management, observability, off-host backups, and telephony are operational or future work.
