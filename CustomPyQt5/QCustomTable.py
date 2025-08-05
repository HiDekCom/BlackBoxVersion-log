#modified QCustomTable.py

from PyQt5.QtWidgets import QTableWidget, QLineEdit, QPushButton, QApplication, QMainWindow ,QTreeWidgetItem,QTreeWidget, QHBoxLayout ,QVBoxLayout , QGridLayout, QWidget, QTableWidgetItem , QHeaderView , QLabel ,QMenu, QAction
from PyQt5.QtGui import QBrush, QColor, QFont
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from CustomPyQt5 import QCustomCarlog
import bisect

import sys
header_list = ['GSM version', 'MCU version','MDVR version', 'Device(pcs.)', '1st order queue report', 'Last order queue report']
child_header_list = ['serial_sim', 'email', 'Blackbox_id', 'Sim', 'last_r_io', 'time_inserver']
                
class QcustomTreeSearch(QWidget):
    def __init__(self, data) :
        super().__init__()
        self.data = data
        self.rdata = []
        self.menutemp = []
        self.test = "test data"
        self.connect = None
        self.userInfo = []
        
        # print(self.data)
        self.layout = QGridLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText("Search...")
        self.label = QLabel()
        self.label.setText("total device : ")
        self.label.setAlignment(Qt.AlignLeft|Qt.AlignTop)
        self.tree_widget = QCustomTree_widget(self)
        # self.tree_widget.setAlternatingRowColors(True)
        self.query.textChanged.connect(self.tree_widget.searchToplevel)
        
        self.layout.addWidget(self.query,0,0,1,5)
        self.layout.addWidget(self.tree_widget,1,0,1,5)
        self.layout.addWidget(self.label,2,0,1,5)

        self.setLayout(self.layout)
        
        
class QCustomTree_widget(QTreeWidget):
    def __init__(self,parent) :
        super().__init__(parent)
        self.parent = parent
        ## define widget 
        # กำหนดจำนวนคอลัมน์และชื่อ header
        self.setColumnCount(len(header_list))
        self.setHeaderLabels(header_list)
        # เปิดให้ header แสดง (ถ้ามันถูกซ่อนไว้จากที่ใดที่หนึ่ง)
        self.setHeaderHidden(False)
        self.header().setVisible(True)
        # ขยายให้เต็มพื้นที่ และให้ header ปรับขนาดอัตโนมัติ
        header = self.header()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.show()

        self.populate_tree()
        self.itemExpanded.connect(self.add_child_items)
        self.itemClicked.connect(self.add_child_items)
        
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    ## uncomment thos to unlock right click
    def populate_tree(self):
        self.clear()
        final_data = self.parent.data

        for gsm,mcu,mdvr,car,stime,etime in final_data:
            parent_item = QTreeWidgetItem(self, [gsm,mcu,mdvr,str(car),str(stime),str(etime)])
            parent_item.setChildIndicatorPolicy(QTreeWidgetItem.ShowIndicator)  # Indicate it has children
            
            # เพิ่ม header และ child items ทันทีโดยไม่ต้องรอการคลิก
            self.add_child_items_immediately(parent_item, gsm, mcu, mdvr)
            
        self.update_sum()

    def add_child_items_immediately(self, item, gsm, mcu, mdvr):
        """เพิ่ม header และ child items ทันทีโดยไม่ต้องรอการคลิก"""
        # เพิ่ม header row สำหรับ child items
        header_item = QTreeWidgetItem(item, child_header_list)
        
        # ตั้งค่าสไตล์ให้ header item
        font = QFont()
        font.setWeight(QFont.Normal)
        for i in range(len(child_header_list)):
            header_item.setFont(i, font)
            header_item.setBackground(i, QBrush(QColor(230, 230, 230)))  # สีพื้นหลังสีเทาอ่อน
            header_item.setForeground(i, QBrush(QColor(0, 0, 0)))  # ตัวอักษรสีดำ
        
        # ทำให้ header item ไม่สามารถเลือกได้
        header_item.setFlags(header_item.flags() & ~Qt.ItemIsSelectable)

        # วนผ่าน self.parent.rdata เพื่อสร้าง child rows
        for raw in self.parent.rdata:
            if raw[0] == gsm and raw[1] == mcu and raw[2] == mdvr:
                child_item = QTreeWidgetItem(item, [
                    str(raw[8]),   # serial_sim
                    raw[6],         # email
                    str(raw[7]),    # Blackbox_id
                    raw[4],         # Sim
                    str(raw[5]),    # last_r_io
                    str(raw[3]),    # time_inserver
                ])

    def add_child_items(self, item):
        # ถ้ามีลูกแล้ว ก็ไม่ต้องเพิ่มซ้ำ
        if item.childCount() > 0:
            return

        # ฟังก์ชันนี้จะไม่ทำอะไรแล้ว เพราะเราเพิ่ม child items ทันทีใน populate_tree แล้ว
        pass
    
    def show_context_menu(self, position):
        # Get the item at the clicked position
        item = self.itemAt(position)
        if item:
            # Check if the item is a top-level item (has no parent)
            if not item.parent():
                return  # Do not show context menu for top-level items

            # ตรวจสอบว่าเป็น header row หรือไม่
            if item.text(0) in child_header_list:
                return  # ไม่แสดง context menu สำหรับ header row
            
            # Create the context menu
            menu = QMenu(self)
            
            # Add actions to the context menu
            action_1 = QAction("log information", self)
            action_1.triggered.connect(lambda: self.popup_SubWindow(item, "log information"))
            menu.addAction(action_1)
            
            # Show the context menu at the clicked position
            menu.exec_(self.viewport().mapToGlobal(position))
            
    def popup_SubWindow(self, item, action_name):
        # ตรวจสอบว่าเป็น header row หรือไม่
        if item.text(0) in child_header_list:
            return
            
        # print(f"{action_name} on item: {item.text(0),item.text(1),item.text(2),item.text(3),item.text(4),item.text(5)}")
        # print("print test data",self.parent.test)
        list = [item.text(1),item.text(0),item.text(2),item.text(3),self.parent.connect,self.parent.userInfo]
        if item.parent() is not None:
            self.child_info_window = QCustomCarlog.QCustomSingleLog(list)
            self.child_info_window.show()
    
    def binary_search_all(self, data, pair):
        index = bisect.bisect_left(data, pair)
        indices = []
        return_list = []
        
        # If target is not found
        while index < len(data) and data[index][:3] == pair:
            indices.append(index)
            index += 1
        
        if indices:
            #  [ serial_sim, email, Blackbox_id, Sim, last_r_io, time_inserver ]
            return_list = [
                [
                    str(data[i][8]),    # serial_sim
                    data[i][6],         # email
                    str(data[i][7]),    # Blackbox_id
                    data[i][4],         # Sim
                    str(data[i][5]),    # last_r_io
                    str(data[i][3])     # time_inserver
                ]
                for i in indices
            ]
        
        # Return the list of matching rows
        return return_list
    
    def update_sum(self):
        num_of_cars = 0
        for i in range (len(self.parent.data)):
            num_of_cars += self.parent.data[i][3] 
        # print("num carrr" , num_of_cars)
        self.parent.label.setText("total device : {}".format(num_of_cars))
        # num_of_cars = 0
    
    def searchToplevel(self,t):
        if not t:
            self.restore_items()
            return
        for i in range(self.topLevelItemCount()):
            top_level_item = self.topLevelItem(i)
            matches = t.lower() in top_level_item.text(0).lower()
            top_level_item.setHidden(not matches)
            
            # Optionally, hide all children of non-matching top-level items
            if not matches:
                self.hide_all_children(top_level_item)
    
    def get_top_level_items(self):
        # Retrieve all top-level items and their children
        items = []
        for i in range(self.topLevelItemCount()):
            item = self.topLevelItem(i)
            items.append(self.get_item_data(item))
        return items
    
    def hide_all_children(self, item):
        # Recursively hide all child items
        for i in range(item.childCount()):
            child = item.child(i)
            child.setHidden(True)
            self.hide_all_children(child)
    
    def get_item_data(self, item):
        # Retrieve item data including child items
        data = {"text": item.text(0), "children": []}
        for i in range(item.childCount()):
            data["children"].append(self.get_item_data(item.child(i)))
        return data

    def restore_items(self):
        # Restore the original items
        self.clear()
        self.populate_tree()
        # Optionally, scroll to the top
        self.scrollToTop()


# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     q = QcustomTreeSearch([])
#     q.show()
#     app.exec_()