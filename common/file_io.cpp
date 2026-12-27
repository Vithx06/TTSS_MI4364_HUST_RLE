#include "file_io.hpp"
#include <fstream>
#include <stdexcept>

using namespace std;

vector<string> readLines(const string& path) {
    ifstream file(path);
    if (!file) throw runtime_error("Cannot read " + path);
    vector<string> lines;
    string line;

    while (getline(file, line)) {
        // Không đọc phần chú thích kết quả mong đợi.
        if (line.rfind("# Expected:", 0) == 0) {
            break;
        }
        lines.push_back(line);
    }
    return lines;
}

void writeLines(const string& path, const vector<string>& lines) {
    ofstream file(path);
    file.exceptions(ios::failbit | ios::badbit);
    for (int i = 0; i < int(lines.size()); i++) {
        file << lines[i] << '\n';
    }
    file.close();
}

vector<vector<Run>> readRuns(const string& path) {
    vector<string> lines = readLines(path);
    vector<vector<Run>> result;

    for (int i = 0; i < int(lines.size()); i++) {
        vector<Run> runs;
        int length = 0;
        for (int j = 0; j < int(lines[i].size()); j++) {
            char c = lines[i][j];
            if (c >= '0' && c <= '9') {
                length = length * 10 + (c - '0');
            } else {
                runs.push_back({c, length});
                length = 0;
            }
        }
        result.push_back(runs);
    }
    return result;
}

void writeRuns(const string& path, const vector<vector<Run>>& lines) {
    ofstream file(path);
    file.exceptions(ios::failbit | ios::badbit);
    for (int i = 0; i < int(lines.size()); i++) {
        for (int j = 0; j < int(lines[i].size()); j++) {
            file << lines[i][j].length << lines[i][j].value;
        }
        file << '\n';
    }
    file.close();
}
