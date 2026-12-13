#include "rle.hpp"
#include <algorithm>
#include <omp.h>

using namespace std;

vector<Run> encodeParallel(const string& input) {
    const int n = input.size();
    if (n == 0) return {};

    vector<int> B(n);
    vector<int> P(n);
    vector<int> BlockSum(omp_get_max_threads());
    vector<int> Offset(BlockSum.size());
    vector<int> Start;
    vector<Run> runs;
    int m = 0;

    #pragma omp parallel
    {
        const int p = omp_get_num_threads();
        const int k = omp_get_thread_num();
        const int q = min(p, n);
        // Luồng không có khối vẫn tham gia các hàng rào đồng bộ.
        int L = n, R = n;
        // 1LL tránh tràn khi nhân trước khi chia khối.
        if (k < q) {
            L = 1LL * k * n / q;
            R = 1LL * (k + 1) * n / q;
        }

        // 1. Đánh dấu biên, kể cả khi run đi qua ranh giới hai khối.
        for (int i = L; i < R; i++) {
            B[i] = (i == 0 || input[i] != input[i - 1]);
        }
        #pragma omp barrier

        // 2a. Reduce từng khối.
        int sum = 0;
        for (int i = L; i < R; i++) {
            sum += B[i];
        }
        BlockSum[k] = sum;
        #pragma omp barrier

        // 2b. Một luồng tính tổng các khối đứng trước mỗi khối.
        #pragma omp single
        {
            Offset[0] = 0;
            for (int j = 1; j < q; j++) {
                Offset[j] = Offset[j - 1] + BlockSum[j - 1];
            }
        }

        // 2c. Inclusive Scan với giá trị khởi tạo là phần bù.
        sum = Offset[k];
        for (int i = L; i < R; i++) {
            sum += B[i];
            P[i] = sum;
        }
        #pragma omp barrier

        #pragma omp single
        {
            m = P[n - 1];
            runs.resize(m);
            Start.resize(runs.size() + 1);
            Start[m] = n;
        }

        // 3. Scatter. Mỗi đầu run có một vị trí ghi riêng.
        for (int i = L; i < R; i++) {
            if (B[i] == 1) {
                int j = P[i] - 1;
                runs[j].value = input[i];
                Start[j] = i;
            }
        }
        #pragma omp barrier

        // 4. Chia lại theo số run để tính độ dài.
        const int qRuns = min(p, m);
        if (k < qRuns) {
            L = 1LL * k * m / qRuns;
            R = 1LL * (k + 1) * m / qRuns;
            for (int j = L; j < R; j++) {
                runs[j].length = Start[j + 1] - Start[j];
            }
        }
    }
    return runs;
}

int main() {
    string inputPath = "data/test_encode/TC10.txt";
    string outputPath = "data/output/encoded_parallel.txt";
    vector<string> lines = readLines(inputPath);
    vector<vector<Run>> output;

    for (int i = 0; i < int(lines.size()); i++) {
        output.push_back(encodeParallel(lines[i]));
    }

    writeRuns(outputPath, output);
    return 0;
}
