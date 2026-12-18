SOURCES = $(wildcard apps/backend/*.salam apps/frontend/*.salam)
.PHONY: build dev lint format test setup seed
build: build/server
build/server: $(SOURCES) salam.toml Makefile
	mkdir -p build
	awk '/^import / && !seen[$$0]++' $(SOURCES) > build/main.salam
	awk '!/^import /' $(SOURCES) >> build/main.salam
	salam build build/main.salam -o $@
dev: build
	./build/server
lint: build
	salam format --check -r apps
format:
	salam format -r apps
test: build
	python3 -m unittest discover -s tests -v
setup: build
	INIT_ONLY=1 ./build/server
seed: build
	INIT_ONLY=1 DEMO=1 ./build/server
