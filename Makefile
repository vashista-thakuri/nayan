.PHONY: help install dev api build start clean test

# Default target
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Install all dependencies (Python + Frontend)
	@echo "📦 Installing Python dependencies..."
	pip install -r requirements.txt
	@echo "📦 Installing frontend dependencies..."
	cd frontend && npm install
	@echo "✅ All dependencies installed"

dev: ## Start both backend and frontend in dev mode
	@echo "🚀 Starting Nayan in development mode..."
	@echo "   Backend: http://localhost:8000"
	@echo "   Frontend: http://localhost:5173"
	@trap 'kill %1 %2 2>/dev/null' EXIT; \
	python -m nayan --api & \
	cd frontend && npm run dev & \
	wait

api: ## Start only the API server
	python -m nayan --api

cli: ## Start CLI mode
	python -m nayan

build: ## Build frontend for production
	@echo "🔨 Building frontend..."
	cd frontend && npm run build
	@echo "✅ Frontend built to nayan/static/"

start: build ## Build frontend and start production server
	@echo "🚀 Starting Nayan (production)..."
	python -m nayan --api

test: ## Run tests
	pytest nayan/tests/ -v

clean: ## Remove build artifacts and caches
	rm -rf nayan/static/assets nayan/static/index.html
	rm -rf frontend/node_modules/.vite
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@echo "✅ Cleaned"

check-ollama: ## Verify Ollama is running
	@curl -sf http://localhost:11434/api/tags > /dev/null && echo "✅ Ollama is running" || echo "❌ Ollama is not running. Start with: ollama serve"
