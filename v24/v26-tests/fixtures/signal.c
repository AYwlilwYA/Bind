typedef void (*SignalHandler)(int);
SignalHandler signal(int sig, SignalHandler handler);
