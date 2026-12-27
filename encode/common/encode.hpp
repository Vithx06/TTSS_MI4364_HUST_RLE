#pragma once

#include "run.hpp"
#include <string>
#include <vector>

std::vector<Run> encode(const std::string& input);
std::vector<Run> encodeParallel(const std::string& input);
std::vector<Run> encodeParallelPrefixOpt(const std::string& input);
