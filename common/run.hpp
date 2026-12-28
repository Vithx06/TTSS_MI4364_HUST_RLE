#pragma once

#include <cstddef>

struct Run {
    char value;
    std::size_t length;

    // Để resize() của bản static không ghi số 0 trước khi scatter.
    // Phải gán đủ cả hai trường trước khi đọc một Run tạo mặc định.
    Run() noexcept {}
    Run(char c, std::size_t count) noexcept : value(c), length(count) {}
};
