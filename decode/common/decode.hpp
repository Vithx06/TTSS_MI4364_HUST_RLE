#pragma once

#include "run.hpp"
#include <string>
#include <vector>

// Đầu vào đã hợp lệ: mỗi run có độ dài dương và cả dòng vừa một std::string.
std::string decode(const std::vector<Run>& runs);
inline constexpr std::size_t defaultFactor = 4;
std::string decodeDynamic(const std::vector<Run>& runs, std::size_t blocksPerThread = defaultFactor);
