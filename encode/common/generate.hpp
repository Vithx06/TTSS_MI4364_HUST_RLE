#pragma once

#include <cstddef>
#include <cstdint>
#include <string>

struct Dataset {
    std::size_t n;
    std::size_t m;
    std::string distribution;
    std::uint32_t seed;
};

std::string generate(const Dataset& data);
