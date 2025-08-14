test:
	uv run pytest --capture=sys tests/

inter_test:
	uv run pytest -k=interactive --capture=sys tests/

fast_test:
	uv run pytest -k="not interactive" tests/

changelog:
	git log --oneline --decorate --color

mo_compile:
	msgfmt -o src/exam2pdf/locale/it/LC_MESSAGES/exam2pdf.mo src/exam2pdf/locale/it/LC_MESSAGES/exam2pdf.po

clean:
	find . -name '*.pyc' -execdir rm -f {} +
	find . -type d -name '__pycache__' -execdir rm -rf {} +
	find . -name '*.log' -execdir rm -f {} +

black:
	uv run black -l 80 src/
	uv run black -l 80 tests/

.PHONY: test clean black changelog mo_compile
