.PHONY: install lock serve serve-lan makemigrations migrate bootstrap-groups seed-survey superuser setup clean-pycache test test-fast test-accounts test-core test-surveys test-responses \
        lint fmt

lint:
	poetry run ruff check --fix .

fmt:
	poetry run ruff format .

install:
	poetry install

lock:
	poetry lock

serve:
	poetry run python manage.py runserver

serve-lan:
	poetry run python manage.py runserver 0.0.0.0:8000

makemigrations:
	poetry run python manage.py makemigrations

migrate:
	poetry run python manage.py migrate

bootstrap-groups:
	poetry run python manage.py bootstrap_groups

seed-survey:
	poetry run python manage.py seed_nom035_survey

superuser:
	poetry run python manage.py createsuperuser

# Prepare an empty database. Each step needs the previous one, so they run as
# one recipe rather than as prerequisites, which `make -j` would run in parallel.
setup:
	$(MAKE) migrate
	$(MAKE) bootstrap-groups
	$(MAKE) seed-survey

clean-pycache:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -name "*.pyc" -delete

test:
	poetry run pytest

test-fast:
	poetry run pytest --reuse-db

test-accounts:
	poetry run pytest apps/accounts/tests/

test-core:
	poetry run pytest apps/core/tests/

test-surveys:
	poetry run pytest apps/surveys/tests/

test-responses:
	poetry run pytest apps/responses/tests/
