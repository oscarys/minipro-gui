#!/usr/bin/env python3
"""
T48 MiniPro Device Programmer - UI Setup Module
Auto-generated UI class (pyuic6-style) for MiniProGUI.
Do NOT edit business logic here — see minipro_gui.py for that.

@author: Oscar Yanez-Suarez 2026
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QPushButton, QLabel, QLineEdit, QComboBox, QTextEdit,
    QGroupBox, QCheckBox, QSpinBox, QProgressBar, QSplitter
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


class Ui_MiniProGUI:
    """
    Pure UI class — contains only widget creation and layout.
    Mixed into MiniProGUI via setup_ui(self).
    """

    def setup_ui(self, main_window):
        """Build all widgets and layouts. Call once from __init__."""
        main_window.setWindowTitle("T48 MiniPro Device Programmer")
        main_window.setGeometry(100, 100, 1200, 800)

        # ── Central widget ────────────────────────────────────────────────
        central_widget = QWidget()
        main_window.setCentralWidget(central_widget)
        root_layout = QVBoxLayout(central_widget)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # ── Tab widget ────────────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_device_tab(),    "Device Info")
        self.tabs.addTab(self._build_read_write_tab(), "Read/Write")
        self.tabs.addTab(self._build_firmware_tab(),   "Firmware/Erase")
        self.tabs.addTab(self._build_config_tab(),     "Configuration")
        self.tabs.addTab(self._build_advanced_tab(),   "Advanced")
        splitter.addWidget(self.tabs)

        # ── Console panel ─────────────────────────────────────────────────
        console_group = QGroupBox("Console Output")
        console_layout = QVBoxLayout()

        # Console controls row
        console_controls = QHBoxLayout()
        self.clear_console_btn = QPushButton("Clear Console")
        console_controls.addWidget(self.clear_console_btn)

        self.debug_mode = QCheckBox("Debug Mode (show parsing)")
        self.debug_mode.setToolTip("Show detailed progress parsing information")
        console_controls.addWidget(self.debug_mode)
        console_controls.addStretch()
        console_layout.addLayout(console_controls)

        # Console text area
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont("Courier", 9))
        self.console.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4;")
        console_layout.addWidget(self.console)

        # Progress row
        progress_layout = QHBoxLayout()
        self.progress_label = QLabel("Ready")
        progress_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        progress_layout.addWidget(self.progress_bar)
        console_layout.addLayout(progress_layout)

        console_group.setLayout(console_layout)
        splitter.addWidget(console_group)
        splitter.setSizes([500, 300])

        root_layout.addWidget(splitter)

        # ── Status bar ────────────────────────────────────────────────────
        main_window.statusBar().showMessage("Ready")

    # ── Tab builders ──────────────────────────────────────────────────────

    def _build_device_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()

        # Programmer Information
        prog_group = QGroupBox("Programmer Information")
        prog_layout = QVBoxLayout()
        prog_buttons = QHBoxLayout()

        self.detect_btn = QPushButton("Detect Programmer")
        prog_buttons.addWidget(self.detect_btn)

        self.query_btn = QPushButton("Query Supported Programmers")
        prog_buttons.addWidget(self.query_btn)

        self.hw_check_btn = QPushButton("Hardware Check")
        prog_buttons.addWidget(self.hw_check_btn)

        prog_layout.addLayout(prog_buttons)
        prog_group.setLayout(prog_layout)
        layout.addWidget(prog_group)

        # Device Selection
        device_group = QGroupBox("Device Selection")
        device_layout = QVBoxLayout()

        info_label = QLabel(
            "💡 Common devices pre-loaded. Type to search or click "
            "'Load Device List' for all 13,000+ devices"
        )
        info_label.setStyleSheet("color: #64b5f6; font-style: italic;")
        info_label.setWordWrap(True)
        device_layout.addWidget(info_label)

        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Select Device:"))

        self.device_combo = QComboBox()
        self.device_combo.setEditable(True)
        self.device_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.device_combo.setPlaceholderText("Type to search (e.g., AT29C256)...")
        self.device_combo.setMinimumWidth(400)
        self.device_combo.setDuplicatesEnabled(False)
        self.device_combo.completer().setCompletionMode(
            self.device_combo.completer().CompletionMode.PopupCompletion
        )
        self.device_combo.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        search_layout.addWidget(self.device_combo)

        self.refresh_btn = QPushButton("Load Device List")
        self.refresh_btn.setToolTip("Load all supported devices (may take a moment)")
        search_layout.addWidget(self.refresh_btn)
        device_layout.addLayout(search_layout)

        quick_layout = QHBoxLayout()
        self.device_info_btn = QPushButton("Get Device Info")
        quick_layout.addWidget(self.device_info_btn)

        self.clear_device_btn = QPushButton("Clear Selection")
        quick_layout.addWidget(self.clear_device_btn)
        quick_layout.addStretch()
        device_layout.addLayout(quick_layout)

        device_group.setLayout(device_layout)
        layout.addWidget(device_group)

        # Chip Operations
        chip_group = QGroupBox("Chip Operations")
        chip_layout = QHBoxLayout()

        self.read_id_btn = QPushButton("Read Chip ID")
        chip_layout.addWidget(self.read_id_btn)

        self.pin_check_btn = QPushButton("Pin Contact Check")
        chip_layout.addWidget(self.pin_check_btn)

        self.blank_check_btn = QPushButton("Blank Check")
        chip_layout.addWidget(self.blank_check_btn)

        chip_group.setLayout(chip_layout)
        layout.addWidget(chip_group)

        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def _build_read_write_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()

        # Memory Type
        mem_group = QGroupBox("Memory Type")
        mem_layout = QHBoxLayout()
        mem_layout.addWidget(QLabel("Memory Type:"))
        self.memory_type = QComboBox()
        self.memory_type.addItems(["code", "data", "config", "user", "calibration"])
        mem_layout.addWidget(self.memory_type)
        mem_layout.addStretch()
        mem_group.setLayout(mem_layout)
        layout.addWidget(mem_group)

        # File Format
        format_group = QGroupBox("File Format")
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Format:"))
        self.file_format = QComboBox()
        self.file_format.addItems(["binary (default)", "ihex", "srec"])
        format_layout.addWidget(self.file_format)
        format_layout.addStretch()
        format_group.setLayout(format_layout)
        layout.addWidget(format_group)

        # Read from Device
        read_group = QGroupBox("Read from Device")
        read_layout = QVBoxLayout()

        read_file_layout = QHBoxLayout()
        read_file_layout.addWidget(QLabel("Output File:"))
        self.read_file = QLineEdit()
        read_file_layout.addWidget(self.read_file)
        self.read_browse_btn = QPushButton("Browse...")
        read_file_layout.addWidget(self.read_browse_btn)
        read_layout.addLayout(read_file_layout)

        read_buttons = QHBoxLayout()
        self.read_btn = QPushButton("Read Device")
        self.read_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        read_buttons.addWidget(self.read_btn)

        self.skip_id_check = QCheckBox("Skip ID Check")
        read_buttons.addWidget(self.skip_id_check)
        read_buttons.addStretch()
        read_layout.addLayout(read_buttons)

        read_group.setLayout(read_layout)
        layout.addWidget(read_group)

        # Write to Device
        write_group = QGroupBox("Write to Device")
        write_layout = QVBoxLayout()

        write_file_layout = QHBoxLayout()
        write_file_layout.addWidget(QLabel("Input File:"))
        self.write_file = QLineEdit()
        write_file_layout.addWidget(self.write_file)
        self.write_browse_btn = QPushButton("Browse...")
        write_file_layout.addWidget(self.write_browse_btn)
        write_layout.addLayout(write_file_layout)

        write_opts = QHBoxLayout()
        self.skip_erase    = QCheckBox("Skip Erase")
        self.skip_verify   = QCheckBox("Skip Verify")
        self.no_id_error   = QCheckBox("No ID Error")
        self.no_size_error = QCheckBox("No Size Error")
        for cb in (self.skip_erase, self.skip_verify, self.no_id_error, self.no_size_error):
            write_opts.addWidget(cb)
        write_opts.addStretch()
        write_layout.addLayout(write_opts)

        write_buttons = QHBoxLayout()
        self.write_btn = QPushButton("Write to Device")
        self.write_btn.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        write_buttons.addWidget(self.write_btn)

        self.verify_btn = QPushButton("Verify Device")
        write_buttons.addWidget(self.verify_btn)

        self.erase_btn = QPushButton("Erase Device")
        self.erase_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
        write_buttons.addWidget(self.erase_btn)
        write_buttons.addStretch()
        write_layout.addLayout(write_buttons)

        write_group.setLayout(write_layout)
        layout.addWidget(write_group)

        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def _build_firmware_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()

        # Erase Operations
        erase_group = QGroupBox("Erase Operations")
        erase_layout = QVBoxLayout()

        erase_info = QLabel("⚠️ Warning: Erasing will permanently delete all data on the device!")
        erase_info.setStyleSheet("color: #ff9800; font-weight: bold;")
        erase_layout.addWidget(erase_info)

        erase_buttons = QHBoxLayout()
        self.erase_fw_btn = QPushButton("Erase Device")
        self.erase_fw_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
        erase_buttons.addWidget(self.erase_fw_btn)
        erase_buttons.addStretch()
        erase_layout.addLayout(erase_buttons)

        erase_group.setLayout(erase_layout)
        layout.addWidget(erase_group)

        # Firmware Update
        firmware_group = QGroupBox("Firmware Update")
        firmware_layout = QVBoxLayout()

        fw_info = QLabel(
            "Update the T48 programmer firmware.\n"
            "Use UpdateT48.dat file from manufacturer."
        )
        firmware_layout.addWidget(fw_info)

        fw_file_layout = QHBoxLayout()
        fw_file_layout.addWidget(QLabel("Firmware File:"))
        self.firmware_file = QLineEdit()
        fw_file_layout.addWidget(self.firmware_file)
        self.fw_browse_btn = QPushButton("Browse...")
        fw_file_layout.addWidget(self.fw_browse_btn)
        firmware_layout.addLayout(fw_file_layout)

        fw_buttons = QHBoxLayout()
        self.fw_update_btn = QPushButton("Update Firmware")
        self.fw_update_btn.setStyleSheet("background-color: #ff9800; color: white; font-weight: bold;")
        fw_buttons.addWidget(self.fw_update_btn)
        fw_buttons.addStretch()
        firmware_layout.addLayout(fw_buttons)

        firmware_group.setLayout(firmware_layout)
        layout.addWidget(firmware_group)

        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def _build_config_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()

        # Voltage Settings
        voltage_group = QGroupBox("Voltage Settings (T48)")
        voltage_layout = QVBoxLayout()

        vpp_layout = QHBoxLayout()
        vpp_layout.addWidget(QLabel("VPP (Programming):"))
        self.vpp_voltage = QComboBox()
        self.vpp_voltage.addItems([
            "Default", "9", "9.5", "10", "11", "11.5", "12", "12.5",
            "13", "13.5", "14", "14.5", "15.5", "16", "16.5", "17", "18", "21", "25"
        ])
        vpp_layout.addWidget(self.vpp_voltage)
        vpp_layout.addStretch()
        voltage_layout.addLayout(vpp_layout)

        vdd_layout = QHBoxLayout()
        vdd_layout.addWidget(QLabel("VDD (Write):"))
        self.vdd_voltage = QComboBox()
        self.vdd_voltage.addItems(["Default", "3.3", "4", "4.5", "5", "5.5", "6.5"])
        vdd_layout.addWidget(self.vdd_voltage)
        vdd_layout.addStretch()
        voltage_layout.addLayout(vdd_layout)

        vcc_layout = QHBoxLayout()
        vcc_layout.addWidget(QLabel("VCC (Verify):"))
        self.vcc_voltage = QComboBox()
        self.vcc_voltage.addItems(["Default", "3.3", "4", "4.5", "5", "5.5", "6.5"])
        vcc_layout.addWidget(self.vcc_voltage)
        vcc_layout.addStretch()
        voltage_layout.addLayout(vcc_layout)

        voltage_group.setLayout(voltage_layout)
        layout.addWidget(voltage_group)

        # SPI Settings
        spi_group = QGroupBox("SPI Settings (T48)")
        spi_layout = QHBoxLayout()
        spi_layout.addWidget(QLabel("SPI Clock (MHz):"))
        self.spi_clock = QComboBox()
        self.spi_clock.addItems(["Default", "4", "8", "15", "30"])
        spi_layout.addWidget(self.spi_clock)
        spi_layout.addStretch()
        spi_group.setLayout(spi_layout)
        layout.addWidget(spi_group)

        # Programming Options
        prog_group = QGroupBox("Programming Options")
        prog_layout = QVBoxLayout()

        pulse_layout = QHBoxLayout()
        pulse_layout.addWidget(QLabel("Pulse Delay (μsec):"))
        self.pulse_delay = QSpinBox()
        self.pulse_delay.setRange(0, 65535)
        self.pulse_delay.setValue(0)
        pulse_layout.addWidget(self.pulse_delay)
        pulse_layout.addStretch()
        prog_layout.addLayout(pulse_layout)

        self.unprotect = QCheckBox("Unprotect before programming")
        self.protect   = QCheckBox("Protect after programming")
        prog_layout.addWidget(self.unprotect)
        prog_layout.addWidget(self.protect)

        prog_group.setLayout(prog_layout)
        layout.addWidget(prog_group)

        # ICSP Settings
        icsp_group = QGroupBox("ICSP Settings")
        icsp_layout = QVBoxLayout()
        self.icsp_vcc    = QCheckBox("Use ICSP with VCC")
        self.icsp_no_vcc = QCheckBox("Use ICSP without VCC")
        icsp_layout.addWidget(self.icsp_vcc)
        icsp_layout.addWidget(self.icsp_no_vcc)
        icsp_group.setLayout(icsp_layout)
        layout.addWidget(icsp_group)

        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def _build_advanced_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()

        # Logic / RAM IC Test
        logic_group = QGroupBox("Logic/RAM IC Test")
        logic_layout = QVBoxLayout()

        logic_info = QLabel(
            "Test RAM and Logic ICs for proper functionality.\n"
            "VCC voltage can be set in Configuration tab."
        )
        logic_layout.addWidget(logic_info)

        logic_buttons = QHBoxLayout()
        self.logic_test_btn = QPushButton("Run Logic Test")
        logic_buttons.addWidget(self.logic_test_btn)
        logic_buttons.addStretch()
        logic_layout.addLayout(logic_buttons)

        logic_group.setLayout(logic_layout)
        layout.addWidget(logic_group)

        # SPI Device Auto-Detection
        detect_group = QGroupBox("SPI Device Auto-Detection")
        detect_layout = QVBoxLayout()

        detect_info = QLabel("Auto-detect SPI 25xx series devices.")
        detect_layout.addWidget(detect_info)

        detect_opts = QHBoxLayout()
        detect_opts.addWidget(QLabel("Bus Width:"))
        self.auto_detect_width = QComboBox()
        self.auto_detect_width.addItems(["8-bit", "16-bit"])
        detect_opts.addWidget(self.auto_detect_width)

        self.auto_detect_btn = QPushButton("Auto-Detect")
        detect_opts.addWidget(self.auto_detect_btn)
        detect_opts.addStretch()
        detect_layout.addLayout(detect_opts)

        detect_group.setLayout(detect_layout)
        layout.addWidget(detect_group)

        # Custom Command
        custom_group = QGroupBox("Custom Command")
        custom_layout = QVBoxLayout()

        custom_info = QLabel("Run custom minipro commands directly.")
        custom_layout.addWidget(custom_info)

        custom_cmd_layout = QHBoxLayout()
        custom_cmd_layout.addWidget(QLabel("Command:"))
        self.custom_command = QLineEdit()
        self.custom_command.setPlaceholderText("e.g., -p AT29C256@DIP28 -r output.bin")
        custom_cmd_layout.addWidget(self.custom_command)
        custom_layout.addLayout(custom_cmd_layout)

        custom_buttons = QHBoxLayout()
        self.custom_run_btn = QPushButton("Execute")
        custom_buttons.addWidget(self.custom_run_btn)
        custom_buttons.addStretch()
        custom_layout.addLayout(custom_buttons)

        custom_group.setLayout(custom_layout)
        layout.addWidget(custom_group)

        layout.addStretch()
        widget.setLayout(layout)
        return widget
