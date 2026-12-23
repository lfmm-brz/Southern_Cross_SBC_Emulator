"""Bridge between the emulated SerialPort and a real host serial device.

POSIX  : uses a PTY (pseudo-terminal) — behaves as before.
Windows: uses pyserial to open a real or virtual (com0com) COM port.
         Configure with environment variables:
             SBC_SERIAL_PORT = COM10   (required on Windows)
             SBC_SERIAL_BAUD = 4800    (optional, default 4800)
"""
import os
import time
import threading

IS_WINDOWS = (os.name == 'nt')


class PTYBridge:
    def __init__(self, serial):
        self.serial = serial
        self.running = True
        self.slave_name = ""
        self._is_connected_cache = False
        self._last_check = 0.0
        self._check_interval = 0.5

        if IS_WINDOWS:
            self._init_windows()
        else:
            self._init_posix()

    # ------------------------------------------------------------------
    # POSIX (unchanged behavior)
    # ------------------------------------------------------------------
    def _init_posix(self):
        import pty
        import fcntl
        import tty
        import select  # noqa: F401  (used in _reader_posix)

        self.master, self.slave = pty.openpty()
        self.slave_name = os.ttyname(self.slave)

        flags = fcntl.fcntl(self.master, fcntl.F_GETFL)
        fcntl.fcntl(self.master, fcntl.F_SETFL, flags | os.O_NONBLOCK)

        try:
            tty.setraw(self.slave)
        except Exception:
            pass

        # Close the slave in the emulator process; /dev/pts/N persists.
        os.close(self.slave)

        self.serial.on_tx_byte = self._on_tx_posix
        self.thread = threading.Thread(target=self._reader_posix, daemon=True)
        self.thread.start()

    def _on_tx_posix(self, byte):
        try:
            os.write(self.master, bytes([byte]))
        except (BlockingIOError, OSError):
            pass

    def _reader_posix(self):
        import select

        while self.running:
            try:
                r, _, _ = select.select([self.master], [], [], 0.05)
            except (OSError, ValueError):
                break
            if r:
                try:
                    data = os.read(self.master, 256)
                except BlockingIOError:
                    continue
                except OSError:
                    time.sleep(0.1)
                    continue
                for b in data:
                    self.serial.send_byte(b)

    # ------------------------------------------------------------------
    # Windows (pyserial + com0com)
    # ------------------------------------------------------------------
    def _init_windows(self):
        try:
            import serial as pyserial
        except ImportError:
            raise RuntimeError(
                "Windows: pyserial is not installed. "
                "Run:  pip install pyserial"
            )

        port = os.environ.get('SBC_SERIAL_PORT', '').strip()
        if not port:
            raise RuntimeError(
                "Windows: set SBC_SERIAL_PORT=COMx "
                "(e.g. COM10). Use com0com to create a virtual pair "
                "(COM10 <-> COM11) and connect your terminal program "
                "to COM11."
            )

        baud = int(os.environ.get('SBC_SERIAL_BAUD', '4800'))

        try:
            self.py_serial = pyserial.Serial(
                port, baud, timeout=0, write_timeout=0
            )
        except Exception as e:
            raise RuntimeError(
                f"Windows: failed to open {port}: {e}"
            )

        self.slave_name = port
        self.serial.on_tx_byte = self._on_tx_windows
        self.thread = threading.Thread(target=self._reader_windows, daemon=True)
        self.thread.start()

    def _on_tx_windows(self, byte):
        try:
            self.py_serial.write(bytes([byte]))
        except Exception:
            pass

    def _reader_windows(self):
        while self.running:
            try:
                data = self.py_serial.read(256)
            except Exception:
                time.sleep(0.1)
                continue
            if data:
                for b in data:
                    self.serial.send_byte(b)
            else:
                time.sleep(0.005)

    # ------------------------------------------------------------------
    # Common API
    # ------------------------------------------------------------------
    def is_connected(self):
        """Best-effort connection status.

        POSIX  : scans /proc/*/fd for handles pointing to our PTY.
        Windows: COM ports are exclusive on open — if our port is open,
                 "connected" is meaningless.  Always return False (green)
                 so the user knows the emulator side is fine.
        """
        if IS_WINDOWS:
            return False

        now = time.time()
        if now - self._last_check < self._check_interval:
            return self._is_connected_cache
        self._last_check = now

        try:
            target = self.slave_name
            my_pid = os.getpid()
            for entry in os.listdir('/proc'):
                if not entry.isdigit():
                    continue
                if int(entry) == my_pid:
                    continue
                fd_dir = f'/proc/{entry}/fd'
                try:
                    for fd in os.listdir(fd_dir):
                        try:
                            link = os.readlink(f'{fd_dir}/{fd}')
                            if link == target or link.startswith(target + ' '):
                                self._is_connected_cache = True
                                return True
                        except (OSError, PermissionError):
                            continue
                except (OSError, PermissionError):
                    continue
            self._is_connected_cache = False
            return False
        except Exception:
            return self._is_connected_cache

    def stop(self):
        self.running = False
        try:
            self.thread.join(timeout=1.0)
        except Exception:
            pass
        if IS_WINDOWS:
            try:
                self.py_serial.close()
            except Exception:
                pass
        else:
            try:
                os.close(self.master)
            except OSError:
                pass