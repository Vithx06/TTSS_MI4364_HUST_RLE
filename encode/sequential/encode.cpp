#include "encode.hpp"
#ifdef RLE_PROFILE_MEMORY
#include "measurement.hpp"
#endif

using namespace std;

vector<Run> encode(const string& input) {
    vector<Run> runs;

    for (int i = 0; i < int(input.size()); i++) {
        int length = 1;

        // Đếm các ký tự giống nhau liên tiếp.
        while (i + 1 < int(input.size()) && input[i] == input[i + 1]) {
            length++;
            i++;
        }

#ifdef RLE_PROFILE_MEMORY
        // Chỉ đo push_back làm tăng capacity, gồm cả di chuyển dữ liệu cũ.
        if (runs.size() == runs.capacity()) {
            const auto start = MemoryStats::Clock::now();
            runs.push_back({input[i], length});
            memoryStats.output(start);
            continue;
        }
#endif
        runs.push_back({input[i], length});
    }
    return runs;
}
