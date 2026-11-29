/* Original MIT native regression for hostile VERSIONINFO count/offset boundaries. */
#include "moreinfo.c"
#include <limits.h>
int main(void) {
    wchar_t block[4] = {L'x', 0, L'y', L'z'};
    if (!valid_wide_result(block, sizeof(block), block, 2)) return 1;
    if (valid_wide_result(block, sizeof(block), block, UINT_MAX)) return 2;
    if (valid_wide_result(block, sizeof(block), block + 4, 1)) return 3;
    if (valid_wide_result(block, sizeof(block), block + 2, 2)) return 4;
    puts("MOREINFO_BOUNDS_OK cases=4"); return 0;
}
