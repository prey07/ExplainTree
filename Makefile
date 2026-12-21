.PHONY: test lint run experiments

lint:
	ruff check src api tests
	mypy src api tests

test: lint
	pytest --cov=src/explaintree --cov-branch --cov-report=term-missing

run:
	docker compose up --build

experiments:
	python experiments/run_all.py
