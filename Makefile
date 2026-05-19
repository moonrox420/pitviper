#!/usr/bin/env make
# PitViper development makefile

.PHONY: help install install-dev test lint type-check security-check format run clean coverage

help:
	@echo "PitViper IDE - Development Makefile"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  install          Install PitViper"
	@echo "  install-dev      Install with dev dependencies"
	@echo "  test             Run all tests"
	@echo "  test-fast        Run tests (skip slow tests)"
	@echo "  test-offline     Run offline/air-gap tests only"
	@echo "  test-large       Run large-file tests"
	@echo "  coverage         Run tests with coverage report"
	@echo "  lint             Lint code with ruff"
	@echo "  type-check       Type check with mypy (strict)"
	@echo "  security-check   Security audit with bandit"
	@echo "  check            Run all checks (lint, type, security)"
	@echo "  format           Format code with ruff"
	@echo "  run              Run the IDE"
	@echo "  clean            Clean build artifacts"
	@echo "  docs             Build documentation"
	@echo ""

install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

test:
	pytest tests/ -v --tb=short

test-fast:
	pytest tests/ -v -m "not slow" --tb=short

test-offline:
	pytest tests/ -v -m "offline" --tb=short

test-large:
	pytest tests/ -v -m "slow" --tb=short

coverage:
	pytest tests/ --cov=src/pitviper --cov-report=html --cov-report=term --cov-report=xml
	@echo "Coverage report generated in htmlcov/index.html"

lint:
	ruff check src tests
	@echo "✅ Linting passed"

type-check:
	mypy src/pitviper --strict
	@echo "✅ Type checking passed"

security-check:
	@echo "Running bandit security scan..."
	bandit -r src/pitviper -ll
	@echo "✅ Security check passed"
	@echo ""
	@echo "Checking for telemetry code..."
	@! grep -r "analytics\|telemetry\|sentry\|datadog\|segment" src/pitviper --include="*.py" | grep -v "ZERO TELEMETRY\|telemetry_enabled"
	@echo "✅ No telemetry code found"

check: lint type-check security-check
	@echo ""
	@echo "✅ All checks passed!"

format:
	ruff check --fix src tests
	ruff format src tests
	@echo "✅ Code formatted"

run:
	python -m pitviper.app.main

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf build/ dist/ *.egg-info htmlcov/ .coverage .pytest_cache/ .mypy_cache/
	@echo "✅ Cleaned"

docs:
	@echo "Documentation build coming in M2"

# Dev convenience
dev: install-dev clean
	@echo "✅ Dev environment ready"
	@echo "Run: make check"

# CI simulation
ci: install-dev lint type-check security-check test coverage
	@echo "✅ CI pipeline passed locally"
