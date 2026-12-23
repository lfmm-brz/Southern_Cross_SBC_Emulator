"""Emulador Z80 compacto, com suporte a IX/IY nos opcodes usados pelo SCMON."""

CF, NF, PF, HF, ZF, SF = 0x01, 0x02, 0x04, 0x10, 0x40, 0x80

_PAR = [PF if bin(i).count('1') % 2 == 0 else 0 for i in range(256)]
_SZP = [(ZF if i == 0 else 0) | (SF if i & 0x80 else 0) | _PAR[i] | (i & 0x28)
        for i in range(256)]


class Z80:
    def __init__(self, mem, io):
        self.mem, self.io = mem, io
        self.A = self.F = 0
        self.B = self.C = self.D = self.E = self.H = self.L = 0
        self.A2 = self.F2 = 0
        self.B2 = self.C2 = self.D2 = self.E2 = self.H2 = self.L2 = 0
        self.IX = self.IY = 0
        self.SP = 0xFFFF
        self.PC = 0
        self.I = self.R = 0
        self.IFF1 = self.IFF2 = 0
        self.IM = 0
        self.halted = False
        self._idx = 0          # 0=HL, 1=IX, 2=IY
        self._idx_addr = 0

    def rd(self, a):  return self.mem.read(a & 0xFFFF)
    def wr(self, a, v): self.mem.write(a & 0xFFFF, v & 0xFF)

    def fetch(self):
        v = self.rd(self.PC)
        self.PC = (self.PC + 1) & 0xFFFF
        return v

    def fetch16(self):
        lo = self.fetch()
        return lo | (self.fetch() << 8)

    def rd16(self, a): return self.rd(a) | (self.rd((a + 1) & 0xFFFF) << 8)

    def wr16(self, a, v):
        self.wr(a, v & 0xFF)
        self.wr((a + 1) & 0xFFFF, (v >> 8) & 0xFF)

    def push(self, v):
        self.SP = (self.SP - 1) & 0xFFFF
        self.wr(self.SP, (v >> 8) & 0xFF)
        self.SP = (self.SP - 1) & 0xFFFF
        self.wr(self.SP, v & 0xFF)

    def pop(self):
        lo = self.rd(self.SP); self.SP = (self.SP + 1) & 0xFFFF
        hi = self.rd(self.SP); self.SP = (self.SP + 1) & 0xFFFF
        return lo | (hi << 8)

    # ---- pares ----
    @property
    def BC(self): return (self.B << 8) | self.C
    @BC.setter
    def BC(self, v): self.B, self.C = (v >> 8) & 0xFF, v & 0xFF
    @property
    def DE(self): return (self.D << 8) | self.E
    @DE.setter
    def DE(self, v): self.D, self.E = (v >> 8) & 0xFF, v & 0xFF
    @property
    def HL(self): return (self.H << 8) | self.L
    @HL.setter
    def HL(self, v): self.H, self.L = (v >> 8) & 0xFF, v & 0xFF
    @property
    def AF(self): return (self.A << 8) | self.F
    @AF.setter
    def AF(self, v): self.A, self.F = (v >> 8) & 0xFF, v & 0xFF

    # ---- helpers de IX/IY (fix principal) ----
    def get_hl_idx(self):
        if self._idx == 1: return self.IX
        if self._idx == 2: return self.IY
        return self.HL

    def set_hl_idx(self, v):
        v &= 0xFFFF
        if self._idx == 1: self.IX = v
        elif self._idx == 2: self.IY = v
        else: self.HL = v

    def get_rp(self, n):
        if n == 2: return self.get_hl_idx()
        return [self.BC, self.DE, self.HL, self.SP][n]

    def set_rp(self, n, v):
        v &= 0xFFFF
        if n == 2: self.set_hl_idx(v)
        elif n == 0: self.BC = v
        elif n == 1: self.DE = v
        else: self.SP = v

    def get_rp2(self, n):
        return [self.BC, self.DE, self.HL, self.AF][n]

    def set_rp2(self, n, v):
        v &= 0xFFFF
        if n == 0: self.BC = v
        elif n == 1: self.DE = v
        elif n == 2: self.HL = v
        else: self.AF = v

    # ---- registradores 8-bit ----
    def get_r(self, n):
        if n == 0: return self.B
        if n == 1: return self.C
        if n == 2: return self.D
        if n == 3: return self.E
        if n == 4:
            if self._idx == 0: return self.H
            v = self.IX if self._idx == 1 else self.IY
            return (v >> 8) & 0xFF
        if n == 5:
            if self._idx == 0: return self.L
            v = self.IX if self._idx == 1 else self.IY
            return v & 0xFF
        if n == 6:
            return self.rd(self.HL if self._idx == 0 else self._idx_addr)
        return self.A

    def set_r(self, n, v):
        v &= 0xFF
        if n == 0: self.B = v
        elif n == 1: self.C = v
        elif n == 2: self.D = v
        elif n == 3: self.E = v
        elif n == 4:
            if self._idx == 0: self.H = v
            elif self._idx == 1: self.IX = (self.IX & 0xFF) | (v << 8)
            else: self.IY = (self.IY & 0xFF) | (v << 8)
        elif n == 5:
            if self._idx == 0: self.L = v
            elif self._idx == 1: self.IX = (self.IX & 0xFF00) | v
            else: self.IY = (self.IY & 0xFF00) | v
        elif n == 6:
            self.wr(self.HL if self._idx == 0 else self._idx_addr, v)
        else:
            self.A = v

    # ---- ALU ----
    def add(self, a, b, c=0):
        r = a + b + c
        f = 0
        if r > 0xFF: f |= CF
        r &= 0xFF
        if r == 0: f |= ZF
        if r & 0x80: f |= SF
        if ((a & 0xF) + (b & 0xF) + c) > 0xF: f |= HF
        if ((a ^ b ^ 0x80) & (a ^ r) & 0x80): f |= PF
        f |= r & 0x28
        self.F = f
        return r

    def sub(self, a, b, c=0, cp=False):
        r = a - b - c
        f = NF
        if r < 0: f |= CF
        r &= 0xFF
        if r == 0: f |= ZF
        if r & 0x80: f |= SF
        if ((a & 0xF) - (b & 0xF) - c) < 0: f |= HF
        if ((a ^ b) & (a ^ r) & 0x80): f |= PF
        f |= (b if cp else r) & 0x28
        self.F = f
        return r

    def alu(self, op, b):
        a = self.A
        if op == 0: self.A = self.add(a, b)
        elif op == 1: self.A = self.add(a, b, self.F & CF)
        elif op == 2: self.A = self.sub(a, b)
        elif op == 3: self.A = self.sub(a, b, self.F & CF)
        elif op == 4:
            r = a & b; self.F = HF | _SZP[r]; self.A = r
        elif op == 5:
            r = a ^ b; self.F = _SZP[r]; self.A = r
        elif op == 6:
            r = a | b; self.F = _SZP[r] & ~HF; self.A = r
        else: self.sub(a, b, 0, cp=True)

    def inc8(self, v):
        r = (v + 1) & 0xFF
        f = self.F & CF
        if r == 0: f |= ZF
        if r & 0x80: f |= SF
        if (v & 0xF) == 0xF: f |= HF
        if v == 0x7F: f |= PF
        f |= r & 0x28
        self.F = f
        return r

    def dec8(self, v):
        r = (v - 1) & 0xFF
        f = (self.F & CF) | NF
        if r == 0: f |= ZF
        if r & 0x80: f |= SF
        if (v & 0xF) == 0: f |= HF
        if v == 0x80: f |= PF
        f |= r & 0x28
        self.F = f
        return r

    def add16(self, a, b):
        r = a + b
        f = self.F & (SF | ZF | PF)
        if r > 0xFFFF: f |= CF
        if ((a & 0xFFF) + (b & 0xFFF)) > 0xFFF: f |= HF
        r &= 0xFFFF
        f |= (r >> 8) & 0x28
        self.F = f
        return r

    def cond(self, n):
        f = self.F
        return [not f & ZF, bool(f & ZF), not f & CF, bool(f & CF),
                not f & PF, bool(f & PF), not f & SF, bool(f & SF)][n]

    def rot(self, op, v):
        c = self.F & CF
        if op == 0: nc = (v >> 7) & 1; r = ((v << 1) | nc) & 0xFF
        elif op == 1: nc = v & 1; r = ((v >> 1) | (nc << 7)) & 0xFF
        elif op == 2: nc = (v >> 7) & 1; r = ((v << 1) | c) & 0xFF
        elif op == 3: nc = v & 1; r = ((v >> 1) | (c << 7)) & 0xFF
        elif op == 4: nc = (v >> 7) & 1; r = (v << 1) & 0xFF
        elif op == 5: nc = v & 1; r = (v >> 1) | (v & 0x80)
        elif op == 6: nc = (v >> 7) & 1; r = ((v << 1) | 1) & 0xFF
        else: nc = v & 1; r = (v >> 1) & 0xFF
        self.F = _SZP[r] | (CF if nc else 0)
        return r

    # ---- step principal ----
    def step(self):
        if self.halted:
            return 4
        self.R = (self.R + 1) & 0x7F
        op = self.fetch()
        return self._exec(op)

    def _exec(self, op):
        if op == 0xCB: return self._exec_cb()
        if op == 0xED: return self._exec_ed()
        if op in (0xDD, 0xFD): return self._exec_dd(1 if op == 0xDD else 2)
        return self._exec_main(op)

    def _exec_main(self, op):
        if 0x40 <= op < 0x80:
            if op == 0x76:
                self.halted = True
                return 4
            d = (op >> 3) & 7; s = op & 7
            self.set_r(d, self.get_r(s))
            return 7 if (d == 6 or s == 6) else 4
        if 0x80 <= op < 0xC0:
            s = op & 7
            self.alu((op >> 3) & 7, self.get_r(s))
            return 7 if s == 6 else 4

        # LD rp,nn  (com fix de IX/IY)
        if (op & 0xCF) == 0x01:
            self.set_rp((op >> 4) & 3, self.fetch16()); return 10
        # INC rp
        if (op & 0xCF) == 0x03:
            n = (op >> 4) & 3
            self.set_rp(n, (self.get_rp(n) + 1) & 0xFFFF); return 6
        # DEC rp
        if (op & 0xCF) == 0x0B:
            n = (op >> 4) & 3
            self.set_rp(n, (self.get_rp(n) - 1) & 0xFFFF); return 6
        # ADD HL,rp  (com fix)
        if (op & 0xCF) == 0x09:
            n = (op >> 4) & 3
            self.set_hl_idx(self.add16(self.get_hl_idx(), self.get_rp(n))); return 11
        # INC r
        if (op & 0xC7) == 0x04:
            n = (op >> 3) & 7
            self.set_r(n, self.inc8(self.get_r(n)))
            return 11 if n == 6 else 4
        # DEC r
        if (op & 0xC7) == 0x05:
            n = (op >> 3) & 7
            self.set_r(n, self.dec8(self.get_r(n)))
            return 11 if n == 6 else 4
        # LD r,n
        if (op & 0xC7) == 0x06:
            n = (op >> 3) & 7
            self.set_r(n, self.fetch())
            return 10 if n == 6 else 7
        # JR cc,e
        if (op & 0xE7) == 0x20:
            cc = (op >> 3) & 3
            d = self.fetch()
            if d & 0x80: d -= 256
            taken = [not self.F & ZF, bool(self.F & ZF),
                     not self.F & CF, bool(self.F & CF)][cc]
            if taken:
                self.PC = (self.PC + d) & 0xFFFF; return 12
            return 7
        # DJNZ
        if op == 0x10:
            d = self.fetch()
            if d & 0x80: d -= 256
            self.B = (self.B - 1) & 0xFF
            if self.B:
                self.PC = (self.PC + d) & 0xFFFF; return 13
            return 8
        # RST
        if (op & 0xC7) == 0xC7:
            self.push(self.PC); self.PC = op & 0x38; return 11
        # PUSH/POP
        if (op & 0xCF) == 0xC5:
            self.push(self.get_rp2((op >> 4) & 3)); return 11
        if (op & 0xCF) == 0xC1:
            self.set_rp2((op >> 4) & 3, self.pop()); return 10
        # RET cc
        if (op & 0xC7) == 0xC0:
            if self.cond((op >> 3) & 7):
                self.PC = self.pop(); return 11
            return 5
        # JP cc,nn
        if (op & 0xC7) == 0xC2:
            a = self.fetch16()
            if self.cond((op >> 3) & 7):
                self.PC = a
            return 10
        # CALL cc,nn
        if (op & 0xC7) == 0xC4:
            a = self.fetch16()
            if self.cond((op >> 3) & 7):
                self.push(self.PC); self.PC = a; return 17
            return 10

        if op == 0x00: return 4
        if op == 0x08:
            self.A, self.A2 = self.A2, self.A
            self.F, self.F2 = self.F2, self.F; return 4
        if op == 0x18:
            d = self.fetch()
            if d & 0x80: d -= 256
            self.PC = (self.PC + d) & 0xFFFF; return 12
        if op == 0x22:  # LD (nn),HL (fix: IX em DD)
            self.wr16(self.fetch16(), self.get_hl_idx()); return 16
        if op == 0x2A:  # LD HL,(nn)
            self.set_hl_idx(self.rd16(self.fetch16())); return 16
        if op == 0x29:  # ADD HL,HL (fix)
            self.set_hl_idx(self.add16(self.get_hl_idx(), self.get_hl_idx())); return 11
        if op == 0x32:
            self.wr(self.fetch16(), self.A); return 13
        if op == 0x3A:
            self.A = self.rd(self.fetch16()); return 13
        if op == 0x27: self._daa(); return 4
        if op == 0x2F:
            self.A ^= 0xFF
            self.F = (self.F & (SF | ZF | PF | CF)) | HF | NF | (self.A & 0x28); return 4
        if op == 0x37:
            self.F = (self.F & (SF | ZF | PF)) | CF | (self.A & 0x28); return 4
        if op == 0x3F:
            old_c = self.F & CF
            self.F = (self.F & (SF | ZF | PF)) | (HF if old_c else 0) | (0 if old_c else CF) | (self.A & 0x28)
            return 4
        if op == 0x07:
            c = (self.A >> 7) & 1
            self.A = ((self.A << 1) | c) & 0xFF
            self.F = (self.F & (SF | ZF | PF)) | (CF if c else 0) | (self.A & 0x28); return 4
        if op == 0x0F:
            c = self.A & 1
            self.A = ((self.A >> 1) | (c << 7)) & 0xFF
            self.F = (self.F & (SF | ZF | PF)) | (CF if c else 0) | (self.A & 0x28); return 4
        if op == 0x17:
            c = (self.A >> 7) & 1
            self.A = ((self.A << 1) | (self.F & CF)) & 0xFF
            self.F = (self.F & (SF | ZF | PF)) | (CF if c else 0) | (self.A & 0x28); return 4
        if op == 0x1F:
            c = self.A & 1
            self.A = ((self.A >> 1) | ((self.F & CF) << 7)) & 0xFF
            self.F = (self.F & (SF | ZF | PF)) | (CF if c else 0) | (self.A & 0x28); return 4
        if op == 0xE3:  # EX (SP),HL (fix)
            v = self.rd16(self.SP)
            self.wr16(self.SP, self.get_hl_idx())
            self.set_hl_idx(v); return 19
        if op == 0xE9:  # JP (HL) (fix)
            self.PC = self.get_hl_idx(); return 4
        if op == 0xEB:
            self.DE, self.HL = self.HL, self.DE; return 4
        if op == 0xF3:
            self.IFF1 = self.IFF2 = 0; return 4
        if op == 0xFB:
            self.IFF1 = self.IFF2 = 1; return 4
        if op == 0xF9:  # LD SP,HL (fix)
            self.SP = self.get_hl_idx(); return 6
        if op == 0xDB:
            self.A = self.io.read(self.fetch()); return 11
        if op == 0xD3:
            self.io.write(self.fetch(), self.A); return 11
        if op == 0xD9:
            self.B, self.B2 = self.B2, self.B
            self.C, self.C2 = self.C2, self.C
            self.D, self.D2 = self.D2, self.D
            self.E, self.E2 = self.E2, self.E
            self.H, self.H2 = self.H2, self.H
            self.L, self.L2 = self.L2, self.L; return 4
        if op == 0xC9:
            self.PC = self.pop(); return 10
        if op == 0xC3:
            self.PC = self.fetch16(); return 10
        if op == 0xCD:
            a = self.fetch16(); self.push(self.PC); self.PC = a; return 17
            
        # ---- LD (BC),A / LD (DE),A / LD A,(BC) / LD A,(DE) ----
        if op == 0x02: self.wr(self.BC, self.A); return 7
        if op == 0x12: self.wr(self.DE, self.A); return 7
        if op == 0x0A: self.A = self.rd(self.BC); return 7
        if op == 0x1A: self.A = self.rd(self.DE); return 7

        # ---- ALU n (immediate): ADD/ADC/SUB/SBC/AND/XOR/OR/CP n ----
        # Opcodes 0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE
        if (op & 0xC7) == 0xC6:
            alu_op = (op >> 3) & 7
            self.alu(alu_op, self.fetch())
            return 7

        # fallback
          
        return 4

    def _daa(self):
        a = self.A
        correction = 0
        carry = self.F & CF
        if (self.F & HF) or (a & 0xF) > 9:
            correction |= 0x06
        if carry or a > 0x99:
            correction |= 0x60
            carry = CF
        if self.F & NF:
            a = (a - correction) & 0xFF
        else:
            a = (a + correction) & 0xFF
        self.A = a
        f = (self.F & NF) | (_SZP[a] & ~(HF | CF))
        if correction & 0x06: f |= HF
        f |= carry
        self.F = f

    def _exec_cb(self):
        op = self.fetch()
        x = op >> 6; y = (op >> 3) & 7; z = op & 7
        if x == 0:
            self.set_r(z, self.rot(y, self.get_r(z)))
            return 15 if z == 6 else 8
        if x == 1:
            v = self.get_r(z)
            f = (self.F & CF) | HF
            if not (v & (1 << y)): f |= ZF | PF
            if y == 7 and v & 0x80: f |= SF
            f |= v & 0x28
            self.F = f
            return 12 if z == 6 else 8
        if x == 2:
            self.set_r(z, self.get_r(z) & ~(1 << y) & 0xFF)
            return 15 if z == 6 else 8
        self.set_r(z, self.get_r(z) | (1 << y))
        return 15 if z == 6 else 8

    def _exec_ed(self):
        op = self.fetch()
        if op == 0xB0:
            while True:
                self._ldi()
                if self.BC == 0 or not (self.F & PF): return 21
        if op == 0xB1:
            while True:
                self._cpi()
                if self.BC == 0 or self.F & ZF: return 21
        if op == 0xB2:
            self._ini()
            if self.B: self.PC = (self.PC - 2) & 0xFFFF
            return 21
        if op == 0xB3:
            self._outi()
            if self.B: self.PC = (self.PC - 2) & 0xFFFF
            return 21
        if op == 0xB8:
            while True:
                self._ldd()
                if self.BC == 0 or not (self.F & PF): return 21
        if op == 0xB9:
            while True:
                self._cpd()
                if self.BC == 0 or self.F & ZF: return 21
        if op == 0xBA:
            self._ind()
            if self.B: self.PC = (self.PC - 2) & 0xFFFF
            return 21
        if op == 0xBB:
            self._outd()
            if self.B: self.PC = (self.PC - 2) & 0xFFFF
            return 21
        if op == 0xA0: self._ldi(); return 16
        if op == 0xA1: self._cpi(); return 16
        if op == 0xA2: self._ini(); return 16
        if op == 0xA3: self._outi(); return 16
        if op == 0xA8: self._ldd(); return 16
        if op == 0xA9: self._cpd(); return 16
        if op == 0xAA: self._ind(); return 16
        if op == 0xAB: self._outd(); return 16
        if op == 0x42: return self._sbc_hl(self.BC)
        if op == 0x52: return self._sbc_hl(self.DE)
        if op == 0x62: return self._sbc_hl(self.HL)
        if op == 0x72: return self._sbc_hl(self.SP)
        if op == 0x4A: return self._adc_hl(self.BC)
        if op == 0x5A: return self._adc_hl(self.DE)
        if op == 0x6A: return self._adc_hl(self.HL)
        if op == 0x7A: return self._adc_hl(self.SP)
        if op == 0x43: self.wr16(self.fetch16(), self.BC); return 20
        if op == 0x53: self.wr16(self.fetch16(), self.DE); return 20
        if op == 0x63: self.wr16(self.fetch16(), self.HL); return 20
        if op == 0x73: self.wr16(self.fetch16(), self.SP); return 20
        if op == 0x4B: self.BC = self.rd16(self.fetch16()); return 20
        if op == 0x5B: self.DE = self.rd16(self.fetch16()); return 20
        if op == 0x6B: self.HL = self.rd16(self.fetch16()); return 20
        if op == 0x7B: self.SP = self.rd16(self.fetch16()); return 20
        if op == 0x44:
            a = self.A; self.A = 0; self.sub(0, a); self.A = (0 - a) & 0xFF; return 8
        if op == 0x45 or op == 0x4D:
            self.IFF1 = self.IFF2
            self.PC = self.pop(); return 14
        if op in (0x46, 0x4E, 0x66, 0x6E):
            self.IM = [0, 0, 1, 2][(op >> 3) & 3]; return 8
        if op == 0x47: self.I = self.A; return 9
        if op == 0x4F: self.R = self.A & 0x7F; return 9
        if op == 0x57:
            self.A = self.I
            self.F = (self.F & CF) | (PF if self.IFF2 else 0) | \
                     (ZF if self.I == 0 else 0) | (SF if self.I & 0x80 else 0)
            return 9
        if op == 0x5F:
            self.A = self.R
            self.F = (self.F & CF) | (PF if self.IFF2 else 0) | \
                     (ZF if self.R == 0 else 0) | (SF if self.R & 0x80 else 0)
            return 9
        if op in (0x40, 0x48, 0x50, 0x58, 0x60, 0x68, 0x70, 0x78):
            n = (op >> 3) & 7
            v = self.io.read(self.BC & 0xFFFF)
            if n != 6: self.set_r(n, v)
            self.F = (self.F & CF) | _SZP[v]
            return 12
        if op in (0x41, 0x49, 0x51, 0x59, 0x61, 0x69, 0x71, 0x79):
            n = (op >> 3) & 7
            self.io.write(self.BC & 0xFFFF, self.get_r(n) if n != 6 else 0)
            return 12
        if op == 0x67:
            a = self.A; m = self.rd(self.HL)
            self.wr(self.HL, ((a & 0xF) << 4) | (m >> 4))
            self.A = (a & 0xF0) | (m & 0xF)
            self.F = (self.F & CF) | _SZP[self.A]; return 18
        if op == 0x6F:
            a = self.A; m = self.rd(self.HL)
            self.wr(self.HL, ((m << 4) | (a & 0xF)) & 0xFF)
            self.A = (a & 0xF0) | (m >> 4)
            self.F = (self.F & CF) | _SZP[self.A]; return 18
        return 8

    def _sbc_hl(self, v):
        c = self.F & CF
        self.HL = self.sub16(self.HL, v, c); return 15

    def _adc_hl(self, v):
        c = self.F & CF
        self.HL = self.add16_c(self.HL, v, c); return 15

    def sub16(self, a, b, c):
        r = a - b - c
        f = NF
        if r < 0: f |= CF
        r &= 0xFFFF
        if r == 0: f |= ZF
        if r & 0x8000: f |= SF
        if ((a & 0xFFF) - (b & 0xFFF) - c) < 0: f |= HF
        if ((a ^ b) & (a ^ r) & 0x8000): f |= PF
        f |= (r >> 8) & 0x28
        self.F = f
        return r

    def add16_c(self, a, b, c):
        r = a + b + c
        f = 0
        if r > 0xFFFF: f |= CF
        r &= 0xFFFF
        if r == 0: f |= ZF
        if r & 0x8000: f |= SF
        if ((a & 0xFFF) + (b & 0xFFF) + c) > 0xFFF: f |= HF
        if ((a ^ b ^ 0x8000) & (a ^ r) & 0x8000): f |= PF
        f |= (r >> 8) & 0x28
        self.F = f
        return r

    def _ldi(self):
        v = self.rd(self.HL); self.wr(self.DE, v)
        self.HL = (self.HL + 1) & 0xFFFF
        self.DE = (self.DE + 1) & 0xFFFF
        self.BC = (self.BC - 1) & 0xFFFF
        self.F = (self.F & (SF | ZF | CF)) | (PF if self.BC else 0)

    def _ldd(self):
        v = self.rd(self.HL); self.wr(self.DE, v)
        self.HL = (self.HL - 1) & 0xFFFF
        self.DE = (self.DE - 1) & 0xFFFF
        self.BC = (self.BC - 1) & 0xFFFF
        self.F = (self.F & (SF | ZF | CF)) | (PF if self.BC else 0)

    def _cpi(self):
        v = self.rd(self.HL); r = (self.A - v) & 0xFF
        self.HL = (self.HL + 1) & 0xFFFF
        self.BC = (self.BC - 1) & 0xFFFF
        f = (self.F & CF) | NF
        if r == 0: f |= ZF
        if r & 0x80: f |= SF
        if ((self.A & 0xF) - (v & 0xF)) < 0: f |= HF
        if self.BC: f |= PF
        self.F = f

    def _cpd(self):
        v = self.rd(self.HL); r = (self.A - v) & 0xFF
        self.HL = (self.HL - 1) & 0xFFFF
        self.BC = (self.BC - 1) & 0xFFFF
        f = (self.F & CF) | NF
        if r == 0: f |= ZF
        if r & 0x80: f |= SF
        if ((self.A & 0xF) - (v & 0xF)) < 0: f |= HF
        if self.BC: f |= PF
        self.F = f

    def _ini(self):
        v = self.io.read(self.BC & 0xFFFF); self.wr(self.HL, v)
        self.B = (self.B - 1) & 0xFF
        self.HL = (self.HL + 1) & 0xFFFF
        self.F = (ZF if self.B == 0 else 0) | (SF if self.B & 0x80 else 0)

    def _ind(self):
        v = self.io.read(self.BC & 0xFFFF); self.wr(self.HL, v)
        self.B = (self.B - 1) & 0xFF
        self.HL = (self.HL - 1) & 0xFFFF
        self.F = (ZF if self.B == 0 else 0) | (SF if self.B & 0x80 else 0)

    def _outi(self):
        v = self.rd(self.HL); self.io.write(self.BC & 0xFFFF, v)
        self.B = (self.B - 1) & 0xFF
        self.HL = (self.HL + 1) & 0xFFFF
        self.F = (ZF if self.B == 0 else 0) | (SF if self.B & 0x80 else 0)

    def _outd(self):
        v = self.rd(self.HL); self.io.write(self.BC & 0xFFFF, v)
        self.B = (self.B - 1) & 0xFF
        self.HL = (self.HL - 1) & 0xFFFF
        self.F = (ZF if self.B == 0 else 0) | (SF if self.B & 0x80 else 0)

    def _exec_dd(self, idx):
        op = self.fetch()
        if op == 0xCB:
            return self._exec_ddcb(idx)
        old = self._idx
        self._idx = idx
        try:
            # LD (IX+d),n
            if op == 0x36:
                d = self.fetch()
                if d & 0x80: d -= 256
                self._idx_addr = ((self.IX if idx == 1 else self.IY) + d) & 0xFFFF
                self.wr(self._idx_addr, self.fetch())
                return 19
            # INC/DEC (IX+d)  ← fix adicional
            if op in (0x34, 0x35):
                d = self.fetch()
                if d & 0x80: d -= 256
                self._idx_addr = ((self.IX if idx == 1 else self.IY) + d) & 0xFFFF
            # LD r,(IX+d) / LD (IX+d),r / ALU A,(IX+d)
            elif (0x40 <= op < 0x80 and (op & 7) == 6) or \
                 (0x80 <= op < 0xC0 and (op & 7) == 6):
                d = self.fetch()
                if d & 0x80: d -= 256
                self._idx_addr = ((self.IX if idx == 1 else self.IY) + d) & 0xFFFF
            return self._exec_main(op)
        finally:
            self._idx = old

    def _exec_ddcb(self, idx):
        d = self.fetch()
        if d & 0x80: d -= 256
        addr = ((self.IX if idx == 1 else self.IY) + d) & 0xFFFF
        op = self.fetch()
        x = op >> 6; y = (op >> 3) & 7; z = op & 7
        v = self.rd(addr)
        if x == 0:
            v = self.rot(y, v); self.wr(addr, v)
            if z != 6: self.set_r(z, v)
            return 23
        if x == 1:
            f = (self.F & CF) | HF
            if not (v & (1 << y)): f |= ZF | PF
            if y == 7 and v & 0x80: f |= SF
            f |= v & 0x28
            self.F = f
            return 20
        if x == 2:
            v &= ~(1 << y) & 0xFF; self.wr(addr, v)
            if z != 6: self.set_r(z, v)
            return 23
        v |= (1 << y); self.wr(addr, v)
        if z != 6: self.set_r(z, v)
        return 23

    def interrupt(self, data=0xFF):
        if not self.IFF1:
            return False
        if self.halted:
            self.halted = False
            # PC já aponta para a instrução seguinte ao HALT (fetch já avançou)
        self.IFF1 = self.IFF2 = 0
        if self.IM == 0:
            self.push(self.PC); self.PC = data & 0x38
        elif self.IM == 1:
            self.push(self.PC); self.PC = 0x38
        else:
            self.push(self.PC)
            addr = (self.I << 8) | (data & 0xFE)
            self.PC = self.rd16(addr)
        return True
