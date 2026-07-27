# Refactor to FastAPI + Selected Frontend Architecture - Plan

## Context

Current architecture: Gradio-based web UI built on top of Kotaemon with Python-based page components (`learning_ext/pages/*.py`), SQLite database, and all UI generated dynamically via Gradio Blocks.

Goal: Refactor backend to FastAPI with clean REST/GraphQL APIs, and migrate to selected frontend framework (React/Vue/etc.) with proper separation of concerns.

## Phase 1: Clarify Frontend Choice & Current State Assessment ⚠️

**ACTION REQUIRED**: Which frontend framework/architecture was previously selected? Options:
- Next.js (React) - full-stack React with API routes/pages
- Vite + Vue 3 + Pinia - modern Vue stack
- SvelteKit - lightweight reactive framework
- Other: please specify

Confirm this before proceeding with frontend implementation details.

### Current Scope Analysis
| Component | Current Implementation | Notes |
|-----------|----------------------|-------|
| Authentication | Kotaemon built-in, `public_events` for session management | Need JWT/auth for FastAPI |
| Database | SQLite (KH_DATABASE), SQLAlchemy Core + sqlmodel | Keep or migrate? |
| LLM Integration | Kotaemon LLM managers, direct OpenAI/DeepSeek calls | Extract into service layer |
| Pages | 8+ Gradio Page classes in `learning_ext/pages/` | Convert to API endpoints + React components |
| Assets | Embedded CSS/JS in Gradio, `word_lookup.js` | Move to static/vite asset pipeline |

## Phase 2: Backend Refactoring to FastAPI

### 2.1 Project Structure Restructuring
```
learning_ext/
├── api/                  # FastAPI main application
│   ├── __init__.py
│   ├── app.py            # FastAPI app setup
│   ├── auth.py           # JWT auth middleware
│   ├── deps.py           # Dependencies (db, llm services)
│   └── routers/          # API endpoints
│       ├── __init__.py
│       ├── auth.py
│       ├── projects.py
│       ├── nodes.py      # Knowledge nodes
│       ├── study.py      # Study/workbench logic
│       ├── quiz.py       # Quiz/exam logic
│       ├── dashboard.py  # Analytics
│       └── memories.py   # FSRS memory management
├── models/               # SQLAlchemy models (replace sqlmodel in pages)
│   ├── __init__.py
│   ├── base.py
│   ├── learning_project.py
│   ├── knowledge_node.py
│   ├── knowledge_edge.py
│   ├── quiz_question.py
│   ├── quiz_attempt.py
│   └── task.py
├ schemas/                # Pydantic request/response schemas
├ services/               # Business logic extraction
│   ├── __init__.py
│   ├── llm_service.py    # LLM abstraction layer
│   ├── study_service.py  # Study/workbench business logic
│   ├── quiz_service.py   # Quiz generation/grading
│   ├── dashboard_service.py
│   ├── memory_service.py # FSRS, memory extraction
│   └── node_service.py   # Node CRUD + content generation
├ utils/                  # Helpers, async workers, etc.
└ config.py               # Environment config (.env)
```

### 2.2 Database Layer Migration
- Replace sqlmodel inline queries with SQLAlchemy ORM models
- Create Pydantic schemas for API serialization
- Maintain backward compatibility with existing SQLite database during migration

### 2.3 Service Layer Extraction
Move all business logic from `pages/*.py` into pure Python services:
- `StudyWorkbenchPage._on_node_select()` → `study_service.get_node_content()`
- `StudyWorkbenchPage._chat_send()` → `llm_service.chat_with_context()`
- `QuickSetupPage._apply_to_runtime()` → `llm_config.update_llm_settings()`
- `DashboardPage._build_gantt_cached()` → `dashboard_service.generate_gantt_data()`

### 2.4 API Endpoint Design

#### Auth API
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | JWT token generation |
| GET | `/auth/me` | Get current user info |
| DELETE | `/auth/logout` | Logout |

#### Projects API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/projects` | List all projects |
| POST | `/projects` | Create project |
| GET | `/projects/{id}` | Get project detail |
| PUT | `/projects/{id}` | Update project |
| DELETE | `/projects/{id}` | Delete project |

#### Nodes (Knowledge Points) API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/projects/{pid}/nodes` | List nodes in project |
| GET | `/projects/{pid}/nodes/{nid}` | Get node content |
| POST | `/projects/{pid}/nodes/generate` | Generate content for node |
| PATCH | `/projects/{pid}/nodes/{nid}` | Update node status |

#### Study Workbench API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/workbench/project/{pid}` | Load workbench state (progress, courses) |
| POST | `/workbench/chat/send` | Chat with teaching context |
| POST | `/workbench/nodes/{nid}/note` | Save note |
| POST | `/workbench/nodes/{nid}/resources` | Fetch reference resources |

#### Quiz API
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/quiz/generate` | Generate quiz based on weak points |
| POST | `/quiz/{qid}/submit` | Submit answer |
| GET | `/quiz/{qid}/result` | Get quiz results |

### 2.5 Async Task Queue Integration
Use Celery/RQ for:
- Background content generation (`generate_node_summary_to_db`)
- Memory extraction after chat sessions
- Resource fetching (web scraping for references)
- Large report generation (daily reports, exports)

### 2.6 LLM Configuration Migration
Convert `.env` file configuration to use Pydantic SettingsV2:
```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    openai_api_key: str
    openai_base_url: str = "https://api.openai.com/v1"
    openai_chat_model: str = "gpt-4o-mini"
    embed_model: str | None = None
    database_url: str = "sqlite:///kh_database.sqlite"
    
    class Config:
        env_file = ".env"
```

## Phase 3: Frontend Migration

**Depends on chosen frontend framework.** General approach:

1. Build SPA with selected framework
2. Consume FastAPI REST endpoints via axios/fetch
3. Implement local storage persistence (localStorage/sessionStorage)
4. Migrate Gradio JS event handlers to framework-native event handling
5. Reimplement UI components (CSS reuse from current BEAUTIFY_CSS/WORKBENCH_CSS)

## Phase 4: Data Migration & Compatibility

### Database Migration Script
- Run existing schema migrations from Kotaemon/ktem
- Add learning_ext tables if not present (Review already covers this)

### Dual-Mode Support Phase
- Run both old Gradio app and new FastAPI concurrently
- Feature toggle to switch between old/new UI gradually

## Phase 5: Testing & Deployment

- Unit tests for service layers (pytest)
- API endpoint tests (TestClient)
- E2E test with Playwright/Cypress
- Dockerize with multi-stage build
- Production deployment (Gunicorn + Nginx)

## Key Migration Challenges

1. **Gradio-specific state management**: Gradio uses internal State objects; need to convert to frontend state management (Redux/Pinia/Zustand)
2. **Event flow conversion**: Gradio click events → component event listeners
3. **Component reactivity**: Gradio auto-updates → manual state updates or React Query
4. **Large JSON payload issue**: The current gradio_config > 500KB issue doesn't exist in separate frontend
5. **WebSocket streaming**: Need to implement server-sent events or WebSockets for LLM streaming responses

## Timeline Estimate

| Phase | Duration | Effort |
|-------|----------|--------|
| Phase 1: Clarification & Planning | 1 day | Low |
| Phase 2: Backend API Layer | 5-7 days | Medium-High |
| Phase 3: Frontend SPA Build | 3-5 days | Medium |
| Phase 4: Data Migration & Testing | 2 days | Medium |
| Phase 5: Rollout & Deprecation | 1-2 days | Low |

Total: ~10-16 development days (depends on team size and complexity)