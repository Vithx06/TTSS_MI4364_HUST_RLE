#pragma once

#include "run.hpp"
#include <string>
#include <vector>

using namespace std;

vector<string> readLines(const string& path);
vector<vector<Run>> parseRuns(const vector<string>& lines);
void writeLines(const string& path, const vector<string>& lines);
vector<vector<Run>> readRuns(const string& path);
void writeRuns(const string& path, const vector<vector<Run>>& lines);
