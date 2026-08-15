# -*- coding: utf-8 -*-
"""
APC40 MK2 LED Mapper
Standalone Windows GUI - no third-party Python packages required.

Uses the APC40 MK2 MIDI protocol represented by AkaiAPC40Utils.java:
- RGB pads: MIDI Note On, channel = RGB type, note = pad index, velocity = color code.
- Solid mode = MIDI channel 0.
- 40 Clip Launch pads + 5 Scene Launch RGB buttons = 45 RGB controls.

Windows only: MIDI I/O is done directly through winmm.dll.
"""

import ctypes
from ctypes import wintypes
import json
import math
import os
import sys
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox

# -----------------------------
# APC40 MK2 palette from the supplied Java reference
# -----------------------------
PALETTE = ["000000", "1E1E1E", "7F7F7F", "FFFFFF", "FF4C4C", "FF0000", "590000", "190000", "FFBD6C", "FF5400", "591D00", "271B00", "FFFF4C", "FFFF00", "595900", "191900", "88FF4C", "54FF00", "1D5900", "142B00", "4CFF4C", "00FF00", "005900", "001900", "4CFF5E", "00FF19", "00590D", "001902", "4CFF88", "00FF55", "00591D", "001F12", "4CFFB7", "00FF99", "005935", "001912", "4CC3FF", "00A9FF", "004152", "001019", "4C88FF", "0055FF", "001D59", "000819", "4C4CFF", "0000FF", "000059", "000019", "874CFF", "5400FF", "190064", "0F0030", "FF4CFF", "FF00FF", "590059", "190019", "FF4C87", "FF0054", "59001D", "220013", "FF1500", "993500", "795100", "436400", "033900", "005735", "00547F", "0000FF", "00454F", "2500CC", "7F7F7F", "202020", "FF0000", "BDFF2D", "AFED06", "64FF09", "108B00", "00FF87", "00A9FF", "002AFF", "3F00FF", "7A00FF", "B21A7D", "402100", "FF4A00", "88E106", "72FF15", "00FF00", "3BFF26", "59FF71", "38FFCC", "5B8AFF", "3151C6", "877FE9", "D31DFF", "FF005D", "FF7F00", "B9B000", "90FF00", "835D07", "392B00", "144C10", "0D5038", "15152A", "16205A", "693C1C", "A8000A", "DE513D", "D86A1C", "FFE126", "9EE12F", "67B50F", "1E1E30", "DCFF6B", "80FFBD", "9A99FF", "8E66FF", "404040", "757575", "E0FFFF", "A00000", "350000", "1AD000", "074200", "B9B000", "3F3100", "B35F00", "4B1502"]

# MIDI RGB mode channels from the supplied reference:
# 0 = Solid
# 1..5 = One-shot 1/24 .. 1/2
# 6..10 = Pulse 1/24 .. 1/2
# 11..15 = Blink 1/24 .. 1/2
MODES = [
    ("Solid", 0),
    ("One-shot 1/24", 1),
    ("One-shot 1/16", 2),
    ("One-shot 1/8", 3),
    ("One-shot 1/4", 4),
    ("One-shot 1/2", 5),
    ("Pulse 1/24", 6),
    ("Pulse 1/16", 7),
    ("Pulse 1/8", 8),
    ("Pulse 1/4", 9),
    ("Pulse 1/2", 10),
    ("Blink 1/24", 11),
    ("Blink 1/16", 12),
    ("Blink 1/8", 13),
    ("Blink 1/4", 14),
    ("Blink 1/2", 15),
]
MODE_BY_NAME = {name: value for name, value in MODES}

# -----------------------------
# Windows Multimedia MIDI API
# -----------------------------
winmm = ctypes.WinDLL("winmm.dll")

class MIDIOUTCAPSW(ctypes.Structure):
    _fields_ = [
        ("wMid", wintypes.WORD),
        ("wPid", wintypes.WORD),
        ("vDriverVersion", wintypes.UINT),
        ("szPname", wintypes.WCHAR * 32),
        ("wTechnology", wintypes.WORD),
        ("wVoices", wintypes.WORD),
        ("wNotes", wintypes.WORD),
        ("wChannelMask", wintypes.WORD),
        ("dwSupport", wintypes.DWORD),
    ]

winmm.midiOutGetNumDevs.restype = wintypes.UINT
winmm.midiOutGetDevCapsW.argtypes = [
    wintypes.UINT, ctypes.POINTER(MIDIOUTCAPSW), wintypes.UINT
]
winmm.midiOutGetDevCapsW.restype = wintypes.UINT
winmm.midiOutOpen.argtypes = [
    ctypes.POINTER(wintypes.HANDLE), wintypes.UINT, wintypes.DWORD,
    wintypes.DWORD, wintypes.DWORD
]
winmm.midiOutOpen.restype = wintypes.UINT
winmm.midiOutShortMsg.argtypes = [wintypes.HANDLE, wintypes.DWORD]
winmm.midiOutShortMsg.restype = wintypes.UINT
winmm.midiOutReset.argtypes = [wintypes.HANDLE]
winmm.midiOutReset.restype = wintypes.UINT
winmm.midiOutClose.argtypes = [wintypes.HANDLE]
winmm.midiOutClose.restype = wintypes.UINT

MMSYSERR_NOERROR = 0

class MidiOut:
    def __init__(self):
        self.handle = None

    @staticmethod
    def devices():
        result = []
        count = int(winmm.midiOutGetNumDevs())
        for i in range(count):
            caps = MIDIOUTCAPSW()
            err = winmm.midiOutGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps))
            if err == MMSYSERR_NOERROR:
                result.append((i, caps.szPname))
        return result

    def open(self, device_id):
        self.close()
        h = wintypes.HANDLE()
        err = winmm.midiOutOpen(ctypes.byref(h), int(device_id), 0, 0, 0)
        if err != MMSYSERR_NOERROR:
            raise RuntimeError(f"midiOutOpen error {err}")
        self.handle = h

    def send_note_on(self, channel, note, velocity):
        if self.handle is None:
            raise RuntimeError("No hay una salida MIDI seleccionada.")
        status = 0x90 | (int(channel) & 0x0F)
        msg = status | ((int(note) & 0x7F) << 8) | ((int(velocity) & 0x7F) << 16)
        err = winmm.midiOutShortMsg(self.handle, msg)
        if err != MMSYSERR_NOERROR:
            raise RuntimeError(f"midiOutShortMsg error {err}")

    def all_notes_off(self):
        if self.handle is not None:
            for ch in range(16):
                self.send_note_on(ch, 123, 0)

    def close(self):
        if self.handle is not None:
            try:
                winmm.midiOutReset(self.handle)
                winmm.midiOutClose(self.handle)
            finally:
                self.handle = None

# -----------------------------
# Color helpers
# -----------------------------
def rgb(hex_value):
    h = hex_value.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

PALETTE_RGB = [rgb(h) for h in PALETTE]

def nearest_color_index(hex_value):
    r, g, b = rgb(hex_value)
    best_i = 0
    best_d = float("inf")
    # Same distance family used by the supplied Java utility.
    for i, (r2, g2, b2) in enumerate(PALETTE_RGB):
        rmean = (r + r2) // 2
        dr, dg, db = r-r2, g-g2, b-b2
        d = (((512+rmean)*dr*dr) >> 8) + 4*dg*dg + (((767-rmean)*db*db) >> 8)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i

# -----------------------------
# GUI
# -----------------------------
class APCMapper(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("APC40 MK2 LED Mapper")
        self.geometry("1120x760")
        self.minsize(980, 680)

        self.midi = MidiOut()
        self.device_map = {}
        self.selected_pad = 1
        self.pad_colors = [0] * 45
        self.pad_modes = [0] * 45

        self.status_var = tk.StringVar(value="Sin salida MIDI seleccionada")
        self.selected_var = tk.StringVar(value="Pad 1")
        self.hex_var = tk.StringVar(value="#000000")
        self.rgb_var = tk.StringVar(value="RGB 0, 0, 0")
        self.mode_var = tk.StringVar(value="Solid")

        self._build_ui()
        self.refresh_midi_devices()
        self._select_pad(1)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)

        top = ttk.Frame(root)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="MIDI OUT:").pack(side="left")
        self.midi_combo = ttk.Combobox(top, state="readonly", width=45)
        self.midi_combo.pack(side="left", padx=8)
        ttk.Button(top, text="Actualizar", command=self.refresh_midi_devices).pack(side="left")
        ttk.Button(top, text="Conectar", command=self.connect_midi).pack(side="left", padx=6)

        ttk.Label(top, textvariable=self.status_var).pack(side="right")

        main = ttk.Panedwindow(root, orient="horizontal")
        main.pack(fill="both", expand=True)

        left = ttk.Frame(main, padding=(0, 0, 12, 0))
        right = ttk.Frame(main, padding=(12, 0, 0, 0))
        main.add(left, weight=3)
        main.add(right, weight=2)

        # APC40-like 8 x 5 grid
        ttk.Label(left, text="CLIP LAUNCH", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.grid_frame = ttk.Frame(left)
        self.grid_frame.pack(pady=(8, 16))

        self.pad_widgets = {}
        for row in range(5):
            for col in range(8):
                pad_id = row * 8 + col + 1
                b = tk.Button(
                    self.grid_frame, text=str(pad_id), width=7, height=3,
                    relief="raised", bd=2,
                    command=lambda p=pad_id: self._select_pad(p)
                )
                b.grid(row=row, column=col, padx=4, pady=4)
                self.pad_widgets[pad_id] = b

        ttk.Label(left, text="SCENE LAUNCH", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        scene_frame = ttk.Frame(left)
        scene_frame.pack(pady=8)
        for i in range(5):
            pad_id = 41 + i
            b = tk.Button(
                scene_frame, text=f"SCENE {i+1}", width=11, height=2,
                relief="raised", bd=2,
                command=lambda p=pad_id: self._select_pad(p)
            )
            b.grid(row=0, column=i, padx=4)
            self.pad_widgets[pad_id] = b

        ttk.Separator(left).pack(fill="x", pady=10)
        ttk.Label(left, text="Nota: los 45 controles RGB usan el protocolo oficial de la APC40 MK2.",
                  foreground="#666").pack(anchor="w")

        # Right panel
        selected = ttk.LabelFrame(right, text="Pad seleccionado", padding=12)
        selected.pack(fill="x")

        ttk.Label(selected, textvariable=self.selected_var, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        self.preview = tk.Label(selected, text="     ", width=10, height=2, relief="sunken")
        self.preview.pack(pady=12)

        row = ttk.Frame(selected)
        row.pack(fill="x")
        ttk.Label(row, text="Color elegido:").pack(side="left")
        ttk.Label(row, textvariable=self.hex_var, font=("Consolas", 11, "bold")).pack(side="left", padx=8)
        ttk.Button(row, text="Elegir color…", command=self.choose_custom_color).pack(side="right")

        ttk.Label(selected, textvariable=self.rgb_var).pack(anchor="w", pady=(4, 10))

        ttk.Label(selected, text="Modo LED:").pack(anchor="w")
        self.mode_combo = ttk.Combobox(
            selected, textvariable=self.mode_var,
            values=[x[0] for x in MODES], state="readonly"
        )
        self.mode_combo.pack(fill="x", pady=(4, 10))

        ttk.Button(selected, text="APLICAR AL PAD", command=self.apply_selected).pack(fill="x", pady=3)
        ttk.Button(selected, text="APLICAR A TODOS", command=self.apply_all).pack(fill="x", pady=3)
        ttk.Button(selected, text="APAGAR TODOS", command=self.clear_all).pack(fill="x", pady=3)

        palette_box = ttk.LabelFrame(right, text="Paleta APC40 MK2", padding=8)
        palette_box.pack(fill="both", expand=True, pady=(12, 0))

        self.palette_canvas = tk.Canvas(palette_box, highlightthickness=0)
        self.palette_canvas.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(palette_box, orient="vertical", command=self.palette_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.palette_canvas.configure(yscrollcommand=scrollbar.set)

        self.palette_inner = ttk.Frame(self.palette_canvas)
        self.palette_window = self.palette_canvas.create_window((0, 0), window=self.palette_inner, anchor="nw")
        self.palette_inner.bind(
            "<Configure>",
            lambda e: self.palette_canvas.configure(scrollregion=self.palette_canvas.bbox("all"))
        )

        self.palette_buttons = []
        for i, hx in enumerate(PALETTE):
            btn = tk.Button(
                self.palette_inner, width=3, height=1, bg="#" + hx,
                relief="flat", bd=1,
                command=lambda idx=i: self.select_palette_color(idx)
            )
            btn.grid(row=i // 8, column=i % 8, padx=2, pady=2)
            self.palette_buttons.append(btn)

        bottom = ttk.Frame(root)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Button(bottom, text="Guardar configuración…", command=self.save_config).pack(side="left")
        ttk.Button(bottom, text="Cargar configuración…", command=self.load_config).pack(side="left", padx=6)
        ttk.Button(bottom, text="Salir", command=self.on_close).pack(side="right")

    def refresh_midi_devices(self):
        try:
            devs = MidiOut.devices()
        except Exception as e:
            messagebox.showerror("MIDI", f"No se pudieron enumerar las salidas MIDI:\n{e}")
            return
        self.device_map = {name: idx for idx, name in devs}
        names = list(self.device_map.keys())
        self.midi_combo["values"] = names
        if names:
            # Prefer an APC40 entry.
            preferred = next((n for n in names if "APC40" in n.upper()), names[0])
            self.midi_combo.set(preferred)
            self.status_var.set(f"{len(names)} salida(s) MIDI detectada(s)")
        else:
            self.midi_combo.set("")
            self.status_var.set("No hay salidas MIDI")

    def connect_midi(self):
        name = self.midi_combo.get()
        if not name:
            messagebox.showwarning("MIDI", "Selecciona una salida MIDI.")
            return
        try:
            self.midi.open(self.device_map[name])
            self.status_var.set(f"Conectado: {name}")
            # Send current mapping so the APC40 immediately reflects it.
            self.apply_all(show_message=False)
        except Exception as e:
            messagebox.showerror("MIDI", str(e))

    def _select_pad(self, pad_id):
        self.selected_pad = pad_id
        self.selected_var.set(f"Pad {pad_id}" if pad_id <= 40 else f"Scene {pad_id-40}")
        idx = pad_id - 1
        hx = PALETTE[self.pad_colors[idx]]
        self.hex_var.set("#" + hx)
        r, g, b = rgb(hx)
        self.rgb_var.set(f"RGB {r}, {g}, {b}")
        self.mode_var.set(next(name for name, val in MODES if val == self.pad_modes[idx]))
        self._refresh_buttons()

    def _refresh_buttons(self):
        for pad_id, widget in self.pad_widgets.items():
            idx = pad_id - 1
            hx = PALETTE[self.pad_colors[idx]]
            # Slightly lighten text on dark colors.
            r, g, b = rgb(hx)
            lum = 0.299*r + 0.587*g + 0.114*b
            fg = "white" if lum < 145 else "black"
            widget.configure(bg="#" + hx, fg=fg, activebackground="#" + hx)
            widget.configure(relief="sunken" if pad_id == self.selected_pad else "raised")
        hx = self.hex_var.get().lstrip("#")
        self.preview.configure(bg="#" + hx)

    def select_palette_color(self, index):
        self.pad_colors[self.selected_pad - 1] = index
        hx = PALETTE[index]
        self.hex_var.set("#" + hx)
        r, g, b = rgb(hx)
        self.rgb_var.set(f"RGB {r}, {g}, {b}")
        self._refresh_buttons()

    def choose_custom_color(self):
        chosen = colorchooser.askcolor(
            color=self.hex_var.get(), title="Elige un color"
        )
        if not chosen or not chosen[1]:
            return
        hx = chosen[1].lstrip("#").upper()
        idx = nearest_color_index(hx)
        self.select_palette_color(idx)
        self.status_var.set(f"Color solicitado {hx}; APC40 usa {PALETTE[idx]} (código {idx})")

    def _send_pad(self, pad_id, color_idx, mode):
        # APC40 MK2:
        # Clip Launch 1-40: note 0x00-0x27, MIDI channel = RGB type.
        # Scene Launch 1-5: note 0x52-0x56, MIDI channel = RGB type.
        if pad_id <= 40:
            note = pad_id - 1
        else:
            note = 0x52 + (pad_id - 41)
        self.midi.send_note_on(mode, note, color_idx)

    def apply_selected(self):
        if self.midi.handle is None:
            messagebox.showwarning("MIDI", "Conecta primero una salida MIDI.")
            return
        idx = self.selected_pad - 1
        mode = MODE_BY_NAME[self.mode_var.get()]
        self.pad_modes[idx] = mode
        try:
            self._send_pad(self.selected_pad, self.pad_colors[idx], mode)
            self.status_var.set(f"{self.selected_var.get()}: {self.hex_var.get()} / {self.mode_var.get()}")
        except Exception as e:
            messagebox.showerror("MIDI", str(e))

    def apply_all(self, show_message=True):
        if self.midi.handle is None:
            if show_message:
                messagebox.showwarning("MIDI", "Conecta primero una salida MIDI.")
            return
        try:
            for pad_id in range(1, 46):
                idx = pad_id - 1
                self._send_pad(pad_id, self.pad_colors[idx], self.pad_modes[idx])
            self._refresh_buttons()
            self.status_var.set("Configuración enviada a la APC40 MK2")
        except Exception as e:
            if show_message:
                messagebox.showerror("MIDI", str(e))

    def clear_all(self):
        if self.midi.handle is None:
            messagebox.showwarning("MIDI", "Conecta primero una salida MIDI.")
            return
        try:
            for pad_id in range(1, 46):
                self._send_pad(pad_id, 0, 0)
                self.pad_colors[pad_id-1] = 0
                self.pad_modes[pad_id-1] = 0
            self._select_pad(self.selected_pad)
            self.status_var.set("Todos los LEDs apagados")
        except Exception as e:
            messagebox.showerror("MIDI", str(e))

    def save_config(self):
        path = filedialog.asksaveasfilename(
            title="Guardar configuración",
            defaultextension=".apc40.json",
            filetypes=[("APC40 Mapper", "*.apc40.json"), ("JSON", "*.json")]
        )
        if not path:
            return
        data = {
            "controller": "Akai APC40 MK2",
            "version": 1,
            "pads": [
                {"color_index": self.pad_colors[i], "mode": self.pad_modes[i]}
                for i in range(45)
            ]
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            self.status_var.set(f"Guardado: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Guardar", str(e))

    def load_config(self):
        path = filedialog.askopenfilename(
            title="Cargar configuración",
            filetypes=[("APC40 Mapper", "*.apc40.json"), ("JSON", "*.json")]
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            pads = data["pads"]
            if len(pads) != 45:
                raise ValueError("La configuración no contiene exactamente 45 controles.")
            for i, p in enumerate(pads):
                ci = int(p["color_index"])
                mode = int(p["mode"])
                if not (0 <= ci < len(PALETTE)) or not (0 <= mode <= 15):
                    raise ValueError(f"Valor inválido en pad {i+1}")
                self.pad_colors[i] = ci
                self.pad_modes[i] = mode
            self._select_pad(self.selected_pad)
            self.apply_all(show_message=False)
            self.status_var.set(f"Cargado: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Cargar", str(e))

    def on_close(self):
        try:
            self.midi.close()
        finally:
            self.destroy()

if __name__ == "__main__":
    if sys.platform != "win32":
        messagebox.showerror("APC40 MK2 LED Mapper", "Este programa está diseñado para Windows.")
        raise SystemExit(1)
    app = APCMapper()
    app.mainloop()
