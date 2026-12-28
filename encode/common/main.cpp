#include "encode.hpp"
#include "file_io.hpp"
#include "measurement.hpp"
#include <algorithm>
#include <charconv>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string_view>
#include <iostream>
#include <omp.h>

using namespace std;

// Đo một lượt nén toàn bộ các dòng đã đọc vào bộ nhớ.
double compareSmall(const vector<string>& lines, vector<vector<Run>>& output,
               const Compressor& compress) {
    vector<double> samples;
    for (size_t sample = 0; sample < 5; sample++) {
        size_t repeats = 0;
        double start = omp_get_wtime();
        double elapsed;
        // Lặp lại test ngắn để tránh đo ở sát độ phân giải của đồng hồ.
        do {
            for (size_t i = 0; i < lines.size(); i++) {
                output[i] = compress(lines[i]);
            }
            repeats++;
            elapsed = omp_get_wtime() - start;
        } while (elapsed < 0.002);
        samples.push_back(elapsed * 1e6 / repeats);
    }
    sort(samples.begin(), samples.end());
    return samples[2];
}

template<class T>
T number(string_view text) {
    T value;
    const auto end = text.data() + text.size();
    const auto parsed = from_chars(text.data(), end, value);
    if (parsed.ec != errc{} || parsed.ptr != end || value < 0)
        throw invalid_argument("Invalid integer");
    return value;
}

Dataset dataset(char** args) {
    return {number<size_t>(args[0]), number<size_t>(args[1]), args[2], number<uint32_t>(args[3])};
}

Compressor configure(const string& mode, int threads, size_t factor) {
    if (mode != "seq" && mode != "base" && mode != "static" && mode != "dynamic")
        throw invalid_argument("Unknown algorithm");
    if (threads < 1 || threads > 256 || threads > omp_get_thread_limit() ||
        (mode == "seq" && threads != 1))
        throw invalid_argument("Use 1 thread for seq, 1..256 for parallel");
    omp_set_dynamic(0);
    omp_set_num_threads(threads);
    if (mode == "seq") return encode;
    if (mode == "base") return encodeParallel;
    if (mode == "dynamic") return [factor](const string& input) {
        return encodeParallelPrefixDynamic(input, factor);
    };
    return encodeParallelPrefixStatic;
}

int main(int argc, char* argv[]) try {
    size_t factor = 8;
    if (argc >= 4 && string_view(argv[1]) == "--factor") {
        factor = number<size_t>(argv[2]);
        argc -= 2;
        argv += 2;
        const bool measuring = string_view(argv[1]) == "measure";
        const int modeIndex = measuring ? 2 : 1;
        if (factor < 1 || factor > 256 || argc <= modeIndex || string_view(argv[modeIndex]) != "dynamic")
            throw invalid_argument("Expected factor 1..256 for dynamic");
    }
    if (argc == 7 && string(argv[1]) == "generate") {
        if (filesystem::exists(argv[6])) throw invalid_argument("Output already exists");
        const auto input = generate(dataset(argv + 2));
        ofstream file(argv[6], ios::binary);
        file.exceptions(ios::failbit | ios::badbit);
        file.write(input.data(), input.size());
        file.close();
        return 0;
    }
    if (argc >= 2 && string(argv[1]) == "measure") {
        if (argc != 9 && argc != 10 && argc != 7)
            throw invalid_argument("Expected measure MODE THREADS gen N M DISTRIBUTION SEED [BLOCKS] or file INPUT OUTPUT");
        const string mode = argv[2];
        const int threads = number<int>(argv[3]);
        const auto compress = configure(mode, threads, factor);
        if (mode == "base") {
#ifdef RLE_PROFILE_MEMORY
            throw invalid_argument("Memory profiling requires seq or static");
#endif
            if (string(argv[4]) != "gen")
                throw invalid_argument("The base comparison uses generated data");
        }
        if ((argc == 9 || argc == 10) && string(argv[4]) == "gen") {
            const size_t blocks = argc == 10 ? number<size_t>(argv[9]) : 0;
            if (blocks > 256) throw invalid_argument("Too many blocks");
            measure(compress, mode, threads, dataset(argv + 5), {}, {}, blocks);
        } else if (argc == 7 && string(argv[4]) == "file") {
            if (filesystem::exists(argv[6])) throw invalid_argument("Output already exists");
            measure(compress, mode, threads, {}, argv[5], argv[6]);
        } else {
            throw invalid_argument("Invalid measurement source");
        }
        return 0;
    }
    if ((argc != 5 && argc != 6) || (argc == 6 && string(argv[5]) != "--time"))
        throw invalid_argument("Expected MODE THREADS INPUT OUTPUT [--time]");
    if (argc == 6 && string(argv[1]) == "base")
        throw invalid_argument("Use the design experiment to time base");
    const auto compress = configure(argv[1], number<int>(argv[2]), factor);
    vector<string> lines = readLines(argv[3]);
    vector<vector<Run>> output(lines.size());
    for (size_t i = 0; i < lines.size(); i++) {
        output[i] = compress(lines[i]);
    }

    // Lượt đầu ở trên cũng là lượt khởi động khi đo thời gian.
    if (argc == 6 && !lines.empty()) {
        cout << compareSmall(lines, output, compress);
    }
    writeRuns(argv[4], output);
    return 0;
} catch (const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
