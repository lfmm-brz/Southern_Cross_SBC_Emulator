"""Ponto de entrada do emulador Southern Cross SBC."""
import sys
from sbc import SBC
from gui import GUI


def load_rom(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:1] == b':':
        rom = bytearray(0x2000)
        for line in data.decode('ascii').splitlines():
            line = line.strip()
            if not line.startswith(':'):
                continue
            n = int(line[1:3], 16)
            addr = int(line[3:7], 16)
            typ = int(line[7:9], 16)
            if typ == 0:
                payload = bytes.fromhex(line[9:9 + n * 2])
                for i, b in enumerate(payload):
                    if addr + i < 0x2000:
                        rom[addr + i] = b
        return bytes(rom)
    return data[:0x2000]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = [a for a in sys.argv[1:] if a.startswith('--')]

    path = args[0] if args else "SCMonitorV18.hex"
    rom = load_rom(path)
    print(f"ROM carregada: {path} ({len(rom)} bytes)")

    enable_acia = "--no-acia" not in flags
    sbc = SBC(rom_data=rom, clock_hz=4_000_000, enable_acia=enable_acia)

    pty_bridge = None
    acia_pty = None
    if "--no-pty" not in flags:
        try:
            from pty_serial import PTYBridge
            pty_bridge = PTYBridge(sbc.serial)
            print()
            print(f"[PTY bit-bang] {pty_bridge.slave_name}")
            print(f"    picocom --nolock -b 4800 {pty_bridge.slave_name}")
            if enable_acia:
                acia_pty = PTYBridge(sbc.acia)
                print(f"[PTY ACIA]     {acia_pty.slave_name}")
                print(f"    picocom --nolock -b 4800 {acia_pty.slave_name}")
            print()
        except Exception as e:
            print(f"[PTY] Desabilitado: {e}")

    gui = GUI(sbc, pty_bridge=pty_bridge, acia_pty=acia_pty)
    try:
        gui.run()
    finally:
        if pty_bridge:
            pty_bridge.stop()
        if acia_pty:
            acia_pty.stop()


if __name__ == "__main__":
    main()