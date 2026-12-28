#include "encode.hpp"
#include "file_io.hpp"
#include <algorithm>
#include <iostream>
#include <omp.h>

using namespace std;

// Đo một lượt nén toàn bộ các dòng đã đọc vào bộ nhớ.
double measure(const vector<string>& lines, vector<vector<Run>>& output,
               vector<Run> (*compress)(const string&)) {
    vector<double> samples;
    for (int sample = 0; sample < 5; sample++) {
        int repeats = 0;
        double start = omp_get_wtime();
        double elapsed;
        // Lặp lại test ngắn để tránh đo ở sát độ phân giải của đồng hồ.
        do {
            for (int i = 0; i < int(lines.size()); i++) {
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

int main(int argc, char* argv[]) try {
    if ((argc != 5 && argc != 6) || (argc == 6 && string(argv[5]) != "--time")) {
        cerr << "Usage: encode <seq|base|static> <threads> <input> <output> [--time]\n";
        return 1;
    }
    string algorithm = argv[1];
    string count = argv[2];
    size_t end = 0;
    int threads = stoi(count, &end);
    if (end != count.size() || threads < 1) {
        cerr << "Invalid thread count\n";
        return 1;
    }
    omp_set_dynamic(0);
    omp_set_num_threads(algorithm == "seq" ? 1 : threads);

    vector<Run> (*compress)(const string&) = nullptr;
    if (algorithm == "seq") compress = encode;
    else if (algorithm == "base") compress = encodeParallel;
    else if (algorithm == "static") compress = encodeParallelPrefixStatic;
    else return 1;
    vector<string> lines = readLines(argv[3]);
    vector<vector<Run>> output(lines.size());
    for (int i = 0; i < int(lines.size()); i++) {
        output[i] = compress(lines[i]);
    }

    // Lượt đầu ở trên cũng là lượt khởi động khi đo thời gian.
    if (argc == 6 && !lines.empty()) {
        cout << measure(lines, output, compress);
    }
    writeRuns(argv[4], output);
    return 0;
} catch (const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
