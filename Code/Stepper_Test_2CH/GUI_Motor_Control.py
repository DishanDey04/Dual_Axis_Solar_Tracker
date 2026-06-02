import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None


class StepperGui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Stepper Control GUI")
        self.geometry("600x330")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.serial_port = None
        self.serial_lock = threading.Lock()
        self.continuous_sending = False
        self.continuous_thread = None

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        frame = ttk.Frame(self, padding=16)
        frame.grid(row=0, column=0, sticky="nsew")

        # Define larger fonts
        label_font = ("Arial", 11, "bold")
        value_font = ("Arial", 13, "bold")
        button_font = ("Arial", 11, "bold")
        status_font = ("Arial", 10)

        ttk.Label(frame, text="ESP32 Serial Port:", font=label_font).grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.port_combo = ttk.Combobox(frame, width=28, state="readonly", font=("Arial", 11))
        self.port_combo.grid(row=0, column=1, padx=(12, 0), sticky="w", pady=(0, 8))

        self.refresh_button = ttk.Button(frame, text="Refresh", command=self._refresh_ports)
        self.refresh_button.grid(row=0, column=2, padx=(12, 0), pady=(0, 8))

        self.connect_button = ttk.Button(frame, text="Connect", command=self._connect)
        self.connect_button.grid(row=1, column=0, columnspan=3, pady=(8, 16), sticky="ew")

        ttk.Label(frame, text="Motor 1 Angle (0–360):", font=label_font).grid(row=2, column=0, sticky="w", pady=(12, 8))
        self.motor1_value = tk.IntVar(value=0)
        self.motor1_slider = ttk.Scale(frame, from_=0, to=360, orient="horizontal", variable=self.motor1_value, length=300)
        self.motor1_slider.grid(row=2, column=1, columnspan=2, sticky="ew", pady=(12, 8))
        self.motor1_label = ttk.Label(frame, text="0°", font=value_font, foreground="blue")
        self.motor1_label.grid(row=2, column=3, padx=(12, 0), pady=(12, 8))

        ttk.Label(frame, text="Motor 2 Angle (0–360):", font=label_font).grid(row=3, column=0, sticky="w", pady=(12, 8))
        self.motor2_value = tk.IntVar(value=0)
        self.motor2_slider = ttk.Scale(frame, from_=0, to=360, orient="horizontal", variable=self.motor2_value, length=300)
        self.motor2_slider.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(12, 8))
        self.motor2_label = ttk.Label(frame, text="0°", font=value_font, foreground="blue")
        self.motor2_label.grid(row=3, column=3, padx=(12, 0), pady=(12, 8))

        # Continuous sending checkbox
        self.continuous_var = tk.BooleanVar(value=False)
        self.continuous_check = ttk.Checkbutton(frame, text="Continuous Send", variable=self.continuous_var, command=self._toggle_continuous)
        self.continuous_check.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 8))

        self.send_button = ttk.Button(frame, text="Send Angles", command=self._send_angles, state="disabled")
        self.send_button.grid(row=4, column=2, columnspan=2, pady=(8, 8), sticky="ew", padx=(0, 0))

        self.stop_button = ttk.Button(frame, text="Stop", command=self._stop_continuous, state="disabled")
        self.stop_button.grid(row=5, column=0, columnspan=4, pady=(0, 12), sticky="ew")

        self.status_label = ttk.Label(frame, text="Status: Not connected", foreground="blue", font=status_font)
        self.status_label.grid(row=6, column=0, columnspan=4, pady=(8, 0), sticky="w")

        self.motor1_value.trace_add("write", self._update_angle_labels)
        self.motor2_value.trace_add("write", self._update_angle_labels)

        for i in range(4):
            frame.columnconfigure(i, weight=1)

    def _update_angle_labels(self, *_):
        self.motor1_label.config(text=f"{self.motor1_value.get():03d}°")
        self.motor2_label.config(text=f"{self.motor2_value.get():03d}°")
        
        # If continuous mode is ON, send angles as slider moves
        if self.continuous_var.get() and self.serial_port and self.serial_port.is_open:
            self._send_angles_internal()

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
            # Enable send button only if continuous mode is OFF
            if not self.continuous_var.get():
                self.send_button.config(state="normal")
            self.status_label.config(text=f"Status: Connected to {selected_port}", foreground="green")
        except serial.SerialException as exc:
            self.serial_port = None
            messagebox.showerror("Connection Failed", f"Could not open port {selected_port}:\n{exc}")
            self.status_label.config(text="Status: Connection failed", foreground="red")

    def _disconnect(self):
        if self.serial_port is not None:
            with self.serial_lock:
                try:
                    self.serial_port.close()
                except Exception:
                    pass
            self.serial_port = None

        self.connect_button.config(text="Connect")
        self.send_button.config(state="disabled")
        self.status_label.config(text="Status: Disconnected", foreground="orange")

    def _send_angles(self):
        """Send angles once (when continuous mode is OFF)"""
        if self.serial_port is None or not self.serial_port.is_open:
            messagebox.showwarning("Not Connected", "Please connect to a COM port before sending instructions.")
            self.status_label.config(text="Status: Not connected", foreground="red")
            return

        self._send_angles_internal()

    def _send_angles_internal(self):
        """Internal function to send angles"""
        if self.serial_port is None or not self.serial_port.is_open:
            return

        angle1 = int(self.motor1_value.get())
        angle2 = int(self.motor2_value.get())
        packet = f"A{angle1:03d} B{angle2:03d}\n"

        try:
            with self.serial_lock:
                self.serial_port.write(packet.encode("ascii"))
                self.serial_port.flush()
            self.status_label.config(text=f"Status: Sent {angle1}°, {angle2}°", foreground="green")
        except serial.SerialException as exc:
            messagebox.showerror("Send Failed", f"Could not send data:\n{exc}")
            self.status_label.config(text="Status: Send failed", foreground="red")

    def _send_continuous(self):
        """Continuously send angles in a background thread"""
        import time
        while self.continuous_sending:
            if self.serial_port is None or not self.serial_port.is_open:
                self.continuous_sending = False
                self.status_label.config(text="Status: Connection lost", foreground="red")
                break

            angle1 = int(self.motor1_value.get())
            angle2 = int(self.motor2_value.get())
            packet = f"A{angle1:03d} B{angle2:03d}\n"

            try:
                with self.serial_lock:
                    self.serial_port.write(packet.encode("ascii"))
                    self.serial_port.flush()
            except serial.SerialException:
                self.continuous_sending = False
                self.status_label.config(text="Status: Send failed", foreground="red")
                break

            time.sleep(0.1)  # Send every 100ms

    def _toggle_continuous(self):
        """Enable/disable continuous mode"""
        if not self.serial_port or not self.serial_port.is_open:
            messagebox.showwarning("Not Connected", "Please connect to a COM port first.")
            self.continuous_var.set(False)
            return

        if self.continuous_var.get():
            # Turn ON continuous mode
            self.send_button.config(state="disabled")
            self.stop_button.config(state="normal")
            self.status_label.config(text="Status: Continuous mode ON - Move sliders to send angles", foreground="green")
        else:
            # Turn OFF continuous mode
            self.send_button.config(state="normal")
            self.stop_button.config(state="disabled")
            self.status_label.config(text="Status: Continuous mode OFF - Click 'Send Angles' to send", foreground="orange")

    def _stop_continuous(self):
        """Stop continuous sending"""
        self.continuous_var.set(False)
        self.send_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Status: Continuous mode stopped", foreground="orange")

    def on_close(self):
        self.continuous_sending = False
        self._disconnect()
        self.destroy()


def main():
    app = StepperGui()
    app.mainloop()


if __name__ == "__main__":
    main()
