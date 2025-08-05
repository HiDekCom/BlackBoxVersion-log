# login.py (Upgraded with auto-checking "Remember me")

import sys
import json
import os
from PyQt5.QtWidgets import (QWidget, QLabel, QLineEdit, QPushButton, QHBoxLayout, QMessageBox, QApplication, QCheckBox, QFrame, QCompleter, QVBoxLayout)
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtCore import Qt, QStringListModel
from CustomPyQt5 import DB_connect
import psycopg2
import keyring 

APP_NAME = "my-login-app"
USER_LIST_KEY = "__user_list__"

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        
        # --- Hard-coded connection details ---
        self.HOSTNAME = "61.91.5.28"
        self.PORT = "5432"
        self.DATABASE = "master_config"
        
        # --- Internal attributes ---
        self.accessable = False
        self.db = None
        self.user_profile = []
        self.known_users = []

        self.initUI()
        self.load_credentials() # Load all known users on startup

    def initUI(self):
        self.setWindowTitle("User Login")
        self.setFixedSize(400, 450)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setAlignment(Qt.AlignCenter)

        welcome_label = QLabel("Welcome", self)
        welcome_label.setAlignment(Qt.AlignCenter)
        
        self.password_input = QLineEdit(self)
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        
        self.remember_checkbox = QCheckBox("Remember me", self)
        self.login_button = QPushButton("LOGIN", self)
        
        main_layout.addWidget(welcome_label)
        main_layout.addSpacing(20)
        # สร้าง layout สำหรับ username และปุ่มลบ
        username_layout = QHBoxLayout()
        username_layout.setContentsMargins(0, 0, 0, 0)
        username_layout.setSpacing(5)

        # QLineEdit สำหรับกรอก username
        self.username_input = QLineEdit(self)
        self.username_input.setPlaceholderText("Username")

        # QCompleter setup
        self.completer_model = QStringListModel()
        self.completer = QCompleter(self.completer_model, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchContains)
        self.username_input.setCompleter(self.completer)

        # ปุ่มลบผู้ใช้ (✖) — กากบาทชัดเจน พื้นหลังแดงพอดี เป็นวงกลม
        self.clear_user_btn = QPushButton("✖", self)
        self.clear_user_btn.setFixedSize(40, 40)
        self.clear_user_btn.setStyleSheet("""
            background-color: #e74c3c;    /* แดงพอดี */
            color: #FFFFFF;               /* กากบาทเป็นสีขาว */
            border: none;
            border-radius: 20px;          /* ครึ่งนึงของขนาดปุ่ม = วงกลม */
            font-size: 18px;              /* ทำให้กากบาทใหญ่ขึ้น */
            font-weight: bold;
        """)
        self.clear_user_btn.clicked.connect(self.delete_selected_user)
        self.clear_user_btn.hide()

        # ใส่ใน layout แนวนอน
        username_layout.addWidget(self.username_input)
        username_layout.addWidget(self.clear_user_btn)

        # ใส่ layout นี้ใน main layout แทนบรรทัดเก่า
        main_layout.addLayout(username_layout)

        main_layout.addSpacing(10)
        main_layout.addWidget(self.password_input)
        main_layout.addSpacing(15)
        main_layout.addWidget(self.remember_checkbox)
        main_layout.addStretch()
        main_layout.addWidget(self.login_button)

        self.apply_stylesheet()
        
        self.login_button.clicked.connect(self.handle_login_attempt)
        self.password_input.returnPressed.connect(self.handle_login_attempt)
        self.completer.activated.connect(self.on_suggestion_selected)

    def apply_stylesheet(self):
        """Applies a modern blue theme to the login window."""
        self.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
            }
            QLabel {
                font-family: 'Segoe UI', Arial;
                font-size: 24px;
                font-weight: 300;
                color: #2c3e50;
            }
            QLineEdit {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                padding: 12px;
                font-size: 14px;
                background-color: #ecf0f1;
            }
            QLineEdit:focus {
                border: 1px solid #2980B9;
            }
            QCheckBox {
                font-size: 13px;
                color: #34495e;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QPushButton {
                background-color: #2980B9;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 13px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3498DB;
            }
            QPushButton:pressed {
                background-color: #2471A3;
            }
            QAbstractItemView {
                background-color: white;
                border: 1px solid #bdc3c7;
                selection-background-color: #3498DB;
                selection-color: white;
                padding: 4px;
            }
        """)

    def handle_login_attempt(self):
        username = self.username_input.text()
        password = self.password_input.text()
        if not username or not password:
            QMessageBox.warning(self, "Input Error", "Username and Password cannot be empty.")
            return
        self.login_approval(username, password)
    
    def login_approval(self, username, password):
        try:
            self.user_profile = [self.DATABASE, username, password, self.HOSTNAME, self.PORT]
            self.db = DB_connect.PostgreSQLDB(dbname=self.DATABASE, user=username, password=password, host=self.HOSTNAME, port=self.PORT)
            
            if self.remember_checkbox.isChecked():
                self.save_credentials(username, password)
            else:
                self.clear_specific_credential(username)

            QMessageBox.information(self, "Login Success", f"Welcome to the program, {username}!")
            self.accessable = True
            self.close()

        except (psycopg2.DatabaseError, Exception) as e:
            QMessageBox.warning(self, "Login Failed", f"Could not connect.\nPlease check your credentials.\n\nError: {e}")
            self.accessable = False
            self.db = None

    def get_userProfile(self):
        return self.user_profile
    
    def load_credentials(self):
        self.known_users = []

        credential = keyring.get_credential(APP_NAME, None)
        if credential:
            self.known_users.append(credential.username)

        self.update_completer_model()


    def save_credentials(self, username, password):
        keyring.set_password(APP_NAME, username, password)
        if username not in self.known_users:
            self.known_users.append(username)
            self.update_completer_model()

    def clear_specific_credential(self, username_to_clear):
        try:
            keyring.delete_password(APP_NAME, username_to_clear)
        except keyring.errors.PasswordDeleteError:
            pass

        self.known_users.remove(username_to_clear) if username_to_clear in self.known_users else None
        self.update_completer_model()

    def update_completer_model(self):
        self.completer_model.setStringList(self.known_users)

    def on_suggestion_selected(self, username):
        password = keyring.get_password(APP_NAME, username)
        if password:
            self.password_input.setText(password)
            self.remember_checkbox.setChecked(True)
        self.username_input.setText(username)
        self.username_input.setFocus()

        if username in self.known_users:
            self.clear_user_btn.show()
        else:
            self.clear_user_btn.hide()

    def delete_selected_user(self):
        username = self.username_input.text().strip()
        if not username:
            return
        self.clear_specific_credential(username)
        self.username_input.clear()
        self.password_input.clear()
        self.clear_user_btn.hide()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    login_win = LoginWindow()
    login_win.show()
    sys.exit(app.exec_())