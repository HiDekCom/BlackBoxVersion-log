#original QCustomTable.py

from PyQt5.QtWidgets import QTableWidget, QLineEdit, QPushButton, QApplication, QMainWindow ,QTreeWidgetItem,QTreeWidget, QHBoxLayout ,QVBoxLayout , QGridLayout, QWidget, QTableWidgetItem , QHeaderView , QLabel ,QMenu, QAction
from PyQt5.QtGui import QBrush, QColor
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from CustomPyQt5 import QCustomCarlog
import bisect

import sys
header_list = ['GSM version', 'MCU version','MDVR version', 'Device(pcs.)', '1st order queue report', 'Last order queue report']
                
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
        self.setColumnCount(len(header_list))
        self.setHeaderLabels(header_list)

        header = self.header()
        header.setSectionResizeMode(QHeaderView.Stretch)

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
            
        self.update_sum()

    def add_child_items(self, item):
        if item.childCount() > 0:
            return  # Prevent adding children multiple times

        child_data = {}
        parent_name = str(item.text(0)) + ":" + str(item.text(1)) + ":" + str(item.text(2))
        search_pair = (item.text(0), item.text(1), item.text(2))
        new_parents = {
            parent_name: {
                "headers": ["serial_sim","email", "Blackbox_id", "Sim", "last_r_io", "time_inserver"],
                "rows": []
            }
        }
        
        for key, value in new_parents.items():
            child_data[key] = value
        
        new_rows = self.binary_search_all(self.parent.rdata, search_pair)
        # print('new_rows :::', new_rows)
        
        # Ensure each element in new_rows is a list of strings
        for row in new_rows:
            child_data[parent_name]["rows"].append([str(col) for col in row])
        
        # print(self.parent.rdata)
        print("parent name", parent_name)
        child_info = child_data.get(parent_name, {})

        headers = child_info.get("headers", [])
        rows = child_info.get("rows", [])

        if headers and rows:
            # Adjust the column count to fit the child structure
            item.treeWidget().setColumnCount(len(headers))

            # Create a child item to serve as a header for this group
            header_item = QTreeWidgetItem(item, headers)
            b = QBrush(QColor("#ececec"))
            for i in range(len(headers)):
                header_item.setBackground(i  , b)
            header_item.setFlags(header_item.flags() & ~Qt.ItemIsSelectable)  # Make it unselectable to behave like a header

            temp = []
            # Add rows with varying columns
            for row in rows:
                o = QTreeWidgetItem(item, row)
                temp.append(o)
            
            self.parent.menutemp = temp
            # print("list of temp",temp)
            # Optionally, adjust column width to fit the content
            self.expandItem(item)  # Automatically expand to show new children
    
    def show_context_menu(self, position):
        # Get the item at the clicked position
        item = self.itemAt(position)
        if item:
            # Check if the item is a top-level item (has no parent)
            if not item.parent():
                return  # Do not show context menu for top-level items

            if item.text(0) == "serial_sim":
                return
            # Create the context menu
            menu = QMenu(self)
            
            # Add actions to the context menu
            action_1 = QAction("log information", self)
            action_1.triggered.connect(lambda: self.popup_SubWindow(item, "log information"))
            menu.addAction(action_1)
            
            # Show the context menu at the clicked position
            menu.exec_(self.viewport().mapToGlobal(position))
            
    def popup_SubWindow(self, item, action_name):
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
            try:
                # for i in data:
                #     print(type[data])
                temp = data[4]
                return_list = [[data[i][8],data[i][6],data[i][7],data[i][4].strip(), data[i][5], data[i][3]] for i in indices]
            except Exception as e:
                print("Error Occur in binary_search_all", e)
        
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