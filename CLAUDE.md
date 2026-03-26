# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Factory Inventory Management System Demo - Full-stack application with Vue 3 frontend, Python FastAPI backend, and in-memory mock data (no database).

## Critical Tool Usage Rules

### Subagents
- **vue-expert**: Use for Vue 3 frontend features, UI components, styling, and client-side functionality
  - **MANDATORY RULE: ANY time you need to create or significantly modify a .vue file, you MUST delegate to vue-expert**
- **code-reviewer**: Use after writing significant code to review quality and best practices
- **Explore**: Use for understanding codebase structure or searching for patterns
- **general-purpose**: Use for complex multi-step tasks or when other agents don't fit

### Skills
- **backend-api-test** skill: Use when writing or modifying tests in `tests/backend/` with pytest and FastAPI TestClient

### MCP Tools
- **ALWAYS use GitHub MCP tools** (`mcp__github__*`) for ALL GitHub operations
  - Exception: Local branches only - use `git checkout -b` instead of `mcp__github__create_branch`
- **ALWAYS use Playwright MCP tools** (`mcp__playwright__*`) for browser testing
  - Test against: `http://localhost:3000` (frontend), `http://localhost:8001` (API)

## Commands

```bash
# Start both servers (installs deps, runs in background)
./scripts/start.sh

# Stop both servers
./scripts/stop.sh

# Start individually
cd server && uv run python main.py          # Backend on :8001
cd client && npm install && npm run dev      # Frontend on :3000

# Tests (run from tests/ directory)
cd tests && uv run pytest -v                              # All 51 tests
cd tests && uv run pytest backend/test_inventory.py -v    # Single file
cd tests && uv run pytest backend/test_orders.py::test_get_orders -v  # Single test
cd tests && uv run pytest --cov=../server                 # With coverage

# Build
cd client && npm run build       # Production build → client/dist/
```

## Stack
- **Frontend**: Vue 3 (Composition API) + Vue Router + Axios + Vite (port 3000)
- **Backend**: Python FastAPI + Pydantic (port 8001), API docs at http://localhost:8001/docs
- **Data**: JSON files in `server/data/` loaded into memory via `server/mock_data.py`
- **Dependencies**: `uv` for Python, `npm` for frontend
- **Tests**: pytest + FastAPI TestClient (51 tests across 4 files)

## Architecture

### Data Flow
```
Vue filters (useFilters composable) → api.js (Axios) → FastAPI endpoints → In-memory filtering → Pydantic validation → JSON response
```

### Frontend State Management
No Vuex/Pinia — uses Vue 3 composables as singleton shared state:
- **`useFilters.js`**: 4 global filters (period, warehouse, category, status) shared across all views. Views call `getCurrentFilters()` and pass to API, watch filters to trigger reloads.
- **`useAuth.js`**: Mock user data with language-aware fields (EN/JA)
- **`useI18n.js`**: Full EN/JA internationalization (200+ keys in `locales/en.js`, `locales/ja.js`)

### Filter System
4 filters apply to data via query params: Time Period, Warehouse, Category, Order Status. Not all endpoints support all filters:
- `GET /api/inventory` — warehouse, category only (no time dimension)
- `GET /api/orders` — warehouse, category, status, month/quarter
- `GET /api/dashboard/summary` — all 4 filters
- `GET /api/demand`, `/api/backlog` — no filters
- `GET /api/spending/*` — summary, monthly, categories, transactions (no filters)
- `GET /api/reports/quarterly`, `/api/reports/monthly-trends` — auto-calculated

### Backend
All routes and Pydantic models live in `server/main.py` (single file, 309 LOC). Filtering uses `apply_filters()` helper and `QUARTER_MAP` for quarter-to-month mapping. Data loaded at startup from 7 JSON files — no persistence (restart reloads from disk).

### Frontend Structure
- **Views** (`client/src/views/`): 7 page-level components, Dashboard.vue is largest (1,271 LOC)
- **Components** (`client/src/components/`): 9 reusable components (FilterBar, modals, ProfileMenu)
- **Composables** (`client/src/composables/`): Shared state (filters, auth, i18n)
- **API** (`client/src/api.js`): 19 Axios methods wrapping all backend endpoints
- **Charts**: Custom SVG — no chart library dependencies

## Common Issues
1. Use unique keys in v-for (not `index`) — use `sku`, `id`, `month`, etc.
2. Validate dates before `.getMonth()` calls
3. Update Pydantic models in `server/main.py` when changing JSON data structure
4. Inventory filters don't support month/period (inventory has no time dimension)
5. Revenue goals: $800K/month single, $9.6M YTD all months

## Design System
- Colors: Slate/gray (#0f172a, #64748b, #e2e8f0), accent blue (#2563eb)
- Status: green (success), blue (info), yellow (warning), red (danger)
- Charts: Custom SVG, CSS Grid for layouts
- Global styles defined in `client/src/App.vue` (.card, .stat-card, .badge classes)
- No emojis in UI
