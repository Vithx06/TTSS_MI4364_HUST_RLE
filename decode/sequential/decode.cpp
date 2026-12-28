#include "decode.hpp"

using namespace std;

string decode(const vector<Run>& runs) {
    size_t n = 0;
    for (const Run& run : runs) {
        n += run.length;
    }

    string output;
    output.reserve(n);
    for (const Run& run : runs) {
        output.append(run.length, run.value);
    }
    return output;
}
