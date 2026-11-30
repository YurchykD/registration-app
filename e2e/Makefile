# Короткі команди. Windows: запускайте команди з README напряму.
.PHONY: install lint test smoke regression parallel report clean

install:
	pip install -r requirements-dev.txt
	playwright install --with-deps chromium

lint:
	ruff check .
	ruff format --check .
	mypy framework tests

test:
	pytest

smoke:
	pytest -m smoke

regression:
	pytest -m "regression"

parallel:
	pytest -n auto --dist loadfile

headed:
	pytest -m smoke --headed --slowmo 300

report:
	allure serve allure-results

clean:
	rm -rf allure-results allure-report test-results .pytest_cache
