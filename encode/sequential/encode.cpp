#include "encode.hpp"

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
