#include "decode.hpp"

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
