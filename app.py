import sys
import os
import time
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QListWidget, QPushButton, QLineEdit, QLabel, 
                             QSystemTrayIcon, QMenu)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QAction
import pyperclip

class ClipboardMonitor(QThread):
    """Background thread that watches the system clipboard for changes."""
    text_copied = pyqtSignal(str)

    def run(self):
        last_text = ""
        while True:
            try:
                current_text = pyperclip.paste()
                # If there's new text that isn't empty, send it to the UI
                if current_text and current_text != last_text:
                    self.text_copied.emit(current_text)
                    last_text = current_text
            except Exception:
                pass # Fail silently if clipboard is temporarily locked by OS
            time.sleep(0.5) # Check every half second

class ClipboardApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.start_monitoring()

    def init_ui(self):
        # 1. Main Window Settings
        self.setWindowTitle("Private Clipboard Manager")
        self.resize(400, 450)
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint) # Always on top

        # 2. Layout Elements
        layout = QVBoxLayout()
        
        # Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("🔍 Search your history...")
        self.search_bar.textChanged.connect(self.filter_history)
        layout.addWidget(self.search_bar)

        # History List
        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self.copy_selected_item)
        layout.addWidget(self.history_list)

        # Action Buttons Layout
        btn_layout = QHBoxLayout()
        
        self.copy_btn = QPushButton("Copy Selected")
        self.copy_btn.clicked.connect(self.copy_selected_item)
        btn_layout.addWidget(self.copy_btn)

        self.clear_btn = QPushButton("Clear All")
        self.clear_btn.clicked.connect(self.clear_history)
        btn_layout.addWidget(self.clear_btn)

        layout.addLayout(btn_layout)

        # Quick Instruction Footer
        self.footer = QLabel("💡 Tip: Double-click an item to copy it back to clipboard.")
        self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.footer.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(self.footer)

        self.setLayout(layout)

        # 3. Memory storage for clips (preserves formatting for search)
        self.all_clips = []

        # 4. System Tray Integration
        self.setup_tray_icon()

    def start_monitoring(self):
        """Launches the background clipboard sniffer."""
        self.monitor_thread = ClipboardMonitor()
        self.monitor_thread.text_copied.connect(self.add_to_history)
        self.monitor_thread.start()

    def add_to_history(self, text):
        """Adds a newly copied snippet to the top of the UI list."""
        text = text.strip()
        
        # Avoid duplicate entries in history
        if text in self.all_clips:
            self.all_clips.remove(text)
            
        self.all_clips.insert(0, text)
        self.update_list_display(self.all_clips)

    def update_list_display(self, items_to_show):
        """Refresh the UI list component with current items."""
        self.history_list.clear()
        for item in items_to_show:
            # Show previews if text spans multiple lines
            preview = item.replace('\n', ' ')
            if len(preview) > 50:
                preview = preview[:47] + "..."
            self.history_list.addItem(preview)

    def copy_selected_item(self):
        """Sends the highlighted list item back to system clipboard."""
        selected_row = self.history_list.currentRow()
        if selected_row >= 0:
            # Match filtered UI row back to actual stored text array
            current_displayed_items = [self.history_list.item(i).text() for i in range(self.history_list.count())]
            target_preview = current_displayed_items[selected_row]
            
            # Find matching original full text
            for original_text in self.all_clips:
                preview = original_text.replace('\n', ' ')
                if (len(preview) > 50 and preview[:47] == target_preview[:47]) or preview == target_preview:
                    pyperclip.copy(original_text)
                    break

    def filter_history(self):
        """Filters clips based on search queries."""
        query = self.search_bar.text().lower()
        filtered = [clip for clip in self.all_clips if query in clip.lower()]
        self.update_list_display(filtered)

    def clear_history(self):
        """Wipes the session logs clean."""
        self.all_clips.clear()
        self.history_list.clear()

    def setup_tray_icon(self):
        """Creates system tray capability to let app run in background."""
        self.tray_icon = QSystemTrayIcon(self)
        # Uses default application icon or a placeholder
        self.tray_icon.setIcon(QApplication.style().standardIcon(QApplication.StandardPixmap.SP_ComputerIcon))
        
        tray_menu = QMenu()
        show_action = QAction("Open Window", self)
        show_action.triggered.connect(self.show)
        
        quit_action = QAction("Quit App", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        
        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def closeEvent(self, event):
        """Overrides window close action to minimize to tray instead."""
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "Clipboard Manager",
            "App is running silently in the background.",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ClipboardApp()
    window.show()
    sys.exit(app.exec())
