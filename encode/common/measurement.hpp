#pragma once

#include "encode.hpp"
#include "generate.hpp"
#include <functional>

#if defined(RLE_PROFILE_BALANCE) || defined(RLE_PROFILE_MEMORY)
#include <chrono>
#endif
#ifdef RLE_PROFILE_BALANCE
#include <array>
#include <omp.h>
#endif
#include <cstddef>

using Compressor = std::function<std::vector<Run>(const std::string&)>;

void measure(Compressor compress, const std::string& mode, int threads, const Dataset& data,
             const std::string& inputPath = {}, const std::string& outputPath = {}, std::size_t blocks = 0);

#ifdef RLE_PROFILE_BALANCE
using BalanceClock = std::chrono::steady_clock;

inline double elapsedWorkMs(BalanceClock::time_point start) {
    return std::chrono::duration<double, std::milli>(BalanceClock::now() - start).count();
}

// Mỗi luồng ghi vào một ô riêng. Giới hạn 256 luồng như ở configure().
struct alignas(64) OutputWork {
    double scan_ms = 0;
    std::size_t runs = 0;
    int team = 0;
};

inline std::array<OutputWork, 256> outputWork;

// Đo trong phạm vi khối có đầu run, không tính thời gian chờ tại barrier.
// Với dynamic, một luồng có thể nhận nhiều khối hoặc không nhận khối nào.
class ScanTimer {
    OutputWork& work;
    BalanceClock::time_point start;

public:
    explicit ScanTimer(std::size_t count) : work(outputWork[omp_get_thread_num()]) {
        work.team = omp_get_num_threads();
        work.runs += count;
        start = BalanceClock::now();
    }

    ~ScanTimer() {
        work.scan_ms += elapsedWorkMs(start);
    }
};
#endif

#ifdef RLE_PROFILE_MEMORY
// Chỉ dùng cho encode_memory.exe. Mỗi tiến trình đo một lượt nén sau làm nóng.
// Các lần ghi nằm ngoài vùng song song hoặc trong omp single.

struct MemoryStats {
    using Clock = std::chrono::steady_clock;
    std::size_t aux_bytes = 0;
    double aux_ms = 0;
    double output_ms = 0;
    std::size_t output_allocations = 0;

    void auxiliary(Clock::time_point start, std::size_t capacity) {
        aux_ms += std::chrono::duration<double, std::milli>(Clock::now() - start).count();
        aux_bytes += capacity * sizeof(std::size_t);
    }

    void output(Clock::time_point start) {
        output_ms += std::chrono::duration<double, std::milli>(Clock::now() - start).count();
        ++output_allocations;
    }
};

inline MemoryStats memoryStats;
#endif
