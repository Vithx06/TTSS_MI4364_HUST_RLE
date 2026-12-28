#pragma once

#include "run.hpp"
#include <string>
#include <vector>

std::vector<Run> encode(const std::string& input);
std::vector<Run> encodeParallel(const std::string& input);
std::vector<Run> encodeParallelPrefixStatic(const std::string& input);
std::vector<Run> encodeParallelPrefixDynamic(const std::string& input, std::size_t blocksPerThread);
