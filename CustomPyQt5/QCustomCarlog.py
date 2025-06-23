from PyQt5.QtWidgets import QPushButton,QVBoxLayout,QTableWidget,QDateTimeEdit,QFileDialog,QMessageBox,QTableWidgetItem,QLabel,QGridLayout,QStyledItemDelegate,QGroupBox, QLineEdit ,QMainWindow ,QWidget , QApplication,QTableWidget ,QHeaderView
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from CustomPyQt5 import DB_connect
from .interactive_graph_window import InteractiveGraphWindow # Ensure relative import
import traceback  

import psycopg2
from psycopg2 import OperationalError, errorcodes, errors
import pandas as pd
import sys
import os
import sip 

class QCustomSingleLog(QWidget):
    def __init__(self,list:list):
        super().__init__()
        self.instance = list
        # print("first instance",self.instance)
        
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
        if self.table.dataframe is None or self.table.dataframe.empty:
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
            except NameError: # Fallback if sip isn't available for some reason
                 print("Warning: 'sip' module not found. Cannot reliably check if window was deleted. Checking visibility only.")
                 # Less reliable check if sip is not found:
                 try:
                      if self.interactive_graph_window.isVisible():
                           window_is_alive = True
                 except RuntimeError: # Catch if isVisible() itself fails
                      window_is_alive = False

        # --- Bring existing window to front OR create new one ---
        if window_is_alive:
            print("Graph window already open and valid. Bringing to front.")
            self.interactive_graph_window.raise_()
            self.interactive_graph_window.activateWindow()
            return # Don't create a new one
        else:
             # If window doesn't exist, was deleted, or check failed, clear the reference
             print("Creating a new graph window.")
             self.interactive_graph_window = None # Ensure old invalid reference is gone

        # --- Get DataFrame and Headers ---
        # Adjusted path based on traceback
        df_to_plot, headers_list = self.table.table.get_data()
        if df_to_plot is None or df_to_plot.empty: # Add check here too
            QMessageBox.warning(self, "Data Error", "Failed to retrieve valid data from table.")
            return

        # Filter Headers (Use actual columns from DataFrame for reliability)
        headers_for_plotting = [h for h in df_to_plot.columns if h not in ['DATE', 'TIME']]
        print(f"Passing headers to Graph Window: {headers_for_plotting}")

        # Get Device ID
        try: device_id = self.topmenu.entry3.text() # Assumes topmenu is direct child
        except AttributeError: device_id = "Unknown Device"

        # --- Create and Show New Window ---
        self.interactive_graph_window = InteractiveGraphWindow(
            dataframe=df_to_plot,
            headers=headers_for_plotting,
            parent=self # Set QCustomSingleLog as parent
        )
        # Ensure WA_DeleteOnClose is set if you want auto-deletion
        self.interactive_graph_window.setAttribute(Qt.WA_DeleteOnClose, True) # Explicitly set
        self.interactive_graph_window.show()


class CustomQLineEdit(QLineEdit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Connect the textChanged signal to a custom function
        self.textChanged.connect(self.remove_spaces)

    def remove_spaces(self):
        # Get the current text and remove spaces
        text_without_spaces = self.text().replace(" ", "")
        # Block signals to avoid recursive changes triggering textChanged again
        self.blockSignals(True)
        # Set the modified text back in the QLineEdit
        self.setText(text_without_spaces)
        # Re-enable signals
        self.blockSignals(False)

class TopWidget(QWidget): # This widget displays the static information (IP, Mailbox, SIM, etc.) at the top.
    def __init__(self,parent):
        super().__init__(parent)
        self.parent = parent
        list = self.parent.instance
        self.set_Component(list)
        # print(list)
        
        # userInfo = MainWindow.get_connectionInfo
        # print(userInfo)
        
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
        
# This widget contains the date selectors, commit button, the actual data table,
# and action buttons (Graph, Export).       
class QcustomTableDate(QWidget):
    def __init__(self,parent,data) :
        super().__init__(parent)
        self.parent = parent
        self.data = data
        self.rdata = []
        self.table = QTable_Custom(self)
        self.graph_button = QPushButton("Graph")
        self.graph_button.clicked.connect(self.parent.open_graph_window)
        
        # print(self.data)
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
        self.entry_start.setDateTime(default_time_S) #start

        self.entry_end = QDateTimeEdit()
        self.entry_end.setCalendarPopup(True)
        self.entry_end.setDisplayFormat("dd MMM yyyy hh:mm:ss")
        self.entry_end.setDateTime(default_time_E) # end
        
        
        self.label = QLabel()
        self.label.setText("total report : ")
        self.label.setAlignment(Qt.AlignLeft|Qt.AlignTop)
        self.table = QTable_Custom(self)
        # header = ["time_inserver","HEAD","MCU-FW-VER","GSM-FW-VER","SERIAL-SIMCARD","BUF",
        #           "HEADER","DATE","TIME","CSQ","STATUS","R-VAL","SPC-STS","GPS-STS","GPS-DAT-TIM","LAT","LONG","DEGREE","HDOP","SAT-NUM","SPEED","RPM/Temp2","DISTANCE","VMAIN","VBAT","I/O","FUEL","TEMP","TripDrivTim","INFO,LOG FW","INFO,DEVICE","TCP ERR CNT","SPD SRC CFG","INFO GEOF","TOTAL PSG LEAVE","TOTAL PSG NTER","CFG ID","GSS ALPAH","GSS-X","GSS-Y","GSS-Z","Sup Header I","SCN NWK CNT","TCP OPN FAIL TIM","REG NWK STS","N HEAD I","SUB HEAD II","N HEAD III","SUB HEAD III","","SUP HEAD IV","LC ID DV-1","LC ID DV-2","HD","HOURS","N HEAD IV","SUB HEAD V","N HEAD V","","","","","END PTC & SERVER"]
        # self.table.setColumnCount(len(header))
        # self.table.setHorizontalHeaderLabels(header)
        # self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        # self.table.horizontalHeader().setSelectionMode(QTableWidget.NoSelection)
        # self.table.setSortingEnabled(True)
        
        
        
        self.csv_button = QPushButton()
        self.csv_button.setText("export")     # introducing buttons
        # self.tree_widget.setAlternatingRowColors(True)

        self.graph_button = QPushButton("Graph")
        # self.graph_button.setText("graph")
        
        self.layout.addWidget(self.label_start,0,0) #placement in the window
        self.layout.addWidget(self.entry_start,0,1)
        self.layout.addWidget(self.label_end,0,2)
        self.layout.addWidget(self.entry_end,0,3)
        self.layout.addWidget(self.commit,0,4)
        self.layout.addWidget(self.table,1,0,1,5)
        self.layout.addWidget(self.label,2,0)
        self.layout.addWidget(self.csv_button,2,3) #export button
        self.layout.addWidget(self.graph_button,2,1)

        self.setLayout(self.layout)
        
        self.csv_button.clicked.connect(self.save_file)
        self.graph_button.clicked.connect(self.open_graph_window)
        
    def on_clicked_commit(self): # Method called when the "Commit" button is clicked
        # userinfo = [self.parent.topmenu.entry2.text(),self.parent.instance[5][1],self.parent.instance[5][2],self.parent.topmenu.entry1.text(),self.parent.instance[5][4]]
        userinfo = [self.parent.topmenu.entry2.text(),"bbversion","vZKrr7eR66cc",self.parent.topmenu.entry1.text(),"5432"]
        print(userinfo)
        
        start_date = self.parent.table.entry_start.dateTime()
        end_date = self.parent.table.entry_end.dateTime()
        str_date_s , str_date_e = start_date.toString('yyyy-MM-dd hh:mm:ss') , end_date.toString('yyyy-MM-dd hh:mm:ss')
        
        sql_command = 'SELECT time_inserver , data FROM "public"."raw_data" WHERE "serial_sim" = {} AND "time_inserver" BETWEEN {} AND {};'.format("'"+self.parent.topmenu.entry3.text()+"'","'"+str_date_s+"'","'"+str_date_e+"'")
        try :
            db = DB_connect.PostgreSQLDB(
                dbname= userinfo[0],
                user= userinfo[1],
                password= userinfo[2],
                host= userinfo[3],
                port= userinfo[4]
            )
            result = db.get_table(sql_command)
            # print(result)
            print("command code = ",sql_command)
            data = self.result_split(result)
            # print(len(result))
            
            self.table.update_data(data)
            
        except OperationalError as e:
            err_txt = "Error The error '{}' occurred".format(e)
            QMessageBox.warning(self,"Error",err_txt)
            # print(f"The error '{e}' occurred")
        except psycopg2.Error as e:
            err_code , err_message = e.pgcode , e.pgerror
            err_txt = "Psycopg2 error: {} - {}".format(err_code,err_message)
            QMessageBox.warning(self,"Error",err_txt)

        # print("in QCustomCarlog",result)
        # print("._.",db)
        
    def result_split(self,d):     # Helper method to process raw database results
        data = d
        for i in range(len(data)):
            data[i] = list(data[i])
            temp = data[i][1].split(",")
            del data[i][1]
            data[i].extend(temp)
        return data
    
    def save_file(self):
        """Saves the current table data to either an Excel or CSV file."""
        # Check if there's data in the table's DataFrame
        if self.table.dataframe is None or self.table.dataframe.empty:
             QMessageBox.warning(self, "No Data", "There is no data in the table to export.")
             return

        try:
            # --- Suggest a Default Filename ---
            base_name = "" # Default empty base name
            try: # Safely try to get serial_sim from parent
                base_name = self.parent.topmenu.entry3.text()
            except AttributeError:
                print("Warning: Could not get serial_sim for default filename.")

            timestamp_str = QDateTime.currentDateTime().toString("yyyyMMdd_hhmmss")
            default_filename_base = f"{base_name}_{timestamp_str}" if base_name else timestamp_str

            # --- Define File Filters ---
            filters = "Excel Files (*.xlsx);;CSV Files (*.csv);;All Files (*)"
            default_filter = "Excel Files (*.xlsx)" # Make Excel the default

            # --- Open Save File Dialog ---
            file_path, selected_filter = QFileDialog.getSaveFileName(
                self,
                "Save File",
                default_filename_base + ".xlsx", # Suggest .xlsx initially
                filters,
                default_filter
            )

            # --- Process User Choice ---
            if file_path: # Proceed only if the user selected a file path
                print(f"User selected file path: {file_path}")
                print(f"User selected filter: {selected_filter}")

                # Get the DataFrame and its actual columns for saving
                df_to_save, _ = self.table.get_data() # We only need the DataFrame here
                if df_to_save is None or df_to_save.empty: # Double check after get_data
                     QMessageBox.warning(self, "Data Error", "Failed to retrieve data for saving.")
                     return
                headers_for_saving = df_to_save.columns.tolist() # Use actual columns from DF
                print(f"DEBUG: DataFrame to save has {len(headers_for_saving)} columns: {headers_for_saving}")


                save_as_excel = False
                save_as_csv = False

                # Determine save format based on selected filter or extension
                if "Excel Files (*.xlsx)" in selected_filter:
                    save_as_excel = True
                    if not file_path.lower().endswith(".xlsx"):
                        file_path += ".xlsx"
                elif "CSV Files (*.csv)" in selected_filter:
                    save_as_csv = True
                    if not file_path.lower().endswith(".csv"):
                        file_path += ".csv"
                else: # Fallback: Infer from extension if "All Files" was chosen OR user typed extension
                    # This block IS NOW CORRECTLY INDENTED
                    if file_path.lower().endswith(".xlsx"):
                        save_as_excel = True
                    elif file_path.lower().endswith(".csv"):
                        save_as_csv = True
                    else:
                        # If extension is unknown/not provided for "All Files", default to Excel
                        print("Unknown extension or 'All Files' chosen without extension. Defaulting to Excel.")
                        save_as_excel = True
                        # Avoid adding .xlsx if it's already .csv or .xlsx from typing
                        if not (file_path.lower().endswith(".xlsx") or file_path.lower().endswith(".csv")):
                             file_path += ".xlsx"

                # --- Perform Saving ---
                if save_as_excel:
                    print(f"Saving as Excel to: {file_path}")
                    df_display = df_to_save.copy()
                    # Format datetime columns for better readability in Excel
                    for col in ['time_inserver', 'DateTime']: # Columns to format
                        if col in df_display.columns and pd.api.types.is_datetime64_any_dtype(df_display[col]):
                             # Ensure conversion to string AFTER checking dtype, handle NaT
                             df_display[col] = df_display[col].apply(lambda x: x.strftime('%Y-%m-%d %H:%M:%S') if pd.notna(x) else '')
                    df_display.to_excel(file_path, index=False, header=headers_for_saving)
                    QMessageBox.information(self, "Export Successful", f"Data successfully exported to Excel:\n{file_path}")

                elif save_as_csv:
                    print(f"Saving as CSV to: {file_path}")
                    # For CSV, pandas handles datetime to string conversion well enough with date_format
                    df_to_save.to_csv(file_path, index=False, header=headers_for_saving, date_format='%Y-%m-%d %H:%M:%S')
                    QMessageBox.information(self, "Export Successful", f"Data successfully exported to CSV:\n{file_path}")

                else: # Should not be reached if logic above is correct
                    QMessageBox.critical(self, "Export Error", "Could not determine save format.")

            else:
                print("Save file operation cancelled by user.")

        except Exception as e :
            QMessageBox.critical(self, "Export Error", f"An error occurred while saving the file:\n{e}")
            print(f"Error in save_file method: {e}")
            traceback.print_exc()
    
    def open_graph_window(self):  # Method defined to open the graph window (connected to self.graph_button)
        """Opens the interactive graphing window, passing only relevant headers."""
        if self.table.dataframe is None or self.table.dataframe.empty:
            QMessageBox.warning(self, "No Data", "Please load data using 'Commit' before showing graphs.")
            return

        # --- Get DataFrame and ORIGINAL headers ---
        df_to_plot, original_headers = self.table.get_data() # Assuming get_data returns df, header_list

        # --- Filter Headers: Remove 'DATE' and 'TIME' ---
        headers_for_plotting = [h for h in original_headers if h not in ['DATE', 'TIME']]
        # Also add any newly created columns (like DateTime, IO_BitX) if get_data doesn't include them
        # More robust way: get all columns from the df itself
        headers_for_plotting = [h for h in df_to_plot.columns if h not in ['DATE', 'TIME']]


        print(f"Passing headers to Graph Window: {headers_for_plotting}") # Debug print

        try:
             device_id = self.parent.topmenu.entry3.text()
        except AttributeError:
            device_id = "Unknown Device"

        # --- Pass the DataFrame and the FILTERED headers ---
        self.graph_win = InteractiveGraphWindow(dataframe=df_to_plot,
                                                headers=headers_for_plotting, # Pass the filtered list
                                                parent=self) # Or self.parent
        self.graph_win.setAttribute(Qt.WA_DeleteOnClose)
        self.graph_win.show()
        
class QTable_Custom(QTableWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.dataframe = None # Will hold the cleaned DataFrame

        # --- Define Headers ---
        # Make sure this matches the ORDER and NUMBER of columns after splitting the 'data' string
        self.header = ["time_inserver","HEAD","MCU-FW-VER","GSM-FW-VER","SERIAL-SIMCARD","BUF","HEADER","DATE","TIME","GSM signal(CSQ)","STATUS","R-VAL","SPC-STS","GPS-STS","GPS-DAT-TIM","LAT","LONG","DEGREE","HDOP","no. of sat","SPEED","RPM/Temp2","DISTANCE","VMAIN","VBAT","I/O","FUEL","TEMP","TripDrivTim","INFO,LOG FW","INFO,DEVICE","TCP ERR CNT","SPD SRC CFG","INFO GEOF","TOTAL PSG LEAVE","TOTAL PSG NTER","CFG ID","GSS ALPAH","GSS-X","GSS-Y","GSS-Z","Sub Header I","SCN NWK CNT","TCP OPN FAIL TIM","REG NWK STS","N HEAD I","SUB HEAD II","N HEAD III","SUB HEAD III","Reserved1","SUB HEAD IV","LC ID DV-1","LC ID DV-2","HD","HOURS","N HEAD IV","SUB HEAD V","N HEAD V","Reserved2","Reserved3","Reserved4","Reserved5","END PTC & SERVER"]

        # --- Call Reset Default ---
        # reset_default will now use self.header correctly
        self.reset_default()

        # --- Configure Table Appearance ---
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents) # Adjust size to content
        # self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch) # Or stretch columns
        self.horizontalHeader().setSelectionMode(QTableWidget.NoSelection)
        self.setSortingEnabled(True) # Enable column sorting
        self.horizontalHeader().setStyleSheet("QHeaderView::section { background-color: yellow; }")
        style = """QTableWidget::item:selected {
            background-color: lightblue;
            color : black;
        }"""
        self.setStyleSheet(style)
        self.setAlternatingRowColors(True) # Improve readability

    def reset_default(self):
        """Clears table content, resets headers, and internal DataFrame."""
        self.setSortingEnabled(False) # Disable sorting during reset
        self.clear() # Clears content AND headers
        self.dataframe = None # Reset internal DataFrame
        self.setRowCount(0) # Reset visual rows

        # Reset the headers using the defined self.header list
        if hasattr(self, 'header') and self.header:
            self.setColumnCount(len(self.header))
            self.setHorizontalHeaderLabels(self.header) # Set string headers
        else:
            print("Warning: reset_default called but self.header is not available.")
            self.setColumnCount(0)

        # Re-enable sorting after resetting
        self.setSortingEnabled(True)
        # Optional: Set initial sort order, e.g., by time_inserver ascending
        # self.sortItems(0, Qt.AscendingOrder)

    def update_data(self, data_list):
        """
        Updates the table's internal DataFrame and the visual QTableWidget.
        Creates a combined 'DateTime' column and performs type conversions.
        """
        # 1. Handle Empty Input
        if not data_list:
            print("update_data received empty list. Resetting table.")
            self.reset_default()
            self.update_sum()
            return

        # --- OUTER TRY BLOCK STARTS (handles overall update process) ---
        try:
            # --- 2. Create Initial DataFrame ---
            num_expected_cols = len(self.header)
            processed_data = []
            for row in data_list:
                padded_row = list(row) + [None] * (num_expected_cols - len(row))
                processed_data.append(padded_row[:num_expected_cols])
            self.dataframe = pd.DataFrame(processed_data, columns=self.header)
            rename_dict = {
                # Your existing translations
                "สัญญGSM": "GSM signal(CSQ)",
                "ดาวเทียม": "no. of sat",}
            self.dataframe.rename(columns=rename_dict, inplace=True)
            print(f"DEBUG: Columns renamed. New columns are: {self.dataframe.columns.tolist()}")

            # Also update the self.header attribute to match the new names
            self.header = self.dataframe.columns.tolist()

            # --- 3. Perform Type Conversions on DataFrame ---

            # a) Convert 'time_inserver' to datetime
            if 'time_inserver' in self.dataframe.columns:
                 self.dataframe['time_inserver'] = pd.to_datetime(self.dataframe['time_inserver'], errors='coerce')
                 original_rows = len(self.dataframe)
                 self.dataframe.dropna(subset=['time_inserver'], inplace=True)
                 if len(self.dataframe) < original_rows:
                     print(f"Warning: Dropped {original_rows - len(self.dataframe)} rows due to invalid 'time_inserver'.")
                 # Note: Sorting by time_inserver might affect order relative to combined DateTime
                 # self.dataframe.sort_values(by='time_inserver', inplace=True)
            else:
                print("Warning: 'time_inserver' column not found.")


            # b) Combine 'DATE' and 'TIME' (with corrected try/except structure)
            datetime_created = False # Flag to see if we attempted creation
            if 'DATE' in self.dataframe.columns and 'TIME' in self.dataframe.columns:
                datetime_created = True # We will attempt it
                print("Attempting to combine DATE and TIME columns.")
                # --- INNER TRY BLOCK for DateTime creation ---
                # Indented one level inside the 'if' block
                try:
                    date_str = self.dataframe['DATE'].astype(str)
                    time_str = self.dataframe['TIME'].astype(str)
                    combined_dt_str = date_str + " " + time_str

                    # --- LINE 362 or similar ---
                    required_format = '%y/%m/%d %H:%M:%S' # <<<*** ADJUST THIS ***
                    # --- ADJUSTMENT NEEDED ABOVE ---
                    print(f"Using datetime format: {required_format}")

                    self.dataframe['DateTime'] = pd.to_datetime(
                        combined_dt_str,
                        format=required_format,
                        errors='coerce'
                    )

                    failed_conversions = self.dataframe['DateTime'].isnull().sum()
                    total_rows = len(self.dataframe)
                    if failed_conversions > 0:
                        print(f"Warning: {failed_conversions} out of {total_rows} rows failed DATE/TIME combination...")

                    if failed_conversions < total_rows: # Sort if successful
                        self.dataframe.sort_values(by='DateTime', inplace=True, na_position='last')
                        print("DataFrame sorted by combined 'DateTime' column.")

                # --- INNER EXCEPT BLOCK for DateTime creation ---
                # Must be at the SAME indentation level as the inner 'try'
                except Exception as dt_err:
                    print(f"ERROR creating combined 'DateTime' column: {dt_err}. Filling with NaT.")
                    traceback.print_exc()
                    # Ensure column exists even if creation failed
                    if 'DateTime' not in self.dataframe.columns:
                         self.dataframe['DateTime'] = pd.NaT
            # End of 'if DATE and TIME exist' block

            # Ensure 'DateTime' column exists even if DATE/TIME columns were missing
            if not datetime_created:
                 print("Warning: 'DATE' or 'TIME' column not found. 'DateTime' column filled with NaT.")
                 if 'DateTime' not in self.dataframe.columns:
                      self.dataframe['DateTime'] = pd.NaT


            # c) Convert other potential numeric columns
            numeric_cols = ['BUF', 'สัญญGSM', 'R-VAL', 'LAT', 'LONG', 'DEGREE', 'HDOP', 'SPEED', 'RPM/Temp2', 'DISTANCE', 'VMAIN', 'VBAT', 'FUEL', 'TEMP', 'ดาวเทียม','STATUS', 'SPC-STS', 'GPS-DAT-TIME', 'TripDrivTim','TCP ERR CNT', 'TOTAL PSG LEAVE', 'TOTAL PSG NTER', 'GSS ALPAH', 'GSS-X', 'GSS-Y','GSS-Z', 'SCN NWK CNT', 'TCP OPN FAIL TIM', 'HD', 'HOURS', 'Reserved2'   # etc...
            ]
            print(f"Attempting numeric conversion for columns(excluding I/O string): {numeric_cols}")
            for col in numeric_cols:
                if col in self.dataframe.columns:
                    try:
                        self.dataframe[col] = pd.to_numeric(self.dataframe[col], errors='coerce')
                    except Exception as e:
                         print(f"Error converting column '{col}' to numeric: {e}")
                         
            if 'I/O' in self.dataframe.columns:
                 print(f"DEBUG: Final 'I/O' column dtype in DataFrame: {self.dataframe['I/O'].dtype}")


            # --- 4. Populate Visual QTableWidget ---
            self.setSortingEnabled(False)
            self.setRowCount(0)
            self.setRowCount(len(self.dataframe))
            for row_idx, row_data in self.dataframe.iterrows():
                for col_idx, col_name in enumerate(self.header): # Use original headers for display
                    value = row_data.get(col_name, None)
                    # ... (value formatting logic for display) ...
                    display_text = ""
                    if pd.isna(value): display_text = ""
                    elif isinstance(value, pd.Timestamp): display_text = value.strftime('%Y-%m-%d %H:%M:%S')
                    elif isinstance(value, float): display_text = f"{value:.2f}" if not value.is_integer() else str(int(value))
                    else: display_text = str(value)
                    item = QTableWidgetItem(display_text)
                    self.setItem(row_idx, col_idx, item)


            # --- 5. Finalize ---
            self.setSortingEnabled(True)
            # self.resizeColumnsToContents()
            self.update_sum()

        # --- OUTER EXCEPT BLOCK (handles errors in the overall update process) ---
        # Must be at the SAME indentation level as the OUTER 'try'
        except Exception as e:
            print(f"ERROR in update_data: {e}")
            traceback.print_exc()
            self.reset_default()
            self.update_sum()
            QMessageBox.warning(self.parent, "Data Processing Error",
                                f"Failed to process and display data.\nError: '{e}'\nPlease check data format or console output.")

    # ... (rest of QTable_Custom methods: get_data, update_sum, search) ...

    def get_data(self):
        """
        Returns the internal processed DataFrame and headers.
        Avoids reading back from the visual table.
        """
        # Primarily return the stored, cleaned DataFrame
        if self.dataframe is None:
            # If dataframe is None, return an empty one with correct columns
            print("get_data called when self.dataframe is None. Returning empty DataFrame.")
            return pd.DataFrame(columns=self.header), self.header
        else:
            return self.dataframe.copy(), self.header # Return a copy to prevent external modification


    def update_sum(self):
        """Updates the total report count label in the parent widget."""
        report_count = 0
        if self.dataframe is not None:
            report_count = len(self.dataframe) # Count rows in the DataFrame

        # Ensure parent and label exist before updating
        if self.parent and hasattr(self.parent, 'label') and self.parent.label:
            self.parent.label.setText(f"Total Reports: {report_count}")
        else:
             print("Warning: Could not find parent label to update report count.")

    def search(self, s):
        """ Hides rows that do not contain the search string 's'. (Case-insensitive) """
        if not hasattr(self, 'dataframe') or self.dataframe is None:
             return # Cannot search if no data

        self.setSortingEnabled(False) # Disable sorting during filtering

        s_lower = s.lower() # Search case-insensitive
        something_visible = False

        for row in range(self.rowCount()):
            matches = False
            if not s: # Show all if search string is empty
                 matches = True
            else:
                # Check all columns in this row for the search term
                for col in range(self.columnCount()):
                    item = self.item(row, col)
                    if item and s_lower in item.text().lower():
                        matches = True
                        break # Found a match in this row, no need to check other columns

            self.setRowHidden(row, not matches) # Hide row if it doesn't match
            if matches:
                something_visible = True

        # Optional: Inform user if search yields no results
        # if s and not something_visible:
        #     print(f"Search term '{s}' not found.")

        self.setSortingEnabled(True) # Re-enable sorting

    
               

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     q = QCustomSingleLog()
#     q.show()
#     app.exec_()g]