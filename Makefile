.PHONY: up down build rebuild clean test shell logs

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

rebuild: down build up

clean:
	docker compose down -v
	rm -rf backend/data/processed/*

test:
	docker compose run --rm backend pytest -v

shell:
	docker compose run --rm backend bash

logs:
	docker compose logs -f
