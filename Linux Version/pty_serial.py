"""Bridge entre o SerialPort emulado e um pseudo-terminal real."""
import os
import pty
import select
import threading
import fcntl
import tty
import termios
import time


class PTYBridge:
    def __init__(self, serial):
        self.serial = serial
        self.master, self.slave = pty.openpty()
        self.slave_name = os.ttyname(self.slave)

        flags = fcntl.fcntl(self.master, fcntl.F_GETFL)
        fcntl.fcntl(self.master, fcntl.F_SETFL, flags | os.O_NONBLOCK)

        try:
            tty.setraw(self.slave)
        except Exception:
            pass

        # Fecha o slave no processo do emulador. O caminho /dev/pts/N continua
        # existindo e pode ser aberto por programas externos (picocom, minicom).
        os.close(self.slave)

        self._is_connected_cache = False
        self._last_check = 0.0
        self._check_interval = 0.5  # cache de 500 ms para não fritar a CPU

        serial.on_tx_byte = self._on_tx
        self.running = True
        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()

    def is_connected(self):
        """Retorna True se algum OUTRO processo tem /dev/pts/N aberto."""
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
                            # O link pode ser exatamente "/dev/pts/N" ou
                            # "/dev/pts/N (deleted)"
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

    def _on_tx(self, byte):
        try:
            os.write(self.master, bytes([byte]))
        except (BlockingIOError, OSError):
            pass

    def _reader(self):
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
                    # EIO: ninguém tem o slave aberto. Não é erro real,
                    # apenas indica que a porta está livre no momento.
                    time.sleep(0.1)
                    continue
                for b in data:
                    self.serial.send_byte(b)

    def stop(self):
        self.running = False
        try:
            self.thread.join(timeout=1.0)
        except Exception:
            pass
        try:
            os.close(self.master)
        except OSError:
            pass