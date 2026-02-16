import sqlite3
import os
from contextlib import contextmanager

# --- DATABASE CONFIGURATION ---

def get_database_path():
    """
    Returns the path to the SQLite database file in the script's directory.
    This ensures the database is created next to the application files.
    """
    # Get the directory of the current script file
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # Join the directory path with the desired database filename
    return os.path.join(script_dir, ".bloodpit_war_ledger.db")

@contextmanager
def get_db_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(get_database_path())
    conn.row_factory = sqlite3.Row  # Enable column access by name
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# --- DATABASE SCHEMA INITIALIZATION ---

def initialize_database():
    """Creates the database schema if it doesn't exist."""
    db_path = get_database_path()
    print(f"Database location: {db_path}")
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Main fights table - stores ALL fight data
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fights (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                turn_number INTEGER NOT NULL,
                turn_filename TEXT NOT NULL,
                section TEXT NOT NULL,
                warrior_name TEXT NOT NULL,
                warrior_team TEXT NOT NULL,
                warrior_team_no TEXT NOT NULL,
                warrior_manager TEXT NOT NULL,
                warrior_record TEXT NOT NULL,
                opponent_name TEXT NOT NULL,
                opponent_record TEXT NOT NULL,
                opponent_team TEXT NOT NULL,
                opponent_manager TEXT NOT NULL,
                result TEXT NOT NULL,
                duration TEXT NOT NULL,
                UNIQUE(turn_filename, warrior_name, opponent_name, section)
            )
        ''')
        
        # Index for fast turn lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_turn_number 
            ON fights(turn_number)
        ''')
        
        # Index for fast manager lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_warrior_manager 
            ON fights(warrior_manager)
        ''')
        
        # Metadata table to track which turns have been processed
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS turn_metadata (
                turn_number INTEGER PRIMARY KEY,
                filename TEXT NOT NULL,
                processed_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Check if database has data
        cursor.execute('SELECT COUNT(*) FROM fights')
        fight_count = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM turn_metadata')
        turn_count = cursor.fetchone()[0]
        
        print(f"Database initialized. Current stats: {fight_count} fights across {turn_count} turns.")
        
        if os.path.exists(db_path):
            print(f"Database file confirmed at: {db_path}")
        else:
            print(f"WARNING: Database file not found at expected location!")


# --- DATABASE OPERATIONS ---

def get_processed_turns():
    """Returns a set of turn numbers that have already been processed."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT turn_number FROM turn_metadata')
        return set(row[0] for row in cursor.fetchall())

def insert_fights_for_turn(turn_number, turn_filename, fights_data):
    """
    Inserts all fights for a specific turn into the database.
    Uses INSERT OR IGNORE to handle potential duplicates gracefully.
    
    Args:
        turn_number: Integer turn number
        turn_filename: The XML filename for this turn
        fights_data: List of fight dictionaries (ALL fights, not filtered by manager)
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        for fight in fights_data:
            cursor.execute('''
                INSERT OR IGNORE INTO fights (
                    turn_number, turn_filename, section,
                    warrior_name, warrior_team, warrior_team_no, warrior_manager, warrior_record,
                    opponent_name, opponent_record, opponent_team, opponent_manager,
                    result, duration
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                turn_number,
                turn_filename,
                fight['Section'],
                fight['Warrior'],
                fight['Team'],
                fight['Team No'],
                fight['Manager'],
                fight['W Record'],
                fight['Opponent'],
                fight['O Record'],
                fight['Opp Team'],
                fight['Opponent Manager'],
                fight['Result'],
                fight['Duration']
            ))
        
        # Mark this turn as processed
        cursor.execute('''
            INSERT OR REPLACE INTO turn_metadata (turn_number, filename)
            VALUES (?, ?)
        ''', (turn_number, turn_filename))
        
        print(f"Turn {turn_number} ({len(fights_data)} fights) committed to database.")

def get_fights_from_db(start_turn, end_turn, manager_number=None):
    """
    Retrieves fights from the database for the specified turn range.
    ONLY returns fights where the warrior belongs to the specified manager.
    
    Args:
        start_turn: Starting turn number (inclusive)
        end_turn: Ending turn number (inclusive)
        manager_number: If provided, filters fights for this manager only
        
    Returns:
        List of fight dictionaries matching the existing format
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        if manager_number:
            # ONLY get fights where THIS manager's warrior is fighting
            # (warrior_manager contains the manager number)
            cursor.execute('''
                SELECT * FROM fights 
                WHERE turn_number BETWEEN ? AND ?
                AND warrior_manager LIKE ?
                ORDER BY turn_number DESC
            ''', (start_turn, end_turn, f'%({manager_number})'))
        else:
            cursor.execute('''
                SELECT * FROM fights 
                WHERE turn_number BETWEEN ? AND ?
                ORDER BY turn_number DESC
            ''', (start_turn, end_turn))
        
        rows = cursor.fetchall()
        
        # Convert database rows back to the dictionary format expected by the UI
        fights = []
        for row in rows:
            fights.append({
                'Turn': row['turn_filename'],
                'Section': row['section'],
                'Warrior': row['warrior_name'],
                'Team': row['warrior_team'],
                'Team No': row['warrior_team_no'],
                'Manager': row['warrior_manager'],
                'W Record': row['warrior_record'],
                'Opponent': row['opponent_name'],
                'O Record': row['opponent_record'],
                'Opp Team': row['opponent_team'],
                'Opponent Manager': row['opponent_manager'],
                'Result': row['result'],
                'Duration': row['duration']
            })
        
        return fights

def clear_database():
    """Clears all data from the database (useful for debugging/reset)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM fights')
        cursor.execute('DELETE FROM turn_metadata')
        print("Database cleared.")

# --- INTEGRATION FUNCTIONS ---

def smart_data_collection(dir_path, start_turn, end_turn, manager_dict, manager_number):
    """
    Intelligently collects fight data, using the database when possible
    and only parsing XML files for new turns.
    
    Args:
        dir_path: Path to newsletter directory
        start_turn: Starting turn number
        end_turn: Ending turn number
        manager_dict: Dictionary mapping manager numbers to names
        manager_number: The manager number to filter results for
        
    Returns:
        List of fights for the specified manager and turn range
    """
    # Initialize database if needed
    print(f"Initializing database at: {get_database_path()}")
    initialize_database()
    
    # Get which turns are already in the database
    processed_turns = get_processed_turns()
    
    # Determine which turns need to be parsed from XML
    requested_turns = set(range(start_turn, end_turn + 1))
    turns_to_parse = requested_turns - processed_turns
    
    if turns_to_parse:
        print(f"\nNeed to parse {len(turns_to_parse)} new turns from XML files...")
        
        # Parse only the new turns and store ALL fight data
        import re
        files = [f for f in os.listdir(dir_path) if f.lower().endswith('.xml')]
        turn_pattern = re.compile(r'N\d+-(\d+)-\d+\.xml')
        
        for fname in sorted(files):
            match = turn_pattern.match(fname)
            if match:
                turn_no = int(match.group(1))
                if turn_no in turns_to_parse:
                    fpath = os.path.join(dir_path, fname)
                    print(f"  Parsing turn {turn_no}...")
                    
                    # Parse ALL fights from this turn (not filtered by manager)
                    all_fights_this_turn = parse_file_all_fights(fpath, manager_dict)
                    
                    # Store in database
                    if all_fights_this_turn:
                        insert_fights_for_turn(turn_no, fname, all_fights_this_turn)
                    else:
                        print(f"  Warning: No fights found for turn {turn_no}")
    else:
        print(f"\nAll turns {start_turn}-{end_turn} already in database. Using cached data.")
    
    # Retrieve fights from database (FILTERED BY MANAGER ONLY)
    print(f"Loading fights for manager {manager_number} from database...")
    fights = get_fights_from_db(start_turn, end_turn, manager_number)
    print(f"Loaded {len(fights)} fights for this manager from database.\n")
    
    return fights


def parse_file_all_fights(filepath, manager_dict):
    """
    Modified version of parse_file that returns ALL fights in a turn,
    not just those for a specific manager.
    
    This is used when populating the database.
    """
    # Import necessary functions from main script
    from main5 import parse_team_manager_section, find_fight_sections, extract_fights
    
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()
    except UnicodeDecodeError:
        with open(filepath, "r", encoding="latin-1") as file:
            content = file.read()
    
    team_map = parse_team_manager_section(content)
    sections = find_fight_sections(content)
    parsed_fights = []
    
    for section, sect_text in sections.items():
        fights = extract_fights(sect_text)
        
        for fight in fights:
            # Process winner's info
            warrior_team_info = team_map.get(fight["wteamno"], None)
            if warrior_team_info:
                w_team = warrior_team_info[0]
                w_manager = warrior_team_info[1]
                w_team_no = fight["wteamno"]
            else:
                w_team = ""
                w_manager = ""
                w_team_no = fight["wteamno"]
            
            # Process loser's info
            loser_team_info = team_map.get(fight["lteamno"], None)
            if loser_team_info:
                l_team = loser_team_info[0]
                l_manager = loser_team_info[1]
            else:
                l_team = ""
                l_manager = ""
            
            # Get full manager names from manager_dict if available
            w_manager_full = manager_dict.get(warrior_team_info[2], w_manager) if warrior_team_info else w_manager
            l_manager_full = manager_dict.get(loser_team_info[2], l_manager) if loser_team_info else l_manager
            
            turn_num = os.path.splitext(os.path.basename(filepath))[0]
            kill_str = fight.get("kill", "")
            
            # Create fight record from winner's perspective
            parsed_fights.append({
                "Turn": turn_num,
                "Section": section,
                "Warrior": fight["wname"].strip(),
                "Team": w_team,
                "Team No": w_team_no,
                "Manager": w_manager_full,
                "W Record": fight["wrecord"],
                "Opponent": fight["lname"].strip(),
                "O Record": fight["lrecord"],
                "Opp Team": l_team,
                "Opponent Manager": l_manager_full,
                "Result": "Win" + (" KILL" if kill_str else ""),
                "Duration": fight["duration"],
            })
            
            # Also create fight record from loser's perspective
            parsed_fights.append({
                "Turn": turn_num,
                "Section": section,
                "Warrior": fight["lname"].strip(),
                "Team": l_team,
                "Team No": fight["lteamno"],
                "Manager": l_manager_full,
                "W Record": fight["lrecord"],
                "Opponent": fight["wname"].strip(),
                "O Record": fight["wrecord"],
                "Opp Team": w_team,
                "Opponent Manager": w_manager_full,
                "Result": "Loss" + (" KILL" if kill_str else ""),
                "Duration": fight["duration"],
            })
    
    return parsed_fights

# --- NEW FUNCTION FOR GUI DATA INTEGRATION ---

def get_all_normalized_fights():
    """
    Fetches all records from the 'fights' table (My Warrior's perspective) 
    and generates the complementary Opponent's perspective, returning a 
    list of dictionaries suitable for the GUI analysis.
    """
    all_fights_normalized = []
    
    # Columns to select from the 'fights' table
    COLUMNS = [
        "turn_number", "section", "warrior_name", "warrior_team", "warrior_team_no", 
        "warrior_manager", "warrior_record", "opponent_name", "opponent_team", 
        "opponent_manager", "opponent_record", "result", "duration"
    ]

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Select only the relevant columns used for analysis
            cursor.execute(f"SELECT {', '.join(COLUMNS)} FROM fights")
            db_records = cursor.fetchall()
    except Exception as e:
        print(f"Error fetching fights from DB: {e}")
        return []

    for row in db_records:
        r = dict(row) # Convert Row object to dictionary
        
        # Normalize the result strings to the format expected by the GUI ("Win KILL", "Loss", "Dead", etc.)
        original_result = str(r["result"]).upper().strip()
        is_kill = "KILL" in original_result or "DEAD" in original_result

        # --- 1. Warrior's Perspective (Original DB Record) ---
        warrior_final_result = original_result.title()
        if "WIN" in warrior_final_result and is_kill:
            warrior_final_result = "Win KILL"
        elif "LOSS" in warrior_final_result and is_kill:
            # If Loss was by Kill/Dead, we keep the original format from the DB ("Dead", "Loss")
            pass
        
        warrior_perspective = {
            "Turn": r["turn_number"],
            "Section": r["section"],
            "Warrior": r["warrior_name"],
            "Team": r["warrior_team"],
            "Team No": r["warrior_team_no"],
            "Manager": r["warrior_manager"],
            "W Record": r["warrior_record"],
            "Opponent": r["opponent_name"],
            "O Record": r["opponent_record"],
            "Opp Team": r["opponent_team"],
            "Opponent Manager": r["opponent_manager"],
            "Result": warrior_final_result.strip(),
            "Duration": r["duration"],
        }
        all_fights_normalized.append(warrior_perspective)

        # --- 2. Opponent's Perspective (Flipped Record) ---
        
        # Determine Flipped Result
        if "WIN" in original_result or "KILL" in original_result:
            # Warrior won/killed -> Opponent lost (no KILL suffix for the loser's perspective)
            final_flipped_result = "Loss"
        elif "LOSS" in original_result or "DEAD" in original_result:
            # Warrior lost/died -> Opponent won/killed
            flipped_result = "Win"
            kill_suffix = " KILL" if "DEAD" in original_result else ""
            final_flipped_result = flipped_result + kill_suffix
        else: # Non-win/loss (e.g., "Draw")
            final_flipped_result = original_result.title()

        opponent_perspective = {
            "Turn": r["turn_number"],
            "Section": r["section"],
            "Warrior": r["opponent_name"],    # Flipped
            "Team": r["opponent_team"],      # Flipped
            "Team No": "",                   # Opponent's Team No is not guaranteed in the DB
            "Manager": r["opponent_manager"],  # Flipped
            "W Record": r["opponent_record"],  # New Warrior's (Opponent's) record
            "Opponent": r["warrior_name"],     # Flipped
            "O Record": r["warrior_record"],   # New Opponent's (Warrior's) record
            "Opp Team": r["warrior_team"],     # Flipped
            "Opponent Manager": r["warrior_manager"], # Flipped
            "Result": final_flipped_result.strip(),
            "Duration": r["duration"],
        }
        all_fights_normalized.append(opponent_perspective)
        
    return all_fights_normalized