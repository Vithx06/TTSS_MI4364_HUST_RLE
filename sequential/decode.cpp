#include "rle.hpp"

using namespace std;

string decode(const vector<Run>& runs) {
    string output;

    for (int i = 0; i < int(runs.size()); i++) {
        for (int j = 0; j < runs[i].length; j++) {
            output += runs[i].value;
        }
    }
    return output;
}

int main() {
    // Chỉ cần đổi đường dẫn tệp đầu vào, không cần đổi đường dẫn tệp đầu ra.
    string inputPath = "data/test_decode/TC10.txt";
    string outputPath = "data/output/decoded.txt";
    vector<vector<Run>> lines = readRuns(inputPath);
    vector<string> output;

    for (int i = 0; i < int(lines.size()); i++) {
        output.push_back(decode(lines[i]));
    }

    writeLines(outputPath, output);
    return 0;
}
