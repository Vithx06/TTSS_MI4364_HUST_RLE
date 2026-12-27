#include "../sequential/rle.hpp"
#include "../parallel/rle.hpp"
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
    if (argc != 4 && argc != 5) return 1;
    string algorithm = argv[1];
    string inputPath = argv[2];
    string outputPath = argv[3];

    if (algorithm == "sequential-decode") {
        vector<vector<Run>> lines = readRuns(inputPath);
        vector<string> output;
        for (int i = 0; i < int(lines.size()); i++) {
            output.push_back(decode(lines[i]));
        }
        writeLines(outputPath, output);
        return 0;
    }

    vector<Run> (*compress)(const string&) = nullptr;
    if (algorithm == "sequential-encode") compress = encode;
    else if (algorithm == "parallel-encode") compress = encodeParallel;
    else if (algorithm == "parallel-prefix-encode") compress = encodeParallelPrefixOpt;
    else return 1;
    vector<string> lines = readLines(inputPath);
    vector<vector<Run>> output(lines.size());
    for (int i = 0; i < int(lines.size()); i++) {
        output[i] = compress(lines[i]);
    }

    // Lượt đầu ở trên cũng là lượt khởi động khi đo thời gian.
    if (argc == 5 && string(argv[4]) == "--time" && !lines.empty()) {
        cout << measure(lines, output, compress);
    }
    writeRuns(outputPath, output);
    return 0;
} catch (const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
