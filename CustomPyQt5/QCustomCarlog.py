from PyQt5.QtWidgets import (
    QPushButton, QVBoxLayout, QTableWidget, QDateTimeEdit, QFileDialog,
    QMessageBox, QTableWidgetItem, QLabel, QGridLayout, QStyledItemDelegate,
    QGroupBox, QLineEdit, QMainWindow, QWidget, QApplication, QHeaderView,
    QHBoxLayout, QAbstractItemView, QDialog
)
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from CustomPyQt5 import DB_connect
from .interactive_graph_window import InteractiveGraphWindow
import traceback  

import psycopg2
from psycopg2 import OperationalError, errorcodes, errors
import pandas as pd
import sys
import os
import sip 
from PyQt5.QtGui import QColor
from CustomPyQt5.DB_connect import to_ascii_digits


# แก้ไขคลาส SeatStatusDetailDialog - เอาคำอธิบายออกและไม่ใส่สี

class SeatStatusDetailDialog(QDialog):
    def __init__(self, parent, dataframe, column_name):
        super().__init__(parent)
        self.dataframe = dataframe
        self.column_name = column_name
        self.setup_ui()
        
    def setup_ui(self):
        self.setWindowTitle(f"Detail: {self.column_name}")
        self.setGeometry(200, 200, 1200, 700)
        
        # *** เปลี่ยนจาก Modal เป็น Modeless Dialog ***
        self.setWindowFlags(
            Qt.Window |  # เปลี่ยนจาก Qt.Dialog เป็น Qt.Window
            Qt.WindowMinimizeButtonHint | 
            Qt.WindowMaximizeButtonHint | 
            Qt.WindowCloseButtonHint
        )
        
        # *** เพิ่มการตั้งค่าให้เป็น Modeless ***
        self.setModal(False)  # ไม่บล็อกหน้าต่างอื่น
        
        layout = QVBoxLayout()
        
        # เพิ่ม Label หัวเรื่อง
        title_label = QLabel(f"{self.column_name} Breakdown Data")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px; margin: 10px 0;")
        layout.addWidget(title_label)
        
        # ใช้ FreezeTimeInserverTable
        self.freeze_table = FreezeTimeInserverTable(self)
        
        # ... (ส่วนของการเตรียมข้อมูลเหมือนเดิม) ...
        detail_headers = ["time_inserver", "OBDII_version", "Raw Data", "Seat Status", "Park Status", "Ready Status", "Belt Status"]
        detail_data = []
        
        for idx, row in self.dataframe.iterrows():
            time_val = row['time_inserver']
            obdii_version = row.get('OBDII_version', 'N/A')
            raw_data = str(row[self.column_name]).zfill(4)
            
            # แยกข้อมูล 4 หลัก
            if len(raw_data) >= 4:
                seat_status = raw_data[-4]    # หลักที่ 4 จากขวา
                park_status = raw_data[-3]    # หลักที่ 3 จากขวา  
                ready_status = raw_data[-2]   # หลักที่ 2 จากขวา
                belt_status = raw_data[-1]    # หลักที่ 1 จากขวา (หลักสุดท้าย)
            else:
                seat_status = park_status = ready_status = belt_status = "0"
            
            detail_data.append([
                time_val, obdii_version, raw_data, seat_status, park_status, ready_status, belt_status
            ])
        
        # สร้าง DataFrame สำหรับ FreezeTimeInserverTable
        detail_df = pd.DataFrame(detail_data, columns=detail_headers)
        
        # อัพเดท freeze table
        self.freeze_table.update_data(detail_df, detail_headers)
        
        # ปรับแต่งลักษณะ header ให้เหมือนกับ FORKL (สีเหลือง)
        for table in [self.freeze_table.left_table, self.freeze_table.right_table]:
            table.horizontalHeader().setStyleSheet("QHeaderView::section { background-color: yellow; }")
        
        # ปุ่มปิด
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)  # เปลี่ยนจาก accept เป็น close
        close_button.setFixedSize(80, 30)
        
        # จัด layout
        layout.addWidget(self.freeze_table)
        
        # ปรับ layout ปุ่มให้อยู่ขวาล่าง
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)

# แก้ไข GeneralDetailDialog ด้วยเช่นกัน
class GeneralDetailDialog(QDialog):
    """Dialog สำหรับแสดงรายละเอียดคอลัมน์อื่นๆ ที่ไม่ใช่ Seat_status"""
    def __init__(self, parent, dataframe, column_name):
        super().__init__(parent)
        self.dataframe = dataframe
        self.column_name = column_name
        self.setup_ui()
        
    def setup_ui(self):
        self.setWindowTitle(f"Detail: {self.column_name}")
        self.setGeometry(200, 200, 1000, 600)
        
        # *** เปลี่ยนจาก Modal เป็น Modeless Dialog ***
        self.setWindowFlags(
            Qt.Window |  # เปลี่ยนจาก Qt.Dialog เป็น Qt.Window
            Qt.WindowMinimizeButtonHint | 
            Qt.WindowMaximizeButtonHint | 
            Qt.WindowCloseButtonHint
        )
        
        # *** เพิ่มการตั้งค่าให้เป็น Modeless ***
        self.setModal(False)  # ไม่บล็อกหน้าต่างอื่น

        layout = QVBoxLayout()
        
        # เพิ่ม Label หัวเรื่อง
        title_label = QLabel(f"{self.column_name} Breakdown Data")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px; margin: 10px 0;")
        layout.addWidget(title_label)
        
        # ใช้ FreezeTimeInserverTable
        self.freeze_table = FreezeTimeInserverTable(self)
        
        # เตรียมข้อมูล
        detail_headers = ["time_inserver", "OBDII_version", "Raw Data", "Description"]
        detail_data = []
        
        for idx, row in self.dataframe.iterrows():
            time_val = row['time_inserver']
            obdii_version = row.get('OBDII_version', 'N/A')
            raw_data = str(row[self.column_name])
            description = self.get_description(raw_data, self.column_name)
            detail_data.append([time_val, obdii_version, raw_data, description])
        
        # สร้าง DataFrame และอัพเดท freeze table
        detail_df = pd.DataFrame(detail_data, columns=detail_headers)
        self.freeze_table.update_data(detail_df, detail_headers)
        
        # ปรับแต่งลักษณะ header (สีเหลือง)
        for table in [self.freeze_table.left_table, self.freeze_table.right_table]:
            table.horizontalHeader().setStyleSheet("QHeaderView::section { background-color: yellow; }")
        
        # ปุ่มปิด
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)  # เปลี่ยนจาก accept เป็น close
        close_button.setFixedSize(80, 30)
        
        # จัด layout
        layout.addWidget(self.freeze_table)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    # ... (ส่วน get_description เหมือนเดิม) ...
    def get_description(self, raw_data, column_name):
        """สร้างคำอธิบายตามชื่อคอลัมน์และข้อมูล"""
        if column_name == "Gear_Position":
            if raw_data == "1":
                return "เกียร์ 1"
            elif raw_data == "2":
                return "เกียร์ 2"
            elif raw_data == "3":
                return "เกียร์ 3"
            elif raw_data == "R":
                return "เกียร์ถอยหลัง"
            elif raw_data in ["N", "0"]:
                return "เกียร์ว่าง"
            else:
                return "ไม่ทราบ"
        elif column_name == "Speed_Mode":
            if raw_data == "0":
                return "โหมดปกติ"
            else:
                return f"โหมดพิเศษ {raw_data}"
        elif column_name == "Lift_Status":
            if raw_data == "0":
                return "ไม่ยกของ"
            else:
                return f"กำลังยกของ (ระดับ {raw_data})"
        else:
            return "ข้อมูลดิบ"

class FreezeTimeInserverTable(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dataframe = None
        self.header = []
        
        # --- Table ฝั่งซ้าย (ฟิก time_inserver) ---
        self.left_table = QTableWidget(self)
        self.left_table.setColumnCount(1)
        # *** สำคัญ! ปิด scroll ทุกทิศทางสำหรับตารางซ้าย ***
        self.left_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.left_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # --- Table ฝั่งขวา (เลื่อนได้) ---
        self.right_table = QTableWidget(self)
        # เปิด scroll ได้ตามปกติ (ทั้งแนวตั้ง-แนวนอน)
        
        # Configure table appearance สำหรับทั้งสองตาราง
        for table in [self.left_table, self.right_table]:
            table.horizontalHeader().setStyleSheet("QHeaderView::section { background-color: yellow; }")
            table.setStyleSheet("""
                QTableWidget::item:selected {
                    background-color: lightblue;
                    color: black;
                }
            """)
            table.setAlternatingRowColors(True)
            table.setSortingEnabled(True)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
            table.horizontalHeader().setSelectionMode(QTableWidget.NoSelection)

            # —— เพิ่มการตั้งค่า selection behavior ——
        for table in [self.left_table, self.right_table]:
            # เลือกทั้งแถว
            table.setSelectionBehavior(QAbstractItemView.SelectRows)
            # เลือกได้ทีละแถว
            table.setSelectionMode    (QAbstractItemView.SingleSelection)

        # —— ซิงก์การเลือกแถวระหว่างสองตาราง ——
        # เมื่อเลือกใน right_table ให้ left_table ไฮไลต์แถวเดียวกัน
        self.right_table.selectionModel().selectionChanged.connect(
            lambda selected, deselected: 
                self.left_table.selectRow(selected.indexes()[0].row()) 
                if selected.indexes() else None
        )
        # (ถ้าอยากให้คลิกใน left_table ก็ซิงก์กลับไปเหมือนกัน)
        self.left_table.selectionModel().selectionChanged.connect(
            lambda selected, deselected: 
                self.right_table.selectRow(selected.indexes()[0].row()) 
                if selected.indexes() else None
        )

        # —— เดิมมีการปิด focus ฝั่งซ้ายอยู่แล้ว ถ้าไม่อยากให้ user คลิก left_table ก็เก็บไว้ได้ ——
        self.left_table.setFocusPolicy(Qt.NoFocus)

        
        # แสดงคอลัมน์ลำดับเฉพาะตารางซ้าย, ซ่อนตารางขวา
        self.left_table.verticalHeader().setVisible(True)
        self.right_table.verticalHeader().setVisible(False)

        # ซิงก์ vertical scroll ระหว่างสองตาราง (สำคัญ!)
        self.right_table.verticalScrollBar().valueChanged.connect(
            self.left_table.verticalScrollBar().setValue
        )
        self.left_table.verticalScrollBar().valueChanged.connect(
            self.right_table.verticalScrollBar().setValue
        )

        # layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)  # เว้นระยะห่างเล็กน้อยระหว่างตาราง
        layout.addWidget(self.left_table)
        layout.addWidget(self.right_table)
        self.setLayout(layout)

        # ขนาด table ซ้าย (ปรับให้กว้างขึ้นเพื่อแสดงข้อมูล time_inserver ได้ครบ)
        self.left_table.setFixedWidth(250)  # เพิ่มจาก 200 เป็น 250
        
        # ปรับขนาดคอลัมน์ time_inserver ให้พอดีกับข้อมูล
        self.left_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)

        # (Option) ปิด selection, แก้ไขข้อมูลฝั่งซ้าย
        self.left_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.left_table.setFocusPolicy(Qt.NoFocus)

    def update_data(self, dataframe, header_list):
        """Update the freeze table with new dataframe data"""
        if dataframe is None or dataframe.empty:
            self.clear_data()
            return
            
        self.dataframe = dataframe
        self.header = header_list
        
        # หา index ของ time_inserver
        time_col_idx = 0
        if 'time_inserver' in header_list:
            time_col_idx = header_list.index('time_inserver')
        
        # Setup left table (frozen column - time_inserver)
        self.left_table.setColumnCount(1)
        self.left_table.setHorizontalHeaderLabels(['time_inserver'])
        self.left_table.setRowCount(len(dataframe))
        
        # Setup right table (scrollable columns - ทุกคอลัมน์ยกเว้น time_inserver)
        other_headers = [h for h in header_list if h != 'time_inserver']
        self.right_table.setColumnCount(len(other_headers))
        self.right_table.setHorizontalHeaderLabels(other_headers)
        self.right_table.setRowCount(len(dataframe))
        
        # Fill data
        for i in range(len(dataframe)):
            # Left table (time_inserver)
            time_value = str(dataframe.iloc[i, time_col_idx])
            item = QTableWidgetItem(time_value)
            self.left_table.setItem(i, 0, item)
            
            # Right table (คอลัมน์อื่นๆ)
            col_idx = 0
            for j, col_name in enumerate(header_list):
                if col_name != 'time_inserver':
                    value = str(dataframe.iloc[i, j])
                    item = QTableWidgetItem(value)
                    self.right_table.setItem(i, col_idx, item)
                    col_idx += 1

    def clear_data(self):
        """Clear all data from both tables"""
        self.left_table.clear()
        self.right_table.clear()
        self.left_table.setRowCount(0)
        self.right_table.setRowCount(0)
        self.left_table.setColumnCount(0)
        self.right_table.setColumnCount(0)
        self.dataframe = None
        self.header = []

    def get_data(self):
        """Get data from freeze table"""
        if self.dataframe is None:
            return pd.DataFrame(), []
        return self.dataframe.copy(), self.header

class QCustomSingleLog(QWidget):
    def __init__(self,list:list):
        super().__init__()
        self.instance = list
        
        for i in range (len(self.instance)) :
            print("..",self.instance[i])
        
        self.setWindowTitle("Raw data")
        self.setGeometry(100, 100, 1400, 800)
        
        self.topmenu = TopWidget(self)
        self.table = QcustomTableDate(self,[])
        
        layout = QGridLayout()
        layout.addWidget(self.topmenu)
        layout.addWidget(self.table)    
        
        self.setLayout(layout)
        
    def open_graph_window(self):
        if self.table.table.dataframe is None or self.table.table.dataframe.empty:
            QMessageBox.warning(self, "No Data", "No data available to create a graph.")
            return

        window_is_alive = False
        if hasattr(self, 'interactive_graph_window') and self.interactive_graph_window is not None:
        
            try:
                 if not sip.isdeleted(self.interactive_graph_window) and self.interactive_graph_window.isVisible():
                     window_is_alive = True
            except RuntimeError:
                 print("RuntimeError checking existing graph window, assuming deleted.")
                 window_is_alive = False
            except NameError:
                 print("Warning: 'sip' module not found. Cannot reliably check if window was deleted. Checking visibility only.")
                 try:
                      if self.interactive_graph_window.isVisible():
                           window_is_alive = True
                 except RuntimeError:
                      window_is_alive = False

        if window_is_alive:
            print("Graph window already open and valid. Bringing to front.")
            self.interactive_graph_window.raise_()
            self.interactive_graph_window.activateWindow()
            return
        else:
             print("Creating a new graph window.")
             self.interactive_graph_window = None

        # Get DataFrame and Headers
        df_to_plot, headers_list = self.table.table.get_data()
        if df_to_plot is None or df_to_plot.empty:
            QMessageBox.warning(self, "Data Error", "Failed to retrieve valid data from table.")
            return

        # Filter Headers
        headers_for_plotting = [h for h in df_to_plot.columns if h not in ['DATE', 'TIME']]
        print(f"Passing headers to Graph Window: {headers_for_plotting}")

        # Get Device ID
        try: device_id = self.topmenu.entry3.text()
        except AttributeError: device_id = "Unknown Device"

        # Create and Show New Window
        self.interactive_graph_window = InteractiveGraphWindow(
            dataframe=df_to_plot,
            headers=headers_for_plotting,
            parent=self
        )
        self.interactive_graph_window.setAttribute(Qt.WA_DeleteOnClose, True)
        self.interactive_graph_window.show()

class CustomQLineEdit(QLineEdit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.textChanged.connect(self.remove_spaces)

    def remove_spaces(self):
        text_without_spaces = self.text().replace(" ", "")
        self.blockSignals(True)
        self.setText(text_without_spaces)
        self.blockSignals(False)

class TopWidget(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.parent = parent
        list = self.parent.instance
        self.set_Component(list)
        
    def set_Component(self,list):
        group_box = QGroupBox("Raw Data Table", self)
        group_layout = QGridLayout()
        labels_text = ["IP-No. :","mail_box :","serial_sim :","blackbox_id :","tel_num :"]
        self.label1 = QLabel()
        self.label1.setText('<font color="black">IP-No.</font><font color="red">* </font><font color="black">:</font>')
        self.label2 = QLabel()
        self.label2.setText('<font color="black">mail_box</font><font color="red">* </font><font color="black">:</font>')
        self.label3 = QLabel()
        self.label3.setText('<font color="black">serial_sim</font><font color="red">* </font><font color="black">:</font>')
        self.label4 = QLabel(labels_text[3])
        self.label5 = QLabel(labels_text[4])
        
        self.entry1 = CustomQLineEdit()
        self.entry1.setText(list[5][3])
        self.entry2 = CustomQLineEdit()
        self.entry2.setText(list[0])
        self.entry3 = CustomQLineEdit()
        self.entry3.setText(list[1])
        self.entry4 = CustomQLineEdit()
        self.entry4.setText(list[2])
        self.entry5 = CustomQLineEdit()
        self.entry5.setText(list[3])
        
        group_layout.addWidget(self.label1,0,0)
        group_layout.addWidget(self.entry1,0,1)
        group_layout.addWidget(self.label2,0,2)
        group_layout.addWidget(self.entry2,0,3)
        group_layout.addWidget(self.label3,0,4)
        group_layout.addWidget(self.entry3,0,5)
        group_layout.addWidget(self.label4,1,0)
        group_layout.addWidget(self.entry4,1,1)
        group_layout.addWidget(self.label5,1,2)
        group_layout.addWidget(self.entry5,1,3)
        
        group_box.setLayout(group_layout)
        
        main_layout = QVBoxLayout()
        main_layout.addWidget(group_box)
        self.setLayout(main_layout)

class QcustomTableDate(QWidget):
    def __init__(self,parent,data) :
        super().__init__(parent)
        self.parent = parent
        self.data = data
        self.rdata = []
        self.table = QTable_Custom(self)
        self.graph_button = QPushButton("Graph")
        self.graph_button.clicked.connect(self.parent.open_graph_window)
        
        self.layout = QGridLayout()
        self.commit = QPushButton()
        self.commit.setText("commit")
        self.commit.clicked.connect(self.on_clicked_commit)
        
        self.layout.setColumnStretch(1,2)
        self.layout.setColumnStretch(3,2)
        
        current_date = QDateTime.currentDateTime()
        default_time_S = QDateTime(current_date.date(), QTime(00, 00, 00))
        default_time_E = QDateTime(current_date.date(), QTime(23, 59, 59))
        
        self.label_start = QLabel("start :")
        self.label_end = QLabel("end :")

        self.entry_start = QDateTimeEdit()
        self.entry_start.setCalendarPopup(True)
        self.entry_start.setDisplayFormat("dd MMM yyyy hh:mm:ss")
        self.entry_start.setDateTime(default_time_S)

        self.entry_end = QDateTimeEdit()
        self.entry_end.setCalendarPopup(True)
        self.entry_end.setDisplayFormat("dd MMM yyyy hh:mm:ss")
        self.entry_end.setDateTime(default_time_E)

        self.obdii_button = QPushButton("OBDII DATA")
        self.obdii_button.clicked.connect(self.open_obdii_data_window)
        self.layout.addWidget(self.obdii_button, 2, 2)
        
        self.label = QLabel()
        self.label.setText("total report : ")
        self.label.setAlignment(Qt.AlignLeft|Qt.AlignTop)
        self.table = QTable_Custom(self)
        
        self.csv_button = QPushButton()
        self.csv_button.setText("export")

        self.graph_button = QPushButton("Graph")
        
        self.layout.addWidget(self.label_start,0,0)
        self.layout.addWidget(self.entry_start,0,1)
        self.layout.addWidget(self.label_end,0,2)
        self.layout.addWidget(self.entry_end,0,3)
        self.layout.addWidget(self.commit,0,4)
        self.layout.addWidget(self.table,1,0,1,5)
        self.layout.addWidget(self.label,2,0)
        self.layout.addWidget(self.csv_button,2,3)
        self.layout.addWidget(self.graph_button,2,1)

        self.setLayout(self.layout)
        
        self.csv_button.clicked.connect(self.save_file)
        self.graph_button.clicked.connect(self.open_graph_window)
        
    def open_obdii_data_window(self):
        """เปิดหน้าต่างแสดงข้อมูล OBDII และ FORKL รวมกัน"""
        has_obdii = hasattr(self, 'obdii_df') and self.obdii_df is not None and not self.obdii_df.empty
        has_forkl = hasattr(self, 'forkl_df') and self.forkl_df is not None and not self.forkl_df.empty
        
        if not has_obdii and not has_forkl:
            QMessageBox.warning(self, "No Data", "Neither OBDII nor FORKL data is available.")
            return

        # สร้างหน้าต่างหลัก
        window = QWidget()
        window.setWindowTitle("OBDII & FORKL Breakdown Data")
        main_layout = QVBoxLayout()
        
        # สร้าง Tab Widget สำหรับแยกแสดง OBDII และ FORKL
        from PyQt5.QtWidgets import QTabWidget
        tab_widget = QTabWidget()

        # === TAB 1: OBDII DATA ===
        if has_obdii:
            obdii_tab = QWidget()
            obdii_layout = QVBoxLayout()
            
            obdii_label = QLabel("OBDII Breakdown Data")
            obdii_label.setStyleSheet("font-weight: bold; font-size: 14px; margin: 10px 0;")
            
            # สร้าง freeze table สำหรับ OBDII
            obdii_freeze_table = FreezeTimeInserverTable(obdii_tab)
            obdii_freeze_table.update_data(self.obdii_df, self.obdii_df.columns.tolist())
            
            # ซ่อนคอลัมน์ OBDII_extra_* ถ้าไม่มีข้อมูลจริง
            for col_idx, col_name in enumerate(self.obdii_df.columns):
                if col_name.startswith("OBDII_extra_"):
                    if self.obdii_df[col_name].replace("", pd.NA).dropna().empty:
                        if col_name != 'time_inserver':
                            right_headers = [h for h in self.obdii_df.columns if h != 'time_inserver']
                            if col_name in right_headers:
                                right_col_idx = right_headers.index(col_name)
                                obdii_freeze_table.right_table.setColumnHidden(right_col_idx, True)

            # ใส่สีแถวตามเงื่อนไข OBDII
            for i, row in self.obdii_df.iterrows():
                for j, val in enumerate(row):
                    col_name = self.obdii_df.columns[j]

                    try:
                        num_val = float(val)
                    except (ValueError, TypeError):
                        num_val = -1

                    item = QTableWidgetItem(str(val))
                    
                    # เงื่อนไขสีแบบ OBDII
                    if col_name == "RPM" and num_val > 4000:
                        item.setBackground(QColor("#FFCCCC"))  # แดงอ่อน - RPM สูง
                    elif col_name == "Coolant_temp" and num_val > 90:
                        item.setBackground(QColor("#FFE5B4"))  # ส้มอ่อน - อุณหภูมิสูง
                    elif col_name == "Speed" and num_val > 100:
                        item.setBackground(QColor("#CCFFCC"))  # เขียวอ่อน - ความเร็วสูง
                    elif col_name == "Battery_voltage" and 0 < num_val < 11.5:
                        item.setBackground(QColor("#B3E5FC"))  # ฟ้าอ่อน - แรงดันต่ำ
                    elif col_name == "Engine_load" and num_val > 80:
                        item.setBackground(QColor("#FFB3BA"))  # ชมพูอ่อน - โหลดเครื่องยนต์สูง
                    else:
                        item.setBackground(QColor("#FFFFDD"))  # เหลืองอ่อนพื้นหลังเริ่มต้น

                    # ใส่ item ในตารางที่เหมาะสม
                    if col_name == 'time_inserver':
                        obdii_freeze_table.left_table.setItem(i, 0, item)
                    else:
                        right_headers = [h for h in self.obdii_df.columns if h != 'time_inserver']
                        if col_name in right_headers:
                            right_col_idx = right_headers.index(col_name)
                            obdii_freeze_table.right_table.setItem(i, right_col_idx, item)

            obdii_layout.addWidget(obdii_label)
            obdii_layout.addWidget(obdii_freeze_table)
            obdii_tab.setLayout(obdii_layout)
            tab_widget.addTab(obdii_tab, f"OBDII Data ({len(self.obdii_df)} records)")

        # === TAB 2: FORKL DATA ===
        if has_forkl:
            forkl_tab = QWidget()
            forkl_layout = QVBoxLayout()
            
            forkl_label = QLabel("FORKL Breakdown Data")
            forkl_label.setStyleSheet("font-weight: bold; font-size: 14px; margin: 10px 0;")
            
            # สร้าง freeze table สำหรับ FORKL
            forkl_freeze_table = FreezeTimeInserverTable(forkl_tab)
            forkl_freeze_table.update_data(self.forkl_df, self.forkl_df.columns.tolist())
            
            # *** เพิ่มการจัดการคลิก header สำหรับแสดงรายละเอียด ***
            def on_header_clicked(logical_index):
                """จัดการเมื่อคลิกที่ header"""
                right_headers = [h for h in self.forkl_df.columns if h != 'time_inserver']
                if logical_index < len(right_headers):
                    column_name = right_headers[logical_index]
                    
                    # คอลัมน์ที่สามารถแสดงรายละเอียดได้
                    special_detail_columns = ['Seat_status']  # คอลัมน์พิเศษที่มีการแยกหลัก
                    general_detail_columns = ['Gear_Position', 'Speed_Mode', 'Lift_Status']  # คอลัมน์ทั่วไป
                    
                    if column_name in special_detail_columns:
                        # ใช้ SeatStatusDetailDialog สำหรับ Seat_status
                        detail_dialog = SeatStatusDetailDialog(window, self.forkl_df, column_name)
                        detail_dialog.show()  # เปลี่ยนจาก exec_() เป็น show()
                    elif column_name in general_detail_columns:
                        # ใช้ GeneralDetailDialog สำหรับคอลัมน์อื่นๆ
                        detail_dialog = GeneralDetailDialog(window, self.forkl_df, column_name)
                        detail_dialog.show()  # เปลี่ยนจาก exec_() เป็น show()

            # เชื่อมต่อ signal สำหรับการคลิก header
            forkl_freeze_table.right_table.horizontalHeader().sectionClicked.connect(on_header_clicked)

            # เพิ่ม tooltip สำหรับคอลัมน์
            self.add_column_tooltips(forkl_freeze_table.right_table)

            # *** ปรับปรุง tooltip สำหรับคอลัมน์ที่คลิกได้ ***
            clickable_columns = {
                "Seat_status": "คลิกเพื่อดูรายละเอียด: Seat/Park/Ready/Belt Status\n1=เปิดใช้งาน, 0=ปิดใช้งาน",
                "Gear_Position": "คลิกเพื่อดูรายละเอียด: สถานะเกียร์\n1,2,3=เกียร์เดินหน้า, R=ถอยหลัง, N/0=เกียร์ว่าง",
                "Speed_Mode": "คลิกเพื่อดูรายละเอียด: โหมดความเร็ว\n0=โหมดปกติ, อื่นๆ=โหมดพิเศษ",
                "Lift_Status": "คลิกเพื่อดูรายละเอียด: สถานะการยกของ\n0=ไม่ยก, อื่นๆ=กำลังยก"
            }

            for i in range(forkl_freeze_table.right_table.columnCount()):
                header_item = forkl_freeze_table.right_table.horizontalHeaderItem(i)
                if header_item:
                    col_name = header_item.text()
                    if col_name in clickable_columns:
                        header_item.setToolTip(clickable_columns[col_name])
                        # เปลี่ยนสีหัวคอลัมน์เพื่อบ่งบอกว่าคลิกได้
                        header_item.setBackground(QColor("#E3F2FD"))  # ฟ้าอ่อน
            
            # ใส่สีแถวตามเงื่อนไข FORKL (โค้ดเดิม...)
            for i, row in self.forkl_df.iterrows():
                for j, val in enumerate(row):
                    col_name = self.forkl_df.columns[j]

                    try:
                        num_val = float(val)
                    except (ValueError, TypeError):
                        num_val = -1
                        
                    str_val = str(val).strip()
                    item = QTableWidgetItem(str(val))
                    
                    # เงื่อนไขสีสำหรับ FORKL (โค้ดเดิมยาวๆ จะใส่ตรงนี้...)
                    # แต่เพิ่มการจัดการพิเศษสำหรับ Seat_status
                    if col_name == "Seat_status":
                        # แยกหลักและใส่สีตามสถานะรวม
                        padded_val = str_val.zfill(4)
                        has_any_active = '1' in padded_val
                        if has_any_active:
                            item.setBackground(QColor("#E1F5FE"))  # ฟ้าอ่อน - มีสถานะใดเปิด
                        else:
                            item.setBackground(QColor("#F5F5F5"))  # เทาอ่อน - ทุกสถานะปิด
                    
                    # ... ใส่เงื่อนไขสีอื่นๆ ตามโค้ดเดิม ...
                    elif str_val == "" or str_val == "0":
                        item.setBackground(QColor("#F5F5F5"))
                    else:
                        item.setBackground(QColor("#F9F9F9"))

                    # ใส่ item ในตารางที่เหมาะสม
                    if col_name == 'time_inserver':
                        forkl_freeze_table.left_table.setItem(i, 0, item)
                    else:
                        right_headers = [h for h in self.forkl_df.columns if h != 'time_inserver']
                        if col_name in right_headers:
                            right_col_idx = right_headers.index(col_name)
                            forkl_freeze_table.right_table.setItem(i, right_col_idx, item)

            forkl_layout.addWidget(forkl_label)
            forkl_layout.addWidget(forkl_freeze_table)
            forkl_tab.setLayout(forkl_layout)
            tab_widget.addTab(forkl_tab, f"FORKL Data ({len(self.forkl_df)} records)")

        # === TAB 3: SUMMARY === (โค้ดเดิม...)
        
        # เพิ่ม tab widget ลงใน main layout
        main_layout.addWidget(tab_widget)
        window.setLayout(main_layout)
        window.resize(1600, 700)
        window.show()

        self.obdii_window = window

    def add_column_tooltips(self, table_widget):
        """เพิ่ม tooltip แสดงคำอธิบายคอลัมน์"""
        tooltip_mapping = {
            "Seat_status": "1=มีคนนั่ง, 0=ไม่มีคนนั่ง",
            "Gear_Position": "1,2,3=เกียร์เดินหน้า, R=ถอยหลัง, N/0=เกียร์ว่าง",
            "Speed_Mode": "โหมดความเร็วพิเศษ",
            "Lift_Status": "สถานะการยกของ",
            "Park_Status": "1=จอดเบรก, 0=ไม่จอดเบรก",
            "Belt_Status": "1=คาดเข็มขัด, 0=ไม่คาดเข็มขัด",
            "Battery_Highest_Voltage": "แรงดันแบตเตอรี่สูงสุด (V)",
            "Battery_Lowest_Voltage": "แรงดันแบตเตอรี่ต่ำสุด (V)",
            "Battery_Highest_Temp_Value": "อุณหภูมิแบตเตอรี่สูงสุด (°C)",
            "Battery_Lowest_Temp_Value": "อุณหภูมิแบตเตอรี่ต่ำสุด (°C)",
            "Active_Current": "กระแสไฟฟ้าที่ใช้งาน (A)",
            "Batt_Capacity": "ความจุแบตเตอรี่ (%)",
            "Impact_Force": "แรงกระแทก (G-force)",
            "Error_Code1": "รหัสข้อผิดพลาด 1",
            "Error_Code2": "รหัสข้อผิดพลาด 2", 
            "Error_Code3": "รหัสข้อผิดพลาด 3",
            "Node_Timeout_Bit_mask": "Timeout detection mask",
            "Reserved_19": "Reserved field 19",
            "Reserve_24": "Reserved field 24",
            "Reserve_25": "Reserved field 25",
            "Reserve_26": "Reserved field 26",
            "Reserve_27": "Reserved field 27",
            "Reserve_28": "Reserved field 28"
        }
        
        for i in range(table_widget.columnCount()):
            header_item = table_widget.horizontalHeaderItem(i)
            if header_item:
                col_name = header_item.text()
                if col_name in tooltip_mapping:
                    header_item.setToolTip(tooltip_mapping[col_name])
            
    def on_clicked_commit(self):
        userinfo = [self.parent.topmenu.entry2.text(), "bbversion", "vZKrr7eR66cc", self.parent.topmenu.entry1.text(), "5432"]
        print(userinfo)

        # ✅ แปลง serial_sim ให้เป็นเลขอาราบิก 0-9 เสมอ
        serial = to_ascii_digits(self.parent.topmenu.entry3.text())

        # ✅ ใช้ Python datetime + strftime เพื่อกัน locale/เลขไทย
        start_dt = self.parent.table.entry_start.dateTime().toPyDateTime()
        end_dt   = self.parent.table.entry_end.dateTime().toPyDateTime()
        str_date_s = start_dt.strftime('%Y-%m-%d %H:%M:%S')
        str_date_e = end_dt.strftime('%Y-%m-%d %H:%M:%S')

        # ✅ ใช้ค่าที่ normalize แล้ว (serial, str_date_s, str_date_e)
        sql_command = (
            'SELECT time_inserver , data FROM "public"."raw_data" '
            'WHERE "serial_sim" = {} AND "time_inserver" BETWEEN {} AND {};'
        ).format(
            "'" + serial + "'",
            "'" + str_date_s + "'",
            "'" + str_date_e + "'"
        )

        try:
            db = DB_connect.PostgreSQLDB(
                dbname=userinfo[0],
                user=userinfo[1],
                password=userinfo[2],
                host=userinfo[3],
                port=userinfo[4]
            )
            result = db.get_table(sql_command)
            print("command code = ", sql_command)
            print("Result from database: ", result)
            data, header = self.result_split(result)
            self.table.update_data(data, header)

        except OperationalError as e:
            err_txt = "Error The error '{}' occurred".format(e)
            QMessageBox.warning(self, "Error", err_txt)
        except psycopg2.Error as e:
            err_code, err_message = e.pgcode, e.pgerror
            err_txt = "Psycopg2 error: {} - {}".format(err_code, err_message)
            QMessageBox.warning(self, "Error", err_txt)

    def result_split(self, d):
        data = []
        max_len = 0
        obdii_rows = []
        forkl_rows = []

        obdii_fields = [
            "OBDII_version", "Fuel_type", "Engine_load", "Coolant_temp", "Fuel_pressure",
            "Internal_temp", "Air_flow", "Accelerator_position", "Battery_voltage",
            "Charging_status", "Vehicle_distance", "Speed", "RPM", "SOC", "Engine_Hour",
            "EV_Power_total", "Trip_fuel_used", "EV_Power_per_km", "SOH"
        ]

        forkl_field_mapping = {
            0: "OBDII_version", 
            1: "Fuel_type", 
            2: "Engine_load", 
            3: "Coolant_temp", 
            4: "Fuel_pressure",
            5: "Internal_temp", 
            6: "Air_flow", 
            7: "Accelerator_position", 
            8: "Battery_voltage",
            9: "Charging_status", 
            10: "Vehicle_distance", 
            11: "Speed", 
            12: "RPM", 
            13: "EV_Battery_percent", 
            14: "Engine_Hour",
            15: "EV_Power_con_rate", 
            16: "EV_Power_con_kWh", 
            17: "Engine_Total_trip_used",
            18: "EV_Power_consumption/Km",
            19: "Seat_status",
            20: "Gear_Position",
            21: "Speed_Mode",
            22: "Lift_Status",
            23: "Reserve_25",
            24: "Reserve_26",
            25: "Reserve_27", 
            26: "Reserve_28", 
            27: "Reserve_29", 
            28: "Node_Timeout_Bit_mask",
            29: "Battery_Highest_Voltage",
            30: "Battery_Lowest_Voltage",
            31: "Battery_Highest_Temp_Value",
            32: "Battery_Lowest_Temp_Value",
            33: "Active_Current",
            34: "Batt_Capacity",
            35: "Impact_Force",
            36: "Error_Code1",
            37: "Error_Code2",
            38: "Error_Code3"
        }

        # *** เพิ่มตัวแปรสำหรับติดตาม MSL และข้อมูลเพิ่มเติม ***
        need_msl_column = False
        max_extra_data_count = 0
        msl_data_rows = []  # เก็บข้อมูล MSL สำหรับแต่ละแถว
        
        for row_idx, row in enumerate(d):
            row_list = list(row)
            if len(row_list) > 1 and row_list[1]:
                raw_data = row_list[1]
                parts = raw_data.split(",")
                del row_list[1]
                row_list.extend(parts)

            # *** ตรวจสอบและจัดการข้อมูลระหว่าง GSS-Z และ Sub Header I ***
            # หาตำแหน่ง Sub Header I โดยหา @!
            sub_header_i_idx = None
            for i, item in enumerate(row_list):
                if str(item).strip() == "@!":
                    sub_header_i_idx = i
                    break
            
            # ถ้าไม่เจอ @! ให้หาจาก header
            if sub_header_i_idx is None and hasattr(self, 'header'):
                try:
                    if "Sub Header I" in self.header:
                        sub_header_i_idx = self.header.index("Sub Header I")
                    else:
                        # ตำแหน่งประมาณของ Sub Header I
                        sub_header_i_idx = 41
                except (ValueError, IndexError):
                    sub_header_i_idx = 41
            
            # ตรวจสอบข้อมูลเพิ่มเติมระหว่าง GSS-Z และ Sub Header I
            extra_data_for_row = []
            if sub_header_i_idx is not None:
                # GSS-Z ควรอยู่ที่ตำแหน่ง sub_header_i_idx - 1 ในข้อมูลปกติ
                # แต่ถ้ามีข้อมูลเพิ่ม จะมีข้อมูลแทรกระหว่างกลาง
                
                # หาตำแหน่ง GSS-Z จาก header
                gss_z_expected_idx = sub_header_i_idx - 1
                if hasattr(self, 'header') and "GSS-Z" in self.header:
                    try:
                        gss_z_expected_idx = self.header.index("GSS-Z")
                    except ValueError:
                        gss_z_expected_idx = 40  # ตำแหน่งประมาณ
                
                # ตรวจสอบว่ามีข้อมูลเพิ่มหรือไม่
                # โดยดูว่าระหว่าง GSS-Z position และ @! มีข้อมูลกี่ตัว
                if gss_z_expected_idx < sub_header_i_idx:
                    # นับข้อมูลระหว่าง GSS-Z และ Sub Header I
                    for idx in range(gss_z_expected_idx + 1, sub_header_i_idx):
                        if idx < len(row_list):
                            val = str(row_list[idx]).strip()
                            # ถ้าไม่ใช่ค่าว่างและไม่ใช่ @!
                            if val and val != "@!" and val != "":
                                extra_data_for_row.append(val)
                                need_msl_column = True
                    
                    # อัพเดทจำนวนข้อมูลเพิ่มเติมสูงสุด
                    if len(extra_data_for_row) > max_extra_data_count:
                        max_extra_data_count = len(extra_data_for_row)
            
            # เก็บข้อมูล MSL สำหรับแถวนี้
            msl_data_rows.append(extra_data_for_row)

            # *** แก้ไขปัญหาคอลัมน์เลื่อน (โค้ดเดิม) ***
            tcp_opn_fail_tim_idx = None
            reg_nwk_sts_idx = None
            n_head_i_idx = None
            
            if hasattr(self, 'header'):
                try:
                    tcp_opn_fail_tim_idx = self.header.index("TCP OPN FAIL TIM")
                    reg_nwk_sts_idx = self.header.index("REG NWK STS")
                    n_head_i_idx = self.header.index("N HEAD I")
                except ValueError:
                    tcp_opn_fail_tim_idx = 43
                    reg_nwk_sts_idx = 44
                    n_head_i_idx = 45
            else:
                tcp_opn_fail_tim_idx = 43
                reg_nwk_sts_idx = 44
                n_head_i_idx = 45

            # ตรวจสอบว่ามี #! ในตำแหน่งที่ไม่ถูกต้อง (TCP OPN FAIL TIM)
            if (tcp_opn_fail_tim_idx < len(row_list) and 
                str(row_list[tcp_opn_fail_tim_idx]).strip() == "#!"):
                
                print(f"Found #! in wrong position (TCP OPN FAIL TIM). Moving to N HEAD I.")
                row_list.insert(tcp_opn_fail_tim_idx, "")  # TCP OPN FAIL TIM ว่าง
                row_list.insert(tcp_opn_fail_tim_idx + 1, "")  # REG NWK STS ว่าง
                print(f"Inserted 2 empty columns. #! should now be in N HEAD I position.")
                
            elif (reg_nwk_sts_idx < len(row_list) and 
                str(row_list[reg_nwk_sts_idx]).strip() == "#!"):
                
                print(f"Found #! in REG NWK STS position. Need to insert 1 empty column.")
                row_list.insert(tcp_opn_fail_tim_idx, "")
                print(f"Inserted 1 empty column for TCP OPN FAIL TIM.")
                
            elif (tcp_opn_fail_tim_idx < len(row_list) and 
                reg_nwk_sts_idx < len(row_list)):
                
                try:
                    tcp_val = str(row_list[tcp_opn_fail_tim_idx]).strip()
                    reg_val = str(row_list[reg_nwk_sts_idx]).strip()
                    
                    if (tcp_val.isdigit() and reg_val.isdigit() and 
                        int(tcp_val) > 100 and int(reg_val) > 100):
                        
                        print(f"Detected numeric data shift. TCP={tcp_val}, REG={reg_val}")
                        row_list.insert(tcp_opn_fail_tim_idx, "")
                        row_list.insert(tcp_opn_fail_tim_idx + 1, "")
                        print(f"Inserted 2 empty columns for numeric shift.")
                        
                except (ValueError, IndexError) as e:
                    print(f"Error checking numeric alignment: {e}")
                    pass

            # *** จัดการ FORKL แยกเป็น DataFrame ต่างหาก ***
            forkl_start_idx = None
            forkl_end_idx = None
            
            for i, item in enumerate(row_list):
                if isinstance(item, str):
                    if item.startswith("FORKL") and forkl_start_idx is None:
                        forkl_start_idx = i
                    elif forkl_start_idx is not None and (item == "##" or item.startswith("OBDII") or item.startswith("BDII")):
                        forkl_end_idx = i
                        break
            
            if forkl_start_idx is not None and forkl_end_idx is None:
                forkl_end_idx = len(row_list)
            
            if forkl_start_idx is not None:
                forkl_section = row_list[forkl_start_idx:forkl_end_idx]
                forkl_string = ",".join(str(item) for item in forkl_section)
                
                forkl_values = [str(item) for item in forkl_section]
                forkl_rows.append([row_list[0]] + forkl_values)
                
                del row_list[forkl_start_idx:forkl_end_idx]
                row_list.insert(forkl_start_idx, forkl_string)

            # จัดการ OBDII - รองรับทุก OBDII ที่มีในข้อมูล
            obdii_data_for_main_table = ""
            
            # หา OBDII ทั้งหมดในข้อมูล
            obdii_found = []
            for i, item in enumerate(row_list):
                if isinstance(item, str) and (item.startswith("OBDII") or item.startswith("BDII")):
                    obdii_found.append((i, item))
            
            # ประมวลผล OBDII แต่ละตัวที่เจอ
            for idx, obdii_key in obdii_found:
                print(f"Processing OBDII: {obdii_key} at index {idx}")
                
                obd_fields = []
                for i in range(idx, len(row_list)):
                    if row_list[i] == "##":
                        break
                    obd_fields.append(row_list[i])

                obd_string = ",".join(obd_fields)
                
                # เก็บข้อมูล OBDII สำหรับใส่ในคอลัมน์ OBDII ของตารางหลัก
                if obdii_data_for_main_table:
                    obdii_data_for_main_table += " | " + obd_string
                else:
                    obdii_data_for_main_table = obd_string
                
                # ลบข้อมูล OBDII ออกจาก row_list และใส่แค่ string เดียว
                del row_list[idx:idx + len(obd_fields)]
                row_list.insert(idx, obd_string)

                obd_values = obd_string.split(",")
                obd_code = obd_values[0]  # OBDII_version
                obd_values_clean = obd_values[1:]  # ข้อมูลที่เหลือ

                # สร้าง dynamic_columns
                fields_without_version = obdii_fields[1:]
                dynamic_columns = ["time_inserver", "OBDII_version"] + fields_without_version
                
                # ตรวจสอบว่าข้อมูลเกินหรือไม่
                expected_data_fields = len(fields_without_version)
                if len(obd_values_clean) > expected_data_fields:
                    extra_fields_count = len(obd_values_clean) - expected_data_fields
                    print(f"Info: OBDII data has {len(obd_values_clean)} fields, expected {expected_data_fields}")
                    print(f"Auto-generating {extra_fields_count} additional fields")
                    
                    for i in range(extra_fields_count):
                        field_name = f"OBDII_Field_{expected_data_fields + i + 1}"
                        dynamic_columns.append(field_name)

                padded_values = [obd_code] + obd_values_clean + [""] * (len(dynamic_columns) - 2 - len(obd_values_clean))
                obdii_rows.append([row_list[0]] + padded_values)
                
                # อัพเดท obdii_found หลังจากแก้ไข
                obdii_found = [(new_i if new_i < idx else new_i - len(obd_fields) + 1, key) 
                            for new_i, key in obdii_found if new_i != idx]
            
            # หาตำแหน่งคอลัมน์ OBDII ในตารางหลักและใส่ข้อมูล
            if obdii_data_for_main_table and hasattr(self, 'header'):
                try:
                    obdii_col_idx = self.header.index("OBDII")
                    while len(row_list) <= obdii_col_idx:
                        row_list.append("")
                    row_list[obdii_col_idx] = obdii_data_for_main_table
                    print(f"Inserted OBDII data into main table column")
                except ValueError:
                    print("OBDII column not found in header")
                except Exception as e:
                    print(f"Error inserting OBDII data: {e}")
            
            max_len = max(max_len, len(row_list))
            data.append(row_list)

        # สร้าง OBDII DataFrame
        if obdii_rows:
            longest_row_len = max(len(r) for r in obdii_rows)
            
            base_dynamic_columns = ["time_inserver"] + obdii_fields
            
            if len(base_dynamic_columns) < longest_row_len:
                extra_fields_needed = longest_row_len - len(base_dynamic_columns)
                print(f"Info: Adding {extra_fields_needed} extra OBDII fields")
                
                extra_cols = [f"OBDII_Field_{20 + i}" for i in range(extra_fields_needed)]
                dynamic_columns = base_dynamic_columns + extra_cols
                print(f"Final OBDII columns: {dynamic_columns}")
            else:
                dynamic_columns = base_dynamic_columns

            padded_obdii_rows = [r + [""] * (longest_row_len - len(r)) for r in obdii_rows]
            self.obdii_df = pd.DataFrame(padded_obdii_rows, columns=dynamic_columns)
            
            print("=== OBDII DataFrame Structure ===")
            print(f"Columns: {list(self.obdii_df.columns)}")
            print(f"Shape: {self.obdii_df.shape}")
            if not self.obdii_df.empty:
                print("Sample data:")
                print(self.obdii_df.head(2))
            print("=== End OBDII Structure ===")
        else:
            self.obdii_df = pd.DataFrame()

        # สร้าง FORKL DataFrame
        if forkl_rows:
            max_forkl_len = max(len(r) for r in forkl_rows)
            dynamic_forkl_columns = ["time_inserver"]
            
            for col_idx in range(1, max_forkl_len):
                data_idx = col_idx - 1
                field_name = forkl_field_mapping.get(data_idx, f"FORKL_Field_{data_idx}")
                dynamic_forkl_columns.append(field_name)
            
            max_mapped_idx = max(forkl_field_mapping.keys()) if forkl_field_mapping else -1
            for extra_idx in range(max_mapped_idx + 1, max_forkl_len - 1):
                dynamic_forkl_columns.append(f"FORKL_Extra_{extra_idx}")
            
            padded_forkl_rows = []
            for row in forkl_rows:
                padded_row = row + [""] * (len(dynamic_forkl_columns) - len(row))
                padded_forkl_rows.append(padded_row)
            
            self.forkl_df = pd.DataFrame(padded_forkl_rows, columns=dynamic_forkl_columns)
            
            print("=== FORKL DataFrame Structure ===")
            print(f"Columns: {list(self.forkl_df.columns)}")
            print(f"Shape: {self.forkl_df.shape}")
            if not self.forkl_df.empty:
                print("Sample data:")
                print(self.forkl_df.head(2))
                
                print("\nColumn data statistics:")
                for col in self.forkl_df.columns:
                    if col != 'time_inserver':
                        non_empty = self.forkl_df[col].replace("", pd.NA).dropna()
                        unique_vals = non_empty.unique()[:5]
                        print(f"  {col}: {len(non_empty)} records, unique values: {unique_vals}")
            print("=== End FORKL Structure ===")
        else:
            self.forkl_df = pd.DataFrame()

        # รวม FORKL เข้า OBDII
        try:
            if not self.forkl_df.empty and not self.obdii_df.empty:
                merge_columns = [
                    'Fuel_type', 'Engine_load', 'Coolant_temp', 'Fuel_pressure',
                    'Internal_temp', 'Air_flow', 'Accelerator_position', 'Battery_voltage',
                    'Charging_status', 'Vehicle_distance', 'Speed', 'RPM', 'SOC', 'Engine_Hour',
                    'EV_Power_total', 'Trip_fuel_used', 'EV_Power_per_km', 'SOH',
                ]

                existing_cols = [c for c in merge_columns if c in self.forkl_df.columns]
                df_forkl_trimmed = self.forkl_df[['time_inserver'] + existing_cols]

                self.obdii_df = pd.merge(self.obdii_df, df_forkl_trimmed, on='time_inserver', how='left')
                print("✅ Merged FORKL cols into OBDII dataframe.")
        except Exception as e:
            print("❌ Failed to merge FORKL into OBDII:", e)

        # *** สร้าง header พร้อมกับเพิ่ม MSL column ถ้าจำเป็น ***
        template = self.table.header.copy()  # ใช้ copy เพื่อไม่ให้แก้ไขต้นฉบับ
        
        # ถ้าต้องการเพิ่ม MSL column
        if need_msl_column and "GSS-Z" in template and "Sub Header I" in template:
            gss_z_header_idx = template.index("GSS-Z")
            sub_header_i_header_idx = template.index("Sub Header I")
            
            # สร้าง header ใหม่
            new_header = template[:gss_z_header_idx + 1]  # รวม GSS-Z
            
            # เพิ่ม MSL เป็นคอลัมน์แรก
            new_header.append("MSL")
            
            # เพิ่มคอลัมน์เพิ่มเติมถ้ามีข้อมูลมากกว่า 1 field
            if max_extra_data_count > 1:
                for i in range(1, max_extra_data_count):
                    new_header.append(f"Extra_Field_{i}")
            
            # เพิ่มส่วนที่เหลือตั้งแต่ Sub Header I เป็นต้นไป
            new_header.extend(template[sub_header_i_header_idx:])
            
            template = new_header
            print(f"✅ Added MSL column and {max_extra_data_count-1 if max_extra_data_count > 1 else 0} extra fields between GSS-Z and Sub Header I")
            
            # แทรกข้อมูล MSL ลงในแต่ละแถว
            for i, row in enumerate(data):
                if i < len(msl_data_rows):
                    extra_data = msl_data_rows[i]
                    # หาตำแหน่งที่จะแทรก (หลัง GSS-Z)
                    insert_position = gss_z_header_idx + 1
                    
                    # แทรกข้อมูล MSL และ extra fields
                    if extra_data:
                        # แทรก MSL (ข้อมูลแรก)
                        row.insert(insert_position, extra_data[0] if len(extra_data) > 0 else "")
                        
                        # แทรก extra fields ถ้ามี
                        for j in range(1, max_extra_data_count):
                            if j < len(extra_data):
                                row.insert(insert_position + j, extra_data[j])
                            else:
                                row.insert(insert_position + j, "")
                    else:
                        # ถ้าไม่มีข้อมูล MSL ให้ใส่ค่าว่าง
                        for j in range(max_extra_data_count):
                            row.insert(insert_position + j, "")
            
            # อัพเดท max_len
            max_len = max(max_len, len(template))
        
        # จัดการ header ตามปกติ
        if max_len <= len(template):
            header_list = template[:max_len]
        else:
            header_list = template + [f"Field{i}" for i in range(len(template), max_len)]

        header_list = [h for h in header_list if h not in obdii_fields]

        # Pad data rows
        for i, row in enumerate(data):
            if len(row) < max_len:
                data[i].extend([""] * (max_len - len(row)))

        return data, header_list

    def save_file(self):
        """Saves the current table data to Excel or CSV"""
        if self.table.dataframe is None or self.table.dataframe.empty:
            QMessageBox.warning(self, "No Data", "There is no data in the table to export.")
            return

        try:
            base_name = ""
            try:
                base_name = self.parent.topmenu.entry3.text()
            except AttributeError:
                print("Warning: Could not get serial_sim for default filename.")

            timestamp_str = QDateTime.currentDateTime().toString("yyyyMMdd_hhmmss")
            default_filename_base = f"{base_name}_{timestamp_str}" if base_name else timestamp_str

            last_path_file = "last_save_path.txt"
            if os.path.exists(last_path_file):
                with open(last_path_file, "r", encoding="utf-8") as f:
                    last_save_path = f.read().strip()
                    if not os.path.isdir(last_save_path):
                        last_save_path = os.path.expanduser("~/Desktop")
            else:
                last_save_path = os.path.expanduser("~/Desktop")

            default_full_path = os.path.join(last_save_path, default_filename_base + ".xlsx")

            filters = "Excel Files (*.xlsx);;CSV Files (*.csv);;All Files (*)"
            default_filter = "Excel Files (*.xlsx)"
            file_path, selected_filter = QFileDialog.getSaveFileName(
                self, "Save File", default_full_path, filters, default_filter
            )

            if file_path:
                print(f"User selected file path: {file_path}")

                with open(last_path_file, "w", encoding="utf-8") as f:
                    f.write(os.path.dirname(file_path))

                df_to_save, _ = self.table.get_data()
                if df_to_save is None or df_to_save.empty:
                    QMessageBox.warning(self, "Data Error", "Failed to retrieve data for saving.")
                    return
                headers_for_saving = df_to_save.columns.tolist()

                if "Excel Files (*.xlsx)" in selected_filter:
                    if not file_path.lower().endswith(".xlsx"):
                        file_path += ".xlsx"
                    df_display = df_to_save.copy()
                    for col in ['time_inserver', 'DateTime']:
                        if col in df_display.columns and pd.api.types.is_datetime64_any_dtype(df_display[col]):
                            df_display[col] = df_display[col].apply(lambda x: x.strftime('%Y-%m-%d %H:%M:%S') if pd.notna(x) else '')
                    df_display.to_excel(file_path, index=False, header=headers_for_saving)
                    QMessageBox.information(self, "Export Successful", f"Data successfully exported to Excel:\n{file_path}")
                elif "CSV Files (*.csv)" in selected_filter:
                    if not file_path.lower().endswith(".csv"):
                        file_path += ".csv"
                    df_to_save.to_csv(file_path, index=False, header=headers_for_saving, date_format='%Y-%m-%d %H:%M:%S')
                    QMessageBox.information(self, "Export Successful", f"Data successfully exported to CSV:\n{file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"An error occurred while saving the file:\n{e}")
            traceback.print_exc()
    
    def open_graph_window(self):
        """Opens the interactive graphing window"""
        if self.table.dataframe is None or self.table.dataframe.empty:
            QMessageBox.warning(self, "No Data", "Please load data using 'Commit' before showing graphs.")
            return

        df_to_plot, original_headers = self.table.get_data()
        headers_for_plotting = [h for h in df_to_plot.columns if h not in ['DATE', 'TIME']]

        try:
             device_id = self.parent.topmenu.entry3.text()
        except AttributeError:
            device_id = "Unknown Device"

        self.graph_win = InteractiveGraphWindow(dataframe=df_to_plot,
                                                headers=headers_for_plotting,
                                                parent=self)
        self.graph_win.setAttribute(Qt.WA_DeleteOnClose)
        self.graph_win.show()

# *** แก้ไข QTable_Custom ให้ใช้ FreezeTimeInserverTable ***
class QTable_Custom(QWidget):  # เปลี่ยนจาก QTableWidget เป็น QWidget
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.dataframe = None

        # Define Headers
        self.header = ["time_inserver","HEAD","MCU-FW-VER","GSM-FW-VER","SERIAL-SIMCARD",
                       "BUF","HEADER","DATE","TIME","GSM signal(CSQ)","STATUS","R-VAL","SPC-STS",
                       "GPS-STS","GPS-DAT-TIM","LAT","LONG","DEGREE","HDOP","no. of sat","SPEED",
                       "RPM/Temp2","DISTANCE","VMAIN","VBAT","I/O","FUEL","TEMP","TripDrivTim",
                       "INFO,LOG FW","INFO,DEVICE","TCP ERR CNT","SPD SRC CFG","INFO GEOF",
                       "TOTAL PSG LEAVE","TOTAL PSG NTER","CFG ID","GSS ALPAH","GSS-X","GSS-Y",
                       "GSS-Z","Sub Header I","SCN NWK CNT","TCP OPN FAIL TIM","REG NWK STS",
                       "N HEAD I","SUB HEAD II","OBDII","N HEAD II","SUB HEAD III","BUG","N HEAD III",
                       "SUB HEAD IV","LC ID DV-1","LC ID DV-2","Reserved1","DLT over speed counter",
                       "DLT HA counter per minute","DLT HD counter per minute","Hours","N HEAD IV",
                       "SUB HEAD V","Reserved2","Reserved3","Reserved4","Reserved5","Reserved6",
                       "N HEAD V","SUB HEAD VI","Version of Sup header VI","Reserved7","Reserved8",
                       "Reserved9","Reserved10","Reserved11","Reserved12","END Potocol"]

        # สร้าง FreezeTimeInserverTable แทน QTableWidget ปกติ
        self.freeze_table = FreezeTimeInserverTable(self)
        
        # Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.freeze_table)
        self.setLayout(layout)

        self.reset_default()

    def reset_default(self):
        """Clears table content, resets headers, and internal DataFrame."""
        self.dataframe = None
        
        # Clear freeze table instead of calling QTableWidget methods
        if hasattr(self, 'freeze_table'):
            self.freeze_table.clear_data()

    def update_data(self, data_list, header_list=None):
        if not data_list:
            self.reset_default()
            self.update_sum()
            return

        try:
            # ใช้ header ใหม่ ถ้ามี
            if header_list:
                self.header = header_list

            # Remove END Potocol for counting base columns
            if "END Potocol" in self.header:
                base_header = [h for h in self.header if h != "END Potocol"]
            else:
                base_header = list(self.header)

            max_row_len = max(len(row) for row in data_list)
            extra_fields_needed = max(max_row_len - (len(base_header) + 1), 0)

            # เพิ่ม Field77, Field78, ... ตามจำนวนที่ต้องการ
            start_field_idx = 77 + sum(1 for h in base_header if h.startswith("Field"))
            fields_to_add = [f"Field{start_field_idx + i}" for i in range(extra_fields_needed)]
            all_header = base_header + fields_to_add + ["END Potocol"]
            self.header = all_header

            for i, row in enumerate(data_list):
                row_new = list(row)
                # 1. ขยายความยาวให้เท่า header
                if len(row_new) < len(self.header):
                    row_new += [""] * (len(self.header) - len(row_new))
                # 2. ปรับ Field77 และ END Potocol
                if "Field77" in self.header and "END Potocol" in self.header:
                    field77_idx = self.header.index("Field77")
                    end_idx = self.header.index("END Potocol")
                    if row_new[field77_idx]:
                        row_new[end_idx] = row_new[field77_idx]
                        row_new[field77_idx] = ""
                # 3. set back
                data_list[i] = row_new

            # DEBUG: print Field values
            df_tmp = pd.DataFrame(data_list, columns=self.header)
            print("Field Columns Preview:\n", df_tmp[[f for f in fields_to_add if f in df_tmp.columns]].head())

            # ลบ Field ถ้าทุกแถวว่าง
            fields_to_remove = []
            for field in fields_to_add:
                if field in df_tmp.columns and df_tmp[field].replace("", pd.NA).isna().all():
                    fields_to_remove.append(field)
            if fields_to_remove:
                self.header = [h for h in self.header if h not in fields_to_remove]
                for i, row in enumerate(data_list):
                    for f in reversed(fields_to_remove):
                        idx = all_header.index(f)
                        if len(row) > idx:
                            del row[idx]

            # --- สร้าง DataFrame และอัพเดท freeze table ---
            self.dataframe = pd.DataFrame(data_list, columns=self.header)
            
            # อัพเดท freeze table
            if hasattr(self, 'freeze_table'):
                self.freeze_table.update_data(self.dataframe, self.header)

            self.update_sum()

        except Exception as e:
            print(f"ERROR in update_data: {e}")
            traceback.print_exc()
            self.reset_default()
            self.update_sum()
            QMessageBox.warning(self.parent, "Data Processing Error",
                                f"Failed to display data.\nError: '{e}'")

        # Create DateTime column if DATE and TIME exist
        if hasattr(self, 'dataframe') and self.dataframe is not None:
            if 'DATE' in self.dataframe.columns and 'TIME' in self.dataframe.columns:
                try:
                    self.dataframe['DateTime'] = pd.to_datetime(
                        self.dataframe['DATE'].astype(str) + ' ' + self.dataframe['TIME'].astype(str),
                        format='%y/%m/%d %H:%M:%S',
                        errors='coerce'
                    )
                    # อัพเดท freeze table อีกครั้งหลังจากเพิ่ม DateTime column
                    if hasattr(self, 'freeze_table'):
                        self.freeze_table.update_data(self.dataframe, list(self.dataframe.columns))
                except Exception as e:
                    print(f"Error while creating DateTime column: {e}")

    def get_data(self):
        """Returns the internal processed DataFrame and headers."""
        if self.dataframe is None:
            print("get_data called when self.dataframe is None. Returning empty DataFrame.")
            return pd.DataFrame(columns=self.header), self.header
        else:
            return self.dataframe.copy(), list(self.dataframe.columns)

    def update_sum(self):
        """Updates the total report count label in the parent widget."""
        report_count = 0
        if self.dataframe is not None:
            report_count = len(self.dataframe)

        if self.parent and hasattr(self.parent, 'label') and self.parent.label:
            self.parent.label.setText(f"Total Reports: {report_count}")
        else:
             print("Warning: Could not find parent label to update report count.")

    def search(self, s):
        """Hides rows that do not contain the search string 's'."""
        if not hasattr(self, 'dataframe') or self.dataframe is None:
             return

        if not hasattr(self, 'freeze_table'):
            return

        # Disable sorting on both tables
        self.freeze_table.left_table.setSortingEnabled(False)
        self.freeze_table.right_table.setSortingEnabled(False)

        s_lower = s.lower()
        something_visible = False

        for row in range(self.freeze_table.left_table.rowCount()):
            matches = False
            if not s:
                 matches = True
            else:
                # Check left table
                item = self.freeze_table.left_table.item(row, 0)
                if item and s_lower in item.text().lower():
                    matches = True
                
                # Check right table if not found in left
                if not matches:
                    for col in range(self.freeze_table.right_table.columnCount()):
                        item = self.freeze_table.right_table.item(row, col)
                        if item and s_lower in item.text().lower():
                            matches = True
                            break

            # Hide/show row in both tables
            self.freeze_table.left_table.setRowHidden(row, not matches)
            self.freeze_table.right_table.setRowHidden(row, not matches)
            
            if matches:
                something_visible = True

        # Re-enable sorting on both tables
        self.freeze_table.left_table.setSortingEnabled(True)
        self.freeze_table.right_table.setSortingEnabled(True)