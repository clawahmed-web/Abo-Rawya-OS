#include <efi.h>
#include <efilib.h>
EFI_STATUS efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *st) {
    InitializeLib(image, st);
    EFI_LOADED_IMAGE *loaded = NULL;
    EFI_GUID guid = LOADED_IMAGE_PROTOCOL;
    EFI_STATUS status = uefi_call_wrapper(BS->HandleProtocol,3,image,&guid,(VOID **)&loaded);
    if (EFI_ERROR(status)) return status;
    EFI_DEVICE_PATH *path = FileDevicePath(loaded->DeviceHandle,L"\\EFI\\BOOT\\UNSIGNED.EFI");
    if (!path) return EFI_OUT_OF_RESOURCES;
    EFI_HANDLE child = NULL;
    status = uefi_call_wrapper(BS->LoadImage,6,FALSE,image,path,NULL,0,&child);
    if (status == EFI_SECURITY_VIOLATION) {
        __asm__ volatile("outl %0,%1"::"a"(0x2b),"Nd"((UINT16)0xf4));
    }
    return status;
}
