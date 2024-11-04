from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QGridLayout, QVBoxLayout,
    QHBoxLayout, QFrame, QRadioButton, QButtonGroup, QMessageBox
)
from PyQt5.QtCore import Qt, QStringListModel,QSize
import sys


class SMSConfigApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SMS Config Message Generator")
        self.setGeometry(100, 100, 1000, 300)
        self.setMaximumSize(1400,300)
        self.col_text = ["รายการ", "ค่า", "หน่วย", "คำอธิบาย", "sms code"]
        self.row_text = [
            "ค่า config สำหรับการออกตัวกระชาก",
            "ค่า config สำหรับการเบรคกระทันหัน",
            "ค่า config สำหรับการเข้าโค้งอันตราย : k",
            "ค่า config สำหรับการเข้าโค้งอันตรายที่ช่วงความเร็วต่ำ : W1",
            "ค่า config เงื่อนไขความเร็วช่วงความเร็วต่ำ : V1",
            "ค่า config สำหรับการเข้าโค้งอันตรายที่ช่วงความเร็ว : W2",
            "ค่า config เงื่อนไขความเร็วช่วงความเร็วสูง : V2"
        ]
        self.unitType_text = ["m/s²", "m/s²", "", "", "km/h", "", "km/h"]
        self.color_text = ["#0C0", "#F10", "#999", "#000", "#A0F", "#B33", "#BA0"]
        self.des_mess = "เมื่อค่าลดจะทำให้เกิดง่ายขึ้น"
        self.default_val = ["1.0", "1.0", "5.0", "16", "20", "6", "80"]
        self.radio_var = None
        self.dec_array = []
        self.hex_array = []
        self.entry_vars = []
        self.cols = 5
        self.rows = 8

        self.initUI()

    def initUI(self):
        layout = QGridLayout()

        # Create column headers
        for col, text in enumerate(self.col_text):
            label = QLabel(text)
            label.setAlignment(Qt.AlignCenter)
            layout.addWidget(label, 0, col)

        # Create row headers and units
        for row in range(self.rows - 1):
            R = QLabel(self.row_text[row])
            R.setStyleSheet(f"color: {self.color_text[row]}; font-weight: bold;")
            layout.addWidget(R, row + 1, 0)
            U = QLabel(self.unitType_text[row])
            U.setStyleSheet(f"color: {self.color_text[row]};")
            layout.addWidget(U, row + 1, 2)

        # Create Entry widgets for column 2 and store their QLineEdit
        for i in range(1, self.rows):
            entry = QLineEdit()
            entry.setText(self.default_val[i - 1])
            self.entry_vars.append(entry)
            layout.addWidget(entry, i, 1)

            if i != 5 and i != 7:
                D = QLabel(self.des_mess)
                D.setStyleSheet(f"color: {self.color_text[i - 1]}; font-weight: bold;")
                D.setAlignment(Qt.AlignCenter)
                layout.addWidget(D, i, 3)

        self.S = QLabel("")
        self.S.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.S, 4, 4)

        # Create the OK button
        B1_button = QPushButton("C̲onvert")
        B1_button.clicked.connect(self.B1_command)
        layout.addWidget(B1_button, 8, 0, 1, 1, Qt.AlignRight)

        # Output frame
        self.ER = QFrame()
        self.ER.setFrameShape(QFrame.Box)
        output_layout = QVBoxLayout()
        self.output_label = QLabel("")
        output_layout.addWidget(self.output_label)
        self.ER.setLayout(output_layout)
        layout.addWidget(self.ER, 8, 1, 1, 3)

        # Copy button
        Copy = QPushButton("Click here to copy")
        Copy.setStyleSheet(f"color: {self.color_text[1]};")
        Copy.clicked.connect(self.copy_to_clipboard)
        layout.addWidget(Copy, 5, 4)

        # Radio buttons for options
        frame = QFrame()
        frame_layout = QVBoxLayout()
        frame.setLayout(frame_layout)

        self.radio_group = QButtonGroup()
        radio_button1 = QRadioButton("DTRACK(B02T)")
        radio_button2 = QRadioButton("DTRACK-4CH(ED02-R)")
        radio_button3 = QRadioButton("DTRACK-8CH(ED08-R)")
        radio_button4 = QRadioButton("DTRACK-AI(EH03T)")

        self.radio_group.addButton(radio_button1, 0)
        self.radio_group.addButton(radio_button2, 1)
        self.radio_group.addButton(radio_button3, 2)
        self.radio_group.addButton(radio_button4, 3)

        radio_button1.setChecked(True)
        self.radio_var = str(self.radio_group.checkedId())
        
        self.radio_group.buttonToggled.connect(self.get_checked_button)

        frame_layout.addWidget(radio_button1)
        frame_layout.addWidget(radio_button2)
        frame_layout.addWidget(radio_button3)
        frame_layout.addWidget(radio_button4)

        layout.addWidget(frame, 8, 4)

        self.setLayout(layout)
        
        
    def get_checked_button(self):
        checked_button = self.radio_group.checkedId()
        if checked_button is not None:
            self.radio_var = str(checked_button)

    def dec_to_hex(self, n):
        return hex(n).upper()[2:]

    def B1_command(self):
        print(self.radio_var)
        try:
            self.clear_Err()
            self.dec_array.clear()
            self.hex_array.clear()
            for var in self.entry_vars:
                value = var.text()
                self.dec_array.append(value)

            if self.radio_var == "0":
                for i, value in enumerate(self.dec_array):
                    if i in [0, 1, 2]:
                        try:
                            floatvar = float(value)
                            intvar = int(floatvar * 10)
                            hex_value = self.dec_to_hex(intvar)
                        except ValueError:
                            raise Exception(f"Error: กรุณาใส่ค่าในช่องที่ {i + 1} ให้ถูกประเภท")
                        if len(hex_value) > 4:
                            raise Exception(f"Error:ค่าในช่องที่ {i + 1} ค่าต้องไม่มากกว่า 6553.5")
                        self.hex_array.append(hex_value)
                    else:
                        try:
                            intvar = int(value)
                            hex_value = self.dec_to_hex(intvar)
                        except ValueError:
                            raise Exception(f"Error: กรุณาใส่ค่าในช่องที่ {i + 1} ให้ถูกประเภท")
                        if len(hex_value) > 2:
                            raise Exception(f"Error:ค่าในช่องที่ {i + 1} ค่าต้องไม่มากกว่า 255")
                        self.hex_array.append(hex_value)
            else:
                for i, value in enumerate(self.dec_array):
                    if i in [0, 1, 2]:
                        try:
                            floatvar = float(value)
                            intvar = int(floatvar * 10)
                            dec = str(intvar)
                        except ValueError:
                            raise Exception(f"Error: กรุณาใส่ค่าในช่องที่ {i + 1} ให้ถูกประเภท")
                        if len(dec) > 4:
                            raise Exception(f"Error:ค่าในช่องที่ {i + 1} ค่าต้องไม่มากกว่า 6553.5")
                        self.hex_array.append(dec)
                    else:
                        try:
                            intvar = int(value)
                            dec = str(intvar)
                        except ValueError:
                            raise Exception(f"Error: กรุณาใส่ค่าในช่องที่ {i + 1} ให้ถูกประเภท")
                        if len(dec) > 2:
                            raise Exception(f"Error:ค่าในช่องที่ {i + 1} ค่าต้องไม่มากกว่า 255")
                        self.hex_array.append(dec)

            self.display_Hex()
        except Exception as e:
            self.output_label.setText(str(e))

    def clear_Err(self):
        self.output_label.clear()

    def display_Hex(self):
        for i, hex_value in enumerate(self.hex_array):
            if i in [3, 4, 5, 6]:
                hex_value = hex_value.zfill(2)
            else:
                hex_value = hex_value.zfill(4)
            self.hex_array[i] = hex_value
        self.display_SMS_Message()

    def display_SMS_Message(self):
        self.S.clear()
        sms_txt = "<EXTD8004614"
        for hex_value in self.hex_array:
            sms_txt += hex_value
        sms_txt += ">"
        self.S.setText(sms_txt)

    def copy_to_clipboard(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.S.text())
        QMessageBox.information(self, "Copied", "Text has been copied to clipboard.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ex = SMSConfigApp()
    ex.show()
    sys.exit(app.exec_())
