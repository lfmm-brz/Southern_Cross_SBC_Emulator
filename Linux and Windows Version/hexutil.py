"""Utilidades para Intel HEX."""


def parse_intel_hex(text):
    """Retorna (start_addr, bytes). Lacunas preenchidas com 0xFF."""
    records = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith(':'):
            continue
        try:
            n = int(line[1:3], 16)
            addr = int(line[3:7], 16)
            typ = int(line[7:9], 16)
        except ValueError:
            continue
        if typ == 1:
            break
        if typ == 0:
            try:
                payload = bytes.fromhex(line[9:9 + n * 2])
            except ValueError:
                continue
            records.append((addr, payload))
    if not records:
        return 0, b''
    records.sort()
    start = records[0][0]
    end = max(a + len(d) for a, d in records)
    buf = bytearray([0xFF] * (end - start))
    for addr, payload in records:
        for i, b in enumerate(payload):
            buf[addr - start + i] = b
    return start, bytes(buf)


def to_intel_hex(start_addr, data):
    """Gera Intel HEX, omitindo linhas totalmente zeradas."""
    lines = []
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        if all(b == 0 for b in chunk):
            continue
        addr = start_addr + offset
        rec = [len(chunk), (addr >> 8) & 0xFF, addr & 0xFF, 0x00] + list(chunk)
        chk = (-sum(rec)) & 0xFF
        lines.append(':' + ''.join(f'{b:02X}' for b in rec) + f'{chk:02X}')
    lines.append(':00000001FF')
    return '\n'.join(lines) + '\n'