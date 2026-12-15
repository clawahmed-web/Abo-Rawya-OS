#include <efi.h>
#include <efilib.h>
EFI_STATUS efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *st) {
    InitializeLib(image, st);
    EFI_GUID guid = EFI_GLOBAL_VARIABLE;
    UINT8 secure=0, setup=1;
    UINTN n=1;
    EFI_STATUS a=uefi_call_wrapper(RT->GetVariable,5,L"SecureBoot",&guid,0,&n,&secure);
    n=1;
    EFI_STATUS b=uefi_call_wrapper(RT->GetVariable,5,L"SetupMode",&guid,0,&n,&setup);
    if (!EFI_ERROR(a) && !EFI_ERROR(b) && secure==1 && setup==0) {
        __asm__ volatile("outl %0,%1"::"a"(0x2a),"Nd"((UINT16)0xf4));
    }
    return EFI_SUCCESS;
}
