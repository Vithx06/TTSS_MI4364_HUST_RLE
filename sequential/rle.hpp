#pragma once

#include "../common/file_io.hpp"

using namespace std;

vector<Run> encode(const string& input);
string decode(const vector<Run>& runs);
