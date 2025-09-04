import sys
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QLocale
from Login import LoginWindow
from mainPyqt import MainWindow

def main():
    app = QApplication(sys.argv)

    QLocale.setDefault(QLocale(QLocale.English, QLocale.UnitedStates))

    # Create an instance of the login window
    login_window = LoginWindow()
    login_window.show()
    # Start the event loop
    app.exec_()

    # Initialize db to None
    db = None

    try:
        # After the login window is closed, check if login was successful
        if login_window.accessable == True:
            # login_window.Database
            userInfo = login_window.get_userProfile()
            # Proceed to the main window if login is successful
            db = login_window.db  # Get the database connection from the login window
            main_window = MainWindow(db,userInfo)
            main_window.show()
            sys.exit(app.exec_())
    except Exception as e:
        print(e,": Error Occurs at main.py")
    finally:
        # Ensure the connection is closed only if db was successfully created
        if db is not None:
            print("gate is close")
            db.close()

if __name__ == "__main__":
    main()
