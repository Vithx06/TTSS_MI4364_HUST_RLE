#include "rle.hpp"

using namespace std;

vector<Run> encode(const string& input) {
    vector<Run> runs;

    for (int i = 0; i < int(input.size()); i++) {
        int length = 1;

        // Đếm các ký tự giống nhau liên tiếp.
        while (i + 1 < int(input.size()) && input[i] == input[i + 1]) {
            length++;
            i++;
        }

        runs.push_back({input[i], length});
    }
    return runs;
}

int main() {
    // Chỉ cần đổi đường dẫn tệp đầu vào, không cần đổi đường dẫn tệp đầu ra.
    string inputPath = "data/test_encode/TC10.txt";
    string outputPath = "data/output/encoded.txt";
    vector<string> lines = readLines(inputPath);
    vector<vector<Run>> output;

    for (int i = 0; i < int(lines.size()); i++) {
        output.push_back(encode(lines[i]));
    }

    writeRuns(outputPath, output);
    return 0;
}
