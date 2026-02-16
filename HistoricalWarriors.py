import os
import re
import csv  # Added this import to fix the NameError
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

def parse_file(filepath):
    """
    Reads the selected text file and extracts warriors from 4-line fight blocks.
    Assumes strict 4-line structure per block: warrior, record, team, manager.
    Skips NPC teams 1 and 2, and ensures unique entries.
    """
    with open(filepath, 'r', encoding='cp1252') as f:
        lines = f.readlines()
    
    results = []
    seen = set()  # To track unique combinations
    
    # Process every 4 lines as a block
    for i in range(0, len(lines), 4):
        if i + 3 >= len(lines):
            break  # Incomplete block at end, skip
        
        warrior_line = lines[i].strip()
        record_line = lines[i + 1].strip()  # Ignored, but read for completeness
        team_line = lines[i + 2].strip()
        manager_line = lines[i + 3].strip()
        
        # Split lines by headers, handling extra spaces
        warrior_parts = re.split(r'\s*WARRIOR NAME\s*', warrior_line)
        team_parts = re.split(r'\s*TEAM NAME\s*', team_line)
        manager_parts = re.split(r'\s*MANAGER NAME\s*', manager_line)
        
        # Validate: Each should split into exactly 2 parts (left and right)
        if len(warrior_parts) != 2 or len(team_parts) != 2 or len(manager_parts) != 2:
            continue  # Skip invalid or malformed blocks
        
        # Process both sides (left: index 0, right: index 1)
        for side in [0, 1]:
            warrior_name = warrior_parts[side].strip()
            team_str = team_parts[side].strip()
            manager_str = manager_parts[side].strip()
            
            # Extract team name and number from team_str, e.g., "SILENT RAGE (274)"
            team_match = re.match(r'(.+)\s*\((\d+)\)\s*$', team_str)
            if not team_match:
                continue  # Skip if format does not match
            team_name, team_num = team_match.groups()
            team_name = team_name.strip()
            
            # Skip NPC teams
            if team_num in ['1', '2']:
                continue
            
            # Extract manager name and number from manager_str, e.g., "ILNEVAL (93)"
            manager_match = re.match(r'(.+)\s*\((\d+)\)\s*$', manager_str)
            if not manager_match:
                continue  # Skip if format does not match
            manager_name, manager_id = manager_match.groups()
            manager_name = manager_name.strip()
            
            # Check for uniqueness using a tuple key
            key = (warrior_name, team_num, team_name, manager_id, manager_name)
            if key not in seen:
                seen.add(key)
                results.append({
                    'warrior': warrior_name,
                    'team_num': team_num,
                    'team_name': team_name,
                    'manager_id': manager_id,
                    'manager_name': manager_name
                })
    
    # Sort results alphabetically by warrior name
    return sorted(results, key=lambda x: x['warrior'])

def show_gui():
    root = tk.Tk()
    root.title("Bloodpit Warrior Extractor")
    root.geometry("1200x600")  # Starting window size, resizable
    
    frame = ttk.Frame(root)
    frame.pack(fill='both', expand=True)
    
    # Button to select the text file
    def select_file():
        filepath = filedialog.askopenfilename(
            title="Select Text File",
            filetypes=[("Text files", "*.txt")]
        )
        if filepath:
            results = parse_file(filepath)
            # Clear existing table data
            tree.delete(*tree.get_children())
            # Insert new rows
            for entry in results:
                tree.insert('', 'end', values=(
                    entry['warrior'],
                    entry['team_num'],
                    entry['team_name'],
                    entry['manager_id'],
                    entry['manager_name']
                ))
            if not results:
                messagebox.showinfo("No Data", "No warriors were extracted from the file. Check if the file matches the expected 4-line block format.")
    
    select_button = ttk.Button(root, text="Select Text File to Parse", command=select_file)
    select_button.pack(pady=10)
    
    # Table to display results
    columns = ('warrior', 'team_num', 'team_name', 'manager_id', 'manager_name')
    tree = ttk.Treeview(frame, columns=columns, show='headings')
    tree.heading('warrior', text='Warrior Name')
    tree.heading('team_num', text='Team #')
    tree.heading('team_name', text='Team Name')
    tree.heading('manager_id', text='Manager #')
    tree.heading('manager_name', text='Manager Name')
    
    # Set column widths (adjustable by user in the GUI)
    tree.column('warrior', width=300)
    tree.column('team_num', width=100)
    tree.column('team_name', width=300)
    tree.column('manager_id', width=100)
    tree.column('manager_name', width=300)
    
    # Add scrollbars for large datasets
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    tree.grid(row=0, column=0, sticky='nsew')
    vsb.grid(row=0, column=1, sticky='ns')
    hsb.grid(row=1, column=0, sticky='ew')
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(0, weight=1)
    
    # Button to export to CSV
    def export_csv():
        if not tree.get_children():
            messagebox.showwarning("No Data", "No data available to export.")
            return
        file_path = filedialog.asksaveasfilename(
            title="Save CSV As",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )
        if file_path:
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile, quoting=csv.QUOTE_MINIMAL)
                writer.writerow(['Warrior Name', 'Team #', 'Team Name', 'Manager #', 'Manager Name'])
                for row_id in tree.get_children():
                    row = tree.item(row_id)['values']
                    writer.writerow(row)
            messagebox.showinfo("Export Successful", f"Data has been exported to {file_path}")
    
    export_button = ttk.Button(root, text="Export to CSV", command=export_csv)
    export_button.pack(pady=10)
    
    root.mainloop()

if __name__ == "__main__":
    show_gui()