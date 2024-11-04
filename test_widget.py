from PyQt5.QtWidgets import QApplication, QLineEdit
from PyQt5.QtGui import QClipboard

class CustomLineEdit(QLineEdit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def paste(self):
        clipboard = QApplication.clipboard()
        # Get the text from the clipboard and remove spaces
        pasted_text = clipboard.text().replace(" ", "")
        # Set the modified text in the QLineEdit
        self.insert(pasted_text)

app = QApplication([])

# Create an instance of the custom QLineEdit
line_edit = CustomLineEdit()
line_edit.setPlaceholderText("Paste here (spaces will be auto-removed)")

line_edit.show()

app.exec_()
