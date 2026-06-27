.PHONY: up down test demo logs

up:
	docker compose up --build -d

down:
	docker compose down -v

test:
	pytest

demo:
	docker compose run --rm generator --events 369 --rate 50

logs:
	docker compose logs -f api processor
