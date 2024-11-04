import os
import sys
import itertools
import timeit
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, QDateTimeEdit ,QComboBox , QGridLayout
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
        print("user information from login  : ",self.userinfo)

        self.setWindowTitle("Blackbox Version 2.4.2")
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

        # Adding widgets to the top grid layout
        top_layout.addWidget(QLabel("Host:"),0,0)
        top_layout.addWidget(self.combo_host,0,1)
        top_layout.addWidget(QLabel("Start:"), 1, 0)
        top_layout.addWidget(self.entry_start, 1, 1)
        top_layout.addWidget(QLabel("End:"), 1, 2)
        top_layout.addWidget(self.entry_end, 1, 3)
        top_layout.addWidget(self.commit_button, 1, 4)
        top_layout.addWidget(self.childWin_button,0,4)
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
        # current_host =  self.combo_host.currentText()
        # userValue = self.userinfo[3]
        # print("is {} and {} value equal : {}".format(current_host,userValue,(current_host==userValue)))
        # print('before',self.db)

        # if current_host != userValue :
        #     self.swap_host(current_host)

        try :

            start_date = self.entry_start.dateTime()
            end_date = self.entry_end.dateTime()
            str_date_s , str_date_e = start_date.toString("yyyy-MM-dd hh:mm:ss") , end_date.toString("yyyy-MM-dd hh:mm:ss")
            print(str_date_e,str_date_s)
            
            sql_command = "SELECT last_r_version, last_psoc_version, last_mdvr_version, time_inserver, sim, last_r_io ,email,blackbox_id,serial_sim FROM get_config WHERE last_r_version IS NOT NULL AND last_r_version <> '0' AND time_inserver BETWEEN '{}' AND '{}' ORDER BY last_r_version ASC;".format(str_date_s,str_date_e)
            
            print(f"SQL Command: {sql_command}")
            result = self.db.get_table(sql_command)
            # print(result)
            print("len result before result_process",len(result))
            final_data , sum = result_process(result)
            self.table_view.rdata = result ##raw data before matching if you want to use QtTreeWidget you have to pass this in the self.table_view // create obj from QCustomTree_widget
            self.table_view.data = final_data ##raw data before matching if you want to use QtTreeWidget you have to pass this in the self.table_view // create obj from QCustomTree_widget
            print(result)
            # self.table_view.sum = sum
            # self.table_view.table.update_data()
            
            
            self.table_view.tree_widget.populate_tree()

            # Refresh the table view to ensure it resizes properly
            # self.table_view.resizeColumnsToContents()
            self.table_view.update()
        except Exception as e :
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