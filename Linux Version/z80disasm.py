"""Z80 Disassembler for the Southern Cross SBC."""

def disassemble_one(mem, addr):
    op = mem.read(addr)
    
    # Instruções de 1 byte
    simple = {
        0x00: "NOP", 0x07: "RLCA", 0x0F: "RRCA", 0x17: "RLA", 0x1F: "RRA",
        0x27: "DAA", 0x2F: "CPL", 0x37: "SCF", 0x3F: "CCF", 0x76: "HALT",
        0xC9: "RET", 0xE3: "EX (SP),HL", 0xE9: "JP (HL)", 0xEB: "EX DE,HL",
        0xF3: "DI", 0xF9: "LD SP,HL", 0xFB: "EI", 0xD9: "EXX"
    }
    if op in simple:
        return 1, simple[op]

    # Instruções de 2 bytes (immediate)
    simple_2byte = {
        0x06: "LD B,", 0x0E: "LD C,", 0x16: "LD D,", 0x1E: "LD E,",
        0x26: "LD H,", 0x2E: "LD L,", 0x36: "LD (HL),", 0x3E: "LD A,",
        0xC6: "ADD A,", 0xCE: "ADC A,", 0xD6: "SUB ", 0xDE: "SBC A,",
        0xE6: "AND ", 0xEE: "XOR ", 0xF6: "OR ", 0xFE: "CP ",
        0xDB: "IN A,(", 0xD3: "OUT ("
    }
    if op in simple_2byte:
        n = mem.read(addr+1)
        if op == 0xDB: return 2, f"IN A, ({n:02X}h)"
        if op == 0xD3: return 2, f"OUT ({n:02X}h), A"
        if op == 0x36: return 2, f"LD (HL), {n:02X}h"
        return 2, f"{simple_2byte[op]} {n:02X}h"

    # Instruções de 3 bytes (endereço)
    simple_3byte = {
        0xC3: "JP ", 0xCD: "CALL ",
        0x01: "LD BC,", 0x11: "LD DE,", 0x21: "LD HL,", 0x31: "LD SP,",
        0x02: "LD (BC),A", 0x12: "LD (DE),A", 0x0A: "LD A,(BC)", 0x1A: "LD A,(DE)",
        0x32: "LD (", 0x3A: "LD A,(",
        0x22: "LD (", 0x2A: "LD HL,("
    }
    if op in simple_3byte:
        lo = mem.read(addr+1); hi = mem.read(addr+2)
        target = lo | (hi << 8)
        if op == 0x02 or op == 0x12 or op == 0x0A or op == 0x1A: return 1, simple_3byte[op] # na verdade são 1 byte, mas coloquei no dict errado. Vou tratar antes.
        if op == 0x32: return 3, f"LD ({target:04X}h), A"
        if op == 0x3A: return 3, f"LD A, ({target:04X}h)"
        if op == 0x22: return 3, f"LD ({target:04X}h), HL"
        if op == 0x2A: return 3, f"LD HL, ({target:04X}h)"
        return 3, f"{simple_3byte[op]} {target:04X}h"

    # 0x02, 0x12, 0x0A, 0x1A são de 1 byte
    if op == 0x02: return 1, "LD (BC), A"
    if op == 0x12: return 1, "LD (DE), A"
    if op == 0x0A: return 1, "LD A, (BC)"
    if op == 0x1A: return 1, "LD A, (DE)"

    # Jump relative
    if op in (0x18, 0x20, 0x28, 0x30, 0x38, 0x10):
        d = mem.read(addr+1)
        if d & 0x80: d -= 256
        target = (addr + 2 + d) & 0xFFFF
        names = {0x18: "JR ", 0x20: "JR NZ,", 0x28: "JR Z,", 0x30: "JR NC,", 0x38: "JR C,", 0x10: "DJNZ "}
        return 2, f"{names[op]} {target:04X}h"

    # JP / CALL condicionais
    if (op & 0xC7) == 0xC2 or (op & 0xC7) == 0xC4:
        lo = mem.read(addr+1); hi = mem.read(addr+2)
        target = lo | (hi << 8)
        conds = ["NZ", "Z", "NC", "C", "PO", "PE", "P", "M"]
        mnem = "JP" if (op & 0xC7) == 0xC2 else "CALL"
        return 3, f"{mnem} {conds[(op >> 3) & 7]}, {target:04X}h"

    # RST
    if (op & 0xC7) == 0xC7:
        return 1, f"RST {op & 0x38:02X}h"

    # LD r, r'
    regs = ["B", "C", "D", "E", "H", "L", "(HL)", "A"]
    if 0x40 <= op < 0x80:
        if op == 0x76: return 1, "HALT"
        dest = regs[(op >> 3) & 7]
        src = regs[op & 7]
        return 1, f"LD {dest},{src}"

    # INC/DEC r
    if (op & 0xC7) == 0x04: return 1, f"INC {regs[(op >> 3) & 7]}"
    if (op & 0xC7) == 0x05: return 1, f"DEC {regs[(op >> 3) & 7]}"

    # INC/DEC rp
    rps = ["BC", "DE", "HL", "SP"]
    if (op & 0xCF) == 0x03: return 1, f"INC {rps[(op >> 4) & 3]}"
    if (op & 0xCF) == 0x0B: return 1, f"DEC {rps[(op >> 4) & 3]}"

    # ALU A, r
    if 0x80 <= op < 0xC0:
        alu_ops = ["ADD A,", "ADC A,", "SUB ", "SBC A,", "AND ", "XOR ", "OR ", "CP "]
        return 1, f"{alu_ops[(op >> 3) & 7]}{regs[op & 7]}"

    # ADD HL, rp
    if (op & 0xCF) == 0x09:
        return 1, f"ADD HL,{rps[(op >> 4) & 3]}"

    # PUSH/POP
    if (op & 0xCF) == 0xC5: return 1, f"PUSH {rps[(op >> 4) & 3]}"
    if (op & 0xCF) == 0xC1: return 1, f"POP {rps[(op >> 4) & 3]}"

    # RET cc
    if (op & 0xC7) == 0xC0:
        conds = ["NZ", "Z", "NC", "C", "PO", "PE", "P", "M"]
        return 1, f"RET {conds[(op >> 3) & 7]}"

    # Desconhecido
    return 1, f"DB {op:02X}h"


def disassemble_range(mem, start, length):
    lines = []
    addr = start
    end = (start + length) & 0xFFFF
    while addr < end:
        size, mnemonic = disassemble_one(mem, addr)
        b_str = ""
        for i in range(size):
            b_str += f"{mem.read(addr+i):02X} "
        lines.append(f"{addr:04X}: {b_str:<9} {mnemonic}")
        addr += size
        if addr == 0x0000: break
    return lines