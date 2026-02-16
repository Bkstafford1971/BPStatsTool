import csv
import sys
import tkinter as tk
from tkinter import filedialog
# Import from your database file
from bloodpit_db import get_db_connection, initialize_database 

# --- Configuration ---

# Fixed manager name for 'My Warrior'
MY_MANAGER_NAME = "ILNEVAL"

# The CORRECT list of columns from your 'fights' table schema
DB_COLS = [
    'turn_number', 'turn_filename', 'section',
    'warrior_name', 'warrior_record', 'warrior_team', 'warrior_team_no', 'warrior_manager',
    'opponent_name', 'opponent_record', 'opponent_team', 'opponent_manager', 
    'result', 'duration'
]

# SQL statement using parameter substitution for safe insertion
INSERT_SQL = f"""
    INSERT OR IGNORE INTO fights ({', '.join(DB_COLS)}) 
    VALUES ({', '.join(['?'] * len(DB_COLS))})
"""

def get_clean_value(value):
    """Helper to clean and provide an empty string if value is empty/None."""
    # Note: 'TEXT NOT NULL' columns like 'duration' and 'turn_filename' 
    # must be filled, so we default to a string/integer where appropriate.
    try:
        # Attempt to convert to integer for 'turn_number' and 'warrior_team_no'
        return int(value)
    except ValueError:
        return str(value).strip() if value else ''

def import_historical_csv(csv_filepath, my_manager_name):
    """
    Reads the historical CSV file and maps the fields directly to the database 
    columns based on 'My Warrior's perspective.
    """
    print(f"Starting import from {csv_filepath}...")
    
    records_to_insert = []
    
    try:
        with open(csv_filepath, mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                # Clean up values (important for database consistency)
                row = {k.strip(): v.strip() for k, v in row.items()}
                
                # --- Direct Mapping from CSV to DB Schema ---
                record = {
                    'turn_number': get_clean_value(row.get('Turn')),
                    
                    # Fixed/Default values required by schema
                    'turn_filename': 'Historical_CSV_Import',
                    'section': 'Historical',       
                    'duration': '', # Required because DB schema defines it as TEXT NOT NULL
                    
                    # Warrior (My Warrior) Fields
                    'warrior_name': get_clean_value(row.get('My Warrior')),
                    'warrior_record': get_clean_value(row.get('Rec.')),
                    'warrior_team': get_clean_value(row.get('Team Name')),
                    'warrior_team_no': get_clean_value(row.get('Team Number')),
                    'warrior_manager': my_manager_name, # Fixed to ILNEVAL
                    
                    # Opponent Fields
                    'opponent_name': get_clean_value(row.get('Opposing Warrior')),
                    'opponent_record': get_clean_value(row.get('Op. Rec.')),
                    'opponent_team': get_clean_value(row.get('Opp. Team Name')),
                    'opponent_manager': get_clean_value(row.get('Manager')),
                    
                    # Result Field (Win/Loss/Dead/Kill)
                    'result': get_clean_value(row.get('Result')),
                }

                # Create a tuple of values in the exact order defined by DB_COLS
                records_to_insert.append(tuple(record.get(col) for col in DB_COLS))

    except Exception as e:
        print(f"\n❌ An error occurred during CSV parsing for Turn {row.get('Turn', 'Unknown')}: {e}")
        sys.exit(1)

    if not records_to_insert:
        print("\nNo records found to insert. Exiting.")
        return

    print(f"\nAttempting to insert {len(records_to_insert)} records into the database...")

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Use executemany for efficient batch insertion
            cursor.executemany(INSERT_SQL, records_to_insert)
            # cursor.rowcount will show how many rows were successfully inserted (excluding IGNOREs)
            print(f"✅ Import complete. Successfully processed {len(records_to_insert)} records.")
            
    except Exception as e:
        print(f"\n❌ Database error during insertion: {e}")
        print("Please ensure your database is accessible and the column names match.")


if __name__ == '__main__':
    
    # 1. Initialize the database schema
    try:
        initialize_database() # Ensure the 'fights' table exists
    except Exception as e:
        print(f"Failed to initialize database: {e}")
        sys.exit(1)
        
    # 2. Get CSV file path via GUI
    print("Opening file selection dialog...")
    
    # Initialize Tkinter, but hide the main window (we only need the dialog)
    root = tk.Tk()
    root.withdraw() 
    
    csv_file_path = filedialog.askopenfilename(
        title="Select Historical Records CSV File",
        filetypes=(("CSV files", "*.csv"), ("All files", "*.*"))
    )

    if not csv_file_path:
        print("File selection cancelled. Exiting.")
        sys.exit(0)
    
    # 3. Run the import with the selected file and fixed manager name
    import_historical_csv(csv_file_path, MY_MANAGER_NAME)