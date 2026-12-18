SOURCES = $(wildcard apps/backend/*.salam apps/frontend/*.salam)
.PHONY: build dev run lint format test setup seed
build: build/server
build/server: $(SOURCES) salam.toml Makefile
	mkdir -p build
	awk '/^import / && !seen[$$0]++' $(SOURCES) > build/main.salam
	awk '!/^import /' $(SOURCES) >> build/main.salam
	salam build build/main.salam -o $@
run: dev
dev: build
	./build/server
lint: build
	salam format --check -r apps
format:
	salam format -r apps
test: build
	(echo 'import testing'; sed 's/^func main()/func _entry()/' build/main.salam; cat tests/domain.salam) > build/native_test.salam
	salam test build/native_test.salam
	python3 -m unittest discover -s tests -v
setup: build
	INIT_ONLY=1 ./build/server
seed: build
	INIT_ONLY=1 DEMO=1 ./build/server
