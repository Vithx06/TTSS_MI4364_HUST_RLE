#include "decode.hpp"
#include "encode.hpp"
#include "file_io.hpp"
#include "generate.hpp"
#include <chrono>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <omp.h>
#include <stdexcept>

using namespace std;
using Clock = chrono::steady_clock;

string makeInput(size_t n, uint32_t seed, const string& distribution) {
    const size_t m = n / 16;
    if (distribution != "skewed") return generate({n, m, distribution, seed});

    // Giữ cùng dãy ký tự run. Mỗi 8 run có tổng độ dài trung bình 128 ký tự.
    if (n % 128 != 0) throw invalid_argument("Skewed input requires a multiple of 128 bytes");
    const string symbols = generate({m, m, "uniform", seed});
    string input;
    input.reserve(n);
    for (size_t i = 0; i < m; ++i)
        input.append(i < m / 8 ? 121 : 1, symbols[i]);
    return input;
}

// Python gửi kích thước, seed, phân bố rồi từng bộ (thuật toán, số luồng, k).
// Mỗi bộ dữ liệu dùng chung một tệp nén cho tất cả cấu hình.
int main(int argc, char* argv[]) try {
    if (argc != 3) throw invalid_argument("Expected two temporary file paths");
    const string inputPath = argv[1], outputPath = argv[2];
    if (inputPath == outputPath || filesystem::exists(inputPath) || filesystem::exists(outputPath))
        throw invalid_argument("Expected unused temporary paths");
    size_t n;
    uint32_t seed;
    string distribution;
    if (!(cin >> n >> seed >> distribution) || n < 16) throw invalid_argument("Invalid dataset");
    const string original = makeInput(n, seed, distribution);
    // Sinh và nén dữ liệu thử một lần, ngoài thời gian giải nén.
    writeRuns(inputPath, {encode(original)});

    omp_set_dynamic(0);
    cout << setprecision(17);
    string mode;
    int threads;
    size_t factor;
    while (cin >> mode >> threads >> factor) {
        if ((mode != "seq" && mode != "dynamic") || (mode == "seq" && threads != 1) ||
            threads < 1 || threads > 256 || threads > omp_get_thread_limit() ||
            (mode == "dynamic" && (factor < 1 || factor > 256)))
            throw invalid_argument("Invalid benchmark configuration");
        omp_set_num_threads(threads);
        const bool dynamic = mode == "dynamic";

        const auto start = Clock::now();
        const auto lines = readLines(inputPath);
        const auto readEnd = Clock::now();
        const auto input = parseRuns(lines);
        vector<string> output(1);
        const auto ready = Clock::now();
        if (input.size() != 1 || input[0].size() != n / 16 || original.size() != n)
            throw runtime_error("Unexpected dataset size");
        const auto& runs = input[0];

        // Làm nóng và kiểm tra ngoài ba khoảng đo.
        if ((dynamic ? decodeDynamic(runs, factor) : decode(runs)) != original)
            throw runtime_error("Warm-up mismatch");
        const auto begin = Clock::now();
        output[0] = dynamic ? decodeDynamic(runs, factor) : decode(runs);
        const auto end = Clock::now();
        writeLines(outputPath, output);
        const auto finish = Clock::now();
        if (output[0] != original) throw runtime_error("Round-trip mismatch");
        using Milliseconds = chrono::duration<double, milli>;
        const double init = Milliseconds(ready - readEnd).count();
        const double io = Milliseconds((readEnd - start) + (finish - end)).count();
        const double compute = Milliseconds(end - begin).count();
        cout << mode << ' ' << threads << ' ' << sizeof(Run) << ' ' << factor << ' '
             << init << ' ' << io << ' ' << compute << '\n';
    }
    return 0;
} catch (const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
