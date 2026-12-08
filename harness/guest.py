"""Install a fresh, input-bound ELF in a copy of the PCP OS session disk and boot it."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "work"
BASE = WORK / "uefi-research"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify(coefficients, divisor, packets, out):
    if not 1 <= len(coefficients) <= 5 or any(type(c) is not int or abs(c)>1000 for c in coefficients):
        raise ValueError("Unsupported polynomial")
    if type(divisor) is not int or not 2 <= divisor <= 9:
        raise ValueError("Unsupported divisor")
    if not 1 <= len(packets) <= 9 or any(type(m) is not int or not 2 <= m <= 9 or
                                type(w) is not int or not -1 <= w <= 9 for m, w in packets):
        raise ValueError("Packet outside supported checker grammar")
    payload = json.dumps(dict(coefficients=coefficients,divisor=divisor,packets=packets), separators=(",", ":")).encode()
    key = digest(payload)
    (out / "packet.json").write_bytes(payload)
    rows = ",".join("{%d,%d}" % (m,w) for m,w in packets)
    (out / "packet.h").write_text(f'#define PACKET_HASH "{key}"\n'
                                  f'#define CASES {len(packets)}\n#define DEGREE {len(coefficients)-1}\n'
                                  f'static volatile const int divisor={divisor};\n'
                                  f'static volatile const int coeff[]={{{",".join(map(str,coefficients))}}};\n'
                                  f'static volatile const int packets[CASES][2]={{{rows}}};\n')
    clang = Path.home() / ".elan/toolchains/leanprover--lean4---v4.19.0/bin/clang.exe"
    linker = BASE / "compiler/ziglang/zig.exe"
    obj, elf = out/"check.o", out/"FPCHECK.ELF"
    subprocess.run([clang, "-target","x86_64-unknown-none-elf","-O2","-ffreestanding",
                    "-fno-stack-protector","-fno-pic","-mcmodel=large","-mno-red-zone",
                    "-I",out,"-c",HERE/"check.c","-o",obj],check=True)
    subprocess.run([linker,"ld.lld","-static","-T",BASE/"guest.ld","--build-id=none",
                    "-o",elf,obj],check=True)
    sys.path[:0] = [str(BASE/"legacy-setuptools"), str(BASE/"dependencies")]
    from pyfatfs.PyFatFS import PyFatFS
    parent = (WORK/"uefi-zg1/pcp-zg1-frames.raw").read_bytes()
    if digest(parent) != "98638ce3759abee1bbda9fe835a22289dc3c9a8cff8ad1bd1d450c32d37d2c2a":
        raise ValueError("Unexpected PCP OS base image")
    start, sectors = struct.unpack_from("<II",parent,454)
    if (start+sectors)*512 != len(parent):
        raise ValueError("Unexpected partition geometry")
    with tempfile.TemporaryDirectory(dir=out) as temp:
        fat, disk = Path(temp)/"esp.fat", Path(temp)/"guest.raw"
        fat.write_bytes(parent[start*512:])
        with PyFatFS(str(fat),preserve_case=True) as fs:
            cfg=fs.readtext("/EFI/BOOT/GRUB.CFG")
            if cfg.count("auto=ZG1Frames")!=1 or cfg.count("module /PCPOS/SHEAR.ELF")!=1:
                raise ValueError("Unknown boot profile")
            fs.writebytes("/PCPOS/FPCHECK.ELF",elf.read_bytes())
            fs.writetext("/EFI/BOOT/GRUB.CFG",cfg.replace("auto=ZG1Frames","auto=FPCheck")
                         .replace("module /PCPOS/SHEAR.ELF","module /PCPOS/FPCHECK.ELF FPCheck\nmodule /PCPOS/SHEAR.ELF"))
        disk.write_bytes(parent[:start*512]+fat.read_bytes())
        # Reuse the tested machine configuration; substitute only per-run paths.
        profile=json.loads((WORK/"uefi-register-read/replay-01/boot.json").read_text())
        args=profile["command"].copy()
        vars_path=Path(temp)/"vars.fd"
        shutil.copyfile(WORK/"firmware-vars.fd",vars_path)
        serial=out/"guest-serial.log"
        for i,arg in enumerate(args):
            if arg.startswith("if=pflash,unit=1,"): args[i]="if=pflash,unit=1,format=raw,file="+str(vars_path)
            if arg.startswith("if=ide,"): args[i]="if=ide,media=disk,format=raw,snapshot=on,file="+str(disk)
        import uuid
        args[args.index("-uuid")+1]=str(uuid.uuid4())
        args[args.index("-name")+1]="First Proof ACR checker"
        args[args.index("-serial")+1]="file:"+str(serial)
        with (out/"qemu.log").open("wb") as log:
            subprocess.run(args,stdout=log,stderr=log,timeout=100,check=True,
                           creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        raw=serial.read_bytes()
        transcript=raw.decode("utf8",errors="replace")
        if not all(s in transcript for s in ("FPCheck ended DONE: exit 0","ALL SELF-TESTS PASS","1920x1080")):
            raise ValueError("Guest exit, display or kernel check missing")
        line, = re.findall(r"^FIRST_PROOF "+key+r" ([^\r\n]+)",transcript,re.M)
        pattern=r"case=(\d) bad=([0-9-]) objection=(none|upheld|dismissed) decision=(accept|abstain)"
        results=re.findall(pattern,line)
        if [r[0] for r in results]!=list(map(str,range(len(packets)))):
            raise ValueError("Incomplete guest results")
        receipt=dict(packet_sha256=key,elf_sha256=digest(elf.read_bytes()),disk_sha256=digest(disk.read_bytes()),
                     serial_sha256=digest(raw),kernel_register_head=re.findall(r"kernel register: \d+ events, head ([0-9a-f]{64})",transcript)[-1],
                     results=results)
        (out/"guest-receipt.json").write_text(json.dumps(receipt,indent=2))
        return results
