"""Pygame GUI for the Southern Cross SBC - Single Screen Layout."""
import pygame
import os
IS_WINDOWS = (os.name == 'nt')
from z80disasm import disassemble_one

KEY_LAYOUT = [
    [('Fn', 0x10), ('0', 0x00), ('1', 0x01), ('2', 0x02), ('3', 0x03)],
    [('AD', 0x11), ('4', 0x04), ('5', 0x05), ('6', 0x06), ('7', 0x07)],
    [('+',  0x12), ('8', 0x08), ('9', 0x09), ('A', 0x0A), ('B', 0x0B)],
    [('-',  0x13), ('C', 0x0C), ('D', 0x0D), ('E', 0x0E), ('F', 0x0F)],
]

KEYMAP = {
    pygame.K_0: 0x00, pygame.K_1: 0x01, pygame.K_2: 0x02, pygame.K_3: 0x03,
    pygame.K_4: 0x04, pygame.K_5: 0x05, pygame.K_6: 0x06, pygame.K_7: 0x07,
    pygame.K_8: 0x08, pygame.K_9: 0x09, pygame.K_a: 0x0A, pygame.K_b: 0x0B,
    pygame.K_c: 0x0C, pygame.K_d: 0x0D, pygame.K_e: 0x0E, pygame.K_f: 0x0F,
    pygame.K_F1: 0x10, pygame.K_TAB: 0x11,
    pygame.K_PLUS: 0x12, pygame.K_EQUALS: 0x12, pygame.K_KP_PLUS: 0x12,
    pygame.K_MINUS: 0x13, pygame.K_KP_MINUS: 0x13,
}

USER_CODE_START = 0x2000
USER_CODE_END   = 0x4000

RED_ON,   RED_OFF   = (255, 30, 30),  (40, 10, 10)
GREEN_ON, GREEN_OFF = (60, 255, 90),  (10, 40, 15)


class FilePicker:
    def __init__(self, title, filter_exts, start_dir=None, mode="load", default_name=""):
        self.title = title
        self.filter_exts = filter_exts
        self.mode = mode
        self.active = True
        self.selected_file = default_name if mode == "save" else None
        self.cursor_idx = len(self.selected_file) if self.selected_file else 0
        self.cwd = start_dir if start_dir and os.path.isdir(start_dir) else os.getcwd()
        self.files = []
        self.scroll = 0
        self._update_files()
        self.rect = pygame.Rect(200, 100, 600, 450)
        self.btn_cancel = pygame.Rect(self.rect.x + self.rect.width - 120, self.rect.y + self.rect.height - 40, 100, 30)
        self.btn_action = pygame.Rect(self.rect.x + self.rect.width - 230, self.rect.y + self.rect.height - 40, 100, 30)
        self.btn_up = pygame.Rect(self.rect.x + 20, self.rect.y + self.rect.height - 40, 100, 30)
        self.input_rect = pygame.Rect(self.rect.x + 20, self.rect.y + self.rect.height - 80, self.rect.width - 40, 30)
        self.file_rects = []
        self.input_active = (mode == "save")

    def _update_files(self):
        self.files = []
        try:
            for entry in os.listdir(self.cwd):
                if entry.startswith('.'):
                    continue
                full_path = os.path.join(self.cwd, entry)
                if os.path.isdir(full_path):
                    self.files.append(('DIR', entry))
                elif os.path.isfile(full_path):
                    if not self.filter_exts or any(entry.lower().endswith(ext) for ext in self.filter_exts):
                        self.files.append(('FILE', entry))
        except Exception:
            self.cwd = os.getcwd()
        self.files.sort(key=lambda x: (x[0] != 'DIR', x[1].lower()))

    def draw(self, screen, font):
        bg = pygame.Surface((screen.get_width(), screen.get_height()), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 200))
        screen.blit(bg, (0, 0))
        pygame.draw.rect(screen, (40, 40, 50), self.rect)
        pygame.draw.rect(screen, (200, 200, 220), self.rect, 2)
        screen.blit(font.render(self.title, True, (255, 255, 255)), (self.rect.x + 20, self.rect.y + 10))
        screen.blit(font.render(f"Dir: {self.cwd}", True, (180, 180, 200)), (self.rect.x + 20, self.rect.y + 35))

        self.file_rects = []
        y = self.rect.y + 60
        start_idx = self.scroll
        end_idx = min(len(self.files), start_idx + 11)
        for i in range(start_idx, end_idx):
            ftype, fname = self.files[i]
            r = pygame.Rect(self.rect.x + 20, y, self.rect.width - 40, 24)
            self.file_rects.append((r, ftype, fname))
            color = (150, 200, 255) if ftype == 'DIR' else (200, 200, 200)
            if self.selected_file == fname:
                pygame.draw.rect(screen, (80, 80, 120), r)
            display_name = f"[{fname}]" if ftype == 'DIR' else fname
            screen.blit(font.render(display_name, True, color), (r.x + 5, r.y + 2))
            y += 26

        if self.input_active:
            pygame.draw.rect(screen, (20, 20, 30), self.input_rect)
            pygame.draw.rect(screen, (100, 100, 150), self.input_rect, 1)
            screen.blit(font.render(self.selected_file, True, (255, 255, 255)), (self.input_rect.x + 5, self.input_rect.y + 5))
            if pygame.time.get_ticks() % 1000 < 500:
                cx = self.input_rect.x + 5 + font.size(self.selected_file[:self.cursor_idx])[0]
                pygame.draw.line(screen, (255, 255, 255), (cx, self.input_rect.y + 5), (cx, self.input_rect.y + 25), 2)

        def draw_btn(r, text, color, enabled=True):
            c = color if enabled else (60, 60, 60)
            pygame.draw.rect(screen, c, r, border_radius=4)
            pygame.draw.rect(screen, (200, 200, 220), r, 1, border_radius=4)
            t = font.render(text, True, (255, 255, 255))
            screen.blit(t, t.get_rect(center=r.center))

        draw_btn(self.btn_cancel, "Cancel", (180, 80, 80))
        draw_btn(self.btn_up, "Up Dir", (100, 100, 140))
        can_action = bool(self.selected_file) if self.mode == "load" else True
        draw_btn(self.btn_action, "Open" if self.mode == "load" else "Save", (80, 150, 80), can_action)

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.active = False
                return None
            if self.input_active:
                if ev.key == pygame.K_BACKSPACE:
                    if self.cursor_idx > 0:
                        self.selected_file = self.selected_file[:self.cursor_idx-1] + self.selected_file[self.cursor_idx:]
                        self.cursor_idx -= 1
                elif ev.key == pygame.K_DELETE:
                    if self.cursor_idx < len(self.selected_file):
                        self.selected_file = self.selected_file[:self.cursor_idx] + self.selected_file[self.cursor_idx+1:]
                elif ev.key == pygame.K_LEFT:
                    if self.cursor_idx > 0:
                        self.cursor_idx -= 1
                elif ev.key == pygame.K_RIGHT:
                    if self.cursor_idx < len(self.selected_file):
                        self.cursor_idx += 1
                elif ev.key == pygame.K_HOME:
                    self.cursor_idx = 0
                elif ev.key == pygame.K_END:
                    self.cursor_idx = len(self.selected_file)
                elif ev.unicode and len(ev.unicode) == 1 and 32 <= ord(ev.unicode) <= 126:
                    self.selected_file = self.selected_file[:self.cursor_idx] + ev.unicode + self.selected_file[self.cursor_idx:]
                    self.cursor_idx += 1

        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            pos = ev.pos
            if self.btn_cancel.collidepoint(pos):
                self.active = False
                return None
            if self.btn_up.collidepoint(pos):
                self.cwd = os.path.dirname(self.cwd)
                self.selected_file = "" if self.mode == "save" else None
                self.cursor_idx = 0
                self.scroll = 0
                self._update_files()
                return None
            can_action = bool(self.selected_file) if self.mode == "load" else True
            if can_action and self.btn_action.collidepoint(pos):
                self.active = False
                return os.path.join(self.cwd, self.selected_file)
            for r, ftype, fname in self.file_rects:
                if r.collidepoint(pos):
                    if ftype == 'DIR':
                        self.cwd = os.path.join(self.cwd, fname)
                        self.selected_file = "" if self.mode == "save" else None
                        self.cursor_idx = 0
                        self.scroll = 0
                        self._update_files()
                    else:
                        self.selected_file = fname
                        self.cursor_idx = len(fname)
                    return None
        elif ev.type == pygame.MOUSEWHEEL:
            if self.rect.collidepoint(pygame.mouse.get_pos()):
                self.scroll = max(0, min(self.scroll - ev.y, len(self.files) - 11))
        return None


class GUI:
    W, H = 1050, 690
    DIGIT_W, DIGIT_H, DIGIT_GAP = 50, 90, 8

    def __init__(self, sbc, pty_bridge=None, acia_pty=None):
        pygame.init()
        pygame.key.set_repeat(300, 50)
        self.screen = pygame.display.set_mode((self.W, self.H))
        pygame.display.set_caption("Z80 Southern Cross SBC — Emulator")
        self._set_window_icon()
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 15, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 12)
        self.font_mono = pygame.font.SysFont("consolas", 12)
        self.font_lcd = pygame.font.SysFont("consolas", 11, bold=True)
        self.sbc = sbc
        self.pty_bridge = pty_bridge
        self.acia_pty = acia_pty
        self.running = True
        self.paused = False
        self.memory_base = USER_CODE_START
        self.key_buttons = []

        self.left_col = 20
        self.center_col = 260
        self.right_col = 600

        self._build_key_buttons()

        self.breakpoints = set()
        self.breakpoint_hit = None
        self.skip_bp_once = None

        self.file_picker = None
        self.picker_mode = None
        self.last_dir = os.getcwd()

        self.mem_edit_mode = False
        self.mem_edit_addr = 0x2000
        self.mem_edit_input = ""

        self.btn_reset = pygame.Rect(self.right_col, 190, 80, 30)

        self.y_memory = 330
        
        self.btn_mem_up = pygame.Rect(0, 0, 40, 26)
        self.btn_mem_down = pygame.Rect(0, 0, 40, 26)
        self.btn_mem_edit = pygame.Rect(0, 0, 50, 26)
        self.btn_mem_clear = pygame.Rect(0, 0, 60, 26)

    def _set_window_icon(self):
        """Desenha um ícone 32x32 estilizado de um chip Z80."""
        surf = pygame.Surface((32, 32), pygame.SRCALPHA)
        bg_color = (30, 30, 35)
        pin_color = (180, 180, 190)
        text_color = (255, 255, 255)
        border_color = (80, 80, 90)

        chip_rect = pygame.Rect(8, 4, 16, 24)
        pygame.draw.rect(surf, bg_color, chip_rect, border_radius=2)
        pygame.draw.rect(surf, border_color, chip_rect, 1, border_radius=2)

        for i in range(6):
            y = 6 + i * 4
            pygame.draw.rect(surf, pin_color, (4, y, 4, 2))
            pygame.draw.rect(surf, pin_color, (24, y, 4, 2))

        font = pygame.font.SysFont("consolas", 9, bold=True)
        text = font.render("Z80", True, text_color)
        surf.blit(text, text.get_rect(center=chip_rect.center))
        pygame.display.set_icon(surf)

    def _is_user_code(self):
        return USER_CODE_START <= self.sbc.cpu.PC < USER_CODE_END

    def _in_sstep(self):
        """Detecta se o monitor está no loop SSTEP aguardando tecla."""
        if not self.sbc.single_step_enabled:
            return False
        d0 = self.sbc.mem.read(0x3F31)
        d1 = self.sbc.mem.read(0x3F32)
        pairs = {
            (0x39, 0x73), (0x71, 0x77), (0x39, 0x7C), (0x79, 0x5E),
            (0x38, 0x74), (0x76, 0x06), (0x6E, 0x06), (0x73, 0x6D)
        }
        return (d0, d1) in pairs

    def _get_sstep_regs(self):
        """Lê os registradores salvos pelo SSTEP do monitor em RAM."""
        mem = self.sbc.mem
        def rw(addr):
            return mem.read(addr) | (mem.read(addr + 1) << 8)
        return {
            'PC': rw(0x3F41),
            'AF': rw(0x3F43),
            'BC': rw(0x3F45),
            'DE': rw(0x3F47),
            'HL': rw(0x3F49),
            'IX': rw(0x3F4B),
            'IY': rw(0x3F4D),
            'SP': rw(0x3F4F),
        }

    def _show_user_debugger(self):
        return self._is_user_code() or self._in_sstep()

    def _adjust_mem_view(self):
        if self.mem_edit_addr < self.memory_base or self.mem_edit_addr >= self.memory_base + 128:
            self.memory_base = self.mem_edit_addr & 0xFF80

    def _build_key_buttons(self):
        bx = self.right_col
        by = 250
        bw, bh, gap = 70, 42, 10
        self.key_buttons = []
        for r, row in enumerate(KEY_LAYOUT):
            for c, (label, code) in enumerate(row):
                rect = pygame.Rect(bx + c * (bw + gap), by + r * (bh + gap), bw, bh)
                self.key_buttons.append((rect, label, code))

    def _get_mem_cell_at(self, pos):
        mx, my = pos
        y_start = self.y_memory + 90
        if my < y_start or my >= y_start + 16 * 16:
            return None
        row = (my - y_start) // 16
        if row < 0 or row >= 16:
            return None
        x_start = self.center_col + 52
        rel_x = mx - x_start
        if rel_x < 0:
            return None
        col = rel_x // 28
        if col < 0 or col >= 8:
            return None
        cell_start = x_start + col * 28
        if mx < cell_start or mx >= cell_start + 24:
            return None
        return (self.memory_base + row * 8 + col) & 0xFFFF

    def _draw_segment(self, surf, x, y, w, h, seg_idx, on, color_on, color_off):
        segs = {
            0: [(0.1, 0), (0.9, 0), (0.85, 0.1), (0.15, 0.1)],
            1: [(0.9, 0.05), (1.0, 0.1), (1.0, 0.5), (0.9, 0.45)],
            2: [(0.9, 0.55), (1.0, 0.6), (1.0, 0.95), (0.9, 0.9)],
            3: [(0.1, 0.9), (0.9, 0.9), (0.85, 1.0), (0.15, 1.0)],
            4: [(0.0, 0.55), (0.1, 0.6), (0.1, 0.95), (0.0, 0.9)],
            5: [(0.0, 0.1), (0.1, 0.05), (0.1, 0.5), (0.0, 0.45)],
            6: [(0.1, 0.45), (0.9, 0.45), (0.85, 0.55), (0.15, 0.55)],
        }
        pts = [(x + px * w, y + py * h) for px, py in segs[seg_idx]]
        pygame.draw.polygon(surf, color_off, pts)
        if on:
            glow_color = (color_on[0]//3, color_on[1]//3, color_on[2]//3)
            pygame.draw.polygon(surf, glow_color, pts)
            inner_pts = [(px + (x+w/2 - px)*0.15, py + (y+h/2 - py)*0.15) for px, py in pts]
            pygame.draw.polygon(surf, color_on, inner_pts)

    def _draw_digit(self, surf, x, y, w, h, segments, color_on, color_off):
        for i in range(7):
            self._draw_segment(surf, x, y, w, h, i, bool(segments & (1 << i)), color_on, color_off)
        dp_color = color_on if (segments & 0x80) else color_off
        pygame.draw.circle(surf, dp_color, (int(x + w * 0.95), int(y + h * 0.95)), 4)

    def _draw_button(self, rect, label, color, enabled=True):
        pygame.draw.rect(self.screen, color, rect, border_radius=4)
        border = (200, 200, 220) if enabled else (90, 90, 100)
        pygame.draw.rect(self.screen, border, rect, 1, border_radius=4)
        text_col = (255, 255, 255) if enabled else (140, 140, 150)
        txt = self.font.render(label, True, text_col)
        self.screen.blit(txt, txt.get_rect(center=rect.center))

    def _draw_lcd(self, x, y):
        lcd = self.sbc.lcd
        if not lcd: return
        cell_w, cell_h, pad = 7, 13, 4
        panel_w = lcd.cols * cell_w + pad * 2
        panel_h = lcd.rows * cell_h + pad * 2

        title = self.font_small.render("LCD 20x4 (HD44780)", True, (180, 180, 200))
        self.screen.blit(title, (x, y - 20))

        pygame.draw.rect(self.screen, (30, 60, 20), (x, y, panel_w, panel_h))
        pygame.draw.rect(self.screen, (100, 140, 80), (x, y, panel_w, panel_h), 1)

        for row in range(lcd.rows):
            for col in range(lcd.cols):
                cb = lcd.char_at(row, col)
                if 32 <= cb < 127:
                    txt = self.font_lcd.render(chr(cb), True, (100, 220, 100))
                    self.screen.blit(txt, (x + pad + col * cell_w, y + pad + row * cell_h))

        if lcd.cursor_on and lcd.display_on:
            pos = lcd.get_cursor_pos()
            if pos:
                r, c = pos
                cx = x + pad + c * cell_w
                cy = y + pad + r * cell_h + cell_h - 2
                pygame.draw.rect(self.screen, (100, 220, 100), (cx, cy, cell_w - 1, 2))

    def _draw_matrix(self, mx, my):
        lbl = self.font_small.render("8x8 Matrix (Fn+E)", True, (180, 180, 200))
        self.screen.blit(lbl, (mx, my - 18))
        pygame.draw.rect(self.screen, (30, 30, 40), pygame.Rect(mx - 2, my - 2, 8 * 18 + 4, 8 * 18 + 4), border_radius=2)
        for row in range(8):
            byte = self.sbc.matrix_buffer[row]
            for col in range(8):
                on = bool(byte & (1 << (7 - col)))
                color = (255, 200, 0) if on else (50, 40, 20)
                pygame.draw.rect(self.screen, color, pygame.Rect(mx + col * 18, my + row * 18, 16, 16))

    def _draw_relays(self, rx, ry):
        lbl = self.font_small.render("Relays (Fn+D)", True, (180, 180, 200))
        self.screen.blit(lbl, (rx, ry - 18))
        for i in range(8):
            on = bool(self.sbc.relay_state & (1 << i))
            color = (80, 200, 255) if on else (20, 40, 60)
            cx, cy = rx + i * 22 + 8, ry + 8
            pygame.draw.circle(self.screen, color, (cx, cy), 7)
            pygame.draw.circle(self.screen, (100, 100, 120), (cx, cy), 7, 1)
            n = self.font_small.render(str(i + 1), True, (180, 180, 200))
            self.screen.blit(n, (cx - 4, cy + 10))

    def _draw_serial(self, rx, base_y):
        self.screen.blit(self.font.render("Serial Ports", True, (200, 200, 255)), (rx, base_y))
        y = base_y + 22

        label_bb   = "Serial bit-bang" if IS_WINDOWS else "PTY bit-bang"
        label_acia = "Serial ACIA"     if IS_WINDOWS else "PTY ACIA"

        if self.pty_bridge:
            connected = self.pty_bridge.is_connected()
            color = (255, 100, 100) if connected else (100, 255, 100)
            self.screen.blit(
                self.font_small.render(f"{label_bb}: {self.pty_bridge.slave_name}", True, color),
                (rx, y)
            )
            y += 16
        else:
            self.screen.blit(
                self.font_small.render(f"{label_bb}: Disabled", True, (150, 150, 150)),
                (rx, y)
            )
            y += 16

        y += 6

        if self.sbc.acia_enabled:
            self.screen.blit(
                self.font_small.render(
                    f"ACIA: CTRL={self.sbc.acia.control:02X} STAT={self.sbc.acia.status:02X}",
                    True, (200, 200, 255)
                ),
                (rx, y)
            )
            y += 16
            self.screen.blit(
                self.font_small.render(
                    f"  TX={self.sbc.acia.tx_bytes}  RX={self.sbc.acia.rx_bytes}",
                    True, (180, 180, 220)
                ),
                (rx, y)
            )
            y += 16
            if self.acia_pty:
                connected = self.acia_pty.is_connected()
                color = (255, 100, 100) if connected else (100, 255, 100)
                self.screen.blit(
                    self.font_small.render(f"{label_acia}: {self.acia_pty.slave_name}", True, color),
                    (rx, y)
                )
                y += 16
            else:
                self.screen.blit(
                    self.font_small.render(f"{label_acia}: Disabled", True, (150, 150, 150)),
                    (rx, y)
                )
                y += 16

    def _draw_pause_banner(self, rx, y):
        if not self.paused:
            return y
        if self.breakpoint_hit is not None:
            text = f"PAUSED @ BP {self.breakpoint_hit:04X}"
            color = (255, 100, 100)
        else:
            text = "PAUSED"
            color = (255, 200, 0)
        self.screen.blit(self.font_small.render(text, True, color), (rx, y))
        y += 16
        self.screen.blit(self.font_small.render("F5: Resume", True, (180, 180, 180)), (rx, y))
        return y + 16

    def _draw_monitor_info(self, rx, cpu, base_y):
        self._draw_hw_step_indicator(rx, base_y)
        self._draw_pause_banner(rx, base_y + 20)

    def _get_current_instruction(self):
        """Retorna a instrução no PC atual (SSTEP ou CPU): (pc, bytes_str, mnemonic, size)."""
        if self._in_sstep():
            pc = self._get_sstep_regs()['PC']
        else:
            pc = self.sbc.cpu.PC
        try:
            size, mnemonic = disassemble_one(self.sbc.mem, pc)
        except Exception:
            return pc, "??", "???", 1
        bytes_str = ' '.join(f'{self.sbc.mem.read((pc + i) & 0xFFFF):02X}' for i in range(size))
        return pc, bytes_str, mnemonic, size

    def _draw_step_instruction(self, x, y, w, h):
        """Desenha a instrução atual com fundo azul discreto (HW STEP ON ou PAUSED)."""
        if not (self.sbc.single_step_enabled or self.paused):
            return

        pygame.draw.rect(self.screen, (35, 55, 95), (x, y, w, h), border_radius=4)

        pc, bytes_str, mnemonic, size = self._get_current_instruction()

        tx = x + 8
        ty = y + 4

        self.screen.blit(self.font_mono.render(f"@{pc:04X}h", True, (150, 200, 255)), (tx, ty))
        ty += 18

        self.screen.blit(self.font_mono.render(bytes_str, True, (255, 220, 150)), (tx, ty))
        ty += 18

        if self.font_mono.size(mnemonic)[0] <= (w - 16):
            self.screen.blit(self.font_mono.render(mnemonic, True, (200, 255, 200)), (tx, ty))
        else:
            parts = mnemonic.rsplit(' ', 1)
            if len(parts) == 2:
                self.screen.blit(self.font_mono.render(parts[0], True, (200, 255, 200)), (tx, ty))
                ty += 18
                self.screen.blit(self.font_mono.render(parts[1], True, (200, 255, 200)), (tx, ty))
            else:
                self.screen.blit(self.font_mono.render(mnemonic, True, (200, 255, 200)), (tx, ty))

    def _draw_user_registers(self, rx, cpu, base_y):
        y = base_y
        if self._in_sstep():
            regs = self._get_sstep_regs()
            pc = regs['PC']
            sp = regs['SP']
            af = regs['AF']
            bc = regs['BC']
            de = regs['DE']
            hl = regs['HL']
            ix = regs['IX']
            iy = regs['IY']
        else:
            pc = cpu.PC
            sp = cpu.SP
            af = cpu.AF
            bc = cpu.BC
            de = cpu.DE
            hl = cpu.HL
            ix = cpu.IX
            iy = cpu.IY

        f = af & 0xFF
        self.screen.blit(self.font_small.render("USER CODE (STEP enabled)", True, (100, 255, 150)), (rx, y))
        y += 22
        regs_lines = [
            f"PC={pc:04X}  SP={sp:04X}",
            f"AF={af:04X}  BC={bc:04X}",
            f"DE={de:04X}  HL={hl:04X}",
            f"IX={ix:04X}  IY={iy:04X}",
            f"I={cpu.I:02X} R={cpu.R:02X}  IM={cpu.IM}",
            f"S={int(bool(f & 0x80))} Z={int(bool(f & 0x40))} H={int(bool(f & 0x10))} P/V={int(bool(f & 0x04))} N={int(bool(f & 0x02))} C={int(bool(f & 0x01))}",
            ""
        ]
        for line in regs_lines:
            self.screen.blit(self.font_small.render(line, True, (200, 200, 220)), (rx, y))
            y += 18
        y += 4
        self._draw_hw_step_indicator(rx, y)

        prefix = "USER CODE (STEP enab"
        x_box = rx + self.font_small.size(prefix)[0]
        self._draw_step_instruction(x_box, base_y + 18, 130, 65)

        self._draw_pause_banner(rx, y + 20)

    def _draw_hw_step_indicator(self, rx, y):
        on = self.sbc.single_step_enabled
        text = f"HARDWARE STEP: {'ON' if on else 'OFF'}"
        color = (255, 150, 50) if on else (110, 110, 130)
        self.screen.blit(self.font_small.render(text, True, color), (rx, y))

    def _draw_memory(self, rx, base_y):
        self.screen.blit(self.font.render("Memory", True, (200, 200, 255)), (rx, base_y))
        if self.breakpoints:
            self.screen.blit(self.font_small.render(f"({len(self.breakpoints)} BP)", True, (255, 100, 100)), (rx + 70, base_y + 2))

        self.btn_mem_up = pygame.Rect(rx, base_y + 40, 40, 26)
        self.btn_mem_down = pygame.Rect(rx + 50, base_y + 40, 40, 26)
        self.btn_mem_edit = pygame.Rect(rx + 100, base_y + 40, 50, 26)
        self.btn_mem_clear = pygame.Rect(rx + 160, base_y + 40, 60, 26)

        self._draw_button(self.btn_mem_up, "<<", (100, 100, 140))
        self._draw_button(self.btn_mem_down, ">>", (100, 100, 140))
        edit_color = (200, 80, 80) if self.mem_edit_mode else (100, 100, 140)
        self._draw_button(self.btn_mem_edit, "Edit", edit_color)
        self._draw_button(self.btn_mem_clear, "Clear", (180, 80, 80))

        y = base_y + 90
        cpu = self.sbc.cpu
        for row in range(16):
            base = (self.memory_base + row * 8) & 0xFFFF
            self.screen.blit(self.font_mono.render(f"{base:04X}:", True, (150, 150, 200)), (rx, y))
            for i in range(8):
                addr = (base + i) & 0xFFFF
                val = self.sbc.mem.read(addr)
                if self.mem_edit_mode and addr == self.mem_edit_addr:
                    pygame.draw.rect(self.screen, (60, 60, 100), (rx + 52 + i * 28 - 2, y - 2, 24, 16))
                    txt_val = self.mem_edit_input if self.mem_edit_input else "__"
                    self.screen.blit(self.font_mono.render(txt_val, True, (255, 255, 255)), (rx + 52 + i * 28, y))
                else:
                    if addr in self.breakpoints:
                        col = (255, 80, 80)
                        pygame.draw.circle(self.screen, (255, 80, 80), (rx + 52 + i * 28 - 6, y + 7), 3)
                    elif addr == cpu.PC:
                        col = (100, 255, 100)
                    elif addr == cpu.HL:
                        col = (255, 255, 100)
                    else:
                        col = (200, 200, 200)
                    self.screen.blit(self.font_mono.render(f"{val:02X}", True, col), (rx + 52 + i * 28, y))
            y += 16

    def _draw_status_leds(self, lx, ly):
        pygame.draw.circle(self.screen, (255, 60, 0) if self.sbc.cpu.halted else (60, 20, 0), (lx, ly), 7)
        self.screen.blit(self.font_small.render("HALT", True, (200, 200, 200)), (lx + 10, ly - 7))

        pygame.draw.circle(self.screen, (0, 255, 60), (lx + 60, ly), 7)
        self.screen.blit(self.font_small.render("PWR", True, (200, 200, 200)), (lx + 70, ly - 7))

        spk_color = (255, 200, 0) if self.sbc.speaker_state else (50, 40, 0)
        pygame.draw.circle(self.screen, spk_color, (lx + 115, ly), 7)
        self.screen.blit(self.font_small.render("SPK", True, (200, 200, 200)), (lx + 125, ly - 7))

    def draw(self):
        self.screen.fill((20, 20, 25))

        self.screen.blit(self.font.render("Peripherals", True, (200, 200, 255)), (self.left_col, 30))
        self._draw_lcd(self.left_col, 80)
        self._draw_matrix(self.left_col, 180)
        self._draw_relays(self.left_col, 360)
        self._draw_serial(self.left_col, 410)

        self.screen.blit(self.font.render("Debugger", True, (200, 200, 255)), (self.center_col, 30))
        if not self._show_user_debugger():
            self._draw_monitor_info(self.center_col, self.sbc.cpu, 60)
        else:
            self._draw_user_registers(self.center_col, self.sbc.cpu, 60)

        self._draw_memory(self.center_col, self.y_memory)

        self.screen.blit(self.font_small.render("ADDRESS", True, (150, 150, 150)), (self.right_col + 90, 30))
        self.screen.blit(self.font_small.render("DATA", True, (150, 150, 150)), (self.right_col + 270, 30))

        for i in range(6):
            x = self.right_col + i * (self.DIGIT_W + self.DIGIT_GAP)
            c_on, c_off = (RED_ON, RED_OFF) if i < 4 else (GREEN_ON, GREEN_OFF)
            self._draw_digit(self.screen, x, 50, self.DIGIT_W, self.DIGIT_H, self.sbc.digit_latch[i], c_on, c_off)

        self._draw_button(self.btn_reset, "Reset", (200, 50, 50), enabled=True)
        self._draw_status_leds(self.right_col + 110, 205)

        for rect, label, code in self.key_buttons:
            pressed = (self.sbc.key_code == code)
            col = (80, 200, 120) if pressed else (60, 60, 80)
            pygame.draw.rect(self.screen, col, rect, border_radius=4)
            pygame.draw.rect(self.screen, (150, 150, 180), rect, 1, border_radius=4)
            txt = self.font.render(label, True, (255, 255, 255))
            self.screen.blit(txt, txt.get_rect(center=rect.center))

        hints = [
            "F2: Reset | F5: Pause/Resume (Execution)",
            "",
            "Ctrl+O: Load Hex | Ctrl+S: Save Hex",
            "",
            "Right-click Memory Data: Toggle BP | F8: Clear BPs",
            "",
            "8x8 Matrix: IO0 (80h) data, IO2 (82h) scan, buffer 3E00h",
            "Relays: IO1 (81h) output",
            "",
            "Serial ports, run: picocom --nolock -b 4800 /dev/pts/x",
            "",
            "Port 84h (SEG), Port 85h (SCAN), Port 86h (KEY)"
        ]
        for i, h in enumerate(hints):
            color = (200, 200, 255)
            self.screen.blit(self.font_small.render(h, True, color), (self.right_col, 480 + i * 16))

        if self.file_picker:
            self.file_picker.draw(self.screen, self.font_mono)

    def _possible_next_pcs(self, pc, size, mnemonic):
        """Retorna possíveis próximos PCs após executar uma instrução."""
        nexts = set()
        seq = (pc + size) & 0xFFFF
        nexts.add(seq)

        m = mnemonic.strip().upper()
        parts = m.split(None, 1)
        op = parts[0] if parts else ""
        arg = parts[1] if len(parts) > 1 else ""

        def parse_hex(s):
            s = s.strip().rstrip(',').replace('(', '').replace(')', '')
            if s.endswith('H'):
                try: return int(s[:-1], 16)
                except: return None
            if s.startswith('0X'):
                try: return int(s, 16)
                except: return None
            try: return int(s, 16)
            except: return None

        if op in ("JP", "CALL"):
            if arg.startswith("(HL)"):
                nexts.add(self.sbc.cpu.HL)
            elif arg.startswith("(IX)"):
                nexts.add(self.sbc.cpu.IX)
            elif arg.startswith("(IY)"):
                nexts.add(self.sbc.cpu.IY)
            else:
                tokens = arg.replace(',', ' ').split()
                if tokens:
                    addr = parse_hex(tokens[-1])
                    if addr is not None:
                        nexts.add(addr & 0xFFFF)
            return nexts

        if op in ("JR", "DJNZ"):
            off = self.sbc.mem.read((pc + 1) & 0xFFFF)
            if off >= 128:
                off -= 256
            target = (pc + 2 + off) & 0xFFFF
            nexts.add(target)
            return nexts

        if op in ("RET", "RETI", "RETN"):
            sp = self.sbc.cpu.SP
            target = self.sbc.mem.read(sp) | (self.sbc.mem.read((sp + 1) & 0xFFFF) << 8)
            nexts.add(target & 0xFFFF)
            return nexts

        if op == "RST":
            tokens = arg.replace(',', ' ').split()
            if tokens:
                p = parse_hex(tokens[-1])
                if p is not None:
                    nexts.add(p & 0xFFFF)
            return nexts

        return nexts

    def _software_step(self):
        """Executa exatamente uma instrução quando pausado e HARDWARE STEP OFF."""
        if not self.paused or self.sbc.single_step_enabled:
            return

        if hasattr(self.sbc, "step_instruction"):
            self.sbc.step_instruction()
            return
        if hasattr(self.sbc.cpu, "step"):
            self.sbc.cpu.step()
            return

        pc = self.sbc.cpu.PC
        try:
            size, mnemonic = disassemble_one(self.sbc.mem, pc)
        except Exception:
            size, mnemonic = 1, ""

        nexts = self._possible_next_pcs(pc, size, mnemonic)

        self_loop = pc in nexts
        if self_loop:
            nexts.discard(pc)

        temp_bp = set(nexts)
        self.sbc.run_until_breakpoint(64 if not self_loop else 23, temp_bp)

    def handle_events(self):
        for ev in pygame.event.get():
            if self.file_picker:
                if ev.type == pygame.QUIT:
                    self.running = False
                    return
                res = self.file_picker.handle_event(ev)
                if res:
                    if self.picker_mode == "emu_hex":
                        self._load_hex_path(res)
                    elif self.picker_mode == "emu_hex_save":
                        self._save_hex_path(res)
                    self.file_picker = None
                elif not self.file_picker.active:
                    self.file_picker = None
                continue

            if ev.type == pygame.QUIT:
                self.running = False
            elif ev.type == pygame.KEYDOWN:
                mods = pygame.key.get_mods()

                if self.mem_edit_mode:
                    if ev.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                        self.mem_edit_mode = False
                        self.mem_edit_input = ""
                    elif ev.key == pygame.K_RETURN:
                        self.mem_edit_input = ""
                        self.mem_edit_addr = (self.mem_edit_addr + 1) & 0xFFFF
                        self._adjust_mem_view()
                    elif ev.key == pygame.K_BACKSPACE:
                        self.mem_edit_input = self.mem_edit_input[:-1]
                    elif ev.unicode and len(ev.unicode) == 1 and ev.unicode.upper() in "0123456789ABCDEF":
                        self.mem_edit_input += ev.unicode.upper()
                        if len(self.mem_edit_input) == 2:
                            val = int(self.mem_edit_input, 16)
                            self.sbc.mem.force_write(self.mem_edit_addr, val)
                            self.mem_edit_input = ""
                            self.mem_edit_addr = (self.mem_edit_addr + 1) & 0xFFFF
                            self._adjust_mem_view()
                    continue

                if ev.key == pygame.K_ESCAPE:
                    self.running = False
                elif ev.key == pygame.K_F2:
                    self.sbc.reset()
                    self.paused = False
                    self.breakpoint_hit = None
                    self.skip_bp_once = None
                elif ev.key == pygame.K_F5:
                    if self.paused:
                        if self.breakpoint_hit is not None:
                            self.skip_bp_once = self.breakpoint_hit
                        self.paused = False
                        self.breakpoint_hit = None
                    else:
                        self.paused = True
                elif ev.key == pygame.K_F8:
                    self.breakpoints.clear()
                    self.skip_bp_once = None
                    if self.breakpoint_hit is not None:
                        self.breakpoint_hit = None
                        if self.paused:
                            self.paused = False
                            if self.sbc.single_step_enabled:
                                self.sbc.single_step_enabled = False
                elif ev.key == pygame.K_b and (mods & pygame.KMOD_CTRL):
                    pc = self.sbc.cpu.PC
                    if pc in self.breakpoints:
                        self.breakpoints.discard(pc)
                    else:
                        self.breakpoints.add(pc)
                elif ev.key == pygame.K_o and (mods & pygame.KMOD_CTRL):
                    self.file_picker = FilePicker("Load Intel HEX", [".hex", ".ihx"], self.last_dir)
                    self.picker_mode = "emu_hex"
                elif ev.key == pygame.K_s and (mods & pygame.KMOD_CTRL):
                    self.file_picker = FilePicker("Save RAM as Intel HEX", [".hex"], self.last_dir, mode="save", default_name="ram.hex")
                    self.picker_mode = "emu_hex_save"
                elif ev.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self.sbc.shift_pressed = True
                elif ev.key == pygame.K_TAB:
                    if self.paused and not self.sbc.single_step_enabled:
                        self._software_step()
                    else:
                        self.sbc.key_code = KEYMAP[ev.key]
                elif ev.key in KEYMAP:
                    self.sbc.key_code = KEYMAP[ev.key]

            elif ev.type == pygame.KEYUP:
                if ev.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self.sbc.shift_pressed = False
                elif ev.key in KEYMAP and self.sbc.key_code == KEYMAP[ev.key]:
                    self.sbc.key_code = None

            elif ev.type == pygame.MOUSEBUTTONDOWN:
                pos = ev.pos

                if ev.button == 3:
                    addr = self._get_mem_cell_at(pos)
                    if addr is not None:
                        if addr in self.breakpoints:
                            self.breakpoints.discard(addr)
                        else:
                            self.breakpoints.add(addr)
                        if self.breakpoint_hit == addr and addr not in self.breakpoints:
                            self.breakpoint_hit = None
                            self.skip_bp_once = None
                            if self.paused:
                                self.paused = False
                                if self.sbc.single_step_enabled:
                                    self.sbc.single_step_enabled = False
                        continue
                if ev.button != 1:
                    continue

                if self.mem_edit_mode:
                    addr = self._get_mem_cell_at(pos)
                    if addr is not None:
                        self.mem_edit_addr = addr
                        self.mem_edit_input = ""
                        continue

                if self.btn_reset.collidepoint(pos):
                    self.sbc.reset()
                    self.paused = False
                    self.breakpoint_hit = None
                    self.skip_bp_once = None
                    continue
                if self.btn_mem_up.collidepoint(pos):
                    self.memory_base = max(0, self.memory_base - 128) & 0xFFFF
                    continue
                if self.btn_mem_down.collidepoint(pos):
                    self.memory_base = (self.memory_base + 128) & 0xFFFF
                    continue
                if self.btn_mem_edit.collidepoint(pos):
                    self.mem_edit_mode = not self.mem_edit_mode
                    if self.mem_edit_mode:
                        self.mem_edit_addr = self.memory_base
                        self.mem_edit_input = ""
                    continue
                if self.btn_mem_clear.collidepoint(pos):
                    self.sbc.mem.ram = bytearray(0x2000)
                    continue

                for rect, label, code in self.key_buttons:
                    if rect.collidepoint(pos):
                        if self.paused and not self.sbc.single_step_enabled and code == 0x11:
                            self._software_step()
                        else:
                            self.sbc.key_code = code
                        break

            elif ev.type == pygame.MOUSEBUTTONUP:
                if ev.button == 1:
                    self.sbc.key_code = None

    def _load_hex_path(self, path):
        self.last_dir = os.path.dirname(path)
        try:
            from hexutil import parse_intel_hex
            with open(path, 'r') as f:
                start, data = parse_intel_hex(f.read())
            for i, b in enumerate(data):
                self.sbc.mem.force_write((start + i) & 0xFFFF, b)
            print(f"[LOAD] {path}: {len(data)} bytes @ 0x{start:04X}")
        except Exception as e:
            print(f"[LOAD ERROR] {e}")

    def _save_hex_path(self, path):
        self.last_dir = os.path.dirname(path)
        try:
            from hexutil import to_intel_hex
            text = to_intel_hex(0x2000, bytes(self.sbc.mem.ram))
            with open(path, 'w') as f:
                f.write(text)
            print(f"[SAVE] {path}: {len(self.sbc.mem.ram)} bytes")
        except Exception as e:
            print(f"[SAVE ERROR] {e}")

    def run(self):
        while self.running:
            self.handle_events()
            if not self.file_picker:
                if not self.paused:
                    hit = self.sbc.run_until_breakpoint(
                        self.sbc.clock_hz // 60,
                        self.breakpoints,
                        self.skip_bp_once
                    )
                    self.skip_bp_once = None
                    if hit is not None:
                        self.paused = True
                        self.breakpoint_hit = hit
                    else:
                        self.breakpoint_hit = None
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()
