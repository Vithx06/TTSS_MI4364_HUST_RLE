#include "generate.hpp"
#include <algorithm>
#include <random>
#include <stdexcept>

using namespace std;

string generate(const Dataset& data) {
    const auto& [n, m, distribution, seed] = data;
    // Các đầu run thuộc [0, width). Run cuối kéo dài đến hết chuỗi.
    int width = n;
    if (distribution == "half") width = n / 2;
    else if (distribution == "third") width = n / 3;
    else if (distribution == "sixth") width = n / 6;
    else if (distribution != "uniform" && distribution != "random")
        throw invalid_argument("Unknown distribution");
    width = max(1, width);
    if (n < 1 || m < 1 || m > width)
        throw invalid_argument("Run count exceeds the available start positions");

    // Dùng hai bộ sinh riêng để cùng seed cho cùng dãy ký tự giữa các phân bố.
    mt19937 positions(seed), letters(seed + 1);
    uniform_int_distribution<int> step(1, 25);
    int symbol = uniform_int_distribution<int>(0, 25)(letters);
    string input(n, 'A' + symbol);
    int start = 0;
    for (int j = 1; j < m; ++j) {
        int next;
        if (distribution == "random") {
            // Chọn không hoàn lại. Xác suất chọn i là số đầu run còn thiếu
            // chia cho số vị trí còn lại, nên luôn có đúng m run.
            next = start + 1;
            while (uniform_int_distribution<int>(1, n - next)(positions) > m - j)
                ++next;
        } else {
            next = 1LL * j * width / m;
        }
        fill(input.begin() + start, input.begin() + next, 'A' + symbol);
        symbol = (symbol + step(letters)) % 26;
        start = next;
    }
    fill(input.begin() + start, input.end(), 'A' + symbol);
    return input;
}
