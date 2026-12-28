#include "generate.hpp"
#include <algorithm>
#include <random>
#include <stdexcept>

using namespace std;

string generate(const Dataset& data) {
    const auto& [n, m, distribution, seed] = data;
    // Các đầu run thuộc [0, width). Run cuối kéo dài đến hết chuỗi.
    size_t width = n;
    if (distribution == "half") width = n / 2;
    else if (distribution == "third") width = n / 3;
    else if (distribution == "sixth") width = n / 6;
    else if (distribution != "uniform" && distribution != "random")
        throw invalid_argument("Unknown distribution");
    width = max<size_t>(1, width);
    if (n < 1 || m < 1 || m > width)
        throw invalid_argument("Run count exceeds the available start positions");

    // Dùng hai bộ sinh riêng để cùng seed cho cùng dãy ký tự giữa các phân bố.
    mt19937 positions(seed), letters(seed + 1);
    uniform_int_distribution<size_t> step(1, 25);
    size_t symbol = uniform_int_distribution<size_t>(0, 25)(letters);
    string input(n, static_cast<char>('A' + symbol));
    size_t start = 0, carry = 0;
    const size_t stride = width / m, remainder = width % m;
    for (size_t j = 1; j < m; ++j) {
        size_t next;
        if (distribution == "random") {
            // Chọn không hoàn lại. Xác suất chọn i là số đầu run còn thiếu
            // chia cho số vị trí còn lại, nên luôn có đúng m run.
            next = start + 1;
            while (uniform_int_distribution<size_t>(1, n - next)(positions) > m - j)
                ++next;
        } else {
            // Tính floor(j * width / m) bằng cách cộng dồn phần dư, tránh tràn tích.
            next = start + stride;
            if (carry >= m - remainder) {
                ++next;
                carry -= m - remainder;
            } else {
                carry += remainder;
            }
        }
        fill(input.begin() + start, input.begin() + next, static_cast<char>('A' + symbol));
        symbol = (symbol + step(letters)) % 26;
        start = next;
    }
    fill(input.begin() + start, input.end(), static_cast<char>('A' + symbol));
    return input;
}
