CXX=g++-14
CC=gcc-14
CXXFLAGS=-std=c++20 -O1 -g0 -Wall -Wextra -Werror -Iinclude -Isrc
CFLAGS=-std=c11 -O2 -Wall -Wextra -Werror -Iinclude -Isrc -fPIC
CPPS=core_main digest event_bridge ffi frontend heap json linker scheduler selfhost_ir stdlib_cpp_provider value_ops vm java_provider digest_bridge load_v5 emit_v5
CS=c_provider event_provider stdlib_host provider sqlite_provider
OBJECTS=$(addprefix build/,$(addsuffix .o,$(CPPS) $(CS))) build/sqlite_manifest.o build/jvm_objects_provider.o
all: build/bind-core build/host_driver.o
build:
	mkdir -p build
build/%.o: src/%.cpp | build
	$(CXX) $(CXXFLAGS) -c $< -o $@
build/%.o: src/%.c | build
	$(CC) $(CFLAGS) -c $< -o $@
build/sqlite_manifest.o: providers/sqlite/manifest.c | build
	$(CC) $(CFLAGS) -c $< -o $@
build/jvm_objects_provider.o: providers/jvm/src/provider.c | build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -fPIC -DBIND_SHARED_SHA -Iproviders/jvm/include -Iproviders/jvm/generated -c $< -o $@
build/bind-core: $(OBJECTS)
	$(CXX) -std=c++20 -pthread -Wl,-z,noexecstack -o $@ $(OBJECTS) -Wl,-Bstatic -lz -Wl,-Bdynamic -ldl
clean:
	rm -rf build
