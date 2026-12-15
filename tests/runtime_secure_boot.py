"""Real QEMU TCG firmware smoke test; not proof of signature enforcement."""
import json, pathlib, shutil, socket, subprocess, tempfile, time
from contextlib import ExitStack

out=pathlib.Path("runtime-evidence")
out.mkdir(exist_ok=True)
def wait_socket(path,proc):
    for _ in range(100):
        if proc.poll() is not None:raise RuntimeError("Emulator exited")
        if path.exists():return
        time.sleep(.1)
    raise RuntimeError("Socket timeout")
def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
    p=pathlib.Path(tmp)
    (p/"state").mkdir()
    code=pathlib.Path("/usr/share/OVMF/OVMF_CODE_4M.secboot.fd")
    template=pathlib.Path("/usr/share/OVMF/OVMF_VARS_4M.ms.fd")
    shutil.copyfile(template,p/"vars.fd")
    tlog=stack.enter_context((out/"swtpm.log").open("w"))
    tpm=subprocess.Popen(["swtpm","socket","--tpm2","--tpmstate",f"dir={p/'state'}","--ctrl",f"type=unixio,path={p/'tpm.sock'}"],stdout=tlog,stderr=tlog)
    stack.callback(stop,tpm)
    wait_socket(p/"tpm.sock",tpm)
    qlog=stack.enter_context((out/"qemu.log").open("w"))
    qemu=subprocess.Popen(["qemu-system-x86_64","-machine","q35,smm=on,accel=tcg","-m","1024","-global","driver=cfi.pflash01,property=secure,value=on","-drive",f"if=pflash,format=raw,readonly=on,file={code}","-drive",f"if=pflash,format=raw,file={p/'vars.fd'}","-chardev",f"socket,id=chrtpm,path={p/'tpm.sock'}","-tpmdev","emulator,id=tpm0,chardev=chrtpm","-device","tpm-crb,tpmdev=tpm0","-display","none","-serial",f"file:{out/'serial.log'}","-qmp",f"unix:{p/'qmp.sock'},server=on,wait=off"],stdout=qlog,stderr=qlog)
    stack.callback(stop,qemu)
    wait_socket(p/"qmp.sock",qemu)
    s=stack.enter_context(socket.socket(socket.AF_UNIX))
    s.settimeout(10);s.connect(str(p/"qmp.sock"))
    stream=stack.enter_context(s.makefile("rwb"))
    greeting=json.loads(stream.readline())
    def cmd(name,args=None):
        request={"execute":name,"id":name}
        if args is not None:request["arguments"]=args
        stream.write((json.dumps(request)+"\n").encode());stream.flush()
        while True:
            reply=json.loads(stream.readline())
            if reply.get("id")==name:
                if "error" in reply:raise RuntimeError(str(reply))
                return reply["return"]
    cmd("qmp_capabilities")
    time.sleep(30)
    status=cmd("query-status")
    devices=cmd("query-tpm")
    cmd("screendump",{"filename":str(out.resolve()/"firmware.ppm")})
    (out/"qmp.json").write_text(json.dumps({"greeting":greeting,"status":status,"tpm":devices,"limitations":"No signed/unsigned EFI payload tested; no Windows guest."},indent=2))
    assert status["running"],status
    assert any(x["model"]=="tpm-crb" and x["options"]["type"]=="emulator" for x in devices),devices
