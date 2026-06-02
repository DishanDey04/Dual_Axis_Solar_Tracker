import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None


class LDRGui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LDR Sensor Monitor")
        self.geometry("600x450")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.serial_port = None
        self.serial_lock = threading.Lock()
        self.reading_thread = None
        self.reading_active = False

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        frame = ttk.Frame(self, padding=16)
        frame.grid(row=0, column=0, sticky="nsew")

        # Define larger fonts
        label_font = ("Arial", 11, "bold")
        value_font = ("Arial", 14, "bold")
        status_font = ("Arial", 10)

        # Connection section
        ttk.Label(frame, text="ESP32 Serial Port:", font=label_font).grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.port_combo = ttk.Combobox(frame, width=28, state="readonly", font=("Arial", 11))
        self.port_combo.grid(row=0, column=1, padx=(12, 0), sticky="w", pady=(0, 8))

        self.refresh_button = ttk.Button(frame, text="Refresh", command=self._refresh_ports)
        self.refresh_button.grid(row=0, column=2, padx=(12, 0), pady=(0, 8))

        self.connect_button = ttk.Button(frame, text="Connect", command=self._connect)
        self.connect_button.grid(row=1, column=0, columnspan=3, pady=(8, 8), sticky="ew")

        self.start_stop_button = ttk.Button(frame, text="Start Reading", command=self._toggle_reading, state="disabled")
        self.start_stop_button.grid(row=2, column=0, columnspan=3, pady=(8, 16), sticky="ew")

        # LDR Sensors section
        ttk.Label(frame, text="LDR Sensors:", font=label_font).grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 8))

        # LDR 1
        ttk.Label(frame, text="LDR 1:", font=label_font).grid(row=3, column=0, sticky="w", pady=(8, 8))
        self.ldr1_label = ttk.Label(frame, text="0", font=value_font, foreground="blue")
        self.ldr1_label.grid(row=3, column=1, sticky="w", padx=(12, 0), pady=(8, 8))
        self.ldr1_progress = ttk.Progressbar(frame, mode='determinate', maximum=4095, length=200)
        self.ldr1_progress.grid(row=3, column=2, sticky="ew", padx=(12, 0), pady=(8, 8))

        # LDR 2
        ttk.Label(frame, text="LDR 2:", font=label_font).grid(row=4, column=0, sticky="w", pady=(8, 8))
        self.ldr2_label = ttk.Label(frame, text="0", font=value_font, foreground="blue")
        self.ldr2_label.grid(row=4, column=1, sticky="w", padx=(12, 0), pady=(8, 8))
        self.ldr2_progress = ttk.Progressbar(frame, mode='determinate', maximum=4095, length=200)
        self.ldr2_progress.grid(row=4, column=2, sticky="ew", padx=(12, 0), pady=(8, 8))

        # LDR 3
        ttk.Label(frame, text="LDR 3:", font=label_font).grid(row=5, column=0, sticky="w", pady=(8, 8))
        self.ldr3_label = ttk.Label(frame, text="0", font=value_font, foreground="blue")
        self.ldr3_label.grid(row=5, column=1, sticky="w", padx=(12, 0), pady=(8, 8))
        self.ldr3_progress = ttk.Progressbar(frame, mode='determinate', maximum=4095, length=200)
        self.ldr3_progress.grid(row=5, column=2, sticky="ew", padx=(12, 0), pady=(8, 8))

        # LDR 4
        ttk.Label(frame, text="LDR 4:", font=label_font).grid(row=6, column=0, sticky="w", pady=(8, 8))
        self.ldr4_label = ttk.Label(frame, text="0", font=value_font, foreground="blue")
        self.ldr4_label.grid(row=6, column=1, sticky="w", padx=(12, 0), pady=(8, 8))
        self.ldr4_progress = ttk.Progressbar(frame, mode='determinate', maximum=4095, length=200)
        self.ldr4_progress.grid(row=6, column=2, sticky="ew", padx=(12, 0), pady=(8, 8))

        # Status section
        self.status_label = ttk.Label(frame, text="Status: Not connected", foreground="blue", font=status_font)
        self.status_label.grid(row=8, column=0, columnspan=3, pady=(16, 0), sticky="w")

        for i in range(3):
            frame.columnconfigure(i, weight=1)

    def _refresh_ports(self):
        if serial is None:
            ports = []
        else:
            ports = [port.device for port in serial.tools.list_ports.comports()]

        self.port_combo["values"] = ports
        if ports:
            self.port_combo.current(0)
        else:
            self.port_combo.set("")

        self.status_label.config(text="Status: Select a serial port and connect", foreground="orange")

    def _connect(self):
        if serial is None:
            messagebox.showerror("Missing Dependency", "pyserial is required. Install it with:\npython -m pip install pyserial")
            return

        selected_port = self.port_combo.get().strip()
        if not selected_port:
            messagebox.showwarning("No Port Selected", "Please select a COM port before connecting.")
            return

        if self.serial_port and self.serial_port.is_open:
            self._disconnect()
            return

        try:
            self.serial_port = serial.Serial(port=selected_port, baudrate=115200, timeout=2)
            self.connect_button.config(text="Disconnect")
            self.start_stop_button.config(state="normal", text="Start Reading")
            self.reading_active = False
            self.status_label.config(text=f"Status: Connected to {selected_port}", foreground="green")
        except serial.SerialException as exc:
            self.serial_port = None
            messagebox.showerror("Connection Failed", f"Could not open port {selected_port}:\n{exc}")
            self.status_label.config(text="Status: Connection failed", foreground="red")

    def _disconnect(self):
        self.reading_active = False
        if self.serial_port is not None:
            with self.serial_lock:
                try:
                    self.serial_port.close()
                except Exception:
                    pass
            self.serial_port = None

        self.connect_button.config(text="Connect")
        self.start_stop_button.config(state="disabled", text="Start Reading")
        self.status_label.config(text="Status: Disconnected", foreground="orange")

    def _read_sensor_data(self):
        """Read sensor data from serial port in a background thread"""
        import time
        while self.reading_active:
            try:
                if self.serial_port is None or not self.serial_port.is_open:
                    break

                with self.serial_lock:
                    if self.serial_port.in_waiting > 0:
                        line = self.serial_port.readline().decode("utf-8").strip()
                        if line:
                            self._parse_and_update_ldr_data(line)
                    else:
                        time.sleep(0.05)
            except Exception as exc:
                self.status_label.config(text=f"Status: Read error - {str(exc)}", foreground="red")
                break

    def _toggle_reading(self):
        if self.serial_port is None or not self.serial_port.is_open:
            messagebox.showwarning("Not Connected", "Please connect to a serial port before starting readings.")
            self.start_stop_button.config(text="Start Reading")
            self.reading_active = False
            return

        if not self.reading_active:
            self.reading_active = True
            self.start_stop_button.config(text="Stop Reading")
            self.status_label.config(text="Status: Reading started", foreground="green")
            if self.reading_thread is None or not self.reading_thread.is_alive():
                self.reading_thread = threading.Thread(target=self._read_sensor_data, daemon=True)
                self.reading_thread.start()
        else:
            self.reading_active = False
            self.start_stop_button.config(text="Start Reading")
            self.status_label.config(text="Status: Reading stopped", foreground="orange")

    def _parse_and_update_ldr_data(self, data):
        """Parse LDR data and update GUI labels and progress bars"""
        try:
            # Expected format: L1:value1,L2:value2,L3:value3,L4:value4
            values = {}
            for item in data.split(","):
                if ":" in item:
                    key, val = item.split(":")
                    values[key.strip()] = int(val.strip())

            if "L1" in values:
                self.ldr1_label.config(text=str(values["L1"]))
                self.ldr1_progress["value"] = values["L1"]

            if "L2" in values:
                self.ldr2_label.config(text=str(values["L2"]))
                self.ldr2_progress["value"] = values["L2"]

            if "L3" in values:
                self.ldr3_label.config(text=str(values["L3"]))
                self.ldr3_progress["value"] = values["L3"]

            if "L4" in values:
                self.ldr4_label.config(text=str(values["L4"]))
                self.ldr4_progress["value"] = values["L4"]

            self.status_label.config(text=f"Status: Reading data...", foreground="green")
        except Exception as exc:
            self.status_label.config(text=f"Status: Parse error - {str(exc)}", foreground="red")

    def on_close(self):
        self.reading_active = False
        self._disconnect()
        self.destroy()


def main():
    app = LDRGui()
    app.mainloop()


if __name__ == "__main__":
    main()
