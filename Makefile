.DEFAULT_GOAL := help

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?##' Makefile | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

up: ## Start the full stack
	docker-compose up -d

down: ## Stop and remove the stack
	docker-compose down

build: ## Build all containers
	docker-compose build

seed: ## Generate synthetic customer profiles inside the API service
	docker-compose up -d spark-master spark-worker
	docker-compose run --rm -e APP_SPARK_MASTER=local[*] api python -m app.seed

test: ## Run API and frontend unit tests with coverage and linting
	docker-compose run --rm api bash -c "pytest --cov=app && black --check app && flake8 app && mypy app"
	docker-compose run --rm frontend npm run test:ci

logs: ## Tail compose logs
	docker-compose logs -f

lint: ## Run formatting and linting locally without docker
	python -m black api/app
	python -m flake8 api/app
	python -m mypy api/app
	npm --prefix frontend run lint

format: ## Format source code
	python -m black api/app
	npm --prefix frontend run format

clean-data: ## Remove persisted lakehouse data (todos and customers)
	docker-compose down
	rm -rf ~/.img-data/lakehouse/todos ~/.img-data/lakehouse/customers
