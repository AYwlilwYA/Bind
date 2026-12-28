# Bind native stage-0. The runtime build needs only a C++20 implementation.
CXX ?= g++
CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra
CPPFLAGS ?= -Iinclude
CXXFLAGS ?= -O2 -std=c++20 -Wall -Wextra
LDFLAGS ?=
LDLIBS ?= -pthread -ldl

BUILD := build
BOOTSTRAP_OUTPUT ?= $(BUILD)/bootstrap-artifacts
BOOTSTRAP_FLAGS ?=
CORE := $(filter-out src/main.cpp src/bootstrap_vm.cpp,$(wildcard src/*.cpp))
CORE_C := $(wildcard src/*.c)
CORE_OBJECTS := $(patsubst src/%.cpp,$(BUILD)/%.o,$(CORE)) $(patsubst src/%.c,$(BUILD)/%.o,$(CORE_C))
MAIN_OBJECT := $(BUILD)/main.o
CPP_TESTS := $(wildcard tests/test_*.cpp)
CPP_TEST_BINS := $(patsubst tests/%.cpp,$(BUILD)/%,$(CPP_TESTS))

.PHONY: all clean test test-native bootstrap
all: $(BUILD)/bind

$(BUILD):
	mkdir -p $@

$(BUILD)/%.o: src/%.cpp | $(BUILD)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -MMD -MP -c $< -o $@

$(BUILD)/%.o: src/%.c | $(BUILD)
	$(CC) $(CPPFLAGS) $(CFLAGS) -MMD -MP -c $< -o $@

# The exact statically linked provider object is also the trusted object
# supplied to later native AOT links. Its identity is tied to this compiler.
$(BUILD)/aot.o: src/aot.cpp $(BUILD)/c_provider.o $(BUILD)/event_provider.o | $(BUILD)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -DBIND_TRUSTED_C_PROVIDER_SHA256=\"$$(sha256sum $(BUILD)/c_provider.o | cut -d' ' -f1)\" -DBIND_TRUSTED_EVENT_PROVIDER_SHA256=\"$$(sha256sum $(BUILD)/event_provider.o | cut -d' ' -f1)\" -MMD -MP -c $< -o $@

$(BUILD)/bind: $(MAIN_OBJECT) $(CORE_OBJECTS)
	$(CXX) $(LDFLAGS) $^ $(LDLIBS) -o $@

# The small bootstrap executor consumes independently generated numeric
# bytecode; it shares the JSON transport implementation, not AST lowering.
$(BUILD)/bind-mini-run: $(BUILD)/bootstrap_vm.o $(BUILD)/json.o $(BUILD)/value_ops.o $(BUILD)/heap.o
	$(CXX) $(LDFLAGS) $^ $(LDLIBS) -o $@

bootstrap: all $(BUILD)/bind-mini-run
	python3 experiments/bootstrap.py --output $(BOOTSTRAP_OUTPUT) $(BOOTSTRAP_FLAGS)

$(BUILD)/test_%: tests/test_%.cpp $(CORE_OBJECTS) | $(BUILD)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $(LDFLAGS) $< $(CORE_OBJECTS) $(LDLIBS) -o $@

$(BUILD)/native-composite: experiments/native_composite.cpp $(CORE_OBJECTS) | $(BUILD)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $(LDFLAGS) $< $(CORE_OBJECTS) $(LDLIBS) -o $@

$(BUILD)/native-durability-worker: examples/native_durability_worker.cpp examples/native_payment_provider.cpp $(CORE_OBJECTS) | $(BUILD)
	$(CXX) $(CPPFLAGS) -Iexamples $(CXXFLAGS) $(LDFLAGS) $^ $(LDLIBS) -o $@

test-native: $(CPP_TEST_BINS)
	@set -e; for t in $(CPP_TEST_BINS); do echo "Running $$t"; "$$t"; done

test: all test-native $(BUILD)/native-durability-worker $(BUILD)/native-composite
	python3 -m unittest discover -s tests -p 'test_*.py' -v

clean:
	rm -rf $(BUILD)

-include $(wildcard $(BUILD)/*.d)
