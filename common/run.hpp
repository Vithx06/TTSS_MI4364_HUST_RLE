#pragma once

struct Run {
    char value;
    int length;

    // Để resize() của bản static không ghi số 0 trước khi scatter.
    // Phải gán đủ cả hai trường trước khi đọc một Run tạo mặc định.
    Run() noexcept {}
    Run(char c, int count) noexcept : value(c), length(count) {}
};
