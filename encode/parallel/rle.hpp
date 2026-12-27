#pragma once

#include "../common/file_io.hpp"

using namespace std;

vector<Run> encodeParallel(const string& input);
vector<Run> encodeParallelPrefixOpt(const string& input);
