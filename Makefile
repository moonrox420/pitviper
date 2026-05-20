.PHONY: help install dev test lint format run clean docs

help:
	@echo "PitViper IDE — Makefile Commands"
	@echo ""
	@echo "install       Install PitViper (production)"
	@echo "dev           Install with development tools"
	@echo "run           Start PitViper"
	@echo "test          Run test suite (coming M2)"
	@echo "lint          Check code with ruff"
	@echo "format        Format code with ruff"
	@echo "clean         Remove build artifacts"
	@echo "docs          Build documentation (coming)"

install:
	pip install -r requirements.txt

dev:
	pip install -r requirements.txt
	pip install -e ".[dev]"

run:
	python -m pitviper

test:
	pytest tests/ -v

lint:
	ruff check pitviper/

format:
	ruff format pitviper/

clean:
	rm -rf build/ dist/ *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

.DEFAULT_GOAL := help
