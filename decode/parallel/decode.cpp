#include "decode.hpp"
#include <algorithm>
#include <omp.h>

using namespace std;

string decodeDynamic(const vector<Run>& runs, size_t blocksPerThread) {
    const size_t m = runs.size();
    if (m == 0) return {};

    const size_t p = min<size_t>(m, omp_get_max_threads());
    const size_t q = min(m, blocksPerThread * p);
    vector<size_t> offset(q);

    // Pha 1. Tính tổng độ dài các run trong mỗi khối [L, R).
    #pragma omp parallel for schedule(dynamic, 1) num_threads(p)
    for (size_t k = 0; k < q; ++k) {
        const size_t L = k * m / q;
        const size_t R = (k + 1) * m / q;

        size_t sum = 0;
        for (size_t i = L; i < R; ++i) {
            sum += runs[i].length;
        }
        offset[k] = sum;
    }

    // Pha 2. Exclusive Prefix Sum chuyển độ dài mỗi khối thành vị trí bắt đầu ghi.
    size_t n = 0;
    for (size_t k = 0; k < q; ++k) {
        const size_t sum = offset[k];
        offset[k] = n;
        n += sum;
    }
    string output(n, '\0');

    // Pha 3 động. Luồng rảnh nhận khối tiếp theo, vẫn ghi đúng offset của khối.
    #pragma omp parallel for schedule(dynamic, 1) num_threads(p)
    for (size_t k = 0; k < q; ++k) {
        const size_t L = k * m / q;
        const size_t R = (k + 1) * m / q;

        size_t pos = offset[k];
        for (size_t i = L; i < R; ++i) {
            const Run& run = runs[i];
            fill_n(output.data() + pos, run.length, run.value);
            pos += run.length;
        }
    }
    return output;
}
