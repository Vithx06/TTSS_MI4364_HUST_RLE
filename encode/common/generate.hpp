#pragma once

#include <cstdint>
#include <string>

struct Dataset {
    int n;
    int m;
    std::string distribution;
    std::uint32_t seed;
};

std::string generate(const Dataset& data);
