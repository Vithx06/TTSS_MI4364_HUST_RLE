#include "decode.hpp"
#include "file_io.hpp"
#include <charconv>
#include <filesystem>
#include <iostream>
#include <omp.h>
#include <stdexcept>
#include <string_view>

using namespace std;

int main(int argc, char* argv[]) try {
    bool dynamic = false;
    size_t factor = defaultFactor;
    if (argc == 7 && string_view(argv[1]) == "--factor" && string_view(argv[3]) == "dynamic") {
        const string_view value = argv[2];
        const auto end = value.data() + value.size();
        const auto parsed = from_chars(value.data(), end, factor);
        if (parsed.ec != errc{} || parsed.ptr != end || factor < 1 || factor > 256)
            throw invalid_argument("Expected factor 1..256 for dynamic");
        argv += 2;
        argc -= 2;
    }
    if (argc == 5) {
        const string_view mode = argv[1], count = argv[2];
        int threads = 0;
        const auto end = count.data() + count.size();
        const auto parsed = from_chars(count.data(), end, threads);
        if (mode != "seq" && mode != "dynamic")
            throw invalid_argument("Unknown algorithm");
        if (parsed.ec != errc{} || parsed.ptr != end || threads < 1 || threads > 256 ||
            threads > omp_get_thread_limit() || (mode == "seq" && threads != 1))
            throw invalid_argument("Use 1 thread for seq, 1..256 for parallel");
        omp_set_dynamic(0);
        omp_set_num_threads(threads);
        dynamic = mode == "dynamic";
    } else if (argc != 3) {
        throw invalid_argument("Usage: decode [seq 1 | [--factor K] dynamic THREADS] INPUT OUTPUT");
    }
    const string inputPath = argv[argc - 2], outputPath = argv[argc - 1];
    if (filesystem::exists(outputPath) && filesystem::equivalent(inputPath, outputPath))
        throw invalid_argument("Input and output must be different files");
    const auto lines = readRuns(inputPath);
    vector<string> output;
    output.reserve(lines.size());
    for (const auto& runs : lines) {
        output.push_back(dynamic ? decodeDynamic(runs, factor) : decode(runs));
    }
    writeLines(outputPath, output);
    return 0;
} catch (const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
