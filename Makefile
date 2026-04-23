.PHONY: install dev backend frontend test lint clean

install:
	pip install -r requirements.txt
	cd frontend && npm install

dev:
	@echo "Starting AlphaMind v2..."
	@make -j2 backend frontend

backend:
	uvicorn api.server:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	python -m pytest tests/ -v

lint:
	ruff check .
	cd frontend && npm run lint

build:
	cd frontend && npm run build

docker-up:
	docker-compose up --build

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf frontend/dist frontend/node_modules
