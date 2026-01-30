.PHONY: install-backend install-frontend dev-backend dev-frontend test-backend test-frontend test lint-backend lint-frontend clean-storage

install-backend:
	cd backend && poetry install

install-frontend:
	cd frontend && npm install

dev-backend:
	cd backend && poetry run uvicorn app.main:app --port 8100 --reload

dev-frontend:
	cd frontend && npm run dev

lint-backend:
	cd backend && poetry run ruff check .

lint-frontend:
	cd frontend && npm run lint

test-backend:
	cd backend && poetry run pytest

test-frontend:
	cd frontend && npm run test

test: test-backend test-frontend

clean-storage:
	rm -rf backend/app/storage/*
