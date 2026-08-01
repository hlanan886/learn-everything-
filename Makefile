.PHONY: all up db-init down status test test-backend help

all: up

## up          — Initialize DB and start both services
up: db-init
	@echo "🚀 Starting backend (FastAPI)..."
	@cd backend && python -m uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000 &
	@sleep 3
	@echo "🚀 Starting frontend (Next.js)..."
	@cd frontend && npm run dev

## db-init     — Initialize database tables
db-init:
	@echo "🗄️ Initializing database..."
	@cd backend && python init_db.py

## down        — Stop services
down:
	@echo "⛔ Stopping services..."
	@-pkill -f "uvicorn backend.app" 2>/dev/null || true
	@-pkill -f "next dev" 2>/dev/null || true

## status      — Check running services
status:
	@echo "Checking service status..."
	@echo "Backend:  $$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/ 2>/dev/null || echo 'stopped')"
	@echo "Frontend: $$(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/ 2>/dev/null || echo 'stopped')"

## test        — Run backend unit tests
test: test-backend

## test-backend — Run pytest backend/tests
test-backend:
	@echo "🧪 Running backend tests..."
	@cd backend && python -m pytest tests/ -v

## help        — Show available targets
help:
	@echo "LearnEverything Makefile"
	@echo ""
	@echo "Available targets:"
	@echo "  make up        - Initialize DB + start backend + frontend"
	@echo "  make db-init   - Initialize database tables only"
	@echo "  make down      - Stop all services"
	@echo "  make status    - Check running services"
	@echo "  make test      - Run backend unit tests"
	@echo "  make help      - Show this help"