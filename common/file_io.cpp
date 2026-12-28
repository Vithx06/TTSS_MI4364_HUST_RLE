#include "file_io.hpp"
#include <fstream>
#include <limits>
#include <stdexcept>
#include <utility>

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
    for (size_t i = 0; i < lines.size(); i++) {
        file << lines[i] << '\n';
    }
    file.close();
}

vector<vector<Run>> readRuns(const string& path) {
    return parseRuns(readLines(path));
}

vector<vector<Run>> parseRuns(const vector<string>& lines) {
    vector<vector<Run>> result;

    for (const string& line : lines) {
        vector<Run> runs;
        size_t length = 0;
        size_t total = 0;
        bool hasDigits = false;
        for (char c : line) {
            if (c >= '0' && c <= '9') {
                const size_t digit = c - '0';
                if (length > (numeric_limits<size_t>::max() - digit) / 10)
                    throw invalid_argument("RLE length exceeds SIZE_MAX");
                length = length * 10 + digit;
                hasDigits = true;
            } else {
                if (!length) throw invalid_argument("Expected a positive RLE length");
                if (length > line.max_size() - total)
                    throw length_error("Decoded line too long");
                total += length;
                runs.emplace_back(c, length);
                length = 0;
                hasDigits = false;
            }
        }
        if (hasDigits) throw invalid_argument("Missing character after RLE length");
        result.push_back(move(runs));
    }
    return result;
}

void writeRuns(const string& path, const vector<vector<Run>>& lines) {
    ofstream file(path);
    file.exceptions(ios::failbit | ios::badbit);
    for (size_t i = 0; i < lines.size(); i++) {
        for (size_t j = 0; j < lines[i].size(); j++) {
            file << lines[i][j].length << lines[i][j].value;
        }
        file << '\n';
    }
    file.close();
}
