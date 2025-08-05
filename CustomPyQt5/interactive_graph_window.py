# interactive_graph_window.py

from PyQt5.QtWidgets import (QMainWindow, QVBoxLayout, QWidget, QLabel, QComboBox, QPushButton, QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QGridLayout, QMessageBox, QSizePolicy, QSpacerItem)
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import pandas as pd
import numpy as np 
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
import traceback

# --- AxisRangeDialog Class (Unchanged) ---
class AxisRangeDialog(QDialog):
    def __init__(self, current_ranges, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Adjust Axis Range")
        x_min_text, x_max_text, y_min_val, y_max_val = current_ranges

        # UI Setup
        self.x_min_label = QLabel("X-Axis Minimum:")
        self.x_min_edit = QLineEdit(str(x_min_text or '')) # Pre-fill with existing value
        self.x_min_edit.setPlaceholderText("YYYY-MM-DD HH:MM:SS or number")
        
        self.x_max_label = QLabel("X-Axis Maximum:")
        self.x_max_edit = QLineEdit(str(x_max_text or '')) # Pre-fill
        self.x_max_edit.setPlaceholderText("YYYY-MM-DD HH:MM:SS or number")
        
        self.y_min_label = QLabel("Y-Axis Minimum:")
        self.y_min_edit = QLineEdit(str(y_min_val or '')) # Pre-fill
        self.y_min_edit.setPlaceholderText("(Numeric or blank for auto)")
        
        self.y_max_label = QLabel("Y-Axis Maximum:")
        self.y_max_edit = QLineEdit(str(y_max_val or '')) # Pre-fill
        self.y_max_edit.setPlaceholderText("(Numeric or blank for auto)")

        # Buttons
        button_box = QDialogButtonBox()
        self.clear_button = button_box.addButton("Clear Range", QDialogButtonBox.ResetRole)
        button_box.addButton(QDialogButtonBox.Ok)
        button_box.addButton(QDialogButtonBox.Cancel)
        
        self.clear_button.clicked.connect(self.clear_fields)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        # Layout
        layout = QFormLayout(self)
        layout.addRow(self.x_min_label, self.x_min_edit); layout.addRow(self.x_max_label, self.x_max_edit)
        layout.addRow(self.y_min_label, self.y_min_edit); layout.addRow(self.y_max_label, self.y_max_edit)
        layout.addWidget(button_box)

    def clear_fields(self):
        """Clears all input fields in the dialog."""
        self.x_min_edit.clear()
        self.x_max_edit.clear()
        self.y_min_edit.clear()
        self.y_max_edit.clear()

    def get_ranges(self):
        x_min = self.try_convert_to_numeric(self.x_min_edit.text(), "X-Min")
        x_max = self.try_convert_to_numeric(self.x_max_edit.text(), "X-Max")
        y_min = self.try_convert_to_numeric(self.y_min_edit.text(), "Y-Min")
        y_max = self.try_convert_to_numeric(self.y_max_edit.text(), "Y-Max")
        if x_min is not None and x_max is not None and x_min >= x_max: x_min, x_max = None, None; print("Warn: X range invalid")
        if y_min is not None and y_max is not None and y_min >= y_max: y_min, y_max = None, None; print("Warn: Y range invalid")
        return (x_min, x_max, y_min, y_max)

    def try_convert_to_numeric(self, text, field_name="Value"):
        text = text.strip()
        if not text: return None
        try: return float(text)
        except ValueError: print(f"Warn: Invalid numeric input '{text}' for {field_name}."); return None

# --- InteractiveGraphWindow Class ---
class InteractiveGraphWindow(QMainWindow):
    def __init__(self, dataframe: pd.DataFrame, headers: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Interactive Graph")
        if dataframe is None or dataframe.empty:
             QMessageBox.critical(self, "Data Error", "Graph window cannot initialize with empty data.")
             self.dataframe = pd.DataFrame()
             self.headers = []
        else:
             self.dataframe = dataframe.copy()
             self.headers = [h for h in headers if h in self.dataframe.columns]
             if 'I/O' not in self.dataframe.columns:
                  print("Note: 'I/O' column not found in provided data.")
        self.axis_ranges = (None, None, None, None)
        self.graph_type = 'line'
        self.setup_ui()

    def setup_ui(self):
        """Sets up the User Interface elements, with filtered dropdowns."""
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.grid_layout = QGridLayout(self.central_widget)

        all_available_columns = list(self.dataframe.columns)
        
        # Y-AXIS FILTERING
        y_axis_to_exclude = {'HEAD', 'MCU-FW-VER', 'GSM-FW-VER', 'SERIAL-SIMCARD', 'HEADER',
                             'STATUS', 'R-VAL', 'SPC-STS', 'GPS-DAT-TIM', 'N HEAD V', 'LAT', 'LONG',
                             'TripDrivTim', 'INFO,LOG FW', 'INFO,DEVICE', 'TCP ERR CNT','SPD SRC CFG',
                               'TOTAL PSG LEAVE', 'TOTAL PSG NTER', 'GSS ALPAH','GSS-X', 'GSS-Y', 'GSS-Z',
                               'Sub Header I', 'SCN NWK CNT', 'TCP OPN FAIL TIM', 'REG NWK STS','N HEAD I', 
                               'SUB HEAD II', 'N HEAD III', 'SUB HEAD III', 'Reserved1','SUB HEAD IV', 
                               'LC ID DV-1', 'LC ID DV-2', 'HD', 'HOURS', 'N HEAD IV','SUB HEAD V', 'Reserved2',
                                 'Reserved3', 'Reserved4', 'Reserved5','END PTC & SERVER',"DLT over speed counter",
                                 "DLT HA counter per minute","DLT HD counter per minute", 'time_inserver',"Reserved6","Reserved7",
                                 "Reserved8","Reserved9","Reserved10","Reserved11","Reserved12"
                                    'DATE', 'TIME',"END Potocol","BUG","Hours","N HEAD II","OBDII",
                                   "Reserved12","SUB HEAD VI","Version of Sup header VI",'DATE','DateTime'}
        # Exclude FieldXX columns automatically
        final_y_options_unfiltered = [
            h for h in all_available_columns
            if h not in y_axis_to_exclude and not h.startswith("Field")
        ]
        io_bits = sorted([h for h in final_y_options_unfiltered if h.startswith("IO_Bit")], key=lambda x: int(x.replace("IO_Bit","")))
        other_y_options = sorted([h for h in final_y_options_unfiltered if not h.startswith("IO_Bit")])
        final_y_options = io_bits + other_y_options
        
        # X-AXIS FILTERING
        final_x_options = []
        if 'time_inserver' in all_available_columns: final_x_options.append('time_inserver')
        if 'DateTime' in all_available_columns: final_x_options.append('DateTime')

        row = 0
        
        # Y-Axis Selection
        self.grid_layout.addWidget(QLabel("Select Y-Axis:"), row, 0); row += 1
        self.y_axis_combo = QComboBox()
        self.y_axis_combo.addItem("Select Parameter")
        self.y_axis_combo.addItems(final_y_options)
        self.grid_layout.addWidget(self.y_axis_combo, row, 0); row += 1

        # X-Axis Selection
        self.grid_layout.addWidget(QLabel("Select X-Axis:"), row, 0); row += 1
        self.x_axis_combo = QComboBox()
        self.x_axis_combo.addItem("Select Parameter")
        self.x_axis_combo.addItems(final_x_options)
        self.grid_layout.addWidget(self.x_axis_combo, row, 0); row += 1

        # Graph Type Selection
        self.grid_layout.addWidget(QLabel("Graph Type:"), row, 0); row += 1
        self.graph_type_combo = QComboBox()
        self.graph_type_combo.addItems(["Line", "Step", "Scatter", "Bar"])
        self.graph_type = self.graph_type_combo.currentText().lower()
        self.graph_type_combo.currentTextChanged.connect(self.update_graph_type)
        self.grid_layout.addWidget(self.graph_type_combo, row, 0); row += 1

        # Buttons, Spacer, Graph Area
        self.adjust_range_button = QPushButton("Adjust Axis Range")
        self.adjust_range_button.clicked.connect(self.open_axis_range_dialog)
        self.grid_layout.addWidget(self.adjust_range_button, row, 0); row += 1
        
        self.display_button = QPushButton("Display Graph")
        self.display_button.clicked.connect(self.plot_graph)
        self.grid_layout.addWidget(self.display_button, row, 0); row += 1
        
        self.grid_layout.addItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding), row, 0)
        
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.grid_layout.addWidget(self.toolbar, 0, 1)
        self.grid_layout.addWidget(self.canvas, 1, 1, row, 1)
        
        self.grid_layout.setColumnStretch(0, 0)
        self.grid_layout.setColumnStretch(1, 1)
        self.grid_layout.setRowStretch(1, 1)

        self.show_initial_message()
    
    def update_graph_type(self, graph_type_text):
        self.graph_type = graph_type_text.lower()
        print(f"Graph type set to: {self.graph_type}")

    def open_axis_range_dialog(self):
            dialog = AxisRangeDialog(self.axis_ranges, self)
            if dialog.exec_() == QDialog.Accepted:
                self.axis_ranges = dialog.get_ranges()
                self.plot_graph()


    def show_initial_message(self):
        # ... (code as before, ensures axes exist and shows message) ...
        if not self.figure.axes: self.figure.add_subplot(111)
        ax = self.figure.axes[0]; ax.clear()
        ax.text(0.5, 0.5, "Select Y and X axes\nand click 'Display Graph'.", ha='center', va='center', color='grey')
        ax.grid(True, linestyle='--', alpha=0.6); self.canvas.draw()


     # --- DEDICATED I/O BIT PLOTTING FUNCTION ---
    def plot_io_bits(self, ax, x_data_dt, y_data_io_str):
        """ Plots individual I/O bits with specific labels for IG and "=0/=1" for others. """
        print("**** EXECUTING plot_io_bits FUNCTION (IG On/Off, Others =0/1) ****")
        try:
            # Define Custom Bit Names (Used for Legend and Labels)
            custom_bit_names = {
                0: "IG", 1: "INPUT1", 5: "INPUT6", 6: "INPUT5",
                7: "INPUT4", 8: "INPUT3", 9: "INPUT2", 11: "INPUT7",
            }

            # Determine number of bits (as before)
            # ... (logic to find num_io_bits) ...
            valid_io_series = y_data_io_str.dropna().astype(str).str.strip(); valid_io_series = valid_io_series[valid_io_series.str.match(r'^[01]+$')]
            if valid_io_series.empty: raise ValueError("No valid binary I/O strings found.")
            first_valid_io = valid_io_series.iloc[0]; num_io_bits = len(first_valid_io)
            if num_io_bits == 0: raise ValueError("I/O string length is zero.")
            max_bits_to_plot = 16; num_bits_to_plot = min(num_io_bits, max_bits_to_plot)
            if num_io_bits > max_bits_to_plot: print(f"Warn: Showing first {max_bits_to_plot} bits.")

            offset_step = 1.5 # Keep increased offset
            colors = plt.get_cmap('tab20')
            tick_label_pairs = [] # To store (position, label)

            # Plot each bit
            print("--- Generating Plot Lines and Labels ---")
            for bit_index in range(num_bits_to_plot):
                # Get the base label (custom or default) - Used for Legend and Ticks
                base_label = custom_bit_names.get(bit_index, f"Bit {bit_index}")
                print(f"  Index {bit_index}: Plotting legend='{base_label}'")

                bit_char = y_data_io_str.astype(str).str.strip().str.get(bit_index)
                bit_state = pd.to_numeric(bit_char, errors='coerce')
                vertical_offset = bit_index * offset_step
                plot_y = bit_state + vertical_offset

                valid_indices = plot_y.notna()
                if valid_indices.any():
                    ax.plot(
                        x_data_dt[valid_indices], plot_y[valid_indices],
                        marker='.', markersize=2, linestyle='-', drawstyle='steps-post',
                        linewidth=1, label=base_label, # Legend uses base name
                        color=colors(bit_index % colors.N)
                    )

                    # --- Generate Y-Tick Labels based on bit_index ---
                    # Check if it's the special case for IG (Bit 0)
                    if bit_index == 0:
                        label_off = 'IG=Off'
                        label_on = 'IG=On'
                    else:
                        # For all other bits, use "Name=0" and "Name=1"
                        label_off = f'{base_label}=0'
                        label_on = f'{base_label}=1'
                    # ---

                    # Add pairs using the determined tick labels
                    tick_label_pairs.append((vertical_offset, label_off))
                    tick_label_pairs.append((vertical_offset + 1, label_on))

            print("--- Finished Plotting Loop ---")

            # Configure Y-Axis with Correctly Ordered Labels
            if tick_label_pairs:
                sorted_pairs = sorted(tick_label_pairs, key=lambda item: item[0])
                final_ticks = [pair[0] for pair in sorted_pairs]
                final_labels = [pair[1] for pair in sorted_pairs] # Contains mixed formats now

                print(f"DEBUG: Final Y Tick Labels to be set: {final_labels}")

                ax.set_yticks(final_ticks)
                # Set labels, adjust font size if needed
                ax.set_yticklabels(final_labels, fontsize=7) # Keep smaller font for now

                # Adjust Y limits
                min_tick = min(final_ticks) - (offset_step * 0.2) if final_ticks else -0.5
                max_tick = max(final_ticks) + (offset_step * 0.2) if final_ticks else 1.5
                ax.set_ylim(min_tick, max_tick)

                # Add Legend
                if num_bits_to_plot > 0:
                     ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1), borderaxespad=0., fontsize='x-small')

            else:
                 ax.text(0.5, 0.5, "No valid I/O bit data points found.", ha='center', va='center', color='orange')

            ax.set_ylabel("I/O Bit States (Vertically Offset)")

        # ... (Error Handling) ...
        except Exception as e:
            print(f"ERROR plotting I/O bits: {e}"); traceback.print_exc()
            ax.text(0.5, 0.5, f"Error plotting I/O bits:\n{e}", ha='center', va='center', color='red', wrap=True)
            
    def plot_status_data(self, ax, x_data, y_data, y_axis_name):
        """
        Plots categorical status data like 'GPS-STS' as a state-change graph.
        
        WHAT THIS FUNCTION DOES:
        1. It defines a "map" to translate text statuses into numbers and labels.
        2. It converts the text data (e.g., 'A', 'V') into numeric data (1, 0).
        3. It plots this numeric data as a step graph for a clear visual of state changes.
        4. It customizes the Y-axis so that instead of showing numbers (0, 1), it shows
           the meaningful text labels ('V (Void)', 'A (Active)').
        """
        print(f"**** EXECUTING plot_status_data for '{y_axis_name}' ****")
        
        # --- Define your status mappings here ---
        # Format: { "Text from data": (Numeric_Value, "Label for graph") }
        # You can add more statuses as you discover them (e.g., 'FIX', 'NO_FIX').
        status_map = {
            'A': (1, 'A (Active)'),
            'V': (0, 'V (inactive)')
        }
        
        # Convert the text data to numbers using the map.
        # .get(str(s).strip(), {}).get(0, np.nan) safely handles any value not in our map by making it NaN
        # .
        numeric_y = y_data.map(lambda s: status_map.get(str(s).strip())[0] if str(s).strip() in status_map else np.nan)        
        # Clean data: drop rows where conversion failed (NaN)
        plot_df = pd.DataFrame({'x': x_data, 'y': numeric_y}).dropna()

        if plot_df.empty:
            raise ValueError(f"No mappable status values (e.g., 'A' or 'V') found in '{y_axis_name}' column.")
            
        # Plot using a step graph for clear state changes
        ax.plot(plot_df['x'], plot_df['y'], marker='.', markersize=4, linestyle='-', drawstyle='steps-post', linewidth=1.5)
        
        # --- Customize the Y-axis ticks and labels ---
        # Get the numeric values and text labels from our map
        y_ticks = [val[0] for val in status_map.values()]
        y_tick_labels = [val[1] for val in status_map.values()]
        
        # Tell matplotlib to place ticks at these numeric positions (0 and 1)...
        ax.set_yticks(y_ticks)
        # ...but to display these text labels at those positions.
        ax.set_yticklabels(y_tick_labels)
        
        # Add a little padding to the Y-axis so the line isn't on the edge
        ax.set_ylim(min(y_ticks) - 0.5, max(y_ticks) + 0.5)

        ax.set_ylabel(y_axis_name)
        ax.set_title(f"{y_axis_name} State Change vs Time")
    # --- plot_graph Method (Main plotting logic) ---
    
    def plot_categorical_data(self, ax, x_data, y_data, y_axis_name):
        """
        Dynamically plots any categorical (text-based) data as a state-change graph.
        This is perfect for columns like 'INFO GEOF' with many unique states.
        """
        print(f"**** EXECUTING plot_categorical_data for '{y_axis_name}' ****")
        
        # --- 1. Discover all unique states and create a dynamic map ---
        # Find all unique non-empty text values in the column
        unique_states = sorted(y_data.dropna().unique())
        if not unique_states:
            raise ValueError(f"No unique states found in '{y_axis_name}' column.")
            
        # Create a mapping from each state to a number (0, 1, 2, ...)
        state_to_num_map = {state: i for i, state in enumerate(unique_states)}
        
        # --- 2. Convert text data to corresponding numbers ---
        numeric_y = y_data.map(state_to_num_map) # NaN is automatically handled for non-matching values
        
        # Clean data by dropping any rows that couldn't be mapped
        plot_df = pd.DataFrame({'x': x_data, 'y': numeric_y}).dropna()
        if plot_df.empty:
            raise ValueError(f"Data for '{y_axis_name}' could not be processed.")

        # --- 3. Plot the data as a step graph ---
        ax.plot(plot_df['x'], plot_df['y'], marker='.', markersize=4, linestyle='-', drawstyle='steps-post', linewidth=1.5, label=y_axis_name)

        # --- 4. Customize the Y-axis to show text labels ---
        # Get the numeric levels (0, 1, 2...)
        y_ticks = list(state_to_num_map.values())
        # Get the corresponding text labels ('G0102-06', 'G0103-11'...)
        y_tick_labels = list(state_to_num_map.keys())

        ax.set_yticks(y_ticks)
        ax.set_yticklabels(y_tick_labels, fontsize=8) # Use a slightly smaller font if many states
        
        # Add a little padding to the Y-axis
        ax.set_ylim(min(y_ticks) - 0.5, max(y_ticks) + 0.5)

        ax.set_ylabel(y_axis_name)
        ax.set_title(f"{y_axis_name} State vs Time")
    
    def plot_graph(self):
        y_axis_param = self.y_axis_combo.currentText()
        x_axis_param = self.x_axis_combo.currentText()
        x_min_text, x_max_text, y_min_manual, y_max_manual = self.axis_ranges

        if y_axis_param == "Select Parameter" or not x_axis_param:
            self.show_initial_message(); return
        if y_axis_param not in self.dataframe.columns or x_axis_param not in self.dataframe.columns:
            QMessageBox.warning(self, "Selection Error", "Columns not found."); return

        if not self.figure.axes: self.figure.add_subplot(111)
        ax = self.figure.axes[0]; ax.clear(); ax.grid(True, linestyle='--', alpha=0.6)
        ax.ticklabel_format(style='plain', axis='y')
        
        try:
            plot_data = self.dataframe[[x_axis_param, y_axis_param]].copy()
            x_axis_is_datetime = x_axis_param in ['time_inserver', 'DateTime']
            
            if x_axis_is_datetime:
                plot_data[x_axis_param] = pd.to_datetime(plot_data[x_axis_param], errors='coerce')
                
            plot_data.dropna(subset=[x_axis_param, y_axis_param], inplace=True)
            if plot_data.empty: raise ValueError(f"No valid initial data for plotting.")

            # --- FILTERING LOGIC ---
            try:
                if y_min_manual is not None:
                    y_numeric = pd.to_numeric(plot_data[y_axis_param], errors='coerce')
                    plot_data = plot_data[y_numeric >= y_min_manual]
                if y_max_manual is not None:
                    y_numeric = pd.to_numeric(plot_data[y_axis_param], errors='coerce')
                    plot_data = plot_data[y_numeric <= y_max_manual]
                if x_min_text:
                    if x_axis_is_datetime:
                        plot_data = plot_data[plot_data[x_axis_param] >= pd.to_datetime(x_min_text)]
                    else:
                        plot_data = plot_data[pd.to_numeric(plot_data[x_axis_param], errors='coerce') >= float(x_min_text)]
                if x_max_text:
                    if x_axis_is_datetime:
                        plot_data = plot_data[plot_data[x_axis_param] <= pd.to_datetime(x_max_text)]
                    else:
                        plot_data = plot_data[pd.to_numeric(plot_data[x_axis_param], errors='coerce') <= float(x_max_text)]
            except Exception as filter_err:
                print(f"Warning: Could not apply filter range. Invalid format? Error: {filter_err}")
            
            if plot_data.empty: raise ValueError(f"No data points remain in the specified axis range.")
            
            x_data_plot = plot_data[x_axis_param]
            y_data_plot = plot_data[y_axis_param]

            # --- ROUTING LOGIC ---
            status_columns = ['GPS-STS']
            geofence_cols = ['INFO GEOF']

            if y_axis_param == 'I/O':
                self.plot_io_bits(ax, x_data_plot, y_data_plot)
            elif y_axis_param in status_columns:
                self.plot_status_data(ax, x_data_plot, y_data_plot, y_axis_param)
            elif y_axis_param in geofence_cols:
                self.plot_categorical_data(ax, x_data_plot, y_data_plot, y_axis_param)
            else:
                y_data_plot_numeric = pd.to_numeric(y_data_plot, errors='coerce')
                cleaned_data = pd.DataFrame({'x': x_data_plot, 'y': y_data_plot_numeric}).dropna()
                if cleaned_data.empty: raise ValueError(f"No valid numeric data for '{y_axis_param}'.")
                
                if self.graph_type == 'scatter': ax.scatter(cleaned_data['x'], cleaned_data['y'], marker='.', s=10)
                elif self.graph_type == 'bar': ax.bar(cleaned_data['x'].astype(str), cleaned_data['y'])
                else: ax.plot(cleaned_data['x'], cleaned_data['y'], marker='.', linestyle='-', markersize=3, linewidth=1.5)
                ax.set_ylabel(y_axis_param)
                ax.set_title(f"{y_axis_param} vs {x_axis_param}")
            
            # Common Axis Formatting
            if x_axis_is_datetime:
                locator = mdates.AutoDateLocator(minticks=5, maxticks=10)
                formatter = mdates.ConciseDateFormatter(locator)
                ax.xaxis.set_major_locator(locator)
                ax.xaxis.set_major_formatter(formatter)
                self.figure.autofmt_xdate(rotation=30, ha='right')
            
            ax.set_xlabel(x_axis_param)
            self.figure.tight_layout()
            if hasattr(self, 'toolbar'): self.toolbar.update()

        except Exception as e:
             print(f"ERROR during graph plotting: {e}"); traceback.print_exc()
             error_msg = f"Error plotting:\n{type(e).__name__}: {e}"
             if not self.figure.axes: self.figure.add_subplot(111)
             ax = self.figure.axes[0]; ax.clear()
             ax.text(0.5, 0.5, error_msg, ha='center', va='center', color='red', fontsize=9, wrap=True)
             ax.grid(True, linestyle='--', alpha=0.6)
        
        self.canvas.draw()
        
        
# --- Keep the __main__ block for testing if needed ---
if __name__ == '__main__':
    import sys
    from PyQt5.QtWidgets import QApplication
    # Example DataFrame ...
    # ... (rest of the testing block) ...
    app = QApplication(sys.argv)
    # Create sample data (ensure TIME column exists for testing)
    data = {'time_inserver': pd.to_datetime(['2025-04-24 10:00:00', '2025-04-24 10:01:00', '2025-04-24 10:02:00',
                                           '2025-04-24 10:03:00', '2025-04-24 10:04:00', '2025-04-24 10:04:05']),
            'TIME': ['10:00:00', '10:01:00', '10:02:00', '10:03:00', '10:04:00', '10:04:05'], # Add TIME column
            'BUF': [5, 7, 6, 8, 7, 9], # Example Y data
            'VBAT': [3500, 4000, 4050, 3900, 4100, 4080],
            'SPEED': [60, 65, 70, 55, 75, 72],
            'STATUS': ['Moving', 'Moving', 'Idle', 'Moving', 'Idle', 'Moving']} # Categorical example
    df = pd.DataFrame(data)
    headers = df.columns.tolist()

    window = InteractiveGraphWindow(df, headers)
    window.show()
    sys.exit(app.exec_())
