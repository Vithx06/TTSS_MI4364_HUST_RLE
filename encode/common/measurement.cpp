#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
#include "measurement.hpp"
#include "file_io.hpp"
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <omp.h>
#include <stdexcept>

using namespace std;

namespace {
// So khớp từng ký tự sau khi dừng đồng hồ. Hai run kề nhau phải khác nhau.
void verify(const string& input, const vector<Run>& runs) {
    size_t i = 0;
    for (const Run& run : runs) {
        if (run.length == 0 || run.length > input.size() - i ||
            (i && input[i - 1] == run.value))
            throw runtime_error("Invalid run boundary");
        for (size_t j = 0; j < run.length; ++j)
            if (input[i++] != run.value) throw runtime_error("Incorrect run value");
    }
    if (i != input.size()) throw runtime_error("Incomplete output");
}

double nowMs() {
    return chrono::duration<double, milli>(chrono::steady_clock::now().time_since_epoch()).count();
}
}

void measure(Compressor compress, const string& mode, int threads, const Dataset& data,
             const string& inputPath, const string& outputPath, size_t blocks) {
    const bool fromFile = !inputPath.empty();
#ifdef _WIN32
    DWORD_PTR allowed, systemMask;
    if (!GetProcessAffinityMask(GetCurrentProcess(), &allowed, &systemMask))
        throw runtime_error("Cannot read process affinity");
#endif
    const double start = nowMs();
    string input;
    vector<vector<Run>> output(1);
    double io = 0;
    if (fromFile) {
        // Tệp benchmark chỉ có một chuỗi A-Z, không có chú thích hoặc xuống dòng.
        const double open = nowMs();
        ifstream file(inputPath, ios::binary | ios::ate);
        const streamoff size = file.tellg();
        if (size <= 0 || size > numeric_limits<streamsize>::max() ||
            static_cast<uintmax_t>(size) > input.max_size())
            throw runtime_error("Cannot read input or invalid file size");
        file.seekg(0);
        const double allocate = nowMs();
        input.resize(static_cast<size_t>(size));
        const double read = nowMs();
        if (!file.read(input.data(), size)) throw runtime_error("Incomplete read");
        file.close();
        io = (allocate - open) + (nowMs() - read);
    } else {
        input = generate(data);
    }
    const double ready = nowMs();
    const double init = ready - start - io;

    // Hủy kết quả làm nóng trước khi cấp phát đầu ra chính thức.
    double warmEnd;
    {
        const auto warm = compress(input);
        warmEnd = nowMs();
        if (warm.empty()) throw runtime_error("Missing warm-up result");
    }
#ifdef RLE_PROFILE_MEMORY
    memoryStats = {};
#endif
#ifdef RLE_PROFILE_BALANCE
    outputWork = {};
#endif
    const double begin = nowMs();
    output[0] = compress(input);
    const double done = nowMs();
    if (fromFile) writeRuns(outputPath, output);
    const double finish = nowMs();
    if (fromFile) io += finish - done;

    const auto& runs = output[0];
    verify(input, runs);
    if (!fromFile && runs.size() != data.m) throw runtime_error("Unexpected run count");
    const size_t bytes = runs.size() * sizeof(Run);
    const double compute = done - begin;
    cout << setprecision(17)
         << "{\"mode\":\"" << mode << "\",\"threads\":" << threads
#ifdef _WIN32
         << ",\"mask\":\"0x" << hex << allowed << dec << "\""
#endif
         << ",\"source\":\"" << (fromFile ? "file" : "gen") << "\""
         << ",\"n\":" << input.size() << ",\"m\":" << runs.size()
         << ",\"input_bytes\":" << input.size() * sizeof(char)
         << ",\"output_bytes\":" << bytes << ",\"run_bytes\":" << sizeof(Run)
         << ",\"compression_ratio\":" << double(input.size()) / bytes
         << ",\"init_ms\":" << init << ",\"io_ms\":" << io
         << ",\"warmup_ms\":" << warmEnd - ready << ",\"compute_ms\":" << compute
         << ",\"total_ms\":" << init + io + compute << ",\"elapsed_ms\":" << finish - start
         << ",\"openmp\":" << _OPENMP;
#ifdef RLE_PROFILE_MEMORY
    cout << ",\"size_t_bytes\":" << sizeof(size_t)
         << ",\"aux_bytes\":" << memoryStats.aux_bytes
         << ",\"output_capacity_bytes\":" << runs.capacity() * sizeof(Run)
         << ",\"output_allocations\":" << memoryStats.output_allocations
         << ",\"aux_init_ms\":" << memoryStats.aux_ms
         << ",\"output_init_ms\":" << memoryStats.output_ms
         << ",\"allocation_ms\":" << memoryStats.aux_ms + memoryStats.output_ms;
#endif
#ifdef RLE_PROFILE_BALANCE
    size_t assigned = 0;
    for (size_t t = 0; t < static_cast<size_t>(threads); ++t) {
        const auto& work = outputWork[t];
        if (work.runs && work.team != threads) throw runtime_error("Unexpected OpenMP team size");
        assigned += work.runs;
        cout << ",\"scan_" << t << "_ms\":" << work.scan_ms
             << ",\"thread_" << t << "_runs\":" << work.runs;
    }
    if (assigned != runs.size()) throw runtime_error("Missing runs in balance profile");
#endif
    // Đếm vị trí bắt đầu của các run đã kiểm chứng, ngoài phạm vi đo.
    // Dùng cùng cách chia khối cả khi chạy mốc tuần tự.
    if (blocks) {
        size_t start = 0, j = 0;
        for (size_t k = 0; k < blocks; ++k) {
            const size_t end = (k + 1) * input.size() / blocks;
            const size_t first = j;
            while (start < end) start += runs[j++].length;
            cout << ",\"block_" << k << "_runs\":" << j - first;
        }
    }
    cout << "}\n";
}
