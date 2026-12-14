#include <stdio.h>
#include <windows.h>
int main(void) {
    SYSTEM_INFO info;
    GetSystemInfo(&info);
    if (info.wProcessorArchitecture != PROCESSOR_ARCHITECTURE_AMD64) return 2;
    puts("RAWYA_WINDOWS_X64_READY");
    return 0;
}
