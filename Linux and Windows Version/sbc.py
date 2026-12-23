"""Hardware do Southern Cross SBC Rev 3.3 + LCD HD44780."""
from collections import deque


class Memory:
    def __init__(self, rom_data=b""):
        self.rom = bytearray(0x2000)
        self.rom[:len(rom_data)] = rom_data[:0x2000]
        self.ram = bytearray(0x2000)

    def read(self, addr):
        addr &= 0xFFFF
        if addr < 0x2000:
            return self.rom[addr]
        if addr < 0x4000:
            return self.ram[addr - 0x2000]
        return 0xFF

    def write(self, addr, val):
        addr &= 0xFFFF
        if 0x2000 <= addr < 0x4000:
            self.ram[addr - 0x2000] = val & 0xFF

    def force_write(self, addr, val):
        addr &= 0xFFFF
        if addr < 0x2000:
            self.rom[addr] = val & 0xFF
        elif addr < 0x4000:
            self.ram[addr - 0x2000] = val & 0xFF


class HD44780:
    LINE_ADDRS = [0x00, 0x40, 0x14, 0x54]

    def __init__(self, cols=20, rows=4):
        self.cols = cols
        self.rows = rows
        self.ddram = bytearray(256)
        self.cgram = bytearray(64)
        self.addr = 0
        self.data_byte = 0
        self.rs = 0
        self.e = 0
        self.entry_inc = True
        self.display_on = False
        self.cursor_on = False
        self.blink_on = False

    def reset(self):
        self.ddram[:] = b'\x00' * len(self.ddram)
        self.cgram[:] = b'\x00' * len(self.cgram)
        self.addr = 0
        self.data_byte = 0
        self.rs = 0
        self.e = 0
        self.entry_inc = True
        self.display_on = False
        self.cursor_on = False
        self.blink_on = False

    def write_data_bus(self, byte):
        self.data_byte = byte & 0xFF

    def write_ctrl(self, byte):
        byte &= 0xFF
        old_e = self.e
        self.rs = byte & 0x01
        self.e = (byte >> 1) & 0x01
        if old_e == 1 and self.e == 0:
            if self.rs:
                self._write_char(self.data_byte)
            else:
                self._write_cmd(self.data_byte)

    def _write_char(self, byte):
        self.ddram[self.addr & 0xFF] = byte
        if self.entry_inc:
            self.addr = (self.addr + 1) & 0xFF
        else:
            self.addr = (self.addr - 1) & 0xFF

    def _write_cmd(self, byte):
        if byte & 0x80:
            self.addr = byte & 0x7F
        elif byte & 0x40:
            self.addr = 0x80 | (byte & 0x3F)
        elif byte & 0x20:
            pass
        elif byte & 0x10:
            pass
        elif byte & 0x08:
            self.display_on = bool(byte & 0x04)
            self.cursor_on = bool(byte & 0x02)
            self.blink_on = bool(byte & 0x01)
        elif byte & 0x04:
            self.entry_inc = bool(byte & 0x02)
        elif byte & 0x02:
            self.addr = 0
        elif byte & 0x01:
            self.ddram[:] = b'\x00' * len(self.ddram)
            self.addr = 0

    def read_status(self):
        return 0x00

    def char_at(self, row, col):
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            return 0x20
        addr = self.LINE_ADDRS[row] + col
        return self.ddram[addr]

    def get_cursor_pos(self):
        for row, base in enumerate(self.LINE_ADDRS):
            if base <= self.addr < base + self.cols:
                return (row, self.addr - base)
        return None


class SerialPort:
    def __init__(self, bit_time_cycles=833):
        self.bit_time = bit_time_cycles
        self.tx_line = 1
        self.tx_state = 'idle'
        self.tx_sample_time = 0
        self.tx_bit_idx = 0
        self.tx_shift = 0
        self.last_high_cycle = 0
        self.rx_line = 1
        self.rx_state = 'idle'
        self.rx_queue = deque()
        self.rx_shift = 0
        self.rx_bit_idx = 0
        self.rx_next_time = 0
        self.received = []
        self.on_tx_byte = None

    def set_tx(self, level, current_cycle):
        if level == self.tx_line:
            return
        self.tx_line = level
        if level == 0 and self.tx_state == 'idle':
            if current_cycle - self.last_high_cycle >= self.bit_time:
                self.tx_state = 'receiving'
                self.tx_bit_idx = 0
                self.tx_shift = 0
                self.tx_sample_time = current_cycle + self.bit_time + self.bit_time // 2
        elif level == 1:
            self.last_high_cycle = current_cycle

    def send_byte(self, byte):
        self.rx_queue.append(byte & 0xFF)

    def tick(self, current_cycle):
        if self.tx_state == 'receiving' and current_cycle >= self.tx_sample_time:
            while current_cycle >= self.tx_sample_time and self.tx_bit_idx < 8:
                if self.tx_line:
                    self.tx_shift |= (1 << self.tx_bit_idx)
                self.tx_bit_idx += 1
                self.tx_sample_time += self.bit_time
            if self.tx_bit_idx >= 8:
                self.received.append(self.tx_shift)
                if self.on_tx_byte:
                    self.on_tx_byte(self.tx_shift)
                self.tx_state = 'idle'
        if self.rx_state == 'idle':
            try:
                byte = self.rx_queue.popleft()
            except IndexError:
                return
            self.rx_shift = byte
            self.rx_state = 'sending'
            self.rx_bit_idx = 0
            self.rx_line = 0
            self.rx_next_time = current_cycle + self.bit_time
        elif self.rx_state == 'sending' and current_cycle >= self.rx_next_time:
            self.rx_bit_idx += 1
            if self.rx_bit_idx <= 8:
                self.rx_line = (self.rx_shift >> (self.rx_bit_idx - 1)) & 1
            else:
                self.rx_line = 1
                self.rx_state = 'idle'
            self.rx_next_time += self.bit_time


class ACIA6850:
    RDRF = 0x01; TDRE = 0x02; DCD = 0x04; CTS = 0x08
    FE = 0x10; OVRN = 0x20; PE = 0x40; IRQ = 0x80

    def __init__(self, byte_time_cycles=8330):
        self.byte_time = byte_time_cycles
        self.control = 0
        self.status = self.TDRE | self.DCD | self.CTS
        self.rx_buffer = deque()
        self.tx_pending = None
        self.tx_ready_at = 0
        self.tx_bytes = 0
        self.rx_bytes = 0
        self.on_tx_byte = None

    def reset(self):
        self.control = 0
        self.status = self.TDRE | self.DCD | self.CTS
        self.rx_buffer.clear()
        self.tx_pending = None
        self.tx_ready_at = 0
        self.tx_bytes = 0
        self.rx_bytes = 0

    def write_control(self, val):
        val &= 0xFF
        if (val & 0x03) == 0x03:
            self.reset()
            return
        self.control = val

    def write_data(self, val, current_cycle):
        val &= 0xFF
        if self.tx_pending is not None:
            return
        self.tx_pending = val
        self.tx_ready_at = current_cycle + self.byte_time
        self.status &= ~self.TDRE
        self.tx_bytes += 1

    def read_status(self):
        if self.rx_buffer:
            self.status |= self.RDRF
            if len(self.rx_buffer) > 1:
                self.status |= self.OVRN
        else:
            self.status &= ~self.RDRF
        return self.status

    def read_data(self):
        if self.rx_buffer:
            b = self.rx_buffer.popleft()
            if not self.rx_buffer:
                self.status &= ~self.RDRF
            self.rx_bytes += 1
            return b
        self.status &= ~self.RDRF
        return 0

    def send_byte(self, byte):
        if len(self.rx_buffer) >= 256:
            self.status |= self.OVRN
            return
        self.rx_buffer.append(byte & 0xFF)

    def tick(self, current_cycle):
        if self.tx_pending is not None and current_cycle >= self.tx_ready_at:
            if self.on_tx_byte:
                self.on_tx_byte(self.tx_pending)
            self.tx_pending = None
            self.status |= self.TDRE


class SBC:
    ACIA_CTRL_PORT = 0x88
    ACIA_DATA_PORT = 0x89
    LCD_DATA_PORT = 0x90
    LCD_CTRL_PORT = 0x91

    def __init__(self, rom_data=b"", clock_hz=4_000_000, enable_acia=True, enable_lcd=True):
        from z80 import Z80
        self.mem = Memory(rom_data)
        self.serial = SerialPort(bit_time_cycles=clock_hz // 4800)
        self.cpu = Z80(self.mem, self)
        self.cpu.PC = 0
        self.clock_hz = clock_hz
        self.cycles = 0

        self.port = [0] * 8
        self.port[6] = 0x40
        self.digit_latch = [0] * 6
        self.seg_latch = 0
        self.scan_latch = 0
        self.key_code = None
        self.shift_pressed = False
        self.speaker_state = 0
        self.speaker_transitions = 0
        self.matrix_buffer = bytearray(8)
        self.io0_value = 0
        self.relay_state = 0
        self.single_step_enabled = False

        self.acia_enabled = enable_acia
        self.acia = ACIA6850(byte_time_cycles=(clock_hz // 4800) * 10) if enable_acia else None

        self.lcd_enabled = enable_lcd
        self.lcd = HD44780(cols=20, rows=4) if enable_lcd else None

    def reset(self):
        self.cpu.PC = 0
        self.cpu.SP = 0xFFFF
        self.cpu.A = self.cpu.F = 0
        self.cpu.B = self.cpu.C = 0
        self.cpu.D = self.cpu.E = 0
        self.cpu.H = self.cpu.L = 0
        self.cpu.A2 = self.cpu.F2 = 0
        self.cpu.B2 = self.cpu.C2 = 0
        self.cpu.D2 = self.cpu.E2 = 0
        self.cpu.H2 = self.cpu.L2 = 0
        self.cpu.IX = self.cpu.IY = 0
        self.cpu.I = self.cpu.R = 0
        self.cpu.IFF1 = self.cpu.IFF2 = 0
        self.cpu.IM = 0
        self.cpu.halted = False

        self.port = [0] * 8
        self.port[6] = 0x40
        self.digit_latch = [0] * 6
        self.seg_latch = 0
        self.scan_latch = 0
        self.key_code = None
        self.shift_pressed = False
        self.speaker_state = 0
        self.speaker_transitions = 0
        self.matrix_buffer = bytearray(8)
        self.io0_value = 0
        self.relay_state = 0
        self.single_step_enabled = False
        if self.acia_enabled:
            self.acia.reset()
        if self.lcd_enabled:
            self.lcd.reset()

        self.serial.tx_line = 1
        self.serial.tx_state = 'idle'
        self.serial.rx_line = 1
        self.serial.rx_state = 'idle'
        self.serial.rx_queue.clear()
        self.cycles = 0

    def read(self, port):
        p = port & 0xFF
        if self.acia_enabled:
            if p == self.ACIA_CTRL_PORT:
                return self.acia.read_status()
            if p == self.ACIA_DATA_PORT:
                return self.acia.read_data()
        if self.lcd_enabled:
            if p == self.LCD_DATA_PORT:
                return 0x00
            if p == self.LCD_CTRL_PORT:
                return self.lcd.read_status()
        if 0x80 <= p <= 0x87:
            idx = p - 0x80
            if idx == 6:
                r = 0
                if not self.shift_pressed:
                    r |= 0x40
                if self.key_code is not None:
                    r |= (self.key_code & 0x1F) | 0x20
                if self.serial.rx_line:
                    r |= 0x80
                return r
            return self.port[idx]
        return 0xFF

    def write(self, port, val):
        p = port & 0xFF
        val &= 0xFF
        if self.acia_enabled:
            if p == self.ACIA_CTRL_PORT:
                self.acia.write_control(val)
                return
            if p == self.ACIA_DATA_PORT:
                self.acia.write_data(val, self.cycles)
                return
        if self.lcd_enabled:
            if p == self.LCD_DATA_PORT:
                self.lcd.write_data_bus(val)
                return
            if p == self.LCD_CTRL_PORT:
                self.lcd.write_ctrl(val)
                return
        if not (0x80 <= p <= 0x87):
            return
        idx = p - 0x80
        self.port[idx] = val

        if idx == 4:
            self.seg_latch = val
        elif idx == 5:
            self.scan_latch = val
            sel = val & 0x3F
            if sel:
                remap = [5, 4, 3, 2, 1, 0]
                for pos in range(6):
                    if sel & (1 << remap[pos]):
                        self.digit_latch[pos] = self.seg_latch
            spk = (val >> 7) & 1
            if spk != self.speaker_state:
                self.speaker_transitions += 1
                self.speaker_state = spk
            tx = (val >> 6) & 1
            self.serial.set_tx(tx, self.cycles)
        elif idx == 0:
            self.io0_value = val
        elif idx == 1:
            self.relay_state = val
        elif idx == 2:
            one_hot = val & (val - 1) == 0 and val != 0
            if one_hot:
                for row in range(8):
                    if val & (1 << (7 - row)):
                        self.matrix_buffer[row] = self.io0_value
                        break
        elif idx == 7:
            self.single_step_enabled = not self.single_step_enabled

    def step(self):
        pc_before = self.cpu.PC
        c = self.cpu.step()
        self.cycles += c
        self.serial.tick(self.cycles)
        if self.acia_enabled:
            self.acia.tick(self.cycles)
        if (self.single_step_enabled and pc_before >= 0x2000 and self.cpu.IFF1):
            self.cpu.interrupt()
        return c

    def run_cycles(self, target):
        start = self.cycles
        while self.cycles - start < target:
            self.step()

    def run_until_breakpoint(self, max_cycles, breakpoints, skip_pc=None):
        """Executa até max_cycles ou até atingir um breakpoint.

        Retorna o endereço do breakpoint atingido, ou None.
        skip_pc: endereço de breakpoint que deve ser ignorado uma única vez
                 ao retomar a execução (evita re-disparar o mesmo BP).
        """
        if not breakpoints:
            start = self.cycles
            while self.cycles - start < max_cycles:
                self.step()
            return None

        start = self.cycles
        skipped = False
        while self.cycles - start < max_cycles:
            pc = self.cpu.PC
            if pc in breakpoints:
                if skip_pc is not None and not skipped and pc == skip_pc:
                    skipped = True
                else:
                    return pc
            self.step()
        return None