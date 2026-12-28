#include "encode.hpp"
#include <algorithm>
#include <omp.h>

using namespace std;

vector<Run> encodeParallel(const string& input) {
    const size_t n = input.size();
    if (n == 0) return {};

    vector<size_t> B(n);
    vector<size_t> P(n);
    vector<size_t> BlockSum(omp_get_max_threads());
    vector<size_t> Offset(BlockSum.size());
    vector<size_t> Start;
    vector<Run> runs;
    size_t m = 0;

    #pragma omp parallel
    {
        const size_t p = omp_get_num_threads();
        const size_t k = omp_get_thread_num();
        const size_t q = min(p, n);
        // Luồng không có khối vẫn tham gia các hàng rào đồng bộ.
        size_t L = n, R = n;
        if (k < q) {
            L = k * n / q;
            R = (k + 1) * n / q;
        }

        // 1. Đánh dấu biên, kể cả khi run đi qua ranh giới hai khối.
        for (size_t i = L; i < R; i++) {
            B[i] = (i == 0 || input[i] != input[i - 1]);
        }
        #pragma omp barrier

        // 2a. Reduce từng khối.
        size_t sum = 0;
        for (size_t i = L; i < R; i++) {
            sum += B[i];
        }
        BlockSum[k] = sum;
        #pragma omp barrier

        // 2b. Một luồng tính tổng các khối đứng trước mỗi khối.
        #pragma omp single
        {
            Offset[0] = 0;
            for (size_t j = 1; j < q; j++) {
                Offset[j] = Offset[j - 1] + BlockSum[j - 1];
            }
        }

        // 2c. Inclusive Scan với giá trị khởi tạo là phần bù.
        sum = Offset[k];
        for (size_t i = L; i < R; i++) {
            sum += B[i];
            P[i] = sum;
        }
        #pragma omp barrier

        #pragma omp single
        {
            m = P[n - 1];
            runs.resize(m, Run{'\0', 0});
            Start.resize(runs.size() + 1);
            Start[m] = n;
        }

        // 3. Scatter Mỗi đầu run có một vị trí ghi riêng.
        for (size_t i = L; i < R; i++) {
            if (B[i] == 1) {
                size_t j = P[i] - 1;
                runs[j].value = input[i];
                Start[j] = i;
            }
        }
        #pragma omp barrier

        // 4. Chia lại theo số run để tính độ dài.
        const size_t qRuns = min(p, m);
        if (k < qRuns) {
            L = k * m / qRuns;
            R = (k + 1) * m / qRuns;
            for (size_t j = L; j < R; j++) {
                runs[j].length = Start[j + 1] - Start[j];
            }
        }
    }
    return runs;
}
