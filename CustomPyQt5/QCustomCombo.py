#original QCustomCombo.py

from PyQt5.QtWidgets import QComboBox, QStyledItemDelegate, QLineEdit
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeyEvent

class CustomComboBox(QComboBox):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.host_list = [
            '61.91.5.28', '203.151.93.25', '203.151.4.6', '203.151.4.9',
            '203.151.232.29', '203.151.232.33', '210.4.150.218', '203.151.232.145',
            '203.151.232.152', '203.151.21.166', '203.151.20.252', '210.4.157.195',
            '203.154.32.189', '203.154.32.113', '203.150.210.17', '203.154.32.217'
        ]
        self.line = QLineEdit()
        # self.line.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.setItemDelegate(CustomItemDelegate(self))
        self.setLineEdit(self.line)
        self.addItems(self.host_list)

    def keyPressEvent(self, event):
        # Ignore arrow keys
        if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
            event.ignore()
        else:
            super().keyPressEvent(event)
            
    def index_change_onInit(self,host):
        # print("host ip :",host)
        res = self.host_list.index(host)
        # print("result of index in host_list ",res)
        return res
        

class CustomItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        # Get the text of the item
        text = index.data(Qt.DisplayRole)
        
        # Split the text by periods
        parts = text.split('.')
        
        # Ensure there are enough parts to apply formatting
        if len(parts) > 2:
            # Replace specific parts with 'XX'
            if len(parts) > 1:
                parts[1] = 'xx'
            if len(parts) > 2:
                parts[2] = 'xx'
        
        # Reassemble the text
        display_text = '.'.join(parts)
        
        # Draw the text
        painter.save()
        painter.drawText(option.rect, Qt.AlignLeft, display_text)
        painter.restore()