#include "decode.hpp"
#include "file_io.hpp"
#include <iostream>

using namespace std;

int main(int argc, char* argv[]) try {
    if (argc != 3) {
        cerr << "Usage: decode <input> <output>\n";
        return 1;
    }
    vector<vector<Run>> lines = readRuns(argv[1]);
    vector<string> output;
    output.reserve(lines.size());
    for (const auto& runs : lines) {
        output.push_back(decode(runs));
    }
    writeLines(argv[2], output);
    return 0;
} catch (const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
