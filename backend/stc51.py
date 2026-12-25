"""Local macOS driver for the STC89C516RD+/LE516RD+ board."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
import signal
import subprocess
import sys
import time
from types import SimpleNamespace

RESOURCES = Path(__file__).resolve().parents[1] / "resources"
sys.path.insert(0, str(RESOURCES / "python-libs.zip"))
import serial
from serial.tools import list_ports
from intelhex import IntelHex
from stcgal.frontend import StcGal

CH340 = (0x1A86, 0x7523)
MCU_ID = 0xF110
# BSL 4.3C reserves the top of flash, leaving 61 KiB for firmware.
CODE_LIMIT = 61 * 1024
DEMO_HASH = "dd5ef840108eecfdb4a8f59a3163c80817f80c371f252b107829ca1ad0035928"


def devices():
    return [dict(port=p.device, location=p.location or "", serial=p.serial_number or "")
            for p in list_ports.comports() if (p.vid, p.pid) == CH340]


def checked_image(path):
    rom = IntelHex(str(path))
    if not rom.segments() or rom.minaddr() != 0 or rom.maxaddr() >= CODE_LIMIT:
        raise ValueError("固件须包含地址 0 的启动代码，且全部地址都在这块板子的 61 KiB 程序区内。")
    return rom


def project_plan(source):
    """Use only the nearest matching uVision target. Never run project commands."""
    for root in source.parents:
        if root in (Path.home(), Path(root.anchor)):
            break
        projects = sorted(p for p in root.iterdir()
                          if p.suffix.lower() in (".uvproj", ".uvprojx") and p.is_file())
        if not projects:
            continue
        matches = []
        for project in projects:
            try:
                tree = ET.parse(project)
            except ET.ParseError as exc:
                raise ValueError(f"无法解析 {project}：{exc}") from exc
            for target in tree.findall("./Targets/Target"):
                paths = []
                for group in target.findall("./Groups/Group"):
                    if group.findtext("GroupOption/CommonProperty/IncludeInBuild") == "0":
                        continue
                    for item in group.findall("./Files/File"):
                        if item.findtext("FileOption/CommonProperty/IncludeInBuild") == "0":
                            continue
                        name = item.findtext("FilePath", "").strip().replace("\\", "/")
                        if name and Path(name).suffix.lower() in (".c", ".c51", ".a51", ".asm", ".lib", ".obj"):
                            paths.append((root / name).resolve())
                if source in paths:
                    matches.append((project, target, list(dict.fromkeys(paths))))
        if len(matches) > 1:
            raise ValueError("当前文件属于多个 Keil 目标，无法唯一确定烧录内容。请保留一个匹配目标。")
        if not matches:
            break
        project, target, sources = matches[0]
        print(f"工程 {project.name} / {target.findtext('TargetName')}，共 {len(sources)} 个源文件")
        for path in sources:
            if path.suffix.lower() not in (".c", ".c51"):
                raise ValueError(f"不支持混合链接 Keil 汇编或库文件：{path}")
            if not path.is_file():
                raise ValueError(f"工程源文件不存在：{path}")
        controls = target.find("./TargetOption/Target51/C51/VariousControls")
        includes = []
        defines = []
        if controls is not None:
            for entry in controls.findtext("IncludePath", "").split(";"):
                entry = entry.strip().strip('"').replace("\\", "/")
                if entry:
                    directory = (root / entry).resolve()
                    if directory.is_dir():
                        includes.append(directory)
            for macro in re.split(r"[,;\s]+", controls.findtext("Define", "")):
                if macro:
                    if not re.fullmatch(r"[A-Za-z_]\w*(?:=[\w.+-]+)?", macro):
                        raise ValueError(f"请将复杂的 Keil 宏移至头文件：{macro}")
                    defines.append("-D" + macro)
        includes.extend([root, *(p.parent for p in sources)])
        return sources, list(dict.fromkeys(includes)), defines
    return [source], [source.parent], []


def build_c(compiler, source, output):
    sources, includes, defines = project_plan(source)
    flags = [compiler, "-mmcs51", "--model-small", "--out-fmt-ihx",
             "--code-size", str(CODE_LIMIT)]
    options = defines + [arg for directory in includes for arg in ("-I", str(directory))]
    # Keep generated assembly, objects and linker files out of the user's project.
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        objects = []
        for index, path in enumerate(sources):
            print(f"[{index + 1}/{len(sources)}] {path}")
            unit = path
            if path.suffix != ".c":
                unit = work / f"input{index}.c"
                unit.symlink_to(path)
            obj = work / f"unit{index}.rel"
            subprocess.run([*flags, "-c", "-I", str(path.parent), *options,
                            "-o", obj.name, unit], cwd=work, check=True)
            objects.append(obj.name)
        subprocess.run([*flags, "-o", "firmware.ihx", *objects], cwd=work, check=True)
        image = work / "firmware.ihx"
        checked_image(image)
        image.replace(output)


def compile_source(source, output):
    source = source.resolve(strict=True)
    if source.suffix.lower() == ".asm":
        subprocess.run([RESOURCES / "as31", "-Fhex", "-O" + str(output), source],
                       cwd=source.parent, check=True)
    elif source.suffix.lower() in (".c", ".c51"):
        candidates = [shutil.which("sdcc"), Path.home() / ".platformio/packages/toolchain-sdcc/bin/sdcc",
                      Path("/opt/homebrew/bin/sdcc"), Path("/usr/local/bin/sdcc")]
        compiler = next((p for p in candidates if p and os.access(p, os.X_OK)), None)
        if not compiler:
            raise ValueError("未找到 SDCC。请安装 SDCC，或安装 PlatformIO 的 toolchain-sdcc。")
        build_c(compiler, source, output)
    else:
        raise ValueError("请选择 AS31 汇编 .asm 或 SDCC .c、.c51。")
    rom = checked_image(output)
    print(f"编译成功，程序含 {len(rom.addresses())} 字节。")


class SyncTimeout(Exception):
    pass


def timeout_handler(_signal, _frame):
    raise SyncTimeout()


def connect(protocol, selected):
    # Only rescan while waiting for ISP. Never restart erase/program on a disconnect.
    deadline = time.monotonic() + 75
    modes = iter(("rts", "dtr"))
    signal.signal(signal.SIGALRM, timeout_handler)
    print("等待下载模式。可保持 USB 连接，用板上电源开关关、开一次。", flush=True)
    while time.monotonic() < deadline:
        def same_device(p):
            if selected["serial"] and p["serial"] != selected["serial"]:
                return False
            if selected["location"]:
                return p["location"] == selected["location"]
            return p["port"] == selected["port"]
        found = [p for p in devices() if same_device(p)]
        if len(found) != 1:
            time.sleep(.04)
            continue
        protocol.port = found[0]["port"]
        reset = next(modes, None)
        remaining = deadline - time.monotonic()
        signal.setitimer(signal.ITIMER_REAL, max(.01, min(8, remaining) if reset else remaining))
        try:
            protocol.connect(autoreset=bool(reset), resetpin=reset)
            return
        except (OSError, SyncTimeout):
            handle = getattr(protocol, "ser", None)
            if handle is not None:
                handle.close()
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    raise ValueError("未收到芯片的下载应答。检查供电、下载口和串口占用，再点击烧录。")


def verify_demo(port):
    data = bytearray()
    try:
        with serial.Serial(port, 2400, timeout=.4) as uart:
            end = time.monotonic() + 12
            while time.monotonic() < end:
                data.extend(uart.read(32))
                if data.count(b"HELLO 51\r\n") >= 2:
                    print("运行验证通过，串口连续收到两行 HELLO 51。")
                    return True
    except OSError as exc:
        print(f"串口回读失败：{exc}")
    return False


def upload(path, selected, lock_dir):
    rom = checked_image(path)
    rom.padding = 0
    is_demo = hashlib.sha256(rom.tobinstr()).hexdigest() == DEMO_HASH
    lock_key = hashlib.sha256((selected["location"] or selected["port"]).encode()).hexdigest()
    with (lock_dir / (lock_key + ".lock")).open("a") as lock, path.open("rb") as image:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("另一个窗口正在使用这块板子。")
        # Also request the pyserial POSIX lock for other cooperating serial clients.
        opts = SimpleNamespace(protocol="stc89", port=selected["port"], handshake=2400, baud=2400,
                               debug=False, option=[], code_image=image, eeprom_image=None)
        app = StcGal(opts)
        protocol = app.protocol
        try:
            connect(protocol, selected)
            protocol.ser.exclusive = True
            if protocol.mcu_magic != MCU_ID:
                raise ValueError(f"芯片 ID 是 {protocol.mcu_magic:04X}，与目标 F110 不符，已停止写入。")
            protocol.initialize()
            write_packet = protocol.write_packet

            def paced_write(*args, **kwargs):
                time.sleep(.06)
                return write_packet(*args, **kwargs)

            protocol.write_packet = paced_write
            app.program_mcu()
        finally:
            handle = getattr(protocol, "ser", None)
            if handle is not None and handle.is_open:
                handle.close()
        print("程序写入成功，各数据块校验通过。", flush=True)
        if is_demo and not verify_demo(protocol.port):
            print("写入已完成，12 秒内未确认 HELLO 51。")
            return 2
    return 0


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ports")
    build = commands.add_parser("build")
    build.add_argument("source", type=Path)
    build.add_argument("output", type=Path)
    flash = commands.add_parser("flash")
    flash.add_argument("image", type=Path)
    flash.add_argument("device", type=json.loads)
    flash.add_argument("lock_dir", type=Path)
    args = parser.parse_args()
    if args.command == "ports":
        print(json.dumps(devices()))
    elif args.command == "build":
        compile_source(args.source, args.output.resolve())
    else:
        return upload(args.image, args.device, args.lock_dir)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as exc:
        print(f"编译或链接失败（退出码 {exc.returncode}），请查看上方工具输出。", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"错误：{exc}", file=sys.stderr)
        sys.exit(1)
