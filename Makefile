PORT ?= 4176

.PHONY: dev test

dev: test
	python3 -B server/forms.py --port "$(PORT)"

test:
	python3 -B -m unittest discover -s server
