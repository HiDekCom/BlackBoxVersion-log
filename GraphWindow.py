# GraphWindow.py
import sys
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QApplication, QScrollArea, QSizePolicy, QSpacerItem, QLabel)
from PyQt5.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar

# Increase recursion depth for potentially complex plots/layouts (use cautiously)
# sys.setrecursionlimit(2000)

class GraphWindow(QWidget):
    def __init__(self, dataframe, headers, device_id="Device", parent=None):
        super().__init__(parent)
        self.dataframe = dataframe
        self.headers = headers
        self.device_id = device_id # Get device ID for title

        # --- Check if DataFrame is valid ---
        if self.dataframe is None or self.dataframe.empty or 'time_inserver' not in self.dataframe.columns:
             print("GraphWindow Error: Invalid or empty DataFrame, or 'time_inserver' missing.")
             # Optionally show a message to the user here or handle differently
             # For now, create a minimal window or just close immediately (less ideal)
             self.setup_error_ui("No data available or 'time_inserver' column missing.")
             return # Stop initialization if data is bad

        self.plottable_params = self._get_plottable_parameters()

        if not self.plottable_params:
            self.setup_error_ui("No plottable parameters found in the data.")
            return

        self.setup_ui()
        self.setWindowTitle(f"Parameter Graphs for {self.device_id}")
        self.setGeometry(150, 150, 900, 700) # Adjust size as needed

    def setup_error_ui(self, message):
        """Sets up a simple UI to show an error message."""
        self.setWindowTitle("Graph Error")
        self.setGeometry(200, 200, 400, 100)
        layout = QVBoxLayout(self)
        error_label = QLabel(message)
        error_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(error_label)
        self.setLayout(layout)


    def _get_plottable_parameters(self):
        numeric_cols = self.dataframe.select_dtypes(include=['number']).columns.tolist()
        plottable_params = []
        for param in numeric_cols:
        # Check if the column contains at least one non-null value
            if not self.dataframe[param].isnull().all():
                plottable_params.append(param)
        return plottable_params    

    def setup_ui(self):
        """Creates the main layout with buttons and plot area."""
        main_layout = QHBoxLayout(self)

        # --- Left Panel: Parameter Buttons ---
        left_panel_widget = QWidget()
        left_layout = QVBoxLayout(left_panel_widget)
        left_layout.setContentsMargins(5, 5, 5, 5) # Reduce margins
        left_layout.setSpacing(3) # Reduce spacing

        # Add a label
        param_label = QLabel("Parameters:")
        param_label.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(param_label)

        # Scroll Area for Buttons if there are many
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_content_widget)
        scroll_layout.setAlignment(Qt.AlignTop) # Align buttons to top
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(3)


        # Create buttons for each plottable parameter
        for param in self.plottable_params:
            button = QPushButton(param)
            button.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed) # Adjust button size policy
            # Use lambda to capture the correct parameter name for the slot
            button.clicked.connect(lambda checked, p=param: self.show_graph(p))
            scroll_layout.addWidget(button)

        # Add a spacer at the bottom to push buttons up
        scroll_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        scroll_content_widget.setLayout(scroll_layout)
        scroll_area.setWidget(scroll_content_widget)

        left_layout.addWidget(scroll_area)
        left_panel_widget.setLayout(left_layout)
        left_panel_widget.setFixedWidth(200) # Adjust width as needed

        # --- Right Panel: Matplotlib Plot ---
        right_panel_widget = QWidget()
        right_layout = QVBoxLayout(right_panel_widget)

        self.figure, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, right_panel_widget) # Add toolbar

        right_layout.addWidget(self.toolbar) # Add toolbar to layout
        right_layout.addWidget(self.canvas) # Add canvas to layout
        right_panel_widget.setLayout(right_layout)

        # Add panels to main layout
        main_layout.addWidget(left_panel_widget)
        main_layout.addWidget(right_panel_widget, stretch=1) # Make plot area expand

        self.setLayout(main_layout)

        # Show initial message on plot
        self.show_initial_message()

    def show_initial_message(self):
        """Displays a placeholder message on the plot area."""
        self.ax.clear()
        self.ax.text(0.5, 0.5, "Select a parameter button to view its graph.",
                     horizontalalignment='center', verticalalignment='center',
                     transform=self.ax.transAxes, fontsize=12, color='gray')
        self.canvas.draw()

    def show_graph(self, parameter_name):
        """Fetches data and displays the graph for the selected parameter."""
        print(f"Plotting: {parameter_name}") # Debug print

        if self.dataframe is None or parameter_name not in self.dataframe.columns:
            print(f"Error: Dataframe is None or parameter '{parameter_name}' not found.")
            # Optionally show error message on plot
            self.ax.clear()
            self.ax.text(0.5, 0.5, f"Error: Data not found for\n'{parameter_name}'",
                         horizontalalignment='center', verticalalignment='center',
                         transform=self.ax.transAxes, color='red')
            self.canvas.draw()
            return

        # --- Extract data ---
        try:
            # Select relevant columns, drop rows where EITHER time or parameter is NaN/NaT
            plot_data = self.dataframe[['time_inserver', parameter_name]].dropna()

            if plot_data.empty:
                 print(f"No valid data points found for '{parameter_name}' after dropping NaN.")
                 self.ax.clear()
                 self.ax.set_xlabel(x_param) # Set initial labels 
                 self.ax.set_ylabel(y_param) # changes made
                 self.ax.set_title(f"{y_param} vs {x_param}")
                 self.ax.grid(True, linestyle='--', alpha=0.6)
                 # Case 1: X-axis is the full timestamp
            if x_param == 'time_inserver':
                # Ensure x_values are Timestamps (should be from update_data)
                self.ax.plot(x_values, y_values, marker='.', linestyle='-', markersize=3)

                # Apply standard date locator/formatter
                locator = mdates.AutoDateLocator(minticks=5, maxticks=10)
                formatter = mdates.ConciseDateFormatter(locator)
                self.ax.xaxis.set_major_locator(locator)
                self.ax.xaxis.set_major_formatter(formatter)
                self.figure.autofmt_xdate(rotation=30, ha='right')

            # Case 2: X-axis is JUST the time string
            elif x_param == 'TIME':
                # Convert 'TIME' strings to datetime objects using today's date
                # This allows using time-based formatters/locators
                try:
                    # Attempt conversion, assuming "HH:MM:SS" format
                    # Using today's date is arbitrary but consistent for plotting time
                    x_values_dt = pd.to_datetime(x_values, format='%H:%M:%S', errors='coerce')

                    # Check if conversion failed for all values
                    if x_values_dt.isnull().all():
                         raise ValueError("All 'TIME' values failed conversion. Check format.")

                    # Drop rows where time conversion failed AFTER initial dropna
                    valid_indices = x_values_dt.notna()
                    x_values_dt = x_values_dt[valid_indices]
                    y_values_time = y_values[valid_indices] # Filter Y accordingly

                    if x_values_dt.empty:
                         QMessageBox.information(self, "No Data", f"No valid 'TIME' data points found after format conversion.")
                         self.show_initial_message()
                         return

                    self.ax.plot(x_values_dt, y_values_time, marker='.', linestyle='-', markersize=3)

                    # Apply TIME-specific formatter
                    time_format = mdates.DateFormatter('%H:%M:%S') # Format as HH:MM:SS
                    self.ax.xaxis.set_major_formatter(time_format)

                    # Optional: Use a locator for time if needed (e.g., every hour)
                    # locator = mdates.HourLocator(interval=1)
                    # self.ax.xaxis.set_major_locator(locator)

                    # Auto-format rotation
                    self.figure.autofmt_xdate(rotation=45, ha='right') # Maybe more rotation needed for time
                    self.ax.set_xlabel("Time of Day") # More descriptive label

                except ValueError as ve:
                     print(f"Error converting 'TIME' column: {ve}")
                     QMessageBox.warning(self, "Time Format Error", f"Could not plot against 'TIME'. Ensure it is in HH:MM:SS format.\nError: {ve}")
                     self.show_initial_message()
                     return

            # Case 3: X-axis is likely numeric (or categorical - handle later if needed)
            else:
                # Assume X is numeric for now, plot directly
                # You might need to add checks here if X could be categorical
                if pd.api.types.is_numeric_dtype(x_values):
                     self.ax.plot(x_values, y_values, marker='.', linestyle='-', markersize=3)
                     # Could use a standard numeric formatter if needed
                     # self.ax.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f')) # Example
                else:
                    # If x_values are not numeric here (e.g., 'STATUS'), a line plot is wrong.
                    # Consider a scatter plot, bar chart, or message.
                    print(f"Warning: X-axis '{x_param}' is non-numeric. Line plot may be misleading.")
                    # Fallback to scatter plot:
                    self.ax.scatter(x_values, y_values, marker='.', s=10)
                    # Rotate category labels if needed
                    self.ax.tick_params(axis='x', rotation=45, labelsize=8, ha='right')



            # --- Final Draw ---
            self.figure.tight_layout()
            self.canvas.draw()

        except Exception as e:
            print(f"Error during plotting: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Plotting Error", f"An unexpected error occurred while generating the graph:\n{e}")
            self.show_initial_message()
                

            
    # Test case 2: Empty DataFrame
    # graph_win_empty = GraphWindow(pd.DataFrame(columns=['time_inserver', 'A']), ['time_inserver', 'A'], device_id="EmptyData")
    # graph_win_empty.show()

    # Test case 3: No time_inserver column
    # graph_win_no_time = GraphWindow(sample_df.drop('time_inserver', axis=1), sample_headers, device_id="NoTimeCol")
    # graph_win_no_time.show()


    sys.exit(app.exec_())