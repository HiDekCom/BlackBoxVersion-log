import os
import sys
import itertools
import timeit
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, 
                             QDateTimeEdit, QComboBox, QGridLayout, QLineEdit, QMessageBox, QHBoxLayout)
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from CustomPyQt5 import DB_connect
from CustomPyQt5 import QCustomCombo
from CustomPyQt5 import QCustomTable
from CustomPyQt5 import QCustomCarlog
from bisect import bisect_left

from datetime import date

import numpy as np

def result_process(nested_list):
    # print(nested_list)
    # print("-----------------")
    unique_values_1 = set()
    unique_values_2 = set()
    unique_values_3 = set()
    search_list = []

    # Extract unique values from the nested list
    for item in nested_list:
        first_value, second_value , third_value = item[0], item[1] , item[2]
        unique_values_1.add(first_value)
        unique_values_2.add(second_value)
        unique_values_3.add(third_value)

    print("count uniq 1 :",len(unique_values_1))
    print("count uniq 2 :",len(unique_values_2))
    print("count uniq 3 :",len(unique_values_3))

    search_list= list(itertools.product(unique_values_1,unique_values_2,unique_values_3))
    
    # Check if each pair in search_list exists in nested_list and print occurrences
    sum_indices , final_data = binary_search(search_list,nested_list)
    print("sum of all car after binary search",sum_indices)

    return final_data , sum_indices


def binary_search(searchlist, data):
    final_data = []
    total_indices = 0  # Rename sum to avoid shadowing the built-in function
    searchlist.sort(key=lambda x: x[0])  # Ensure the searchlist is sorted
    data.sort()
    print("count data after sort",len(data))

    # print("search list type",type(searchlist))
    # print("data type",type(data))
    count_for = 0

    for pair_to_find in searchlist:
        index = bisect_left(data, pair_to_find)

        indices = []
        while index < len(data) and data[index][:3] == pair_to_find:
            indices.append(index)
            index += 1

        if indices:
            try:
                values_at_index_3 = [data[i][3] for i in indices]
                min_value = min(values_at_index_3)
                max_value = max(values_at_index_3)
                sublist = [pair_to_find[0], pair_to_find[1], pair_to_find[2], len(indices), min_value, max_value]
                final_data.append(sublist)
                total_indices += len(indices)
            except IndexError as e:
                print("Index error: ", e)
            except Exception as e:
                print("Unexpected error in binary_search: ", e)
        count_for+=1
    # print("count for :",count_for)
    return total_indices, final_data

class MainWindow(QMainWindow):
    def __init__(self, db: DB_connect.PostgreSQLDB,userInfo:list):
        super().__init__()
        
        self.db = db
        self.userinfo = userInfo
        self.all_raw_data = []  # เก็บข้อมูลดิบทั้งหมด
        self.all_processed_data = []  # เก็บข้อมูลที่ประมวลผลแล้ว
        print("user information from login  : ",self.userinfo)

        self.setWindowTitle("Blackbox Version 2.5.7")
        self.setGeometry(100, 100, 1400, 800)

        # Main layout
        main_layout = QVBoxLayout()

        # Top frame with grid layout
        top_frame = QWidget()
        top_layout = QGridLayout()

        ## define widget 
        self.combo_host = QCustomCombo.CustomComboBox()
        
        self.combo_host.currentIndexChanged.connect(self.on_index_changed)
        # self.combo_host.addItems(host_list)

        current_date = QDateTime.currentDateTime()
        default_time_S = QDateTime(current_date.date(), QTime(00, 00, 00))
        default_time_E = QDateTime(current_date.date(), QTime(23, 59, 59))

        self.entry_start = QDateTimeEdit()
        self.entry_start.setCalendarPopup(True)
        self.entry_start.setDisplayFormat("dd MMM yyyy hh:mm:ss")
        self.entry_start.setDateTime(default_time_S)

        self.entry_end = QDateTimeEdit()
        self.entry_end.setCalendarPopup(True)
        self.entry_end.setDisplayFormat("dd MMM yyyy hh:mm:ss")
        self.entry_end.setDateTime(default_time_E)

        self.commit_button = QPushButton("Commit")
        
        self.childWin_button = QPushButton("Raw Data")

        # === เพิ่มส่วนการค้นหา BlackBox_ID ===
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("BlackBox_ID...")
        self.search_edit.textChanged.connect(self.validate_search_input)
        
        # สร้าง widget สำหรับใส่ปุ่มค้นหาและปุ่มล้าง
        search_button_widget = QWidget()
        search_button_layout = QHBoxLayout(search_button_widget)
        search_button_layout.setContentsMargins(0, 0, 0, 0)
        search_button_layout.setSpacing(5)
        
        self.search_btn = QPushButton("Search")
        self.search_btn.clicked.connect(self.on_search_blackbox)
        
        self.clear_search_btn = QPushButton("Clear")
        self.clear_search_btn.clicked.connect(self.clear_search)
        self.clear_search_btn.setMaximumWidth(50)  # ลดขนาดปุ่มล้าง
        
        search_button_layout.addWidget(self.search_btn)
        search_button_layout.addWidget(self.clear_search_btn)
        search_button_layout.addStretch()  # เพิ่ม stretch เพื่อผลักปุ่มไปซ้าย
        
        # เพิ่ม label สำหรับแสดงสถานะการค้นหา
        self.search_status_label = QLabel("")

        # Adding widgets to the top grid layout
        top_layout.addWidget(QLabel("Host:"),0,0)
        top_layout.addWidget(self.combo_host,0,1)
        top_layout.addWidget(QLabel("Start:"), 1, 0)
        top_layout.addWidget(self.entry_start, 1, 1)
        top_layout.addWidget(QLabel("End:"), 1, 2)
        top_layout.addWidget(self.entry_end, 1, 3)
        top_layout.addWidget(self.commit_button, 1, 4)
        top_layout.addWidget(self.childWin_button,0,4)
        
        # เพิ่มแถวใหม่สำหรับการค้นหา
        top_layout.addWidget(QLabel("BlackBox:"), 2, 0)
        top_layout.addWidget(self.search_edit, 2, 1)
        top_layout.addWidget(search_button_widget, 2, 2)  # ใส่ widget ที่มีปุ่มทั้งสอง
        top_layout.addWidget(self.search_status_label, 2, 3)  # แสดงสถานะข้างปุ่มล้าง
        
        top_layout.setColumnStretch(1,2)
        top_layout.setColumnStretch(3,2)

        # Set grid layout to the top frame
        top_frame.setLayout(top_layout)

        # Add top frame (with grid layout) to the main layout
        main_layout.addWidget(top_frame)

        # Table frame with VBox layout
        table_frame = QWidget()
        table_layout = QVBoxLayout()

        self.table_view = QCustomTable.QcustomTreeSearch([])
        # Set column resize behavior to stretch

        table_layout.addWidget(self.table_view)
        table_frame.setLayout(table_layout)

        # Add table frame (with VBox layout) to the main layout
        main_layout.addWidget(table_frame)

        # Central widget setup
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        self.table_view.connect = self.db
        self.table_view.userInfo = self.userinfo

        # Connect the commit button to the handler
        self.commit_button.clicked.connect(self.on_commit_buttonpress)
        self.childWin_button.clicked.connect(self.init_nextpage)
        
        self.init_host()
    
    def validate_search_input(self):
        """ตรวจสอบและจำกัดการป้อนข้อมูลในช่องค้นหา"""
        text = self.search_edit.text()
        
        # ถ้าขึ้นต้นด้วย c แล้วยาวเกิน 18 ตัว ให้ตัดทิ้ง (รองรับ ID เต็ม)
        if text.lower().startswith('c') and len(text) > 18:
            self.search_edit.setText(text[:18])
        # ถ้าไม่ขึ้นต้นด้วย c แล้วยาวเกิน 15 ตัว ให้ตัดทิ้ง (รองรับ ID เต็ม)
        elif not text.lower().startswith('c') and len(text) > 15:
            self.search_edit.setText(text[:15])
    
    def on_search_blackbox(self):
        """ฟังก์ชันค้นหา BlackBox_ID"""
        search_key = self.search_edit.text().strip()
        
        if not search_key:
            self.search_status_label.setText("กรุณากรอก BlackBox_ID")
            self.search_status_label.setStyleSheet("color: red;")
            return
        
        # 1) ตรวจดูว่ามี Full-ID ตรงกับ input มั้ย?
        full_matches = [
            item for item in self.all_raw_data
            if str(item[7]) == search_key
        ]

        if full_matches:
            # --- กรณี Full-ID match ---
            # ดึงชื่อกลุ่ม (GSM version) ที่มี ID ตรงกัน
            group_keys = { item[0] for item in full_matches }
            # ใช้ prefix 10 หลักแรก เพื่อกรอง child-rows
            search_prefix = search_key[:10].lower()

            # กรองเฉพาะข้อมูลในกลุ่มนั้น และขึ้นต้นด้วย 10 หลักแรก
            filtered_raw_data = [
                item for item in self.all_raw_data
                if item[0] in group_keys
                   and str(item[7]).lower().startswith(search_prefix)
            ]
        else:
            # --- กรณี Prefix ธรรมดา (ไม่เจอ Full-ID) ---
            is_c_type    = search_key.lower().startswith('c')
            base_prefix  = 10 if is_c_type else 7
            search_prefix = search_key[:base_prefix].lower()

            filtered_raw_data = [
                item for item in self.all_raw_data
                if str(item[7]).lower().startswith(search_prefix)
            ]
        
        print(f"Found raw data: {len(filtered_raw_data)} Items.")
        
        if not filtered_raw_data:
            self.search_status_label.setText(f"No data found '{search_key}'")
            self.search_status_label.setStyleSheet("color: orange;")
            return
        
        try:
            # 5) ประมวลผลกลุ่ม และอัปเดตตารางแบบเดิม (จะโชว์ child-rows: serial_sim, email, Blackbox_id, sim, last_r_io, time_inserver)
            filtered_processed_data, total_devices = result_process(filtered_raw_data)

            self.table_view.rdata = filtered_raw_data
            self.table_view.data = filtered_processed_data
            self.table_view.tree_widget.populate_tree()
            self.table_view.update()

            # 6) แสดงสถานะ
            self.search_status_label.setText(f"{len(filtered_processed_data)} Group, {total_devices} Device")
            self.search_status_label.setStyleSheet("color: green;")

        except Exception as e:
            print(f"An error processing the data: {e}")
            self.search_status_label.setText("An error occurred while searching")
            self.search_status_label.setStyleSheet("color: red;")

            
            print(f"Show search results: {len(filtered_processed_data)} Groups, {total_devices} Devices")
            
        except Exception as e:
            print(f"An error processing the data: {e}")
            self.search_status_label.setText("An error occurred while searching")
            self.search_status_label.setStyleSheet("color: red;")
    
    def clear_search(self):
        """ล้างการค้นหาและแสดงข้อมูลทั้งหมด"""
        self.search_edit.clear()
        self.search_status_label.setText("")  # ล้างข้อความสถานะ
        
        # คืนค่าข้อมูลทั้งหมด
        if self.all_raw_data and self.all_processed_data:
            self.table_view.rdata = self.all_raw_data
            self.table_view.data = self.all_processed_data
            self.table_view.tree_widget.populate_tree()
            self.table_view.update()
            print("Clear search - Show all information")
        
    def init_nextpage(self):
        size = 6  # specify the size
        blank_list = [None] * size

        # Assign a sublist of size 3 to index 4
        blank_list[5] = [None] * 4
        
        self.child_info_window = QCustomCarlog.QCustomSingleLog(blank_list)
        self.child_info_window.show()
        pass
        
    def init_host(self):
        res = self.combo_host.index_change_onInit(self.userinfo[3])
        self.combo_host.setCurrentIndex(res)
        
    def on_index_changed(self,idx):
        print("curent index",idx)
        self.userinfo[3] = self.combo_host.currentText()
        self.swap_host(self.userinfo[3])
        
        self.table_view.connect = self.db
        self.table_view.userInfo = self.userinfo
        
    def on_commit_buttonpress(self):
        """ฟังก์ชันสำหรับดึงข้อมูลจากฐานข้อมูล"""
        # current_host =  self.combo_host.currentText()
        # userValue = self.userinfo[3]
        # print("is {} and {} value equal : {}".format(current_host,userValue,(current_host==userValue)))
        # print('before',self.db)

        # if current_host != userValue :
        #     self.swap_host(current_host)

        try:
            start_date = self.entry_start.dateTime()
            end_date = self.entry_end.dateTime()
            str_date_s, str_date_e = start_date.toString("yyyy-MM-dd hh:mm:ss"), end_date.toString("yyyy-MM-dd hh:mm:ss")
            print(str_date_e, str_date_s)
            
            sql_command = "SELECT last_r_version, last_psoc_version, last_mdvr_version, time_inserver, sim, last_r_io ,email,blackbox_id,serial_sim FROM get_config WHERE last_r_version IS NOT NULL AND last_r_version <> '0' AND time_inserver BETWEEN '{}' AND '{}' ORDER BY last_r_version ASC;".format(str_date_s, str_date_e)
            
            print(f"SQL Command: {sql_command}")
            result = self.db.get_table(sql_command)
            # print(result)
            print("len result before result_process", len(result))
            final_data, sum_devices = result_process(result)
            
            # เก็บข้อมูลดิบและข้อมูลที่ประมวลผลแล้ว
            self.all_raw_data = result
            self.all_processed_data = final_data
            
            self.table_view.rdata = result ##raw data before matching if you want to use QtTreeWidget you have to pass this in the self.table_view // create obj from QCustomTree_widget
            self.table_view.data = final_data ##raw data before matching if you want to use QtTreeWidget you have to pass this in the self.table_view // create obj from QCustomTree_widget
            print(result)
            # self.table_view.sum = sum
            # self.table_view.table.update_data()
            
            self.table_view.tree_widget.populate_tree()

            # Refresh the table view to ensure it resizes properly
            # self.table_view.resizeColumnsToContents()
            self.table_view.update()
            
            # ล้างการค้นหาเมื่อโหลดข้อมูลใหม่
            self.search_edit.clear()
            self.search_status_label.setText("")  # ล้างข้อความสถานะ
            
        except Exception as e:
            print(str(e) + " at commit press 1")

    def swap_host(self,new_host):
        if self.db is not None:
            try:
                self.db.close()  # Assuming the PostgreSQLDB class has a close() method
                print(f"Closed connection to host: {self.userinfo[3]}")
            except Exception as e:
                print(f"Error closing connection: {str(e)}")

        self.userinfo[3] = new_host
        print("Swapping host to:", self.userinfo[3])
        self.db = DB_connect.PostgreSQLDB(
            dbname=self.userinfo[0],
            user=self.userinfo[1],
            password=self.userinfo[2],
            host=self.userinfo[3],
            port=self.userinfo[4],
        )
        print(self.db)
        
    def get_connectionInfo(self):
        return [self.userinfo[0],self.userinfo[1],self.userinfo[2],self.userinfo[3],self.userinfo[4]]