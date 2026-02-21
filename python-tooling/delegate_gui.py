
import csv
import FreeSimpleGUI as sg
from datetime import datetime, timedelta
import re

# File path to the CSV
CSV_FILE = "delegate_report.csv"

def load_data(filename):
    """Loads data from the CSV file."""
    data = []
    try:
        with open(filename, mode='r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
    except FileNotFoundError:
        sg.popup_error(f"File not found: {filename}")
        return []
    return data

def parse_duration(duration_str):
    """Parses a duration string (HH:MM:SS) into a timedelta object."""
    try:
        h, m, s = map(int, duration_str.split(':'))
        return timedelta(hours=h, minutes=m, seconds=s)
    except ValueError:
        return timedelta(0) # Handle errors gracefully

def sort_data(data, sort_key, reverse=False):
    """Sorts the data list based on a key."""
    if not data:
        return []
    
    # Helper to clean and convert values for sorting
    def get_sort_value(row):
        val = row.get(sort_key, "")
        if sort_key in ['gap', 'weight']:
            try:
                return int(val)
            except ValueError:
                return 0
        elif sort_key == 'lastupdate':
            return parse_duration(val)
        return val.lower()

    return sorted(data, key=get_sort_value, reverse=reverse)

def check_condition(value, criteria):
    """
    Checks if a value matches the criteria.
    Criteria can be a simple string (substring match) or start with an operator (>, <, >=, <=, =, !=).
    """
    if not criteria:
        return True
    
    criteria = criteria.strip()
    
    # Try to parse as operator comparison
    match = re.match(r'^(>=|<=|!=|>|<|=)\s*(-?\d+(\.\d+)?)$', criteria)
    if match:
        op, num_str, _ = match.groups()
        try:
            num = float(num_str)
            val = float(value)
            if op == '>': return val > num
            if op == '<': return val < num
            if op == '>=': return val >= num
            if op == '<=': return val <= num
            if op == '=': return val == num
            if op == '!=': return val != num
        except ValueError:
            pass # Fallback to string matching if conversion fails

    # Default to string containment
    return criteria.lower() in str(value).lower()

def filter_data(data, filters):
    """
    Filters data based on a dictionary of filters.
    filters: {'general': str, 'gap': str, 'weight': str}
    """
    filtered = []
    
    gen_filter = filters.get('general', '').lower()
    gap_filter = filters.get('gap', '')
    weight_filter = filters.get('weight', '')

    for row in data:
        # 1. General Filter (Any field matches)
        if gen_filter:
            if not any(gen_filter in str(val).lower() for val in row.values()):
                continue

        # 2. Gap Filter (Specific column)
        if gap_filter:
            if not check_condition(row.get('gap', 0), gap_filter):
                continue

        # 3. Weight Filter (Specific column)
        if weight_filter:
            if not check_condition(row.get('weight', 0), weight_filter):
                continue
        
        filtered.append(row)
    
    return filtered

def main():
    sg.theme('SystemDefault')

    data = load_data(CSV_FILE)
    if not data:
        return

    headers = list(data[0].keys()) if data else ["region", "nation", "gap", "lastupdate", "weight"]
    
    # Store current sort state
    sort_order = {header: False for header in headers} # False for ascending, True for descending
    current_data = data[:]

    layout = [
        [sg.Text("General Filter:"), sg.Input(key="-FILTER-", enable_events=True, expand_x=True, tooltip="Search all fields"),
         sg.Text("Gap:"), sg.Input(key="-FILTER-GAP-", enable_events=True, size=(10, 1), tooltip="e.g. >5, 10"),
         sg.Text("Weight:"), sg.Input(key="-FILTER-WEIGHT-", enable_events=True, size=(10, 1), tooltip="e.g. <=100"),
         sg.Button("Clear Filters")],
        [sg.Table(values=[list(d.values()) for d in current_data], headings=headers, 
                  auto_size_columns=False,
                  col_widths=[25, 20, 5, 10, 5],
                  display_row_numbers=True,
                  justification='left',
                  num_rows=20,
                  key="-TABLE-",
                  enable_events=True,
                  expand_x=True,
                  expand_y=True,
                  enable_click_events=True)], # Enable click events for headers
        [sg.Button("Export to CSV"), sg.Button("Refresh Data"), sg.Button("Exit")]
    ]

    window = sg.Window("Delegate Report Viewer", layout, resizable=True, finalize=True)
    window.bind('<Configure>', "Configure")

    while True:
        event, values = window.read()

        if event in (sg.WIN_CLOSED, "Exit"):
            break

        if event in ("-FILTER-", "-FILTER-GAP-", "-FILTER-WEIGHT-", "Clear Filters"):
            if event == "Clear Filters":
                window["-FILTER-"].update("")
                window["-FILTER-GAP-"].update("")
                window["-FILTER-WEIGHT-"].update("")
                filters = {'general': '', 'gap': '', 'weight': ''}
            else:
                filters = {
                    'general': values["-FILTER-"],
                    'gap': values["-FILTER-GAP-"],
                    'weight': values["-FILTER-WEIGHT-"]
                }
            
            # Apply filter to original data
            current_data = filter_data(data, filters)
            window["-TABLE-"].update(values=[list(d.values()) for d in current_data])

        if event == "Refresh Data":
            data = load_data(CSV_FILE)
            current_data = data[:] # Reset current data
            window["-TABLE-"].update(values=[list(d.values()) for d in current_data])
            window["-FILTER-"].update("")
            window["-FILTER-GAP-"].update("")
            window["-FILTER-WEIGHT-"].update("")

        if event == "Export to CSV":
            filename = sg.popup_get_file("Save as", save_as=True, file_types=(("CSV Files", "*.csv"),), default_extension=".csv")
            if filename:
                try:
                    with open(filename, mode='w', encoding='utf-8', newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=headers)
                        writer.writeheader()
                        writer.writerows(current_data)
                    sg.popup(f"Data exported to {filename}")
                except Exception as e:
                    sg.popup_error(f"Error exporting data: {e}")

        # Check for table header clicks
        if isinstance(event, tuple) and event[0] == "-TABLE-":
            if event[2][0] == -1: # Header clicked (row is -1)
                col_num = event[2][1]
                if col_num != -1:
                    col_name = headers[col_num]
                    # Toggle sort order
                    sort_order[col_name] = not sort_order[col_name]
                    current_data = sort_data(current_data, col_name, reverse=sort_order[col_name])
                    window["-TABLE-"].update(values=[list(d.values()) for d in current_data])
    
    window.close()

if __name__ == "__main__":
    main()
