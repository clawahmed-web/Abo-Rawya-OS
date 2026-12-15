#include <efi.h>
#include <efilib.h>
static void finish(UINT32 code) {
    __asm__ volatile("outl %0,%1"::"a"(code),"Nd"((UINT16)0xf4));
}
EFI_STATUS efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *st) {
    InitializeLib(image, st);
    EFI_LOADED_IMAGE *loaded = NULL;
    EFI_GUID guid = LOADED_IMAGE_PROTOCOL;
    EFI_STATUS status = uefi_call_wrapper(BS->HandleProtocol,3,image,&guid,(VOID **)&loaded);
    if (EFI_ERROR(status)) { finish(0x30); return status; }
    UINT8 secure=0, setup=1;
    UINTN n=1;
    EFI_GUID global = EFI_GLOBAL_VARIABLE;
    status=uefi_call_wrapper(RT->GetVariable,5,L"SecureBoot",&global,NULL,&n,&secure);
    if (EFI_ERROR(status) || secure!=1) { finish(0x36); return EFI_ABORTED; }
    n=1;
    status=uefi_call_wrapper(RT->GetVariable,5,L"SetupMode",&global,NULL,&n,&setup);
    if (EFI_ERROR(status) || setup!=0) { finish(0x36); return EFI_ABORTED; }
    EFI_DEVICE_PATH *control=FileDevicePath(loaded->DeviceHandle,L"\\EFI\\BOOT\\SIGNED.EFI");
    EFI_HANDLE positive=NULL;
    if (!control) { finish(0x37); return EFI_ABORTED; }
    status=uefi_call_wrapper(BS->LoadImage,6,FALSE,image,control,NULL,0,&positive);
    if (EFI_ERROR(status)) { finish(0x37); return status; }
    EFI_DEVICE_PATH *path = FileDevicePath(loaded->DeviceHandle,L"\\EFI\\BOOT\\UNSIGNED.EFI");
    if (!path) { finish(0x31); return EFI_OUT_OF_RESOURCES; }
    EFI_HANDLE child = NULL;
    status = uefi_call_wrapper(BS->LoadImage,6,FALSE,image,path,NULL,0,&child);
    if (status == EFI_SECURITY_VIOLATION) finish(0x2b);
    else if (status == EFI_ACCESS_DENIED) finish(0x32);
    else if (status == EFI_NOT_FOUND) finish(0x33);
    else if (status == EFI_SUCCESS) finish(0x34);
    else finish(0x35);
    return status;
}
