import sys
from PyQt5.QtWidgets import QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox , QApplication
from CustomPyQt5 import DB_connect
import psycopg2

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.accessable = None

    def initUI(self):
        # Create UI elements
        self.setWindowTitle("Login Page")
        self.label_hostname = QLabel("Hostname:", self)
        self.label_username = QLabel("Username:", self)
        self.label_password = QLabel("Password:", self)
        self.label_port = QLabel("Port:", self)
        self.label_Database = QLabel("Database:", self)
        
        self.textbox_hostname = QLineEdit(self)
        self.textbox_username = QLineEdit(self)
        self.textbox_password = QLineEdit(self)
        self.textbox_password.setEchoMode(QLineEdit.Password)
        self.textbox_port = QLineEdit(self)
        self.textbox_Database = QLineEdit(self)

        self.textbox_hostname.setText("61.91.5.28")
        # self.textbox_username.setText("patchara_si")
        # self.textbox_password.setText("Pseg6jH4")
        self.textbox_port.setText("5432")
        self.textbox_Database.setText("master_config")

        self.button_login = QPushButton("Login", self)
        self.button_login.clicked.connect(self.submit_credentials)

        # Set layout
        layout = QVBoxLayout()
        layout.addWidget(self.label_hostname)
        layout.addWidget(self.textbox_hostname)
        layout.addWidget(self.label_username)
        layout.addWidget(self.textbox_username)
        layout.addWidget(self.label_password)
        layout.addWidget(self.textbox_password)
        layout.addWidget(self.label_port)
        layout.addWidget(self.textbox_port)
        layout.addWidget(self.label_Database)
        layout.addWidget(self.textbox_Database)
        layout.addWidget(self.button_login)

        self.setLayout(layout)

    def submit_credentials(self):
        self.Database = self.textbox_Database.text()
        self.username = self.textbox_username.text()
        self.password = self.textbox_password.text()
        self.hostname = self.textbox_hostname.text()
        self.port = self.textbox_port.text()
        self.login_approval()

    def get_userProfile(self):
        database = self.Database
        user = self.username
        psw = self.password
        host = self.hostname
        port = self.port
        return [database,user,psw,host,port]

    def login_approval(self):
        try:
            self.db = DB_connect.PostgreSQLDB(dbname=self.Database,
                               user=self.username,
                               password=self.password,
                               host=self.hostname,
                               port = self.port)
            is_connect = self.db.check_connect()
            QMessageBox.information(self, "Login Success", "Welcome to the program {} !!".format(self.username))
            self.close()  # Close the login window
            print(is_connect)
            self.accessable = True
            
        except (psycopg2.DatabaseError, Exception) as e:
            print(e)
            QMessageBox.warning(self, "Login Failed", str(e))
            self.accessable = False