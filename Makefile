SOURCES := main.salam $(shell find apps packages -name '*.salam')
.PHONY: build run dev lint format test setup seed

build: build/server

build/server: $(SOURCES) salam.toml Makefile
	mkdir -p build
	salam build main.salam -o $@.new
	mv -f $@.new $@

run: dev
dev: build
	./build/server

lint:
	salam check main.salam
	salam format --check -r main.salam apps packages tests/unit

format:
	salam format -r main.salam apps packages tests/unit

test: build
	salam test tests/unit
	python3 -m unittest discover -s tests/integration -v

setup: build
	INIT_ONLY=1 ./build/server

seed: build
	INIT_ONLY=1 DEMO=1 ./build/server
