#!/usr/bin/env python3
"""
T48 MiniPro Device Programmer GUI
A PyQt6 frontend for the minipro command-line tool.

UI layout lives in ui_minipro.py (or load minipro_gui.ui with Qt Designer).
Business logic lives here.

@author: Oscar Yanez-Suarez 2026
"""

import sys
import subprocess
import os
import re

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSettings
from PyQt6.QtGui import QFont, QTextCursor, QColor, QPalette

from ui_minipro import Ui_MiniProGUI


# ─────────────────────────────────────────────────────────────────────────────
# Background worker thread
# ─────────────────────────────────────────────────────────────────────────────

class CommandThread(QThread):
    """Thread for running minipro commands without blocking the GUI."""

    output_received  = pyqtSignal(str)
    error_received   = pyqtSignal(str)
    finished_signal  = pyqtSignal(int)
    progress_update  = pyqtSignal(int, str)   # (percentage, status_text)
    debug_output     = pyqtSignal(str)

    def __init__(self, command, debug_mode=False):
        super().__init__()
        self.command    = command
        self.debug_mode = debug_mode

    # ── Progress parsing ──────────────────────────────────────────────────

    def parse_progress(self, line):
        """Parse minipro output for progress information."""
        clean_line = re.sub(r'\x1b\[[0-9;]*[a-zA-Z]', '', line).strip()

        if self.debug_mode:
            self.debug_output.emit(f"[PARSE] Raw: {repr(line.strip())}")
            if clean_line != line.strip():
                self.debug_output.emit(f"[PARSE] Clean: {clean_line}")

        # Operation start indicators
        low = clean_line.lower()
        if any(w in low for w in ['reading device', 'reading code', 'reading']):
            if 'chip id' not in low and 'id:' not in low:
                self.progress_update.emit(5, "Reading device...")
                if self.debug_mode:
                    self.debug_output.emit("[PROGRESS] Detected: Reading operation")
        elif any(w in low for w in ['writing jedec', 'writing code', 'writing']):
            if 'protection' not in low:
                self.progress_update.emit(5, "Writing to device...")
                if self.debug_mode:
                    self.debug_output.emit("[PROGRESS] Detected: Writing operation")
        elif any(w in low for w in ['verifying', 'verify']):
            self.progress_update.emit(5, "Verifying...")
            if self.debug_mode:
                self.debug_output.emit("[PROGRESS] Detected: Verifying operation")
        elif 'erasing' in low:
            self.progress_update.emit(5, "Erasing device...")
            if self.debug_mode:
                self.debug_output.emit("[PROGRESS] Detected: Erasing operation")

        # Percentage pattern  e.g. "Writing jedec file... 50%"
        pct = re.search(r'(\d+)\s*%', clean_line)
        if pct:
            percentage = int(pct.group(1))
            operation  = (
                "Writing"   if "writing"   in low else
                "Reading"   if "reading"   in low else
                "Verifying" if "verifying" in low else
                "Erasing"   if "erasing"   in low else
                "Progress"
            )
            self.progress_update.emit(percentage, f"{operation}: {percentage}%")
            if self.debug_mode:
                self.debug_output.emit(
                    f"[PROGRESS] Percentage found: {percentage}% (operation: {operation})"
                )

        # Byte progress  e.g. "1024/4096 bytes"
        bm = re.search(r'(\d+)\s*[/\s]+\s*(\d+)\s*(?:bytes|B|b)', clean_line, re.IGNORECASE)
        if bm:
            current, total = int(bm.group(1)), int(bm.group(2))
            if total > 0:
                percentage = int((current / total) * 100)
                self.progress_update.emit(percentage, f"Progress: {current}/{total} bytes")
                if self.debug_mode:
                    self.debug_output.emit(
                        f"[PROGRESS] Bytes found: {current}/{total} -> {percentage}%"
                    )

        # Time + OK  e.g. "3.37 Sec  OK"
        if re.search(r'([\d.]+)\s*(ms|sec|s)\s+ok', low):
            self.progress_update.emit(100, "Complete!")
            if self.debug_mode:
                self.debug_output.emit("[PROGRESS] Time + OK detected - operation complete")

        # Simple completion strings
        if low.strip() in ['ok', 'verification ok', 'done', 'complete', 'success']:
            self.progress_update.emit(100, "Complete!")
            if self.debug_mode:
                self.debug_output.emit("[PROGRESS] Completion detected")

        if 'verification ok' in low:
            self.progress_update.emit(100, "Verification OK!")
            if self.debug_mode:
                self.debug_output.emit("[PROGRESS] Verification success detected")

    @staticmethod
    def _clean(line):
        """Strip ANSI escape sequences for display in the console."""
        return re.sub(r'\x1b\[[0-9;]*[a-zA-Z]', '', line)

    # ── Thread entry point ────────────────────────────────────────────────

    def run(self):
        try:
            command = self.command
            # stdbuf disabled - was injecting stray bytes into the stream
            # import shutil
            # if shutil.which('stdbuf'):
            #     command = f"stdbuf -o0 -e0 {self.command}"

            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=0,
                universal_newlines=True,
            )

            import select

            if hasattr(select, 'select'):
                cur_out = ""
                cur_err = ""

                while True:
                    readable, _, _ = select.select([process.stdout, process.stderr], [], [], 0.1)
                    for stream in readable:
                        ch = stream.read(1)
                        if not ch:
                            continue
                        if stream == process.stderr:
                            cur_err += ch
                            if ch == '\n':
                                # Take the last \r-separated segment (what a terminal shows)
                                visible = cur_err.split('\r')[-1]
                                if visible.strip():
                                    self.output_received.emit(self._clean(visible))
                                    self.parse_progress(visible)
                                cur_err = ""
                        else:
                            cur_out += ch
                            if ch == '\n':
                                visible = cur_out.split('\r')[-1]
                                if visible.strip():
                                    self.output_received.emit(self._clean(visible))
                                cur_out = ""

                    if process.poll() is not None:
                        break

                # Prepend any partial buffered line to the remaining drain
                # so fragments split across the loop boundary are reassembled.
                remaining_err = cur_err + process.stderr.read()
                if remaining_err:
                    for line in remaining_err.split('\n'):
                        visible = line.split('\r')[-1]
                        if visible.strip():
                            self.output_received.emit(self._clean(visible) + '\n')
                            self.parse_progress(visible)

                remaining_out = cur_out + process.stdout.read()
                if remaining_out:
                    for line in remaining_out.split('\n'):
                        visible = line.split('\r')[-1]
                        if visible.strip():
                            self.output_received.emit(self._clean(visible) + '\n')

            else:
                # Windows fallback
                import threading

                def read_stderr():
                    cur = ""
                    while True:
                        ch = process.stderr.read(1)
                        if not ch:
                            break
                        if ch == '\r':
                            cur = ""   # CR resets the line; discard fragment
                        else:
                            cur += ch
                            if ch == '\n':
                                if cur.strip():
                                    self.output_received.emit(self._clean(cur))
                                    self.parse_progress(cur)
                                cur = ""

                def read_stdout():
                    for line in process.stdout:
                        self.output_received.emit(self._clean(line))

                t_err = threading.Thread(target=read_stderr, daemon=True)
                t_out = threading.Thread(target=read_stdout, daemon=True)
                t_err.start(); t_out.start()
                t_err.join();  t_out.join()

            returncode = process.wait()
            self.finished_signal.emit(returncode)

        except Exception as exc:
            self.error_received.emit(f"Error executing command: {exc}")
            self.finished_signal.emit(-1)


# ─────────────────────────────────────────────────────────────────────────────
# Main window
# ─────────────────────────────────────────────────────────────────────────────

class MiniProGUI(QMainWindow, Ui_MiniProGUI):
    """Main application window — logic only; UI comes from Ui_MiniProGUI."""

    def __init__(self):
        super().__init__()

        self.current_thread = None
        self.device_thread  = None
        self.settings       = QSettings("MiniProGUI", "T48Programmer")

        # Build the UI from ui_minipro.py
        self.setup_ui(self)

        # Wire up signals that the UI class left unconnected
        self._connect_signals()

        self.populate_common_devices()
        self.restore_settings()

    # ── Signal wiring ─────────────────────────────────────────────────────

    def _connect_signals(self):
        # Console controls
        self.clear_console_btn.clicked.connect(self.console.clear)

        # Device Info tab
        self.detect_btn.clicked.connect(self.detect_programmer)
        self.query_btn.clicked.connect(self.query_supported)
        self.hw_check_btn.clicked.connect(self.hardware_check)
        self.refresh_btn.clicked.connect(self.load_device_list)
        self.device_info_btn.clicked.connect(self.get_device_info)
        self.clear_device_btn.clicked.connect(lambda: self.device_combo.clearEditText())
        self.read_id_btn.clicked.connect(self.read_chip_id)
        self.pin_check_btn.clicked.connect(self.pin_check)
        self.blank_check_btn.clicked.connect(self.blank_check)

        # Read/Write tab
        self.read_browse_btn.clicked.connect(
            lambda: self.browse_file(self.read_file, save=True)
        )
        self.write_browse_btn.clicked.connect(
            lambda: self.browse_file(self.write_file, save=False)
        )
        self.read_btn.clicked.connect(self.read_device)
        self.write_btn.clicked.connect(self.write_device)
        self.verify_btn.clicked.connect(self.verify_device)
        self.erase_btn.clicked.connect(self.erase_device)

        # Firmware/Erase tab
        self.erase_fw_btn.clicked.connect(self.erase_device)
        self.fw_browse_btn.clicked.connect(
            lambda: self.browse_file(
                self.firmware_file, save=False,
                filter="Firmware Files (*.dat);;All Files (*)"
            )
        )
        self.fw_update_btn.clicked.connect(self.update_firmware)

        # Advanced tab
        self.logic_test_btn.clicked.connect(self.logic_test)
        self.auto_detect_btn.clicked.connect(self.auto_detect)
        self.custom_run_btn.clicked.connect(self.run_custom_command)

    # ── Initialisation helpers ────────────────────────────────────────────

    def populate_common_devices(self):
        """Populate dropdown with commonly used devices."""
        common_devices = [
            # EEPROM
            "AT28C64@DIP28", "AT28C256@DIP28", "AT29C256@DIP28", "AT29C512@DIP28",
            # EPROM
            "27C64@DIP28", "27C128@DIP28", "27C256@DIP28", "27C512@DIP28",
            # SPI Flash
            "W25Q32JV@SOIC8", "W25Q64JV@SOIC8", "W25Q128JV@SOIC8",
            "MX25L3206E@SOIC8", "MX25L6406E@SOIC8",
            # GAL/PAL
            "GAL16V8", "GAL16V8D", "GAL20V8", "GAL22V10",
            "GAL16V8@PLCC20", "GAL16V8@DIP20", "GAL20V8@PLCC28",
            # Microcontrollers
            "ATMEGA328P@DIP28", "ATMEGA16@DIP40", "ATMEGA32@DIP40",
            "PIC16F628A@DIP18", "PIC16F84A@DIP18", "PIC16F877A@DIP40",
            # Logic ICs
            "7404@DIP14", "7400@DIP14", "74HC00@DIP14", "74HC04@DIP14",
        ]
        self.device_combo.addItems(sorted(common_devices))
        self.device_combo.setCurrentIndex(-1)

    def restore_settings(self):
        """Restore saved settings."""
        last_device = self.settings.value("last_device", "")
        if last_device:
            self.device_combo.setCurrentText(last_device)

        geometry = self.settings.value("window_geometry")
        if geometry:
            self.restoreGeometry(geometry)

        last_read_file = self.settings.value("last_read_file", "")
        if last_read_file:
            self.read_file.setText(last_read_file)

        last_write_file = self.settings.value("last_write_file", "")
        if last_write_file:
            self.write_file.setText(last_write_file)

        idx = self.memory_type.findText(self.settings.value("last_memory_type", "code"))
        if idx >= 0:
            self.memory_type.setCurrentIndex(idx)

        idx = self.file_format.findText(self.settings.value("last_format", "binary (default)"))
        if idx >= 0:
            self.file_format.setCurrentIndex(idx)

    def save_settings(self):
        """Persist current settings."""
        self.settings.setValue("last_device",      self.device_combo.currentText())
        self.settings.setValue("window_geometry",  self.saveGeometry())
        self.settings.setValue("last_read_file",   self.read_file.text())
        self.settings.setValue("last_write_file",  self.write_file.text())
        self.settings.setValue("last_memory_type", self.memory_type.currentText())
        self.settings.setValue("last_format",      self.file_format.currentText())

    def closeEvent(self, event):
        self.save_settings()
        event.accept()

    # ── UI helper methods ─────────────────────────────────────────────────

    def browse_file(self, line_edit, save=False, filter="All Files (*)"):
        """Open a file browser dialog and populate line_edit."""
        last_dir = self.settings.value("last_directory", os.path.expanduser("~"))
        if save:
            filename, _ = QFileDialog.getSaveFileName(self, "Save File", last_dir, filter)
        else:
            filename, _ = QFileDialog.getOpenFileName(self, "Open File", last_dir, filter)
        if filename:
            line_edit.setText(filename)
            self.settings.setValue("last_directory", os.path.dirname(filename))

    def log_console(self, message, color=None):
        """Append a message to the console with optional colour."""
        cursor = self.console.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = cursor.charFormat()
        fmt.setForeground(QColor(color) if color else QColor("#d4d4d4"))
        cursor.setCharFormat(fmt)
        # Use insertText (plain text) instead of append() to avoid
        # QTextEdit interpreting the message as HTML (which mangles brackets etc.)
        text = message.rstrip('\r\n') + '\n'
        cursor.insertText(text)
        self.console.setTextCursor(cursor)
        self.console.ensureCursorVisible()

    def update_progress(self, percentage, status):
        """Update the progress bar and labels."""
        self.progress_bar.setValue(percentage)
        self.progress_label.setText(status)
        self.statusBar().showMessage(status)

    # ── Argument builders ─────────────────────────────────────────────────

    def get_device_arg(self):
        device = self.device_combo.currentText().strip()
        return f'-p "{device}"' if device else ""

    def get_memory_arg(self):
        mem = self.memory_type.currentText()
        return f"-c {mem}" if mem and mem != "code" else ""

    def get_format_arg(self):
        fmt = self.file_format.currentText()
        if "ihex" in fmt:
            return "-f ihex"
        if "srec" in fmt:
            return "-f srec"
        return ""

    def get_voltage_args(self):
        args = []
        if self.vpp_voltage.currentText() != "Default":
            args.append(f"--vpp {self.vpp_voltage.currentText()}")
        if self.vdd_voltage.currentText() != "Default":
            args.append(f"--vdd {self.vdd_voltage.currentText()}")
        if self.vcc_voltage.currentText() != "Default":
            args.append(f"--vcc {self.vcc_voltage.currentText()}")
        if self.spi_clock.currentText() != "Default":
            args.append(f"--spi_clock {self.spi_clock.currentText()}")
        if self.pulse_delay.value() > 0:
            args.append(f"--pulse {self.pulse_delay.value()}")
        return " ".join(args)

    def get_protection_args(self):
        args = []
        if self.unprotect.isChecked():
            args.append("-u")
        if self.protect.isChecked():
            args.append("-P")
        return " ".join(args)

    def get_icsp_args(self):
        if self.icsp_vcc.isChecked():
            return "-i"
        if self.icsp_no_vcc.isChecked():
            return "-I"
        return ""

    # ── Command runner ────────────────────────────────────────────────────

    def run_command(self, command):
        """Execute a minipro command in a background thread."""
        if self.current_thread and self.current_thread.isRunning():
            QMessageBox.warning(
                self, "Command Running",
                "A command is already running. Please wait for it to complete."
            )
            return

        self.log_console(f"$ minipro {command}\n", color="#4fc3f7")
        self.statusBar().showMessage("Running command...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Starting...")

        self.current_thread = CommandThread(
            f"minipro {command}",
            self.debug_mode.isChecked()
        )
        self.current_thread.output_received.connect(self.log_console)
        self.current_thread.error_received.connect(
            lambda msg: self.log_console(msg, color="#f44336")
        )
        self.current_thread.progress_update.connect(self.update_progress)
        self.current_thread.debug_output.connect(
            lambda msg: self.log_console(msg, color="#9c27b0")
        )
        self.current_thread.finished_signal.connect(self.command_finished)
        self.current_thread.start()

    def command_finished(self, returncode):
        """Handle command completion."""
        QTimer.singleShot(2000, lambda: self.progress_bar.setVisible(False))
        if returncode == 0:
            self.statusBar().showMessage("Command completed successfully", 3000)
            self.log_console("\n✓ Command completed successfully\n", color="#4caf50")
            self.progress_bar.setValue(100)
            self.progress_label.setText("Complete!")
        else:
            self.statusBar().showMessage(f"Command failed with code {returncode}", 5000)
            self.log_console(f"\n✗ Command failed with exit code {returncode}\n", color="#f44336")
            self.progress_label.setText("Failed")

    # ── Device Info tab actions ───────────────────────────────────────────

    def detect_programmer(self):
        self.run_command("-k")

    def query_supported(self):
        self.run_command("-Q")

    def hardware_check(self):
        reply = QMessageBox.question(
            self, "Hardware Check",
            "This will run a comprehensive hardware test.\n"
            "Make sure no chip is inserted.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.run_command("-t")

    def load_device_list(self):
        """Load all supported devices into the dropdown."""
        reply = QMessageBox.question(
            self, "Load Device List",
            "This will load 13,000+ supported devices into the dropdown.\n"
            "This may take a few moments.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.device_combo.clear()
        self.device_combo.addItem("Loading devices...")
        self.device_combo.setEnabled(False)

        class DeviceListThread(QThread):
            devices_loaded = pyqtSignal(list)

            def run(self):
                try:
                    result = subprocess.run(
                        ["minipro", "-l"], capture_output=True, text=True, timeout=30
                    )
                    devices = []
                    for line in result.stdout.split('\n'):
                        line = line.strip()
                        if not line or line.startswith('-') or line.startswith('Device'):
                            continue
                        if any(k in line.lower() for k in ['supported', 'device', 'name']):
                            continue
                        parts = line.split()
                        if parts:
                            name = parts[0]
                            if (name and not name.startswith('#') and
                                    name.lower() not in ['note:', 'warning:', 'error:', 'found', 'total']):
                                devices.append(name)
                    self.devices_loaded.emit(sorted(set(devices)))
                except Exception:
                    self.devices_loaded.emit([])

        self.device_thread = DeviceListThread()
        self.device_thread.devices_loaded.connect(self.populate_device_list)
        self.device_thread.start()

    def populate_device_list(self, devices):
        self.device_combo.clear()
        self.device_combo.setEnabled(True)
        if devices:
            self.device_combo.addItems(sorted(devices))
            self.statusBar().showMessage(f"Loaded {len(devices)} devices", 3000)
            self.log_console(f"✓ Loaded {len(devices)} devices into dropdown\n", color="#4caf50")
        else:
            QMessageBox.warning(
                self, "Load Failed",
                "Failed to load device list. Make sure minipro is installed."
            )
            self.statusBar().showMessage("Failed to load devices", 3000)

    def get_device_info(self):
        device = self.device_combo.currentText().strip()
        if not device:
            QMessageBox.warning(self, "Device Required", "Please select or enter a device name.")
            return
        self.run_command(f'-d "{device}"')

    def read_chip_id(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        self.run_command(f"{device_arg} -D")

    def pin_check(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        self.run_command(f"{device_arg} -z")

    def blank_check(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        self.run_command(f"{device_arg} -b {self.get_memory_arg()}".strip())

    # ── Read/Write tab actions ────────────────────────────────────────────

    def read_device(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        output_file = self.read_file.text().strip()
        if not output_file:
            QMessageBox.warning(self, "File Required", "Please specify an output file.")
            return
        command = (
            f'{device_arg} -r "{output_file}" '
            f'{self.get_memory_arg()} {self.get_format_arg()} '
            f'{"- x" if self.skip_id_check.isChecked() else ""}'.replace("- x", "-x")
        ).strip()
        self.run_command(command)

    def write_device(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        input_file = self.write_file.text().strip()
        if not input_file:
            QMessageBox.warning(self, "File Required", "Please specify an input file.")
            return
        if not os.path.exists(input_file):
            QMessageBox.warning(self, "File Not Found", f"File not found: {input_file}")
            return

        skip_erase   = "-e" if self.skip_erase.isChecked()    else ""
        skip_verify  = "-v" if self.skip_verify.isChecked()   else ""
        no_id_error  = "-y" if self.no_id_error.isChecked()   else ""
        no_size_error= "-s" if self.no_size_error.isChecked() else ""

        command = (
            f'{device_arg} -w "{input_file}" {self.get_memory_arg()} '
            f'{self.get_voltage_args()} {self.get_protection_args()} '
            f'{self.get_icsp_args()} {skip_erase} {skip_verify} '
            f'{no_id_error} {no_size_error}'
        ).strip()

        reply = QMessageBox.question(
            self, "Write Device",
            f"Write {input_file} to device?\n\n"
            "This will modify the device contents.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.run_command(command)

    def verify_device(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        input_file = self.write_file.text().strip()
        if not input_file:
            QMessageBox.warning(self, "File Required", "Please specify a file to verify against.")
            return
        if not os.path.exists(input_file):
            QMessageBox.warning(self, "File Not Found", f"File not found: {input_file}")
            return
        self.run_command(f'{device_arg} -m "{input_file}" {self.get_memory_arg()}'.strip())

    def erase_device(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        reply = QMessageBox.warning(
            self, "Erase Device",
            "⚠️ WARNING ⚠️\n\n"
            "This will permanently erase ALL data on the device!\n\n"
            "Are you sure you want to continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.run_command(f"{device_arg} -E")

    # ── Firmware/Erase tab actions ────────────────────────────────────────

    def update_firmware(self):
        fw_file = self.firmware_file.text().strip()
        if not fw_file:
            QMessageBox.warning(self, "File Required", "Please specify a firmware file.")
            return
        if not os.path.exists(fw_file):
            QMessageBox.warning(self, "File Not Found", f"File not found: {fw_file}")
            return
        reply = QMessageBox.warning(
            self, "Update Firmware",
            "⚠️ FIRMWARE UPDATE ⚠️\n\n"
            "This will update the programmer firmware.\n"
            "Do NOT disconnect during the update!\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.run_command(f'-F "{fw_file}"')

    # ── Advanced tab actions ──────────────────────────────────────────────

    def logic_test(self):
        device_arg = self.get_device_arg()
        if not device_arg:
            QMessageBox.warning(self, "Device Required", "Please enter a device name.")
            return
        vcc_arg = (
            f"--vcc {self.vcc_voltage.currentText()}"
            if self.vcc_voltage.currentText() != "Default" else ""
        )
        self.run_command(f"{device_arg} -T {vcc_arg}".strip())

    def auto_detect(self):
        width = "8" if "8-bit" in self.auto_detect_width.currentText() else "16"
        self.run_command(f"-a {width}")

    def run_custom_command(self):
        command = self.custom_command.text().strip()
        if not command:
            QMessageBox.warning(self, "Command Required", "Please enter a command.")
            return
        self.run_command(command)


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    os.environ.setdefault('QT_QPA_PLATFORM', 'xcb')

    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,          QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.WindowText,      Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Base,            QColor(25, 25, 25))
    palette.setColor(QPalette.ColorRole.AlternateBase,   QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ToolTipBase,     Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.ToolTipText,     Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Text,            Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Button,          QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ButtonText,      Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.BrightText,      Qt.GlobalColor.red)
    palette.setColor(QPalette.ColorRole.Link,            QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.Highlight,       QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
    app.setPalette(palette)

    window = MiniProGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
