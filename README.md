# Southern_Cross_SBC_Emulator
A Southern Cross SBC Emulator written in Python

I was running some tests with Python and a Z80 assembler when the idea hit me—why not build an emulator for the Southern Cross Computer? Here's the result. There are two versions: one for Linux only, and the other for Linux and Windows. The User Manual and Technical Manual are also available in Portuguese (Brazil).

![Emulator - Main Screen](images/emulator.png)


Quick start:

Prepare the environment:

    On Linux:
    1. Create the SCC folder and copy the downloaded files into it.
    2. Enter the folder: cd SCC
    3. Create the virtual environment: $ python3 -m venv venv
    4. Activate the virtual environment: $ source venv/bin/activate
    5. Install the dependencies: $ pip install -r requirements.txt

    On Windows:
    1. Create the SCC folder and copy the downloaded files into it.
    2. Enter the folder: cd SCC
    3. Create the virtual environment: python -m venv venv
    4. Activate the virtual environment: venv\Scripts\activate.bat
    5. Install the dependencies: pip install -r requirements.txt

Basic command:

    python3 main.py SCM18-SC.hex

Optional flags:

    --no-acia   Disables the 6850 ACIA and its dedicated PTY.
    --no-pty    Disables the bit-bang PTY bridge (no serial ports).

On startup, the emulator prints the PTY paths to the console:

    [PTY bit-bang] /dev/pts/N
    [PTY ACIA]     /dev/pts/M


Keyboard Shorcut Table:
```text
Key            Action                                     Context
-----------    ---------------------------------------    --------------------
ESC            Exit emulator                              global
               Cancel file dialog                         file picker
               Exit memory edit mode                      mem_edit_mode

F1             Fn     (code 0x10)                         global
F2             Hardware reset                             global
F5             Pause / Resume                             global
F8             Clear all breakpoints                      global

Ctrl + B       Toggle breakpoint at current PC            global
Ctrl + O       Open "Load Intel HEX" dialog               global
Ctrl + S       Open "Save RAM as Intel HEX" dialog        global

Tab            Software step  (if paused and HW STEP OFF)
               or AD          (otherwise)

Shift (L/R)    SHIFT pressed (bit 6 of port 0x86)         global

0-9, A-F       key code 0x00-0x0F                         global
+, =, KP+      key code 0x12                              global
-, KP-         key code 0x13                              global
```


 Fun + key:

These commands belong to the SCMonitor firmware (not the emulator). The
emulator only delivers the corresponding key code (Fn = 0x10), and the
firmware decides what to do.

    Fn + 0   Executes the code at the current address
    Fn + 1   Receives Intel HEX file via serial
    Fn + 2   Marks start of memory block
    Fn + 3   Marks end of memory block
    Fn + 4   Copies the marked block to the current address
    Fn + 5   Computes checksum of the marked block
    Fn + 7   Toggles hardware single-step (HW STEP)
    Fn + 8   Plays demo music
    Fn + A   Plays user-programmed music
    Fn + C   Hex number guessing game
    Fn + D   Relay board test
    Fn + E   Matrix 8x8 test
    Fn + Fn  Opens the serial terminal (Monitor v1.5+)

    Enjoy it.
