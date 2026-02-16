import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font
import threading
import time
import csv
import pickle
import hashlib 
from PIL import Image, ImageDraw, ImageFont, ImageTk
from bloodpit_db import smart_data_collection, parse_file_all_fights 

# --- VISUAL CONSTANTS & THEME CONFIG ---
# This is kept for non-main-GUI elements like initial pop-up windows
THEME_COLOR_BG = "#f4f4f4"       # Clean light gray/off-white for background
THEME_COLOR_ACCENT = "#8a0303"   # "Blood Red" for headers/highlights
THEME_COLOR_TEXT = "#333333"     # Softer black for text
THEME_FONT_MAIN = ("Garamond", 12)
THEME_FONT_BOLD = ("Garamond", 12, "bold")
THEME_FONT_HEADER = ("Garamond", 14, "bold")

# ADDED CONSTANTS for Pop-up Theme Consistency (Parchment Color and Border)
PARCHMENT_COLOR = "#d2b48c" # Matches self.PARCHMENT_COLOR in WarriorGUI
BORDER_COLOR_DARK = "#7b5f3a" # Darker tone for ornate border highlights
BORDER_COLOR_DARKEST = "#4e3825" # Even darker tone for more ornate contrast

# INCREASED FONT SIZES FOR LARGER POP-UP MENUS
POPUP_FONT_MAIN = ("Garamond", 16)
POPUP_FONT_HEADER = ("Garamond", 20, "bold")
POPUP_FONT_BOLD = ("Garamond", 16, "bold") 

# ADDED CONSTANTS for default window size, as a large, non-full-screen resolution
DEFAULT_WINDOW_WIDTH = 1400 
DEFAULT_WINDOW_HEIGHT = 900

MONSTER_TEAM = ('THE MONSTERS', 'THE ARENA MASTER', '1')
PEASANT_TEAM = ('THE PEASANT SCUM', 'THE ARENA MASTER', '2')
SECTION_HEADERS = [
    "This Turn's Blood Challenges",
    "This Turn's Challenges",
    "This Turn's Singles Fights",
    "This Turn's Random Fights",
    "This Turn's Monster Fights",
    "This Turn's Team Fight List"
]

SECTION_DISPLAY_MAP = {
    "This Turn's Blood Challenges": "Blood Challenge",
    "This Turn's Challenges": "Challenge",
    "This Turn's Singles Fights": "Random Matchup",
    "This Turn's Random Fights": "Random Matchup",
    "This Turn's Monster Fights": "Monster Challenge",
    "This Turn's Team Fight List": "Team Fight"
}

# --- UTILITY FUNCTIONS ---
def get_cache_dir():
    home = os.path.expanduser("~")
    cache_dir = os.path.join(home, ".bp_gui_cache")
    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)
    return cache_dir

def get_cache_filename(dir_path, manager_number, start_turn, end_turn):
    # Create a unique signature based on the inputs
    raw_string = f"{dir_path}_{manager_number}_{start_turn}_{end_turn}"
    # Generate a hash so the filename is clean and unique
    file_hash = hashlib.md5(raw_string.encode('utf-8')).hexdigest()
    return os.path.join(get_cache_dir(), f"{file_hash}.pkl")

def load_data_from_cache(dir_path, manager_number, start_turn, end_turn):
    filename = get_cache_filename(dir_path, manager_number, start_turn, end_turn)
    if os.path.exists(filename):
        try:
            with open(filename, 'rb') as f:
                return pickle.load(f)
        except Exception:
            return None # Corrupt cache or version mismatch
    return None

def save_data_to_cache(data, dir_path, manager_number, start_turn, end_turn):
    filename = get_cache_filename(dir_path, manager_number, start_turn, end_turn)
    try:
        with open(filename, 'wb') as f:
            pickle.dump(data, f)
    except Exception as e:
        print(f"Could not save cache: {e}")


def is_better_record(record_a, record_b):
    if record_a is None: return False
    if record_b is None: return True
    w_a, l_a, k_a = record_a
    w_b, l_b, k_b = record_b
    if w_a > w_b: return True
    if w_a == w_b:
        if l_a < l_b: return True
        if l_a == l_b:
            if k_a > k_b: return True
    return False

def extract_turn_id(turn_str):
    match = re.search(r'-(\d+)-(\d+)', turn_str)
    if match:
        main = match.group(1)
        sub = match.group(2)
        return f"{main}-{sub}" if sub != '0' else main
    try:
        return str(int(turn_str))
    except Exception:
        return '0'

def clean_league_result_text(text: str) -> str:
    """
    Remove manager name/number parts like (ILNEVAL (93)) from achievement strings
    while keeping warrior, team (optional) and stats.
    """
    if not text:
        return text
    
    # Pattern: remove everything after "from " that looks like manager info
    # Examples matched:
    #   SOLITUDE from ORCLAND RAIDERS (ILNEVAL (93)) (12 Kills)
    #   ROLPH SPICER from LAST COMMAND (ILNEVAL (93)) (81-19-4)
    
    # Aggressive version: keep only up to the last (record/stats) part
    import re
    # Find last parenthesis group that looks like record or kills
    match = re.search(r'\s*\(([\d-]+(?:-\d+)?|\d+\s*Kills?)\)\s*$', text)
    if match:
        stats_part = match.group(0).strip()
        # Take everything before the last manager block
        before = text[:match.start()].rstrip()
        # Remove trailing manager if present:  (something (number))
        before = re.sub(r'\s*\([^()]+\s*\(\d+\)\)\s*$', '', before).rstrip()
        return before + " " + stats_part
    
    # Fallback: remove known manager pattern
    text = re.sub(r'\s*\([^()]+\s*\(\d+\)\)', '', text)
    return text.strip()

# --- CONFIGURATION / SAVE PATHS ---

def get_config_path():
    home = os.path.expanduser("~")
    return os.path.join(home, ".bp_gui_lastdir.txt")

def get_manager_config_path():
    home = os.path.expanduser("~")
    return os.path.join(home, ".bp_gui_manager.txt")

def get_turns_config_path():
    home = os.path.expanduser("~")
    return os.path.join(home, ".bp_gui_turns.txt")

def get_last_directory():
    config_path = get_config_path()
    if os.path.isfile(config_path):
        with open(config_path, "r") as f:
            last_dir = f.read().strip()
            if os.path.isdir(last_dir):
                return last_dir
    return None

def store_last_directory(dir_path):
    config_path = get_config_path()
    with open(config_path, "w") as f:
        f.write(dir_path)

def get_saved_manager():
    config_path = get_manager_config_path()
    if os.path.isfile(config_path):
        try:
            with open(config_path, "r") as f:
                lines = f.read().strip().split("\n")
                if len(lines) >= 3:
                    return lines[0], lines[1], lines[2] == "True"
        except:
            pass
    return None

def save_manager(manager_name, manager_number, remember_me):
    config_path = get_manager_config_path()
    if remember_me:
        with open(config_path, "w") as f:
            f.write(f"{manager_name}\n{manager_number}\n{remember_me}")
    else:
        if os.path.isfile(config_path):
            os.remove(config_path)

def get_saved_turns():
    config_path = get_turns_config_path()
    if os.path.isfile(config_path):
        try:
            with open(config_path, "r") as f:
                lines = f.read().strip().split("\n")
                if len(lines) >= 3:
                    return lines[0], lines[1], lines[2] == "True"
        except:
            pass
    return None

def save_turns(start, end, remember_me):
    config_path = get_turns_config_path()
    if remember_me:
        with open(config_path, "w") as f:
            f.write(f"{start}\n{end}\n{remember_me}")
    else:
        if os.path.isfile(config_path):
            os.remove(config_path)

# --- DIRECTORY / PARSING UTILS ---

def select_directory(force=False):
    last_dir = get_last_directory()
    if not force and last_dir:
        return last_dir
    root = tk.Tk()
    root.withdraw()
    dir_path = filedialog.askdirectory(title="Select Newsletter Directory")
    root.destroy()
    if dir_path:
        store_last_directory(dir_path)
    return dir_path

def newsletters_found(dir_path):
    if not dir_path:
        return False
    files = [f for f in os.listdir(dir_path) if f.lower().endswith('.xml')]
    return len(files) > 0

def extract_turn_number(turn_str):
    match = re.search(r'-(\d+)-', turn_str)
    if match:
        return int(match.group(1))
    try:
        return int(turn_str)
    except Exception:
        return 0

def prompt_manager_selection():
    saved = get_saved_manager()
    
    frm = tk.Tk()
    frm.title('Select Manager')
    # Change outer frame background to parchment color for consistency
    frm.config(bg=PARCHMENT_COLOR) 
    
    # --- NEW CENTERING LOGIC ---
    window_width = 600
    window_height = 400
    screen_width = frm.winfo_screenwidth()
    screen_height = frm.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    frm.geometry(f"{window_width}x{window_height}+{x}+{y}")
    # ---------------------------
    
    # NEW: Ornate border container frame (INCREASED BORDER AND CONTRAST)
    border_frame = tk.Frame(frm, bg=PARCHMENT_COLOR, relief=tk.RIDGE, bd=20, # Increased bd to 20 for thicker border
                            highlightbackground=BORDER_COLOR_DARKEST, highlightcolor=BORDER_COLOR_DARKEST, highlightthickness=3) # Increased highlightthickness to 3
    border_frame.pack(padx=30, pady=30, fill=tk.BOTH, expand=True)

    # Use border_frame for grid and updated fonts/padding
    tk.Label(border_frame, text="Manager Name:", font=POPUP_FONT_MAIN, bg=PARCHMENT_COLOR, fg=THEME_COLOR_TEXT).grid(row=0, column=0, sticky="w", padx=10, pady=10) 
    tk.Label(border_frame, text="Manager Number:", font=POPUP_FONT_MAIN, bg=PARCHMENT_COLOR, fg=THEME_COLOR_TEXT).grid(row=1, column=0, sticky="w", padx=10, pady=10) 
    
    name_var = tk.StringVar()
    number_var = tk.StringVar()
    remember_var = tk.BooleanVar()
    
    if saved:
        name_var.set(saved[0])
        number_var.set(saved[1])
        remember_var.set(saved[2])
    
    tk.Entry(border_frame, textvariable=name_var, width=30, font=POPUP_FONT_MAIN).grid(row=0, column=1, padx=10, pady=10) 
    tk.Entry(border_frame, textvariable=number_var, width=30, font=POPUP_FONT_MAIN).grid(row=1, column=1, padx=10, pady=10) 
    
    # Change Checkbutton background to PARCHMENT_COLOR
    tk.Checkbutton(border_frame, text="Remember this manager", variable=remember_var, font=POPUP_FONT_MAIN, 
                   bg=PARCHMENT_COLOR, fg=THEME_COLOR_TEXT, selectcolor="#cccccc").grid( 
        row=2, column=0, columnspan=2, pady=20
    )
    
    result = []
    def submit():
        name = name_var.get().strip()
        number = number_var.get().strip()
        
        if not name or not number:
            messagebox.showerror("Error", "Please enter both manager name and number")
            return
        if not number.isdigit():
            messagebox.showerror("Error", "Manager number must be a number")
            return
        
        remember = remember_var.get()
        save_manager(name, number, remember)
        result.extend([name.upper(), number, remember])
        frm.destroy()
    
    tk.Button(border_frame, text="OK", command=submit, width=15, font=POPUP_FONT_BOLD, 
              bg=THEME_COLOR_ACCENT, fg="white", activebackground="#600000", activeforeground="white").grid(row=3, column=0, columnspan=2, pady=20) 
    frm.mainloop()
    
    if result:
        return result[0], result[1]
    return None, None

def prompt_turn_range():
    saved = get_saved_turns()

    frm = tk.Tk()
    frm.title('Enter Start and End Turn')
    # Change outer frame background to parchment color for consistency
    frm.config(bg=PARCHMENT_COLOR) 

    # --- NEW CENTERING LOGIC ---
    window_width = 600
    window_height = 450
    screen_width = frm.winfo_screenwidth()
    screen_height = frm.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    frm.geometry(f"{window_width}x{window_height}+{x}+{y}")
    # ---------------------------
    
    # NEW: Ornate border container frame (INCREASED BORDER AND CONTRAST)
    border_frame = tk.Frame(frm, bg=PARCHMENT_COLOR, relief=tk.RIDGE, bd=20, # Increased bd to 20 for thicker border
                            highlightbackground=BORDER_COLOR_DARKEST, highlightcolor=BORDER_COLOR_DARKEST, highlightthickness=3) # Increased highlightthickness to 3
    border_frame.pack(padx=30, pady=30, fill=tk.BOTH, expand=True)

    # Use border_frame for grid and updated fonts/padding
    tk.Label(border_frame, text="Select Analysis Turn Range", font=POPUP_FONT_HEADER, 
             bg=PARCHMENT_COLOR, fg=THEME_COLOR_ACCENT).grid(row=0, column=0, columnspan=2, pady=(15, 25)) 
    
    tk.Label(border_frame, text="Start Turn:", font=POPUP_FONT_MAIN, bg=PARCHMENT_COLOR, fg=THEME_COLOR_TEXT).grid(row=1, column=0, sticky="w", padx=10, pady=10)
    tk.Label(border_frame, text="End Turn:", font=POPUP_FONT_MAIN, bg=PARCHMENT_COLOR, fg=THEME_COLOR_TEXT).grid(row=2, column=0, sticky="w", padx=10, pady=10)
    
    st_var = tk.StringVar()
    et_var = tk.StringVar()
    remember_var = tk.BooleanVar()
    
    if saved:
        st_var.set(saved[0])
        et_var.set(saved[1])
        remember_var.set(saved[2])
    
    tk.Entry(border_frame, textvariable=st_var, width=20, font=POPUP_FONT_MAIN).grid(row=1, column=1, padx=10, pady=10)
    tk.Entry(border_frame, textvariable=et_var, width=20, font=POPUP_FONT_MAIN).grid(row=2, column=1, padx=10, pady=10)
    
    # Change Checkbutton background to PARCHMENT_COLOR
    tk.Checkbutton(border_frame, text="Remember turn range", variable=remember_var, font=POPUP_FONT_MAIN, 
                   bg=PARCHMENT_COLOR, fg=THEME_COLOR_TEXT, selectcolor="#cccccc").grid( 
        row=3, column=0, columnspan=2, pady=15
    )
    
    turns = []
    def submit():
        try:
            start = int(st_var.get())
            end = int(et_var.get())
        except:
            messagebox.showerror("Error", "Please enter valid integers")
            return
        if start > end:
            messagebox.showerror("Error", "Start turn must be <= End turn")
            return
            
        save_turns(start, end, remember_var.get())
        turns.extend([start, end])
        frm.destroy()
        
    tk.Button(border_frame, text="Analyze Data", command=submit, width=20, font=POPUP_FONT_BOLD, 
              bg=THEME_COLOR_ACCENT, fg="white", activebackground="#600000", activeforeground="white").grid(row=4, column=0, columnspan=2, pady=25) 
    
    frm.mainloop()
    return tuple(turns)

# --- PARSING LOGIC ---
# ... (rest of the file remains the same)
# (functions build_manager_dict_from_turns, parse_team_manager_section, find_fight_sections, extract_fights, parse_file, collect_data, compute_facts, etc.)

def build_manager_dict_from_turns(dir_path, start_turn, end_turn):
    manager_dict = {}
    turn_pattern = re.compile(r'N\d+-(\d+)-\d+\.xml')
    files = [f for f in os.listdir(dir_path) if f.lower().endswith('.xml')]
    for fname in files:
        match = turn_pattern.match(fname)
        if match:
            turn_no = int(match.group(1))
            if start_turn <= turn_no <= end_turn:
                fpath = os.path.join(dir_path, fname)
                try:
                    with open(fpath, "r", encoding="utf-8") as file:
                        content = file.read()
                except UnicodeDecodeError:
                    with open(fpath, "r", encoding="latin-1") as file:
                        content = file.read()
                section_title = "This turn's Player List"
                start = content.find(section_title)
                if start == -1: continue
                sep_line = "-----------------------"
                sep_idx = content.find(sep_line, start)
                if sep_idx == -1: continue
                lines = content[sep_idx:].split("\n")
                line_re = re.compile(r'([A-Z][^()]*?)\s*\((\d+)\)\s*$')
                for line in lines:
                    m = line_re.search(line)
                    if m:
                        manager_dict[m.group(2)] = f"{m.group(1).strip()} ({m.group(2)})"
    manager_dict['1'] = 'THE ARENA MASTER (1)'
    manager_dict['2'] = 'THE ARENA MASTER (2)'
    return manager_dict

def parse_team_manager_section(text):
    split_pattern = re.compile(r"(This Turn's Blood Challenges|This Turn's Challenges|This Turn's Singles Fights)", re.I)
    parts = split_pattern.split(text, maxsplit=1)
    if len(parts) < 2: return {}
    top_teams_start = text.find("Top teams by Record")
    if top_teams_start == -1: return {}
    next_section_pos = text.find(parts[1], top_teams_start)
    if next_section_pos == -1: return {}
    top_teams_text = text[top_teams_start:next_section_pos]
    team_map = {}
    line_re = re.compile(r"([^()]+)\s*\((\d+)\).*?([^()]+)\s*\((\d+)\)")
    for line in top_teams_text.split("\n"):
        m = line_re.search(line)
        if m:
            team_map[m.group(2)] = (m.group(1).strip(), m.group(3).strip(), m.group(4))
    team_map['1'] = MONSTER_TEAM
    team_map['2'] = PEASANT_TEAM
    return team_map

def find_fight_sections(text):
    sections = {}
    for idx, header in enumerate(SECTION_HEADERS):
        start = text.find(header)
        if start == -1: continue
        end = None
        for next_header in SECTION_HEADERS[idx+1:]:
            nxt = text.find(next_header, start + 1)
            if nxt != -1:
                end = nxt
                break
        if end is None: end = len(text)
        sections[header] = text[start:end]
    return sections

def extract_fights(section_text):
    # Updated Regex:
    # Changed \)\*? to \)[*+]* to allow parsing of *, +, or both following a record
    fight_re = re.compile(
        r"(?P<wname>.+?)\s+\((?P<wteamno>\d+)\)\s+\((?P<wrecord>\d+-\d+-\d+)\)[*+]*\s+"
        r"(?P<lname>.+?)\s+\((?P<lteamno>\d+)\)\s+\((?P<lrecord>\d+-\d+-\d+)\)[*+]*\s+"
        r"(?P<duration>\d+)\s*(?P<kill>KILL!)?"
    )
    fights = []
    for line in section_text.split('\n'):
        m = fight_re.search(line)
        if m: 
            fights.append(m.groupdict())
    return fights

def parse_file(filepath, manager_dict, manager_number):
    try:
        with open(filepath, "r", encoding="utf-8") as file: content = file.read()
    except UnicodeDecodeError:
        with open(filepath, "r", encoding="latin-1") as file: content = file.read()
    team_map = parse_team_manager_section(content)
    sections = find_fight_sections(content)
    parsed_fights = []
    for section, sect_text in sections.items():
        fights = extract_fights(sect_text)
        for fight in fights:
            warrior_team_info = team_map.get(fight["wteamno"], None)
            opponent_team_info = team_map.get(fight["lteamno"], None)
            if (warrior_team_info and warrior_team_info[2] == manager_number) or \
               (opponent_team_info and opponent_team_info[2] == manager_number):
                if warrior_team_info and warrior_team_info[2] == manager_number:
                    opponent_teamno = fight["lteamno"]
                    opp_team_info = team_map.get(opponent_teamno)
                    if opponent_teamno == "1":
                        opp_manager = "THE ARENA MASTER (1)"; opp_team = MONSTER_TEAM[0]
                    elif opponent_teamno == "2":
                        opp_manager = "THE ARENA MASTER (2)"; opp_team = PEASANT_TEAM[0]
                    elif opp_team_info:
                        opp_manager = manager_dict.get(opp_team_info[2], f"{opp_team_info[1]} ({opp_team_info[2]})")
                        opp_team = opp_team_info[0]
                    else: opp_manager = ""; opp_team = ""
                    warrior = fight["wname"].strip()
                    w_team = warrior_team_info[0]; manager = warrior_team_info[1]
                    w_record = fight["wrecord"]
                    opponent = fight["lname"].strip(); o_record = fight["lrecord"]
                    result = "Win"; w_team_no = fight["wteamno"] 
                else:
                    opponent_teamno = fight["wteamno"] 
                    opp_team_info = team_map.get(opponent_teamno)
                    if opponent_teamno == "1":
                        opp_manager = "THE ARENA MASTER (1)"; opp_team = MONSTER_TEAM[0]
                    elif opponent_teamno == "2":
                        opp_manager = "THE ARENA MASTER (2)"; opp_team = PEASANT_TEAM[0]
                    elif opp_team_info:
                        opp_manager = manager_dict.get(opp_team_info[2], f"{opp_team_info[1]} ({opp_team_info[2]})")
                        opp_team = opp_team_info[0]
                    else: opp_manager = ""; opp_team = ""
                    warrior = fight["lname"].strip()
                    w_team = opponent_team_info[0]; manager = opponent_team_info[1] 
                    w_record = fight["lrecord"]
                    opponent = fight["wname"].strip(); o_record = fight["wrecord"]
                    result = "Loss"; w_team_no = fight["lteamno"] 
                    
                turn_num = os.path.splitext(os.path.basename(filepath))[0]
                kill_str = fight.get("kill", "")
                parsed_fights.append({
                    "Turn": turn_num, "Section": section, "Warrior": warrior,
                    "Team": w_team, "Team No": w_team_no, "Manager": manager,
                    "W Record": w_record, "Opponent": opponent, "O Record": o_record,
                    "Opp Team": opp_team, "Opponent Manager": opp_manager,
                    "Result": result + (" KILL" if kill_str else ""), "Duration": fight["duration"],
                })
    return parsed_fights

def collect_data(dir_path, start_turn, end_turn, manager_dict, manager_number):
    files = [f for f in os.listdir(dir_path) if f.lower().endswith('.xml')]
    turn_pattern = re.compile(r'N\d+-(\d+)-\d+\.xml')
    filtered_files = []
    for fname in files:
        match = turn_pattern.match(fname)
        if match:
            turn_no = int(match.group(1))
            if start_turn <= turn_no <= end_turn:
                filtered_files.append(fname)
    all_fights = []
    for fname in sorted(filtered_files):
        fpath = os.path.join(dir_path, fname)
        fights = parse_file(fpath, manager_dict, manager_number)
        all_fights.extend(fights)
    return all_fights

def collect_all_data(dir_path, manager_dict):
    files = [f for f in os.listdir(dir_path) if f.lower().endswith('.xml')]
    turn_pattern = re.compile(r'N\d+-(\d+)-\d+\.xml')
    all_files = [fname for fname in files if turn_pattern.match(fname)]
    all_arena_fights = []
    all_turns = []
    for fname in sorted(all_files):
        match = turn_pattern.match(fname)
        if match:
            turn_no = int(match.group(1))
            all_turns.append(turn_no)
        fpath = os.path.join(dir_path, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as file: content = file.read()
        except UnicodeDecodeError:
            with open(fpath, "r", encoding="latin-1") as file: content = file.read()
        team_map = parse_team_manager_section(content)
        sections = find_fight_sections(content)
        for section, sect_text in sections.items():
            fights = extract_fights(sect_text)
            for fight in fights:
                w_teamno = fight["wteamno"]
                l_teamno = fight["lteamno"]
                w_team_info = team_map.get(w_teamno, ("Unknown", "Unknown", w_teamno))
                l_team_info = team_map.get(l_teamno, ("Unknown", "Unknown", l_teamno))
                w_manager_raw = manager_dict.get(w_team_info[2], f"{w_team_info[1]} ({w_team_info[2]})")
                l_manager_raw = manager_dict.get(l_team_info[2], f"{l_team_info[1]} ({l_team_info[2]})")
                turn_num = os.path.splitext(os.path.basename(fpath))[0]
                kill_str = fight.get("kill", "")
                duration = fight["duration"]
                # Entry for winner
                all_arena_fights.append({
                    "Turn": turn_num, "Section": section, "Warrior": fight["wname"].strip(),
                    "Team": w_team_info[0], "Team No": w_teamno, "Manager": w_manager_raw,
                    "W Record": fight["wrecord"], "Opponent": fight["lname"].strip(), "O Record": fight["lrecord"],
                    "Opp Team": l_team_info[0], "Opponent Manager": l_manager_raw,
                    "Result": "Win" + (" KILL" if kill_str else ""), "Duration": duration,
                })
                # Entry for loser
                all_arena_fights.append({
                    "Turn": turn_num, "Section": section, "Warrior": fight["lname"].strip(),
                    "Team": l_team_info[0], "Team No": l_teamno, "Manager": l_manager_raw,
                    "W Record": fight["lrecord"], "Opponent": fight["wname"].strip(), "O Record": fight["wrecord"],
                    "Opp Team": w_team_info[0], "Opponent Manager": w_manager_raw,
                    "Result": "Loss" + (" KILL" if kill_str else ""), "Duration": duration,
                })
    min_turn = min(all_turns) if all_turns else 0
    max_turn = max(all_turns) if all_turns else 0
    return all_arena_fights, min_turn, max_turn

def compute_facts(all_fights):
    facts = {}
    fights_by_turn = {}
    warrior_lifespans = {}  # key: (warrior, team, manager) -> list of lifespans, each lifespan is list of fights

    # Group fights by unique warrior key and sort by turn
    fights_by_unique_warrior = {}
    for fight in all_fights:
        key = (fight["Warrior"], fight["Team"], fight["Manager"])
        if key not in fights_by_unique_warrior:
            fights_by_unique_warrior[key] = []
        fights_by_unique_warrior[key].append(fight)

    # For each unique warrior, split into lifespans based on deaths
    for key, wfights in fights_by_unique_warrior.items():
        sorted_wfights = sorted(wfights, key=lambda x: extract_turn_number(x["Turn"]))
        current_lifespan = []
        lifespans = []
        for f in sorted_wfights:
            current_lifespan.append(f)
            if f["Result"] == "Loss KILL":
                lifespans.append(current_lifespan)
                current_lifespan = []
        if current_lifespan:
            lifespans.append(current_lifespan)
        if lifespans:
            warrior_lifespans[key] = lifespans

    # Group by turn for turn stats (using extract_turn_id)
    for fight in all_fights:
        turn_id = extract_turn_id(fight["Turn"])
        if turn_id not in fights_by_turn: fights_by_turn[turn_id] = []
        fights_by_turn[turn_id].append(fight)

    turn_stats = {}
    for turn_id, fights in fights_by_turn.items():
        w = l = k = d = 0 
        for f in fights:
            if "Win" in f["Result"]: w += 1
            if "Loss" in f["Result"]: l += 1
            if f["Result"] == "Win KILL": k += 1
            if f["Result"] == "Loss KILL": d += 1
        total = len(fights)
        win_perc = w / total if total > 0 else 0
        turn_stats[turn_id] = {"w": w, "l": l, "k": k, "d": d, "total": total, "win_perc": win_perc}

    min_fights = 5
    eligible_turns = [(t, s) for t, s in turn_stats.items() if s['total'] >= min_fights]
    
    best_turn = max(eligible_turns, key=lambda x: x[1]['win_perc'], default=(None, None))
    if best_turn[0]:
        facts['Best Turn'] = f"Turn {best_turn[0]} ({best_turn[1]['w']}-{best_turn[1]['l']}) {best_turn[1]['win_perc']*100:.0f}%"
    else: facts['Best Turn'] = "N/A (Min 5 fights)"

    worst_turn = min(eligible_turns, key=lambda x: x[1]['win_perc'], default=(None, None))
    if worst_turn[0]:
        facts['Worst Turn'] = f"Turn {worst_turn[0]} ({worst_turn[1]['w']}-{worst_turn[1]['l']}) {worst_turn[1]['win_perc']*100:.0f}%"
    else: facts['Worst Turn'] = "N/A (Min 5 fights)"

    most_kills_turn = max(turn_stats.items(), key=lambda x: x[1]['k'], default=(None, None))
    facts['Turn with Most Kills'] = f"Turn {most_kills_turn[0]} ({most_kills_turn[1]['k']} Kills)" if most_kills_turn[0] else "N/A"

    most_dead_turn = max(turn_stats.items(), key=lambda x: x[1]['d'], default=(None, None))
    facts['Turn with Most Dead'] = f"Turn {most_dead_turn[0]} ({most_dead_turn[1]['d']} Dead)" if most_dead_turn[0] else "N/A"

    def format_milestone(warrior_record_tuple):
        if warrior_record_tuple is None or warrior_record_tuple[0] is None: return "N/A (No warrior reached this milestone)"
        (warrior, team, manager), record = warrior_record_tuple
        return f"{warrior} from {team} ({manager}) ({record[0]}-{record[1]}-{record[2]})"

    # Milestones
    milestones = {50: None, 100: None, 150: None, 200: None}
    for key, lifespans in warrior_lifespans.items():
        for lifespan in lifespans:
            if len(lifespan) < 50: continue
            sorted_lifespan = sorted(lifespan, key=lambda x: extract_turn_number(x["Turn"]))
            for milestone_count in [50, 100, 150, 200]:  # CHANGED: Added 150 to this list
                if len(sorted_lifespan) >= milestone_count:
                    w = l = k = 0
                    for i in range(milestone_count):
                        f = sorted_lifespan[i]
                        if "Win" in f["Result"]: w += 1
                        if "Loss" in f["Result"]: l += 1
                        if f["Result"] == "Win KILL": k += 1
                    current_record = (w, l, k)
                    current_best = milestones[milestone_count]
                    if current_best is None or is_better_record(current_record, current_best[1]):
                        milestones[milestone_count] = (key, current_record)

    facts['Best Warrior at 50 Fights'] = format_milestone(milestones[50])
    facts['Best Warrior at 100 Fights'] = format_milestone(milestones[100])
    facts['Best Warrior at 150 Fights'] = format_milestone(milestones[150])
    facts['Best Warrior at 200 Fights'] = format_milestone(milestones[200])

    # Best at 250+
    best_record_250 = None; best_key_250 = None
    for key, lifespans in warrior_lifespans.items():
        for lifespan in lifespans:
            if len(lifespan) >= 250:
                sorted_lifespan = sorted(lifespan, key=lambda x: extract_turn_number(x["Turn"]))
                lifespan_best = None
                for i in range(249, len(sorted_lifespan)):
                    w = l = k = 0
                    for j in range(i + 1):
                        f = sorted_lifespan[j]
                        if "Win" in f["Result"]: w += 1
                        if "Loss" in f["Result"]: l += 1
                        if f["Result"] == "Win KILL": k += 1 
                    current_record = (w, l, k)
                    if lifespan_best is None or is_better_record(current_record, lifespan_best):
                        lifespan_best = current_record
                if best_record_250 is None or is_better_record(lifespan_best, best_record_250):
                    best_record_250 = lifespan_best; best_key_250 = key
    facts['Best Warrior at 250+ Fights'] = format_milestone((best_key_250, best_record_250)) if best_key_250 else "N/A"

    # Deadliest Warrior
    best_killer = (None, 0)
    for key, lifespans in warrior_lifespans.items():
        for lifespan in lifespans:
            kills = sum(1 for f in lifespan if f["Result"] == "Win KILL")
            if kills > best_killer[1]:
                best_killer = (key, kills)
    if best_killer[0]:
        (warrior, team, manager), kills = best_killer
        facts['Deadliest Warrior'] = f"{warrior} from {team} ({manager}) ({kills} Kills)"
    else:
        facts['Deadliest Warrior'] = "N/A"

    # Streaks
    longest_win = (None, 0)
    longest_loss = (None, 0)
    for key, lifespans in warrior_lifespans.items():
        for lifespan in lifespans:
            sorted_lifespan = sorted(lifespan, key=lambda x: extract_turn_number(x["Turn"]))
            cur_win = 0; max_win = 0; cur_loss = 0; max_loss = 0
            for fight in sorted_lifespan:
                if "Win" in fight["Result"]:
                    cur_win += 1; cur_loss = 0; max_win = max(max_win, cur_win)
                else: 
                    cur_loss += 1; cur_win = 0; max_loss = max(max_loss, cur_loss)
            if max_win > longest_win[1]: longest_win = (key, max_win)
            if max_loss > longest_loss[1]: longest_loss = (key, max_loss)
    
    if longest_win[0]:
        (warrior, team, manager), streak = longest_win
        facts['Warrior with Longest Winning Streak'] = f"{warrior} from {team} ({manager}) ({streak} Wins)"
    else:
        facts['Warrior with Longest Winning Streak'] = "N/A"
    
    if longest_loss[0]:
        (warrior, team, manager), streak = longest_loss
        facts['Warrior with Longest Losing Streak'] = f"{warrior} from {team} ({manager}) ({streak} Losses)"
    else:
        facts['Warrior with Longest Losing Streak'] = "N/A"
    
    return facts

def compute_arena_facts(all_fights):
    """
    Compute arena-wide achievements across the provided fight list.
    Uses per-manager-per-turn analysis for Best/Worst Turn and Turn with Most Kills/Dead.
    
    UPDATED: Calculates 'Deadliest Warrior' by scanning the W-L-K records of every 
    combatant to find the highest historical 'K' value.
    """
    # Exclude entries for Arena Master controlled warriors/teams
    # We filter this for the stats, but for 'Deadliest Warrior' we scan the raw list 
    # before filtering if we want to include everyone, or after if we want to exclude Monsters.
    # tailored to exclude Arena Master from the achievements:
    filtered_fights = [f for f in all_fights if f["Manager"] not in ['THE ARENA MASTER (1)', 'THE ARENA MASTER (2)']]

    # Start by computing the general facts we already have (for streaks/milestones)
    base_facts = compute_facts(filtered_fights)

    # --- 1. Per-Turn Analysis (Best/Worst Turn, Most Kills/Dead Turn) ---
    per_mgr_turn = {}
    for f in filtered_fights:
        turn_id = extract_turn_id(f["Turn"])
        mgr = f.get("Manager", "")
        key = (turn_id, mgr)
        if key not in per_mgr_turn:
            per_mgr_turn[key] = {"w": 0, "l": 0, "k": 0, "d": 0, "total": 0}
        res = f.get("Result", "")
        if "Win" in res:
            per_mgr_turn[key]["w"] += 1
            if "KILL" in res: per_mgr_turn[key]["k"] += 1
        elif "Loss" in res:
            per_mgr_turn[key]["l"] += 1
            if "KILL" in res: per_mgr_turn[key]["d"] += 1
        per_mgr_turn[key]["total"] += 1

    # For each (turn, manager) compute win perc where total >= 25
    eligible = []
    for (turn_id, mgr), stats in per_mgr_turn.items():
        total = stats["total"]
        if total >= 25:
            win_perc = stats["w"] / total if total > 0 else 0
            eligible.append((turn_id, mgr, stats, win_perc))

    arena_facts = {}

    # Best Turn
    if eligible:
        max_win_perc = max(eligible, key=lambda x: x[3])[3]
        best_entries = [(t, m, s) for (t, m, s, p) in eligible if abs(p - max_win_perc) < 1e-9]
        parts = []
        for turn_id, mgr, s in sorted(best_entries, key=lambda x: (extract_turn_number(x[0]), x[1])):
            parts.append(f"Turn {turn_id}: {mgr} ({s['w']}-{s['l']}-{s['k']})")
        arena_facts['Best Turn'] = {'metric': f"{max_win_perc*100:.0f}%", 'details': parts}
    else:
        arena_facts['Best Turn'] = {'metric': '', 'details': ["N/A (No manager had >=25 fights on a turn)"]}

    # Worst Turn
    if eligible:
        min_win_perc = min(eligible, key=lambda x: x[3])[3]
        worst_entries = [(t, m, s) for (t, m, s, p) in eligible if abs(p - min_win_perc) < 1e-9]
        parts = []
        for turn_id, mgr, s in sorted(worst_entries, key=lambda x: (extract_turn_number(x[0]), x[1])):
            parts.append(f"Turn {turn_id}: {mgr} ({s['w']}-{s['l']}-{s['k']})")
        arena_facts['Worst Turn'] = {'metric': f"{min_win_perc*100:.0f}%", 'details': parts}
    else:
        arena_facts['Worst Turn'] = {'metric': '', 'details': ["N/A (No manager had >=25 fights on a turn)"]}

    # Turn with Most Kills / Dead
    if per_mgr_turn:
        max_k = max(per_mgr_turn.items(), key=lambda kv: kv[1]['k'])[1]['k']
        top_k = [(turn_id, mgr, s) for (turn_id, mgr), s in per_mgr_turn.items() if s['k'] == max_k and max_k > 0]
        if top_k:
            parts = [f"Turn {t}: {m} ({s['k']} Kills)" for (t, m, s) in sorted(top_k, key=lambda x: (extract_turn_number(x[0]), x[1]))]
            arena_facts['Turn with Most Kills'] = {'metric': f"{max_k} Kills", 'details': parts}
        else:
            arena_facts['Turn with Most Kills'] = {'metric': '', 'details': ["N/A"]}

        max_d = max(per_mgr_turn.items(), key=lambda kv: kv[1]['d'])[1]['d']
        top_d = [(turn_id, mgr, s) for (turn_id, mgr), s in per_mgr_turn.items() if s['d'] == max_d and max_d > 0]
        if top_d:
            parts = [f"Turn {t}: {m} ({s['d']} Dead)" for (t, m, s) in sorted(top_d, key=lambda x: (extract_turn_number(x[0]), x[1]))]
            arena_facts['Turn with Most Dead'] = {'metric': f"{max_d} Dead", 'details': parts}
        else:
            arena_facts['Turn with Most Dead'] = {'metric': '', 'details': ["N/A"]}
    else:
        arena_facts['Turn with Most Kills'] = {'metric': '', 'details': ["N/A"]}
        arena_facts['Turn with Most Dead'] = {'metric': '', 'details': ["N/A"]}


    # --- 2. LOGIC CHANGE: Deadliest Warrior (Scan Records for Max K) ---
    max_kills_found = -1
    # Store tuples of (Warrior, Team, Manager) to handle ties
    deadliest_set = set() 

    # We iterate over filtered_fights to exclude Monsters/Arena Master from winning this award
    for fight in filtered_fights:
        # Check Warrior (Winner/Primary) Record
        w_rec = fight.get("W Record", "")
        if w_rec:
            try:
                parts = w_rec.split('-')
                if len(parts) == 3:
                    k_val = int(parts[2])
                    if k_val > max_kills_found:
                        max_kills_found = k_val
                        deadliest_set = {(fight["Warrior"], fight["Team"], fight["Manager"])}
                    elif k_val == max_kills_found:
                        deadliest_set.add((fight["Warrior"], fight["Team"], fight["Manager"]))
            except ValueError: pass
        
        # Check Opponent (Loser/Secondary) Record
        o_rec = fight.get("O Record", "")
        # Ensure Opponent is not Arena Master before checking their record for the award
        if o_rec and fight.get("Opponent Manager") not in ['THE ARENA MASTER (1)', 'THE ARENA MASTER (2)']:
            try:
                parts = o_rec.split('-')
                if len(parts) == 3:
                    k_val = int(parts[2])
                    if k_val > max_kills_found:
                        max_kills_found = k_val
                        deadliest_set = {(fight["Opponent"], fight["Opp Team"], fight["Opponent Manager"])}
                    elif k_val == max_kills_found:
                        deadliest_set.add((fight["Opponent"], fight["Opp Team"], fight["Opponent Manager"]))
            except ValueError: pass

    if max_kills_found > 0:
        details_list = []
        for w, t, m in sorted(list(deadliest_set)):
            details_list.append(f"{w} from {t} ({m})")
        arena_facts['Deadliest Warrior'] = {'metric': f"{max_kills_found} Kills", 'details': details_list}
    else:
        arena_facts['Deadliest Warrior'] = {'metric': '0 Kills', 'details': ['N/A']}


    # --- 3. Other Milestones (Streaks, etc.) from base_facts ---
    # We still use base_facts for streaks and "Best at X fights" as those require lifespan logic
    for key in ['Best Warrior at 50 Fights', 'Best Warrior at 100 Fights', 'Best Warrior at 150 Fights', 
                'Best Warrior at 200 Fights', 'Best Warrior at 250+ Fights', 
                'Warrior with Longest Winning Streak', 'Warrior with Longest Losing Streak']:
        value = base_facts.get(key, "N/A")
        if ' (' in value:
            parts = value.rsplit(' (', 1)
            details = [parts[0]]
            metric = '(' + parts[1]
        else:
            details = [value]
            metric = ''
        arena_facts[key] = {'metric': metric, 'details': details}

    return arena_facts


def get_manager_number_from_string(manager_string):
    match = re.search(r'\((\d+)\)$', manager_string)
    if match: return int(match.group(1))
    return 0 

def format_manager_name(manager_string):
    if manager_string == 'THE ARENA MASTER (1)': return 'THE MONSTERS'
    if manager_string == 'THE ARENA MASTER (2)': return 'THE PEASANT SCUM'
    return manager_string

def build_team_warrior_map(fights):
    team_warriors = {}
    for fight in fights:
        team = fight["Team"]; warrior = fight["Warrior"]
        if team not in team_warriors: team_warriors[team] = set()
        team_warriors[team].add(warrior)
    for team in team_warriors:
        team_warriors[team] = sorted(list(team_warriors[team])) 
    return team_warriors

def get_warrior_fights(warrior, team, fights):
    return [f for f in fights if f["Warrior"] == warrior and f["Team"] == team]

def get_most_recent_record(warrior_fights):
    recent = sorted(warrior_fights, key=lambda x: extract_turn_number(x["Turn"]), reverse=True)
    return recent[0].get("W Record", "") if recent else ""

def compute_last_10_record(warrior_fights):
    sorted_fights = sorted(warrior_fights, key=lambda x: extract_turn_number(x["Turn"]), reverse=True)
    last10 = sorted_fights[:10]
    w = l = k = 0
    for fight in last10:
        result = fight["Result"]
        if result == "Loss KILL": l += 1
        elif result == "Win KILL": w += 1; k += 1
        elif result.startswith("Win"): w += 1
        elif result.startswith("Loss"): l += 1
    return (w, l, k)

def compute_streak(warrior_fights):
    sorted_fights = sorted(warrior_fights, key=lambda x: extract_turn_number(x["Turn"]), reverse=True)
    if not sorted_fights: return "", 0
    last_result = "Win" if "Win" in sorted_fights[0]["Result"] else "Loss"
    count = 0
    for fight in sorted_fights:
        this_result = "Win" if "Win" in fight["Result"] else "Loss"
        if this_result == last_result: count += 1
        else: break
    return last_result, count

def compute_best_win_streak(warrior_fights):
    sorted_fights = sorted(warrior_fights, key=lambda x: extract_turn_number(x["Turn"]))
    best = current = 0
    for fight in sorted_fights:
        if "Win" in fight["Result"]:
            current += 1; best = max(best, current)
        else: current = 0
    return best

def compute_warrior_vs_manager_stats(warrior_fights):
    manager_stats = {}
    for fight in warrior_fights:
        opp_manager_raw = fight.get("Opponent Manager", "Unknown")
        if opp_manager_raw not in manager_stats:
            manager_stats[opp_manager_raw] = {"wins": 0, "losses": 0, "kills": 0}
        result = fight["Result"]
        if "Win" in result:
            manager_stats[opp_manager_raw]["wins"] += 1
            if "KILL" in result: manager_stats[opp_manager_raw]["kills"] += 1
        elif "Loss" in result: manager_stats[opp_manager_raw]["losses"] += 1
    
    stats_list = []
    for manager_raw, stats in manager_stats.items():
        display_manager = format_manager_name(manager_raw)
        stats_list.append({
            "Manager": display_manager, "Wins": stats["wins"], "Losses": stats["losses"],
            "Kills": stats["kills"], "Record": f"{stats['wins']}-{stats['losses']}-{stats['kills']}",
            "Manager_Raw": manager_raw
        })
    stats_list.sort(key=lambda x: get_manager_number_from_string(x["Manager_Raw"]), reverse=False)
    return stats_list

def compute_all_warriors_vs_manager_stats(all_fights):
    manager_stats = {}
    for fight in all_fights:
        opp_manager_raw = fight.get("Opponent Manager", "Unknown")
        if opp_manager_raw not in manager_stats:
            manager_stats[opp_manager_raw] = {"wins": 0, "losses": 0, "kills": 0, "total_fights": 0}
        manager_stats[opp_manager_raw]["total_fights"] += 1
        result = fight["Result"]
        if "Win" in result:
            manager_stats[opp_manager_raw]["wins"] += 1
            if "KILL" in result: manager_stats[opp_manager_raw]["kills"] += 1
        elif "Loss" in result: manager_stats[opp_manager_raw]["losses"] += 1
    
    stats_list = []
    for manager_raw, stats in manager_stats.items():
        win_pct = (stats["wins"] / stats["total_fights"] * 100) if stats["total_fights"] > 0 else 0
        display_manager = format_manager_name(manager_raw)
        stats_list.append({
            "Manager": display_manager, "Wins": stats["wins"], "Losses": stats["losses"],
            "Kills": stats["kills"], "Total Fights": stats["total_fights"],
            "Win %": f"{win_pct:.0f}%", "Record": f"{stats['wins']}-{stats['losses']}-{stats['kills']}",
            "Manager_Raw": manager_raw
        })
    stats_list.sort(key=lambda x: get_manager_number_from_string(x["Manager_Raw"]), reverse=False)
    return stats_list

# --- RETIRED WARRIORS FUNCTIONS ---

def get_retired_warriors_info(dir_path, start_turn, end_turn, manager_dict):
    """
    Search all newsletters for 'Retiring this turn' section and extract retired warriors.
    Returns a list of retired warriors with their information.
    
    Returns list of dictionaries with:
    - Turn Retired (turn number)
    - Warrior (name)
    - Final Record (W-L-K)
    - Team Name (with team number)
    - Manager Name
    """
    retired_info = []
    
    # Get all XML files in the directory
    files = [f for f in os.listdir(dir_path) if f.lower().endswith('.xml')]
    turn_pattern = re.compile(r'N\d+-(\d+)-\d+\.xml')
    
    for fname in files:
        match = turn_pattern.match(fname)
        if not match:
            continue
            
        turn_no = int(match.group(1))
        if not (start_turn <= turn_no <= end_turn):
            continue
            
        fpath = os.path.join(dir_path, fname)
        
        try:
            with open(fpath, "r", encoding="utf-8") as file:
                content = file.read()
        except UnicodeDecodeError:
            with open(fpath, "r", encoding="latin-1") as file:
                content = file.read()
        
        # Look for "Retiring this turn" section
        retire_section_headers = [
            "Retiring this turn",
            "Retiring This Turn",
            "RETIRING THIS TURN"
        ]
        
        retire_start = -1
        retire_header = None
        
        for header in retire_section_headers:
            retire_start = content.find(header)
            if retire_start != -1:
                retire_header = header
                break
        
        if retire_start == -1:
            continue  # No retirement section in this file
            
        # Find the end of the retirement section (next section or end of file)
        next_sections = [
            "New Warriors this turn",
            "New Warriors This Turn",
            "This turn's Blood Challenges",
            "This turn's Challenges",
            "This turn's Singles Fights",
            "This turn's Random Fights",
            "This turn's Monster Fights",
            "This turn's Team Fight List"
        ]
        
        retire_end = len(content)
        for section in next_sections:
            section_start = content.find(section, retire_start + len(retire_header))
            if section_start != -1 and section_start < retire_end:
                retire_end = section_start
        
        # Extract the retirement section text
        retire_text = content[retire_start:retire_end]
        
        # Parse team/manager mapping from the file
        team_map = parse_team_manager_section(content)
        
        # Regex pattern to match retired warriors
        # Format: Warrior Name (Team#) (W-L-K)
        retire_pattern = re.compile(
            r"(?P<warrior>.+?)\s+\((?P<team_no>\d+)\)\s+\((?P<record>\d+-\d+-\d+)\)"
        )
        
        for line in retire_text.split('\n'):
            m = retire_pattern.search(line)
            if m:
                warrior = m.group("warrior").strip()
                team_no = m.group("team_no")
                final_record = m.group("record")
                
                # Get team and manager info from team_map
                team_info = team_map.get(team_no)
                if team_info:
                    team_name = team_info[0]
                    manager_raw = manager_dict.get(team_info[2], f"{team_info[1]} ({team_info[2]})")
                    manager_name = format_manager_name(manager_raw)
                    team_display = f"{team_name} ({team_no})"
                    
                    retired_info.append({
                        "Turn Retired": turn_no,
                        "Warrior": warrior,
                        "Final Record": final_record,
                        "Team Name": team_display,
                        "Manager Name": manager_name
                    })
    
    # Sort by turn retired (most recent first), then by warrior name
    retired_info.sort(key=lambda x: (x["Turn Retired"], x["Warrior"]), reverse=True)
    
    return retired_info

# --- SPLASH SCREEN ---

def show_loading_splash(root):
    splash = tk.Toplevel(root)
    splash.title("Loading Battle Data")
    splash.config(bg="#000000") 
    splash.overrideredirect(True) 
    
    window_width = 1680; window_height = 950
    screen_width = root.winfo_screenwidth(); screen_height = root.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    splash.geometry(f'{window_width}x{window_height}+{x}+{y}')
    
    # Create thin layered ornate border frames - using place for complete border
    # Outer border layer (darkest) - 10px all around
    outer_border = tk.Frame(splash, bg=BORDER_COLOR_DARKEST)
    outer_border.place(x=0, y=0, relwidth=1, relheight=1)
    
    # Middle border layer (dark) - 5px all around
    middle_border = tk.Frame(outer_border, bg=BORDER_COLOR_DARK)
    middle_border.place(x=5, y=5, relwidth=1, relheight=1, width=-10, height=-10)
    
    # Inner content frame (black background) - 5px all around
    border_frame = tk.Frame(middle_border, bg="#000000")
    border_frame.place(x=5, y=5, relwidth=1, relheight=1, width=-10, height=-10)

    blood_red = "#8a0303"
    title_img_filename = 'BPWarLedger.jpg'
    try:
        title_img_raw = Image.open(title_img_filename).resize((850, 240), Image.Resampling.LANCZOS)
        title_img = ImageTk.PhotoImage(title_img_raw)
        title_label = tk.Label(splash, image=title_img, bg="#000000")
        title_label.image = title_img 
        title_label.pack(pady=(25, 5)) 
    except Exception as e:
        print(f"Error loading title image: {e}")
        tk.Label(splash, text="Bloodpit War Ledger", fg=blood_red, bg="#000000", font=('Garamond', 40, 'bold')).pack(pady=(35, 15))

    img_filename = 'image_4ce5fd.jpg' # Use the previously known image name or a default
    try:
        img_raw = Image.open(img_filename).resize((775, 550), Image.Resampling.LANCZOS)
        img = ImageTk.PhotoImage(img_raw)
        img_label = tk.Label(splash, image=img, bg="#000000")
        img_label.image = img 
        img_label.pack(pady=(5, 5), padx=10) 
    except Exception as e:
        print(f"Error loading image: {e}")
        tk.Label(splash, text="[Image Not Found]", fg="#ff5555", bg="#000000", font=('Garamond', 14)).pack(pady=(50, 50), padx=20)

    loading_messages = ["Sourcing fresh prey......", "Sharpening blades......", "Collecting Blood......", "Notifying Next of Kin....."]
    text_var = tk.StringVar(value=loading_messages[0])
    tk.Label(splash, textvariable=text_var, fg=blood_red, bg="#000000", font=('Garamond', 28)).pack(pady=10)
    
    current_index = 0
    def animate_text():
        nonlocal current_index
        current_index = (current_index + 1) % len(loading_messages)
        text_var.set(loading_messages[current_index])
        splash._after_id = splash.after(2000, animate_text)
        
    animate_text()
    root.update_idletasks()
    root.update()
    return splash

# --- MAIN GUI CLASS ---

class WarriorGUI(tk.Tk):
    
    def __init__(self, team_warriors, fights, start_turn, end_turn, facts, manager_name, living_warriors, title_font_tuple, all_arena_fights, all_min_turn, all_max_turn, dir_path, manager_dict): 
        super().__init__()
        
        # NOTE: Keeping a consistent background color for padding/fallbacks.
        self.PARCHMENT_COLOR = "#d2b48c" 
        self.title_font_tuple = title_font_tuple 
        self.background_image_ref = None # Will hold the ImageTk.PhotoImage for parchment.jpg

        # --- Load Background Image (parchment.jpg) ---
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight() 
        
        # Set the window to a fixed size and centered, instead of maximized/full screen.
        x = (screen_width // 2) - (DEFAULT_WINDOW_WIDTH // 2)
        y = (screen_height // 2) - (DEFAULT_WINDOW_HEIGHT // 2)
        self.geometry(f"{DEFAULT_WINDOW_WIDTH}x{DEFAULT_WINDOW_HEIGHT}+{x}+{y}")
        target_width = DEFAULT_WINDOW_WIDTH 
        target_height = DEFAULT_WINDOW_HEIGHT
        
        try:
            # Load and resize 'parchment.jpg'
            parchment_img_raw = Image.open('parchment.jpg')
            self.background_image_ref = ImageTk.PhotoImage(parchment_img_raw.resize((target_width, target_height), Image.Resampling.LANCZOS))
        except FileNotFoundError:
            print("Warning: 'parchment.jpg' not found. Falling back to simple color.")
        except Exception as e:
            print(f"Error loading background image: {e}")
        # -----------------------------------------------------------

        # APPLY STYLES (Uses self.PARCHMENT_COLOR)
        self.setup_styles()
        
        # --- Load BLANK Icon Placeholder ---
        self.blank_icon = None
        try:
            # Create a transparent 30x30 image
            blank_img_raw = Image.new('RGBA', (30, 30), (255, 255, 255, 0)) 
            self.blank_icon = ImageTk.PhotoImage(blank_img_raw)
        except Exception as e:
            print(f"Error creating blank icon: {e}")
        
        # --- Load RIP Icon (SIZE INCREASED TO 30x30) ---
        self.rip_icon = None
        try:
            # Load and resize the image
            rip_img_raw = Image.open('RIP.png').resize((30, 30), Image.Resampling.LANCZOS)
            self.rip_icon = ImageTk.PhotoImage(rip_img_raw)
        except FileNotFoundError:
            print("Warning: RIP.png not found. Deceased warriors will not show an icon.")
        except Exception as e:
            print(f"Error loading RIP.png: {e}")
        # --- Load BeerMug Icon (SIZE 30x30) ---
        self.beer_icon = None
        try:
            beer_img_raw = Image.open('BeerMug.png').resize((30, 30), Image.Resampling.LANCZOS)
            self.beer_icon = ImageTk.PhotoImage(beer_img_raw)
        except FileNotFoundError:
            print("Warning: BeerMug.png not found. Retired warriors will not show an icon.")
        except Exception as e:
            print(f"Error loading BeerMug.png: {e}")

        # --- Compute Warrior Status (living/dead/retired) ---
        self.warrior_status = {}
        if fights:  # self.all_fights_unfiltered = fights (from init params)
            # Manager's most recent active turn (handles skipped turns)
            max_manager_turn = max(extract_turn_number(f["Turn"]) for f in fights) if fights else 0
            
            # Find each warrior's most recent fight
            warrior_last_fights = {}
            for fight in fights:
                key = (fight["Warrior"], fight["Team"])
                turn_num = extract_turn_number(fight["Turn"])
                if key not in warrior_last_fights or turn_num > warrior_last_fights[key][0]:
                    warrior_last_fights[key] = (turn_num, fight["Result"])
            
            # Assign status based on last fight
            for key, (last_turn, last_result) in warrior_last_fights.items():
                if "Loss KILL" in last_result:
                    self.warrior_status[key] = 'dead'
                else:
                    if last_turn < max_manager_turn:
                        self.warrior_status[key] = 'retired'
                    else:
                        self.warrior_status[key] = 'living'

        # Update living_warriors to only 'living' (exclude dead and retired)
        self.living_warriors = {k for k, s in self.warrior_status.items() if s == 'living'}  # k is (warrior, team)
        
        self.all_fights_unfiltered = fights
        self.all_arena_fights = all_arena_fights
        self.all_min_turn = all_min_turn
        self.all_max_turn = all_max_turn
        self.end_turn = end_turn
        self.dir_path = dir_path
        self.manager_dict = manager_dict
        
        self.is_living_only = tk.BooleanVar(value=False)
        self.is_monster_fodder_filtered = tk.BooleanVar(value=False) 
        self.is_all_warriors_vs_all_managers = tk.BooleanVar(value=False)
        self.all_warriors_manager_stats_data = [] 
        self.retired_warriors_info = get_retired_warriors_info(dir_path, start_turn, end_turn, manager_dict)

        self.current_fights = self.all_fights_unfiltered
        self.current_team_warriors = team_warriors 
        
        self.current_warrior = None
        self.start_turn = start_turn
        self.facts = facts 
        self.manager_name = manager_name 
        
        self.title("Warrior Fight History")
        # Set window to fullscreen
        self.attributes('-fullscreen', False)

        # Add keybinding to exit fullscreen with Escape key
        self.bind('<Escape>', lambda e: self.attributes('-fullscreen', False))
        
        # --- Use PARCHMENT_COLOR and Background Image ---
        self.config(bg=self.PARCHMENT_COLOR) 
        
        # Create a container label for the background image or fallback color
        self.background_label = tk.Label(self, bg=self.PARCHMENT_COLOR)
        if self.background_image_ref:
            self.background_label.config(image=self.background_image_ref)
            self.background_label.image = self.background_image_ref # Keep reference
            
        # Use place to cover the whole window as the base layer
        self.background_label.place(x=0, y=0, relwidth=1, relheight=1)
        # ---------------------------------------------------------


        # --- NEW: Build the Header/Title Bar ---
        self.header_frame = self.build_header()
        # Pack the header with MORE margin to show more of the background
        self.header_frame.pack(fill=tk.X, padx=30, pady=(30, 0)) 

        # --- LAYOUT CHANGE: PanedWindow for Resizing ---
        self.main_pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        # Pack the main pane with MORE margins to show more of the background
        self.main_pane.pack(fill=tk.BOTH, expand=True, padx=30, pady=(10, 30)) 

        # 1. Build Left Side (Tree) - Added to Pane inside the function
        self.build_warrior_tree(team_warriors)

        # 2. Build Right Side (Tabs)
        self.right_frame = tk.Frame(self.main_pane, bg=self.PARCHMENT_COLOR)
        # Add right frame to the pane (weight=4 means it takes up more space by default)
        self.main_pane.add(self.right_frame, weight=4)
        
        # Create custom scroll tab notebook
        self.create_scroll_notebook(self.right_frame) 
        
        self.build_fight_history_tab()
        self.build_manager_stats_tab()
        self.build_all_warriors_stats_tab() 
        self.build_facts_tab()
        # NEW: build arena achievements tab
        self.build_arena_tab()
        # NEW: build retired warriors tab
        self.build_retired_tab()
        # NEW: build Monster Slayers tab
        self.build_monster_killers_tab()


    def create_scroll_notebook(self, parent):
        """Create a custom notebook with scroll-like tabs using PNG images"""
        # Load and resize scroll images for better tab sizing
        try:
            # Load original images with PIL for better resizing
            rolled_pil = Image.open("scroll_rolled.png")
            unrolled_pil = Image.open("scroll_unrolled.png")
            
            # Resize for tabs - make them proportional and tab-appropriate
            tab_width = 230
            tab_height = 90
            
            self.scroll_rolled_img = ImageTk.PhotoImage(rolled_pil.resize((tab_width, tab_height), Image.Resampling.LANCZOS))
            self.scroll_unrolled_img = ImageTk.PhotoImage(unrolled_pil.resize((tab_width, tab_height), Image.Resampling.LANCZOS))
            
            print(f"Scroll images loaded and resized to {tab_width}x{tab_height}")
            
        except Exception as e:
            print(f"Error loading scroll images: {e}")
            # Fallback to regular notebook if images can't be loaded
            self.create_fallback_notebook(parent)
            return
            
        # Create main container
        self.notebook_frame = tk.Frame(parent, bg=self.PARCHMENT_COLOR)
        self.notebook_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tab bar
        self.tab_bar = tk.Frame(self.notebook_frame, bg=self.PARCHMENT_COLOR)
        self.tab_bar.pack(fill=tk.X, pady=(0, 5))
        
        # Create content area
        self.content_frame = tk.Frame(self.notebook_frame, bg=self.PARCHMENT_COLOR, 
                                     relief=tk.RAISED, borderwidth=2)
        self.content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Tab data
        self.tabs = {}
        self.current_tab = None
        
        # Create tabs
        self.create_scroll_tab("Fight History")
        self.create_scroll_tab("Warrior Rivalries")
        self.create_scroll_tab("Manager Rivalries")
        self.create_scroll_tab("Manager Achievements")
        self.create_scroll_tab("Arena Achievements")
        self.create_scroll_tab("Shady Pines")
        self.create_scroll_tab("Monster Slayers")
        
        # Set first tab as active
        if self.tabs:
            first_tab_name = list(self.tabs.keys())[0]
            self.show_scroll_tab(first_tab_name)


    def create_scroll_tab(self, name):
        """Create a single scroll tab with improved styling"""
        # Create tab button with better styling and text contrast
        tab_btn = tk.Button(self.tab_bar, 
                           image=self.scroll_rolled_img,
                           text=name,
                           compound=tk.CENTER,
                           font=("Garamond", 12, "bold", "italic"),
                           fg="#4a3520",  # Dark brown for rolled state
                           bg=self.PARCHMENT_COLOR,
                           activebackground=self.PARCHMENT_COLOR,
                           borderwidth=0,
                           highlightthickness=0,
                           relief=tk.FLAT,
                           padx=5, pady=2)
        
        # Store tab data
        self.tabs[name] = {
            'button': tab_btn,
            'frame': None,
            'is_active': False
        }
        
        # Configure button command
        tab_btn.config(command=lambda n=name: self.show_scroll_tab(n))
        tab_btn.pack(side=tk.LEFT, padx=1, pady=2)
        
        # Create content frame for this tab
        self.tabs[name]['frame'] = tk.Frame(self.content_frame, bg=self.PARCHMENT_COLOR)
        
        # Store reference to the content frames
        if name == "Fight History":
            self.fight_history_tab = self.tabs[name]['frame']
        elif name == "Warrior Rivalries":
            self.manager_stats_tab = self.tabs[name]['frame']
        elif name == "Manager Rivalries":
            self.all_warriors_stats_tab = self.tabs[name]['frame']
        elif name == "Manager Achievements":
            self.facts_tab = self.tabs[name]['frame']
        elif name == "Arena Achievements":
            self.arena_tab = self.tabs[name]['frame']
        elif name == "Shady Pines":
            self.retired_tab = self.tabs[name]['frame']
        elif name == "Monster Slayers":
            self.monster_killers_tab = self.tabs[name]['frame']


    def show_scroll_tab(self, name):
        """Show the selected tab and update scroll images"""
        # Hide all tabs and set to rolled state
        for tab_name, tab_data in self.tabs.items():
            tab_data['frame'].pack_forget()
            tab_data['is_active'] = False
            tab_data['button'].config(image=self.scroll_rolled_img)
            tab_data['button'].config(fg="#4a3520")  # Darker text for rolled state
        
        # Show selected tab and set to unrolled state
        self.tabs[name]['frame'].pack(fill=tk.BOTH, expand=True)
        self.tabs[name]['is_active'] = True
        self.tabs[name]['button'].config(image=self.scroll_unrolled_img)
        self.tabs[name]['button'].config(fg="#1a0f08")  # Darker text for unrolled state
        
        self.current_tab = name


    def create_fallback_notebook(self, parent):
        """Fallback to regular notebook if images fail to load"""
        print("Using fallback notebook - scroll images not loaded")
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create regular tabs
        self.fight_history_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.fight_history_tab, text="Fight History")
        
        self.manager_stats_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.manager_stats_tab, text="Warrior Rivalries")
        
        self.all_warriors_stats_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.all_warriors_stats_tab, text="Manager Rivalries")
        
        self.facts_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.facts_tab, text="Manager Achievements")
        
        self.arena_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.arena_tab, text="Arena Achievements")
        
        self.retired_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.retired_tab, text="Shady Pines")
        
        self.monster_killers_tab = tk.Frame(self.notebook, bg=self.PARCHMENT_COLOR)
        self.notebook.add(self.monster_killers_tab, text="Monster Slayers")


    def setup_styles(self):
        style = ttk.Style()
        try: style.theme_use('clam')
        except: pass

        # Use self.PARCHMENT_COLOR for overall background
        style.configure(".", background=self.PARCHMENT_COLOR, foreground=THEME_COLOR_TEXT, font=THEME_FONT_MAIN)
        
        style.configure("TNotebook", background=self.PARCHMENT_COLOR, borderwidth=0)
        
        # SCROLL-LIKE TAB STYLING - Authentic parchment scroll appearance
        # Inactive tabs (rolled up scroll) - weathered, dark parchment
        style.configure("TNotebook.Tab", 
                       padding=[14, 4, 14, 6], 
                       font=("Garamond", 12, "bold"), 
                       background="#4a3520",
                       foreground="#1a1008",
                       borderwidth=2,
                       relief="sunken",
                       darkcolor="#2a1810",
                       lightcolor="#6a5535")
        
        # Active tab (unfurled scroll) - bright, pristine parchment with gold accents
        style.map("TNotebook.Tab", 
                 background=[("selected", "#f8f0e0"), 
                           ("!selected", "#4a3520")],
                 foreground=[("selected", "#0a0500"), 
                           ("!selected", "#2a1810")],
                 borderwidth=[("selected", 4), ("!selected", 2)],
                 relief=[("selected", "raised"), ("!selected", "sunken")],
                 padding=[("selected", [32, 18, 32, 14]), 
                         ("!selected", [14, 4, 14, 6])],
                 expand=[("selected", [1, 1, 1, 0]), 
                        ("!selected", [0, 0, 0, 0])],
                 shiftrelief=[("selected", 2), ("!selected", 0)],
                 darkcolor=[("selected", "#b8a070"), ("!selected", "#1a1008")],
                 lightcolor=[("selected", "#ffffff"), ("!selected", "#5a4525")])

        # Use PARCHMENT_COLOR for Treeview to blend with background
        # style.configure("Treeview", background=self.PARCHMENT_COLOR, fieldbackground=self.PARCHMENT_COLOR, foreground=THEME_COLOR_TEXT, rowheight=30, borderwidth=0, font=THEME_FONT_MAIN)
        # style.configure("Treeview.Heading", background=THEME_COLOR_ACCENT, foreground="white", font=THEME_FONT_BOLD, relief="flat")
        # style.map("Treeview.Heading", background=[('active', '#600000')])
        style = ttk.Style()
        style.configure('Treeview', background='white', fieldbackground='white')
        style.map('Treeview', background=[('selected', '#b03060')])  # just for selected rows

        # Crucial: map tag backgrounds properly
        style.configure('Treeview.Heading', background='#d2b48c', foreground='#4e3825')
        
    def build_header(self):
        # Frame for the entire header, using the accent color (Blood Red)
        header_frame = tk.Frame(self, bg=THEME_COLOR_ACCENT, height=60)
        
        # Inner frame for padding and structure
        inner_frame = tk.Frame(header_frame, bg=THEME_COLOR_ACCENT)
        inner_frame.pack(fill=tk.BOTH, padx=10, pady=5)
        # Configure columns for title (left), ESC hint (center), and manager name (right)
        inner_frame.grid_columnconfigure(0, weight=1) 
        inner_frame.grid_columnconfigure(1, weight=0)
        inner_frame.grid_columnconfigure(2, weight=0) 

        # Main Title (Thematic) - Using Castellar
        title_label = tk.Label(inner_frame, 
                               text="THE BLOODPIT WAR LEDGER", 
                               font=self.title_font_tuple, 
                               fg="white", 
                               bg=THEME_COLOR_ACCENT)
        title_label.grid(row=0, column=0, sticky="w", padx=(10, 0))

        # ESC key hint (centered)
        esc_hint_label = tk.Label(inner_frame, 
                              text="Press ESC to exit fullscreen", 
                              font=("Garamond", 12, "italic"),
                              fg="#ffcccc",  # Light red/pink color
                              bg=THEME_COLOR_ACCENT)
        esc_hint_label.grid(row=0, column=1, padx=20)

        # Manager Name Display
        manager_label = tk.Label(inner_frame, 
                                 text=f"MANAGER: {self.manager_name}", 
                                 font=("Garamond", 16, "bold"),
                                 fg="white", 
                                 bg=THEME_COLOR_ACCENT)
        manager_label.grid(row=0, column=1, sticky="e", padx=(0, 10))
        
        return header_frame 

    def get_warriors_for_tree(self, fights, living_filter=False):
        warriors_to_include = self.living_warriors if living_filter else {(f['Warrior'], f['Team']) for f in fights}
        team_warriors = {}
        for fight in fights:
            warrior = fight["Warrior"]
            team = fight["Team"]
            if (warrior, team) in warriors_to_include:
                if team not in team_warriors: team_warriors[team] = set()
                team_warriors[team].add(warrior)
        for team in team_warriors: team_warriors[team] = sorted(list(team_warriors[team]))
        return {k:v for k,v in team_warriors.items() if v}

    def filter_fights(self, fights, warriors_set):
        # Deprecated by apply_filters but remains for simplicity where used.
        return [f for f in fights if f['Warrior'] == 'THE ARENA MASTER' or f['Warrior'] in warriors_set]

    def build_warrior_tree(self, team_warriors):
        # Create the frame for the tree, and add it to the PanedWindow 
        self.tree_frame = tk.Frame(self.main_pane, bg=self.PARCHMENT_COLOR)
        self.main_pane.add(self.tree_frame, weight=1) 
        
        # New frame to hold the filter checkboxes
        filter_frame = tk.Frame(self.tree_frame, bg=self.PARCHMENT_COLOR)
        
        # Use GRID for alignment
        filter_frame.columnconfigure(0, weight=1)
        filter_frame.pack(fill=tk.X, pady=(0, 5), padx=5)

        # Existing "Living Warriors only" checkbox 
        chk_living = tk.Checkbutton(filter_frame, text="Living Warriors only", variable=self.is_living_only, 
                                     command=self.apply_filters, font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR)
        chk_living.grid(row=0, column=0, sticky="w") 
        
        # New checkbox for Monster Fodder filter
        chk_fodder = tk.Checkbutton(filter_frame, text="Filter Monster/Fodder Fights", variable=self.is_monster_fodder_filtered, 
                                     command=self.apply_filters, font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR)
        chk_fodder.grid(row=1, column=0, sticky="w") 
        
        # Container for Tree + Scrollbar
        tree_container = tk.Frame(self.tree_frame, bg=self.PARCHMENT_COLOR)
        tree_container.pack(fill=tk.BOTH, expand=True)

        # Scrollbar
        self.tree_scroll = ttk.Scrollbar(tree_container, orient="vertical")
        self.tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Treeview (linked to scrollbar)
        self.tree = ttk.Treeview(tree_container, yscrollcommand=self.tree_scroll.set) 
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Configure Scrollbar command
        self.tree_scroll.config(command=self.tree.yview)

        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.repopulate_treeview(team_warriors)

    # In WarriorGUI.repopulate_treeview
    def repopulate_treeview(self, team_warriors):
        self.tree.delete(*self.tree.get_children())
        
        team_name_to_number = {}
        for fight in self.all_fights_unfiltered: 
            team_name_to_number[fight["Team"]] = int(fight["Team No"])
        
        team_names = list(team_warriors.keys())
        sorted_teams = sorted(team_names, key=lambda tn: team_name_to_number.get(tn, float('inf')))
        
        self.tree.tag_configure('manager_tag', font=THEME_FONT_HEADER)
        manager_item_id = self.tree.insert('', 'end', text=self.manager_name, tags=('manager_tag',))
        
        for team in sorted_teams:
            team_id = self.tree.insert(manager_item_id, 'end', text=team)
            for warrior in team_warriors[team]:
                # Insert warrior with/without image
                status = self.warrior_status.get((warrior, team), 'living')  # Default to living if unknown
                if status == 'dead' and self.rip_icon:
                    icon_to_use = self.rip_icon
                elif status == 'retired' and self.beer_icon:
                    icon_to_use = self.beer_icon
                elif status == 'living' and self.blank_icon:
                    icon_to_use = self.blank_icon
                else:
                    icon_to_use = ""
                
                self.tree.insert(team_id, 'end', text=warrior, image=icon_to_use)
                
        self.tree.item(manager_item_id, open=True)

    # REPLACED: toggle_living_warriors replaced by comprehensive apply_filters
    def apply_filters(self):
        # 1. Start with all fights for the manager
        filtered_fights = self.all_fights_unfiltered[:]

        # 2. Apply Monster/Fodder Filter – only remove “true fodder” deaths
        if self.is_monster_fodder_filtered.get():
            # Pre-compute how many fights each of our warriors has in the whole data set
            warrior_total_fights = {}
            for f in self.all_fights_unfiltered:
                key = (f["Warrior"], f["Team"])
                warrior_total_fights[key] = warrior_total_fights.get(key, 0) + 1

            real_fights = []
            for fight in filtered_fights:
                # Is this a fight against monsters / peasant scum?
                opp_manager_raw = fight.get("Opponent Manager", "")
                is_monster_fight = opp_manager_raw in [
                    'THE ARENA MASTER (1)',   # Monsters
                    'THE ARENA MASTER (2)'    # Peasant Scum
                ]

                if not is_monster_fight:
                    # Not a monster fight → always keep it
                    real_fights.append(fight)
                    continue

                # It is a monster fight → decide whether it is “fodder”
                warrior_key = (fight["Warrior"], fight["Team"])
                total_fights = warrior_total_fights.get(warrior_key, 0)

                # If the warrior wins or survives → definitely keep the fight
                if "Win" in fight["Result"]:
                    real_fights.append(fight)
                    continue

                # If the warrior dies (Loss KILL) but has already fought >2 times → keep it
                if fight["Result"] == "Loss KILL" and total_fights > 2:
                    real_fights.append(fight)
                    continue

                # Otherwise it is true fodder (died on his 1st or 2nd fight) → drop it
                # (we simply do not append it)

            filtered_fights = real_fights

        # 3. Apply Living Warriors Filter
        if self.is_living_only.get():
            living_warrior_tuples = self.living_warriors
            fights_by_living_warriors = [f for f in filtered_fights if (f['Warrior'], f['Team']) in living_warrior_tuples]
            filtered_fights = fights_by_living_warriors

        # 4. Update state and GUI
        self.current_fights = filtered_fights
        
        # Get the warriors that remain after the current fight filter. The living_filter flag 
        # passed here is only for the *icon* logic in get_warriors_for_tree.
        self.current_team_warriors = self.get_warriors_for_tree(self.current_fights, living_filter=self.is_living_only.get())
        
        self.repopulate_treeview(self.current_team_warriors)
        self.current_warrior = None
        self.clear_warrior_tabs()
        # Reset All Warriors VS Managers tab display if it's not currently overridden
        if not self.is_all_warriors_vs_all_managers.get():
            self.populate_all_warriors_stats()

    def clear_warrior_tabs(self):
        fields = ["Warrior Name", "Current Record", "Team Name", "Last 10", "Current Streak", "Best Win Streak"]
        for field in fields:
            if field in self.info_labels: self.info_labels[field].config(text="")
        for row in self.fight_table.get_children(): self.fight_table.delete(row)
        self.manager_warrior_label.config(text="")
        for row in self.manager_stats_table.get_children(): self.manager_stats_table.delete(row)

    def on_select(self, event):
        item = self.tree.selection()
        if not item: return
        item = item[0]
        warrior = self.tree.item(item)['text']
        parent_id = self.tree.parent(item)
        is_warrior = bool(parent_id and self.tree.parent(parent_id))

        if is_warrior:
            team = self.tree.item(parent_id)['text']
            warrior_fights = get_warrior_fights(warrior, team, self.current_fights) 
            if not warrior_fights:
                self.clear_warrior_tabs(); return
            self.current_warrior = warrior
            
            current_record = get_most_recent_record(warrior_fights)
            w, l, k = compute_last_10_record(warrior_fights)
            streak_type, streak_len = compute_streak(warrior_fights)
            best_win_streak = compute_best_win_streak(warrior_fights)
            fight = sorted(warrior_fights, key=lambda x: extract_turn_number(x["Turn"]), reverse=True)[0]
            
            self.info_labels["Warrior Name"].config(text=warrior)
            self.info_labels["Current Record"].config(text=current_record)
            self.info_labels["Team Name"].config(text=fight["Team"])
            self.info_labels["Last 10"].config(text=f"{w}-{l}-{k}")
            self.info_labels["Current Streak"].config(text=f"{streak_type}-{streak_len}")
            self.info_labels["Best Win Streak"].config(text=str(best_win_streak))
            
            for row in self.fight_table.get_children(): self.fight_table.delete(row)
            
            # Apply striping
            self.fight_table.tag_configure('oddrow', background='#f9f9f9')
            self.fight_table.tag_configure('evenrow', background='white')
            self.fight_table.tag_configure("dead", foreground="red")
            self.fight_table.tag_configure("kill", foreground="blue")

            sorted_history = sorted(warrior_fights, key=lambda x: extract_turn_number(x["Turn"]), reverse=True)
            for i, fight in enumerate(sorted_history):
                row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                turn_display = str(extract_turn_number(fight["Turn"]))
                
                res_tag = ""
                if fight["Result"] == "Loss KILL":
                    result_disp = "Dead"; res_tag = "dead"
                elif fight["Result"] == "Win KILL":
                    result_disp = "Kill"; res_tag = "kill"
                elif fight["Result"].startswith("Win"): result_disp = "Win"
                elif fight["Result"].startswith("Loss"): result_disp = "Loss"
                else: result_disp = fight["Result"]

                section_display = SECTION_DISPLAY_MAP.get(fight["Section"], fight["Section"].replace("This Turn's ", ""))
                opp_manager_display = format_manager_name(fight.get("Opponent Manager", ""))
                
                tags_to_use = (row_tag, res_tag) if res_tag else (row_tag,)
                
                self.fight_table.insert('', 'end', values=(
                    turn_display, fight["W Record"], section_display, fight["Opponent"],
                    opp_manager_display, fight["O Record"], fight["Opp Team"],
                    result_disp, fight["Duration"]), tags=tags_to_use)
            
            self.update_manager_stats_tab(warrior, warrior_fights)
        else:
            self.clear_warrior_tabs()
            
    def on_all_warriors_manager_double_click(self, event):
        """
        Event handler when the user double-clicks a row in the All Warriors vs Managers table.
        We detect the clicked row and open a filtered results window for that manager.
        """
        # Identify the row under the mouse pointer
        rowid = self.all_warriors_stats_table.identify_row(event.y)
        if not rowid:
            return

        # The row's iid was set to the Manager_Raw value in populate_all_warriors_stats
        manager_raw = rowid
        # Open the new results window showing only fights where Opponent Manager == manager_raw
        self.open_manager_results_window(manager_raw)

    def open_manager_results_window(self, manager_raw):
        filtered_fights = [f for f in self.all_fights_unfiltered if f.get("Opponent Manager", "") == manager_raw]

        if not filtered_fights:
            temp = tk.Toplevel(self)
            temp.withdraw()
            messagebox.showinfo("No Fights", f"No fights found against manager: {format_manager_name(manager_raw)}")
            temp.destroy()
            return

        team_warriors = build_team_warrior_map(filtered_fights)
        facts_filtered = compute_facts(filtered_fights)

        combined_stats = compute_all_warriors_vs_manager_stats(filtered_fights)
        stats_row = combined_stats[0] if combined_stats else {
            "Manager": format_manager_name(manager_raw),
            "Total Fights": 0,
            "Wins": 0,
            "Losses": 0,
            "Kills": 0,
            "Record": "0 - 0"
        }

        win = tk.Toplevel(self)
        win.title(f"{self.manager_name} vs {format_manager_name(manager_raw)}")

        try:
            width = DEFAULT_WINDOW_WIDTH
            height = DEFAULT_WINDOW_HEIGHT
            screen_w = win.winfo_screenwidth()
            screen_h = win.winfo_screenheight()
            x = (screen_w // 2) - (width // 2)
            y = (screen_h // 2) - (height // 2)
            win.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            pass

        win.config(bg=self.PARCHMENT_COLOR)
        background_label = tk.Label(win, bg=self.PARCHMENT_COLOR)
        if self.background_image_ref:
            background_label.config(image=self.background_image_ref)
            background_label.image = self.background_image_ref
        background_label.place(x=0, y=0, relwidth=1, relheight=1)

        header = tk.Frame(win, bg=THEME_COLOR_ACCENT, height=60)
        header.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(
            header,
            text="THE BLOODPIT WAR LEDGER",
            font=self.title_font_tuple,
            fg="white",
            bg=THEME_COLOR_ACCENT
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            header,
            text="Return to Previous Screen",
            font=("Garamond", 12, "bold"),
            command=win.destroy,
            bg="#d9d9d9"
        ).pack(side=tk.RIGHT, padx=10)

        pane = ttk.PanedWindow(win, orient=tk.HORIZONTAL)
        pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left = tk.Frame(pane, bg=self.PARCHMENT_COLOR)
        pane.add(left, weight=1)

        tree_container = tk.Frame(left, bg=self.PARCHMENT_COLOR)
        tree_container.pack(fill=tk.BOTH, expand=True)
        tree_scroll = ttk.Scrollbar(tree_container, orient="vertical")
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        tree = ttk.Treeview(tree_container, yscrollcommand=tree_scroll.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.config(command=tree.yview)

        tree.tag_configure('manager_tag', font=THEME_FONT_HEADER)
        root_mgr_id = tree.insert('', 'end', text=format_manager_name(self.manager_name), tags=('manager_tag',))
        for team in sorted(team_warriors.keys()):
            tid = tree.insert(root_mgr_id, 'end', text=team)
            for warrior in team_warriors[team]:
                tree.insert(tid, 'end', text=warrior)
        tree.item(root_mgr_id, open=True)

        right = tk.Frame(pane, bg=self.PARCHMENT_COLOR)
        pane.add(right, weight=4)
        nb = ttk.Notebook(right)
        nb.pack(fill=tk.BOTH, expand=True)

        fh_tab = tk.Frame(nb, bg=self.PARCHMENT_COLOR)
        nb.add(fh_tab, text="Fight History")

        # Information header for Fight History
        info_box = tk.LabelFrame(fh_tab, text="Warrior", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        info_box.pack(fill=tk.X, padx=8, pady=5)

        tk.Label(
            info_box,
            text=f"Showing fights vs {format_manager_name(manager_raw)}",
            font=THEME_FONT_MAIN,
            bg=self.PARCHMENT_COLOR
        ).pack(padx=6, pady=3)

        # Manager stats embedded here
        stats_frame = tk.Frame(info_box, bg=self.PARCHMENT_COLOR)
        stats_frame.pack(fill=tk.X, padx=6, pady=3)

        tk.Label(stats_frame, text=f"Total Fights: {stats_row['Total Fights']}", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN).grid(row=0, column=0, sticky="w")
        tk.Label(stats_frame, text=f"Wins: {stats_row['Wins']}", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN).grid(row=1, column=0, sticky="w")
        tk.Label(stats_frame, text=f"Losses: {stats_row['Losses']}", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN).grid(row=2, column=0, sticky="w")
        tk.Label(stats_frame, text=f"Kills: {stats_row['Kills']}", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN).grid(row=3, column=0, sticky="w")
        tk.Label(stats_frame, text=f"Record: {stats_row['Record']}", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN).grid(row=4, column=0, sticky="w")

        # Updated columns: Added Warrior, removed Section and Opponent Manager
        cols = ["Turn", "Warrior", "Record", "Opponent", "O Record", "Opp Team", "Result", "Duration"]
        fight_table = ttk.Treeview(fh_tab, columns=cols, show='headings', height=18)

        # Column configuration
        fight_table.heading("Turn", text="Turn")
        fight_table.heading("Warrior", text="Warrior")
        fight_table.heading("Record", text="Record")
        fight_table.heading("Opponent", text="Opponent")
        fight_table.heading("O Record", text="O Record")
        fight_table.heading("Opp Team", text="Opp Team")
        fight_table.heading("Result", text="Result")
        fight_table.heading("Duration", text="Duration")

        fight_table.column("Turn", width=60, anchor="center")
        fight_table.column("Warrior", width=160, anchor="w")
        fight_table.column("Record", width=90, anchor="center")
        fight_table.column("Opponent", width=160, anchor="w")
        fight_table.column("O Record", width=90, anchor="center")
        fight_table.column("Opp Team", width=180, anchor="w")
        fight_table.column("Result", width=70, anchor="center")
        fight_table.column("Duration", width=80, anchor="center")

        fight_table.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        fight_table.tag_configure('oddrow', background='#f9f9f9')
        fight_table.tag_configure('evenrow', background='white')
        fight_table.tag_configure('dead', foreground="red")
        fight_table.tag_configure('kill', foreground="blue")

        sorted_history = sorted(filtered_fights, key=lambda x: extract_turn_number(x["Turn"]), reverse=True)

        for i, fight in enumerate(sorted_history):
            row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            res_tag = ""
            if fight["Result"] == "Loss KILL":
                result_disp = "Dead"; res_tag = "dead"
            elif fight["Result"] == "Win KILL":
                result_disp = "Kill"; res_tag = "kill"
            elif fight["Result"].startswith("Win"):
                result_disp = "Win"
            elif fight["Result"].startswith("Loss"):
                result_disp = "Loss"
            else:
                result_disp = fight["Result"]

            tags_to_use = (row_tag, res_tag) if res_tag else (row_tag,)

            fight_table.insert(
                '',
                'end',
                values=(
                    str(extract_turn_number(fight["Turn"])),
                    fight["Warrior"],                    # Now showing our warrior
                    fight["W Record"],
                    fight["Opponent"],
                    fight["O Record"],
                    fight["Opp Team"],
                    result_disp,
                    fight["Duration"]
                ),
                tags=tags_to_use
            )

        win.transient(self)
        win.grab_set()
        win.focus_force()

    def build_fight_history_tab(self):
        # Use PARCHMENT_COLOR
        tk.Label(self.fight_history_tab, text=f"Turn Range: {self.start_turn} - {self.end_turn}", 
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        
        # Use PARCHMENT_COLOR
        self.info_box = tk.LabelFrame(self.fight_history_tab, text="Warrior", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        self.info_box.pack(fill=tk.X, padx=8, pady=5)
        self.info_labels = {}
        fields = [("Warrior Name",0,0), ("Current Record",0,1), ("Team Name",0,2), ("Last 10",1,0), ("Current Streak",1,1), ("Best Win Streak",1,2)]
        for field, row, col in fields:
            # Use PARCHMENT_COLOR
            tk.Label(self.info_box, text=field, font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR, anchor="w", width=16).grid(row=row*2, column=col, sticky="w", padx=4, pady=(4,0))
            entry = tk.Label(self.info_box, text="", font=THEME_FONT_BOLD, bg="white", anchor="w", relief=tk.SUNKEN, padx=2, width=18)
            entry.grid(row=row*2+1, column=col, sticky="we", padx=4, pady=(0,5))
            self.info_labels[field] = entry
            
        columns = ["Turn", "Record ", "Section", "Opponent", "Opponent Manager", "Record", "Opp Team", "Result", "Duration"]
        # Define custom widths for each column (in pixels, approximately 7-8 pixels per character)
        column_widths = {
            "Turn": 40,              # 5 characters
            "Record ": 80,           # 11 characters
            "Section": 120,          # 25 characters
            "Opponent": 160,         # 20 characters
            "Opponent Manager": 200, # 25 characters
            "Record": 80,            # 11 characters
            "Opp Team": 180,         # 20 characters
            "Result": 48,            # 6 characters
            "Duration": 64           # 8 characters
        }
        
        self.fight_table = ttk.Treeview(self.fight_history_tab, columns=columns, show='headings', height=20)
        for col in columns:
            self.fight_table.heading(col, text=col, anchor="w")
            self.fight_table.column(col, width=column_widths[col], anchor="w")
        self.fight_table.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)

    def build_manager_stats_tab(self):
        # Use PARCHMENT_COLOR
        tk.Label(self.manager_stats_tab, text=f"Turn Range: {self.start_turn} - {self.end_turn}", 
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        
        # Use PARCHMENT_COLOR
        self.manager_info_box = tk.LabelFrame(self.manager_stats_tab, text="Warrior Stats vs Managers", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        self.manager_info_box.pack(fill=tk.X, padx=8, pady=5)
        
        # Use PARCHMENT_COLOR
        tk.Label(self.manager_info_box, text="Warrior Name:", font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR, anchor="w").grid(row=0, column=0, sticky="w", padx=4, pady=(4,0))
        self.manager_warrior_label = tk.Label(self.manager_info_box, text="", font=THEME_FONT_BOLD, bg="white", anchor="w", relief=tk.SUNKEN, padx=2)
        self.manager_warrior_label.grid(row=1, column=0, sticky="we", padx=4, pady=(0,5))
        
        columns = ["Manager", "Wins", "Losses", "Kills", "Record"]
        self.manager_stats_table = ttk.Treeview(self.manager_stats_tab, columns=columns, show='headings', height=25)
        for col in columns:
            self.manager_stats_table.heading(col, text=col, anchor="w")
            if col == "Manager": self.manager_stats_table.column(col, width=300, anchor="w") 
            else: self.manager_stats_table.column(col, width=100, anchor="w")
        self.manager_stats_table.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)

    def export_all_warriors_stats_to_csv(self):
        if not self.all_warriors_manager_stats_data:
            messagebox.showinfo("Export Error", "No data available to export.")
            return
        file_name = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")], title="Save All Warriors vs Managers Stats"
        )
        if file_name:
            try:
                fieldnames = ["Manager", "Total Fights", "Wins", "Losses", "Kills", "Win %", "Record"]
                export_data = []
                for stat in self.all_warriors_manager_stats_data:
                    total = stat.get("Total Fights", 0); wins = stat.get("Wins", 0)
                    export_data.append({
                        "Manager": stat["Manager"], "Total Fights": total, "Wins": wins,
                        "Losses": stat["Losses"], "Kills": stat["Kills"], "Win %": f"{wins/total if total>0 else 0:.4f}", 
                        "Record": stat["Record"]
                    })
                with open(file_name, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader(); writer.writerows(export_data)
                messagebox.showinfo("Export Complete", f"Data successfully exported to:\n{file_name}")
            except Exception as e: messagebox.showerror("Export Error", f"Failed to export data: {e}")

    def sort_treeview(self, tree, col, reverse):
        # Get all items to sort
        l = [(tree.set(k, col), k) for k in tree.get_children('')]
        
        # Determine how to sort based on content type
        try:
            # Try converting to float (handles integers and "76%" style strings)
            l.sort(key=lambda t: float(t[0].replace('%', '')), reverse=reverse)
        except ValueError:
            # Fallback to string sorting (for Names)
            l.sort(key=lambda t: t[0].lower(), reverse=reverse)

        # Move items to new positions
        for index, (val, k) in enumerate(l):
            tree.move(k, '', index)
            # Re-apply striping tags
            row_tag = 'evenrow' if index % 2 == 0 else 'oddrow'
            tree.item(k, tags=(row_tag,))

        # Reset heading command to toggle reverse flag
        tree.heading(col, command=lambda: self.sort_treeview(tree, col, not reverse))

    def build_all_warriors_stats_tab(self):
        # Use PARCHMENT_COLOR
        tk.Label(self.all_warriors_stats_tab, text=f"Turn Range: {self.start_turn} - {self.end_turn}", 
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        
        # Use PARCHMENT_COLOR
        self.all_warriors_info_box = tk.LabelFrame(self.all_warriors_stats_tab, text="Overall Stats vs Managers", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        self.all_warriors_info_box.pack(fill=tk.X, padx=8, pady=5)
        # Use PARCHMENT_COLOR
        tk.Label(self.all_warriors_info_box, text="Combined record of all warriors against each opponent manager", font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR, anchor="w").pack(padx=4, pady=5)
        
        # Use PARCHMENT_COLOR
        toggle_frame = tk.Frame(self.all_warriors_stats_tab, bg=self.PARCHMENT_COLOR)
        toggle_frame.pack(fill=tk.X, padx=8, pady=(0,5))
        # Use PARCHMENT_COLOR
        tk.Checkbutton(toggle_frame, text="Show ALL Warriors in Turn Range (Override Filter)", 
                       variable=self.is_all_warriors_vs_all_managers, command=self.populate_all_warriors_stats, font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR).pack(side=tk.LEFT, padx=4)

        # Use PARCHMENT_COLOR
        export_frame = tk.Frame(self.all_warriors_stats_tab, bg=self.PARCHMENT_COLOR)
        export_frame.pack(fill=tk.X, padx=8, pady=(5, 5))
        # fg changed to "white"
        tk.Button(export_frame, text="Export Current Results to Excel (CSV)", command=self.export_all_warriors_stats_to_csv, 
                  font=THEME_FONT_BOLD, bg="#990000", fg="white", activebackground="#cc0000", activeforeground="white").pack(side=tk.LEFT, padx=4)

        columns = ["Manager", "Total Fights", "Wins", "Losses", "Kills", "Win %", "Record"]
        self.all_warriors_stats_table = ttk.Treeview(self.all_warriors_stats_tab, columns=columns, show='headings', height=25)
        for col in columns:
            self.all_warriors_stats_table.heading(col, text=col, anchor="w", 
                                                 command=lambda c=col: self.sort_treeview(self.all_warriors_stats_table, c, False))
            if col == "Manager": self.all_warriors_stats_table.column(col, width=250, anchor="w")
            elif col == "Total Fights": self.all_warriors_stats_table.column(col, width=100, anchor="w")
            elif col == "Record": self.all_warriors_stats_table.column(col, width=120, anchor="w")
            else: self.all_warriors_stats_table.column(col, width=80, anchor="w")
        self.all_warriors_stats_table.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)
        self.all_warriors_stats_table.bind('<Double-1>', self.on_all_warriors_manager_double_click)
        self.populate_all_warriors_stats()

    def build_facts_tab(self):
        # Use PARCHMENT_COLOR
        tk.Label(self.facts_tab, text=f"Turn Range: {self.start_turn} - {self.end_turn}", 
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        # Use PARCHMENT_COLOR
        self.facts_info_box = tk.LabelFrame(self.facts_tab, text="League Achievements and Records", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        self.facts_info_box.pack(fill=tk.X, padx=8, pady=5)
        # Use PARCHMENT_COLOR
        tk.Label(self.facts_info_box, text="Statistics based on all fights in the selected turn range.", font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR, anchor="w").pack(padx=4, pady=5)
        
        columns = ["Achievement", "Result"]
        self.facts_table = ttk.Treeview(self.facts_tab, columns=columns, show='headings', height=15)
        for col in columns:
            self.facts_table.heading(col, text=col, anchor="w")
            if col == "Achievement": self.facts_table.column(col, width=350, anchor="w")
            else: self.facts_table.column(col, width=400, anchor="w")
        self.facts_table.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)
        self.populate_facts_tab()
    
    def build_arena_tab(self):
        # Use PARCHMENT_COLOR
        tk.Label(self.arena_tab, text=f"All Available Turns: {self.all_min_turn} - {self.all_max_turn}",
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        self.arena_info_box = tk.LabelFrame(self.arena_tab, text="Arena Level Achievements", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        self.arena_info_box.pack(fill=tk.X, padx=8, pady=5)
        tk.Label(self.arena_info_box, text="Statistics based on all fights across all turns and managers in the database",
                 font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR, anchor="w").pack(padx=4, pady=5)

        # Create a frame for the Treeview and scrollbar
        tree_frame = tk.Frame(self.arena_tab, bg=self.PARCHMENT_COLOR)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)
        
        # Create vertical scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Create Treeview with 3 columns
        self.arena_table = ttk.Treeview(tree_frame, 
                                         columns=("Achievement", "Metric", "Result"), 
                                         show='headings',
                                         height=25,
                                         yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.arena_table.yview)
        
        # Configure columns
        self.arena_table.heading("Achievement", text="Achievement", anchor="w")
        self.arena_table.heading("Metric", text="Metric", anchor="w")
        self.arena_table.heading("Result", text="Result", anchor="w")
        
        self.arena_table.column("Achievement", width=250, anchor="w")
        self.arena_table.column("Metric", width=100, anchor="w")
        self.arena_table.column("Result", width=500, anchor="w")
        
        self.arena_table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Configure striping
        self.arena_table.tag_configure('oddrow', background='#f9f9f9')
        self.arena_table.tag_configure('evenrow', background='white')
        
        # Configure a special tag for rows that need more height
        self.arena_table.tag_configure('multi_line', font=THEME_FONT_MAIN)
        
        self.populate_arena_tab_treeview()

    def populate_arena_tab_treeview(self):
        """Populate arena tab using Treeview with proper multi-line support"""
        # Clear existing rows
        for row in self.arena_table.get_children():
            self.arena_table.delete(row)
        
        # Compute arena facts
        arena_facts = compute_arena_facts(self.all_arena_fights)
        
        # Order to display
        fact_order = [
            'Best Turn', 'Worst Turn', 'Turn with Most Kills', 'Turn with Most Dead',
            'Deadliest Warrior',
            'Best Warrior at 50 Fights', 'Best Warrior at 100 Fights', 'Best Warrior at 150 Fights', 
            'Best Warrior at 200 Fights', 'Best Warrior at 250+ Fights',
            'Warrior with Longest Winning Streak', 'Warrior with Longest Losing Streak'
        ]
        
        for i, fact_key in enumerate(fact_order):
            row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            
            # Get the fact data
            result = arena_facts.get(fact_key, {'metric': '', 'details': ['Error: Achievement not computed']})
            metric = result['metric']
            details = result['details']
            
            # Format details - handle multiple entries properly
            if details and len(details) > 0:
                # For single detail, just show it
                if len(details) == 1:
                    formatted_details = details[0]
                    tags = (row_tag,)
                else:
                    # For multiple details, we need to create multiple rows
                    # First row shows achievement and metric
                    self.arena_table.insert('', 'end', 
                                            values=(fact_key, metric, details[0]),
                                            tags=(row_tag, 'multi_line'))
                    
                    # Additional rows for remaining details (blank achievement and metric columns)
                    for j in range(1, len(details)):
                        sub_row_tag = 'evenrow' if (i + j) % 2 == 0 else 'oddrow'
                        self.arena_table.insert('', 'end', 
                                                values=("", "", details[j]),
                                                tags=(sub_row_tag, 'multi_line'))
                    continue  # Skip the regular insert since we already inserted rows
            else:
                formatted_details = "N/A"
                tags = (row_tag,)
            
            # Insert single row for achievements with 0 or 1 detail
            self.arena_table.insert('', 'end', 
                                    values=(fact_key, metric, formatted_details),
                                    tags=tags)
            
    def build_retired_tab(self):
        """Build the Shady Pines tab"""
        # Use PARCHMENT_COLOR
        tk.Label(self.retired_tab, text=f"Shady Pines - Turn Range: {self.start_turn} - {self.end_turn}", 
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        
        # Use PARCHMENT_COLOR
        self.retired_info_box = tk.LabelFrame(self.retired_tab, text="Retired Warriors", bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        self.retired_info_box.pack(fill=tk.X, padx=8, pady=5)
        
        # Description label
        tk.Label(self.retired_info_box, 
                 text="Warriors who officially retired (listed in 'Retiring this turn' section of newsletters).", 
                 font=THEME_FONT_MAIN, bg=self.PARCHMENT_COLOR, anchor="w").pack(padx=4, pady=5)
        
        # Count label
        self.retired_count_label = tk.Label(self.retired_info_box, 
                                            text=f"Total Retired Warriors: {len(self.retired_warriors_info)}", 
                                            font=THEME_FONT_BOLD, bg=self.PARCHMENT_COLOR, anchor="w")
        self.retired_count_label.pack(padx=4, pady=5)
        
        # Create Treeview for retired warriors
        columns = ["Turn Retired", "Warrior", "Final Record", "Team Name (Team #)", "Manager Name"]
        self.retired_table = ttk.Treeview(self.retired_tab, columns=columns, show='headings', height=25)
        
        # Configure columns
        for col in columns:
            self.retired_table.heading(col, text=col, anchor="w", 
                                       command=lambda c=col: self.sort_retired_table(c, False))
            if col == "Turn Retired":
                self.retired_table.column(col, width=100, anchor="center")
            elif col == "Warrior":
                self.retired_table.column(col, width=200, anchor="w")
            elif col == "Final Record":
                self.retired_table.column(col, width=100, anchor="center")
            elif col == "Team Name (Team #)":
                self.retired_table.column(col, width=250, anchor="w")
            elif col == "Manager Name":
                self.retired_table.column(col, width=250, anchor="w")
        
        self.retired_table.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)
        
        # Configure striping
        self.retired_table.tag_configure('oddrow', background='#f9f9f9')
        self.retired_table.tag_configure('evenrow', background='white')
        
        # Populate the table
        self.populate_retired_tab()

    # --- MONSTER SLAYERS FUNCTION ---

    def get_monster_killers_data(self):
        """Extract data about warriors who killed monsters (Team #1) from ALL fights"""
        monster_killers = []
        
        # Debug: Let's see what monster fights look like
        monster_fights_found = 0
        
        # Use all_arena_fights to get ALL monster kills
        for fight in self.all_arena_fights:
            section = fight.get("Section", "")
            opponent_manager = fight.get("Opponent Manager", "")
            result = fight.get("Result", "")
            
            # Check if it's specifically from the Monster Fights section
            is_monster_fight_section = "Monster Fights" in section
            
            # Check if it's a fight against monsters
            is_against_monsters = opponent_manager == "THE ARENA MASTER (1)"
            
            # Check if our warrior won
            is_win = "Win" in result
            
            # In monster fights section, if our warrior won against a monster, it's a kill
            if is_monster_fight_section and is_against_monsters and is_win:
                # Our warrior killed a monster in the monster fights section!
                turn_num = extract_turn_number(fight["Turn"])
                
                monster_killers.append({
                    "Turn": turn_num,
                    "Warrior Name": fight["Warrior"],
                    "Record": fight.get("W Record", "0-0-0"),
                    "Team Name": fight["Team"],
                    "Manager Name": fight["Manager"],  # Keep as-is, will be cleaned in display
                    "Monster Killed": fight.get("Opponent", ""),
                    "Monster Record": fight.get("O Record", "0-0-0"),
                    "Duration": fight["Duration"]
                })
        
        # Debug output
        print(f"DEBUG: Total fights searched: {len(self.all_arena_fights)}")
        print(f"DEBUG: Monster kills identified: {len(monster_killers)}")
        
        # Sort by turn (most recent first)
        monster_killers.sort(key=lambda x: x["Turn"], reverse=True)
        
        return monster_killers

    def build_monster_killers_tab(self):
        """Build the Monster Slayers tab"""
        # Header
        tk.Label(self.monster_killers_tab, 
                 text=f"Monster Slayers - Turn Range: {self.start_turn} - {self.end_turn}", 
                 font=THEME_FONT_HEADER, bg=self.PARCHMENT_COLOR, anchor="w").pack(fill=tk.X, padx=8, pady=(10,5))
        
        # Info box
        info_box = tk.LabelFrame(self.monster_killers_tab, text="Warriors Who Killed Monsters", 
                                 bg=self.PARCHMENT_COLOR, font=THEME_FONT_MAIN)
        info_box.pack(fill=tk.X, padx=8, pady=5)
        
        # Top managers frame with a more prominent background
        top_managers_frame = tk.Frame(info_box, bg="#f0e6d6", relief=tk.RAISED, bd=2)
        top_managers_frame.pack(fill=tk.X, padx=4, pady=8, ipady=5)
        
        # Top managers title with eye-catching font
        top_title = tk.Label(top_managers_frame, 
                             text="TOP MONSTER SLAYERS", 
                             font=("Garamond", 16, "bold", "underline"),
                             fg=THEME_COLOR_ACCENT,  # Blood red color
                             bg="#f0e6d6",  # Slightly darker parchment background
                             anchor="w")
        top_title.pack(fill=tk.X, padx=10, pady=(5, 8))
        
        # Create a container frame for the top managers list
        self.top_managers_container = tk.Frame(top_managers_frame, bg="#f0e6d6")
        self.top_managers_container.pack(fill=tk.X, padx=10, pady=(0, 5))
        
        # Placeholder labels that will be updated when data loads
        self.top_manager_labels = []  # Will hold label widgets for each top manager
        
        # Refresh button
        refresh_frame = tk.Frame(info_box, bg=self.PARCHMENT_COLOR)
        refresh_frame.pack(fill=tk.X, padx=4, pady=5)
        tk.Button(refresh_frame, text="Refresh Monster Slayers List", 
                  command=self.populate_monster_killers_tab,
                  font=THEME_FONT_BOLD, bg=THEME_COLOR_ACCENT, fg="white",
                  activebackground="#600000", activeforeground="white").pack(side=tk.LEFT)
        
        # Count label (will be updated in populate method)
        self.monster_killers_count_label = tk.Label(info_box, 
                                                    text="Loading monster killer data...", 
                                                    font=THEME_FONT_BOLD, bg=self.PARCHMENT_COLOR, anchor="w")
        self.monster_killers_count_label.pack(padx=4, pady=5)
        
        # Create a frame for the treeview and scrollbar
        tree_container = tk.Frame(self.monster_killers_tab, bg=self.PARCHMENT_COLOR)
        tree_container.pack(fill=tk.BOTH, expand=True, padx=6, pady=3)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_container, orient="vertical")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Treeview for Monster Slayers - REMOVED Manager Name column
        columns = ["Turn", "Warrior Name", "Record", "Team Name", "Monster Killed", "Monster Record", "Duration"]
        self.monster_killers_table = ttk.Treeview(tree_container, columns=columns, 
                                                  show='headings', height=25, yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.monster_killers_table.yview)
        
        # Configure columns
        column_widths = {
            "Turn": 150,
            "Warrior Name": 180,
            "Record": 80,
            "Team Name": 200,
            "Monster Killed": 180,
            "Monster Record": 80,
            "Duration": 70
        }
        
        for col in columns:
            self.monster_killers_table.heading(col, text=col, anchor="w",
                                              command=lambda c=col: self.sort_monster_killers_table(c, False))
            self.monster_killers_table.column(col, width=column_widths[col], anchor="w")
        
        self.monster_killers_table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Configure striping
        self.monster_killers_table.tag_configure('oddrow', background='#f9f9f9')
        self.monster_killers_table.tag_configure('evenrow', background='white')
        self.monster_killers_table.tag_configure('manager_row', background='#e8f4f8', font=THEME_FONT_BOLD)
        
        # Populate the table
        self.populate_monster_killers_tab()

    def sort_monster_killers_table(self, col, reverse):
        """Sort Monster Slayers table by column"""
        # Get all items to sort (skip manager rows)
        items = []
        for item_id in self.monster_killers_table.get_children():
            tags = self.monster_killers_table.item(item_id, 'tags')
            # Skip manager header rows for sorting
            if 'manager_row' not in tags:
                items.append((self.monster_killers_table.set(item_id, col), item_id))
        
        if not items:
            return
        
        # Determine how to sort based on content type
        try:
            # Try converting to integer (for Turn, Duration)
            items.sort(key=lambda t: int(t[0]) if t[0].isdigit() else float('inf'), reverse=reverse)
        except ValueError:
            # Fallback to string sorting
            items.sort(key=lambda t: t[0].lower(), reverse=reverse)
        
        # Rebuild the treeview with sorted items
        # We need to maintain the manager grouping structure
        # For simplicity, we'll just sort within each manager group
        self.populate_monster_killers_tab()
        
        # Reset heading command
        self.monster_killers_table.heading(col, command=lambda: self.sort_monster_killers_table(col, not reverse))

    def sort_retired_table(self, col, reverse):
        """Sort retired table by column"""
        # Get all items to sort
        l = [(self.retired_table.set(k, col), k) for k in self.retired_table.get_children('')]
        
        # Determine how to sort based on content type
        try:
            # Try converting to integer (for Turn Retired)
            l.sort(key=lambda t: int(t[0]) if t[0].isdigit() else float('inf'), reverse=reverse)
        except ValueError:
            # Fallback to string sorting
            l.sort(key=lambda t: t[0].lower(), reverse=reverse)
        
        # Move items to new positions
        for index, (val, k) in enumerate(l):
            self.retired_table.move(k, '', index)
            # Re-apply striping tags
            row_tag = 'evenrow' if index % 2 == 0 else 'oddrow'
            self.retired_table.item(k, tags=(row_tag,))
        
        # Reset heading command to toggle reverse flag
        self.retired_table.heading(col, command=lambda: self.sort_retired_table(col, not reverse))

    def populate_arena_tab(self):
        """Populate the arena achievements table with category background colors"""
        # Clear existing rows
        for row in self.arena_table.get_children():
            self.arena_table.delete(row)

        # Compute arena facts
        arena_facts = compute_arena_facts(self.all_arena_fights)

        # HIGH-CONTRAST TEST COLORS — change these to subtle ones once it works
        category_colors = {
            'Best Turn':               '#ffdddd',   # light red
            'Worst Turn':              '#ffdddd',

            'Turn with Most Kills':    '#ddffdd',   # light green
            'Turn with Most Dead':     '#ddffdd',

            'Deadliest Warrior':       '#ddddff',   # light blue

            'Best Warrior at 50 Fights':   '#ffffcc',   # light yellow
            'Best Warrior at 100 Fights':  '#ffffcc',
            'Best Warrior at 150 Fights':  '#ffffcc',
            'Best Warrior at 200 Fights':  '#ffffcc',
            'Best Warrior at 250+ Fights': '#ffffcc',

            'Warrior with Longest Winning Streak':  '#ffddff',   # light magenta
            'Warrior with Longest Losing Streak':   '#ffddff',
        }

        # Configure neutral base (in case category bg fails)
        self.arena_table.tag_configure('evenrow_base', background='white')
        self.arena_table.tag_configure('oddrow_base',  background='#f8f8f8')

        # Spacer — taller and slightly darker so you see category breaks clearly
        self.arena_table.tag_configure('spacer', background='#e8d9c0', height=26)

        # Bold for first row of multi-entry achievements
        self.arena_table.tag_configure('group_top', font=("Garamond", 11, "bold"))

        row_counter = 0

        # Display order
        fact_order = [
            'Best Turn', 'Worst Turn',
            'Turn with Most Kills', 'Turn with Most Dead',
            'Deadliest Warrior',
            'Best Warrior at 50 Fights', 'Best Warrior at 100 Fights',
            'Best Warrior at 150 Fights', 'Best Warrior at 200 Fights',
            'Best Warrior at 250+ Fights',
            'Warrior with Longest Winning Streak', 'Warrior with Longest Losing Streak'
        ]

        last_category = None

        for fact_key in fact_order:
            result = arena_facts.get(fact_key, {'metric': '', 'details': ['N/A']})
            metric = result.get('metric', '')
            details = result.get('details', []) or ['N/A']

            category_bg = category_colors.get(fact_key, self.PARCHMENT_COLOR)

            # Insert spacer between different categories (skip before first)
            if last_category is not None and fact_key != last_category:
                self.arena_table.insert('', 'end', values=("", "", ""), tags=('spacer',))
                row_counter += 1

            last_category = fact_key

            if len(details) > 1:
                # ── Multi-entry group ───────────────────────────────────────
                for i, detail in enumerate(details):
                    achievement_text = fact_key if i == 0 else ""
                    metric_text     = metric   if i == 0 else ""

                    is_even = (row_counter % 2 == 0)
                    cat_tag = f'cat_{fact_key}_{"even" if is_even else "odd"}'

                    # Configure this exact tag combination only once
                    if cat_tag not in self.arena_table.tag_names():
                        bg = category_bg
                        # Optional: very slight variation between even/odd within category
                        # bg = '#f0f0ff' if is_even else category_bg   # example — comment out if not wanted
                        self.arena_table.tag_configure(cat_tag, background=bg)
                        if i == 0:
                            self.arena_table.tag_configure(cat_tag, font=("Garamond", 11, "bold"))

                    self.arena_table.insert('', 'end',
                                            values=(achievement_text, metric_text, detail),
                                            tags=(cat_tag, 'multi_line'))

                    row_counter += 1

                # Small spacer after multi-line groups
                self.arena_table.insert('', 'end', values=("", "", ""), tags=('spacer',))
                row_counter += 1

            else:
                # ── Single entry ────────────────────────────────────────────
                is_even = (row_counter % 2 == 0)
                cat_tag = f'cat_{fact_key}_{"even" if is_even else "odd"}'

                if cat_tag not in self.arena_table.tag_names():
                    self.arena_table.tag_configure(cat_tag, background=category_bg)

                self.arena_table.insert('', 'end',
                                        values=(fact_key, metric, details[0]),
                                        tags=(cat_tag, 'multi_line'))
                row_counter += 1
    
    def populate_retired_tab(self):
        """Populate the retired warriors table"""
        for row in self.retired_table.get_children():
            self.retired_table.delete(row)
        
        for i, warrior_info in enumerate(self.retired_warriors_info):
            row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            
            self.retired_table.insert('', 'end', values=(
                warrior_info["Turn Retired"],
                warrior_info["Warrior"],
                warrior_info["Final Record"],
                warrior_info["Team Name"],
                warrior_info["Manager Name"]
            ), tags=(row_tag,))
    
    def populate_monster_killers_tab(self):
        """Populate the Monster Slayers tab with data"""
        # Clear existing items
        for row in self.monster_killers_table.get_children():
            self.monster_killers_table.delete(row)
        
        # Clear existing top manager labels
        for label in self.top_manager_labels:
            label.destroy()
        self.top_manager_labels = []
        
        # Get monster killer data
        monster_killers_data = self.get_monster_killers_data()
        
        if not monster_killers_data:
            self.monster_killers_count_label.config(text="No monster kills found in selected turn range.")
            # Add a placeholder label
            placeholder = tk.Label(self.top_managers_container, 
                                   text="No monster slayers found.", 
                                   font=("Garamond", 12),
                                   fg="#666666", 
                                   bg="#f0e6d6",
                                   anchor="w")
            placeholder.pack(fill=tk.X, pady=2)
            self.top_manager_labels.append(placeholder)
            return
        
        # Calculate top managers
        manager_kill_counts = {}
        for kill_info in monster_killers_data:
            manager_name = kill_info["Manager Name"]
            manager_kill_counts[manager_name] = manager_kill_counts.get(manager_name, 0) + 1
        
        # Sort managers by kill count (descending)
        sorted_managers = sorted(manager_kill_counts.items(), key=lambda x: x[1], reverse=True)
        
        # Define medal colors
        medal_colors = {
            0: "#FFD700",  # Gold for 1st place
            1: "#C0C0C0",  # Silver for 2nd place  
            2: "#CD7F32",  # Bronze for 3rd place
        }
        
        # Define medal symbols (could also use text)
        medal_symbols = {
            0: "🥇 ",  # Gold medal emoji
            1: "🥈 ",  # Silver medal emoji
            2: "🥉 ",  # Bronze medal emoji
        }
        
        # Create a label for each top manager with appropriate color
        for i, (manager_name, kill_count) in enumerate(sorted_managers[:5]):
            # Remove "MANAGER: " prefix if present
            clean_manager_name = manager_name.replace("MANAGER: ", "")
            
            # Get color for this position
            if i < 3:
                text_color = medal_colors[i]
                symbol = medal_symbols[i]
            else:
                text_color = "#333333"  # Dark gray for 4th and 5th
                symbol = "   "  # Three spaces for alignment
            
            # Format the text
            kill_text = f"{kill_count} Monster{'s' if kill_count != 1 else ''}"
            full_text = f"{symbol}{clean_manager_name:<32} {kill_text:>20}"
            
            # Create the label with appropriate color
            manager_label = tk.Label(self.top_managers_container, 
                                     text=full_text,
                                     font=("Courier New", 12, "bold"),
                                     fg=text_color,
                                     bg="#f0e6d6",
                                     anchor="w")
            manager_label.pack(fill=tk.X, pady=2)
            self.top_manager_labels.append(manager_label)
        
        # Group by manager for better organization
        killers_by_manager = {}
        for kill_info in monster_killers_data:
            manager_name = kill_info["Manager Name"]
            if manager_name not in killers_by_manager:
                killers_by_manager[manager_name] = []
            killers_by_manager[manager_name].append(kill_info)
        
        # Insert data grouped by manager
        row_index = 0
        total_kills = 0
        
        # Sort managers by kill count (highest first)
        sorted_manager_names = sorted(killers_by_manager.keys(), 
                                      key=lambda x: manager_kill_counts.get(x, 0), 
                                      reverse=True)
        
        for manager_name in sorted_manager_names:
            # Add manager header row - without "MANAGER: " prefix
            clean_manager_name = manager_name.replace("MANAGER: ", "")
            # Use a special format for the header row that spans all columns
            manager_id = self.monster_killers_table.insert('', 'end', 
                                                          values=(clean_manager_name, "", "", "", "", "", ""),
                                                          tags=('manager_row',))
            
            # Sort kills by turn number (descending, most recent first)
            manager_kills = sorted(killers_by_manager[manager_name], 
                                  key=lambda x: x["Turn"], reverse=True)
            
            # Add each kill
            for kill_info in manager_kills:
                row_tag = 'evenrow' if row_index % 2 == 0 else 'oddrow'
                
                # Now we have 7 columns instead of 8 (no Manager Name column)
                self.monster_killers_table.insert('', 'end', values=(
                    kill_info["Turn"],
                    kill_info["Warrior Name"],
                    kill_info["Record"],
                    kill_info["Team Name"],
                    kill_info["Monster Killed"],
                    kill_info["Monster Record"],
                    kill_info["Duration"]
                ), tags=(row_tag,))
                
                row_index += 1
                total_kills += 1
        
        # Update count label
        self.monster_killers_count_label.config(text=f"Total Monster Kills Found: {total_kills}")
    
    def populate_facts_tab(self):
        for row in self.facts_table.get_children(): self.facts_table.delete(row)
        self.facts_table.tag_configure('oddrow', background='#f9f9f9')
        self.facts_table.tag_configure('evenrow', background='white')
        self.facts_table.tag_configure('boldtext', font=THEME_FONT_BOLD)
        
        fact_order = [
            'Best Turn', 'Worst Turn', 'Turn with Most Kills', 'Turn with Most Dead',
            'Deadliest Warrior', 
            'Best Warrior at 50 Fights', 'Best Warrior at 100 Fights', 'Best Warrior at 150 Fights', 'Best Warrior at 200 Fights', 'Best Warrior at 250+ Fights',
            'Warrior with Longest Winning Streak', 'Warrior with Longest Losing Streak'
        ]
        
        def clean_result(text):
            """Remove manager name/number like (ILNEVAL (93)) from the result string"""
            if not isinstance(text, str):
                return str(text)
            
            # Remove patterns like " (SOMETHING (93))" or " (ILNEVAL (93))"
            import re
            # Most common pattern: remove " (MANAGER (number))" before the final stats
            cleaned = re.sub(r'\s*\([^()]+\s*\(\d+\)\)\s*(?=\(|$)', '', text)
            # Also catch any leftover "(number)" right before stats
            cleaned = re.sub(r'\s*\(\d+\)\s*(?=\(|$)', '', cleaned)
            return cleaned.strip()
        
        for i, fact_key in enumerate(fact_order):
            row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            raw_result = self.facts.get(fact_key, "Error: Achievement not computed")
            
            # Clean the result text
            clean_result_text = clean_result(raw_result)
            
            # Insert with bold achievement and normal result text
            self.facts_table.insert(
                '', 'end',
                values=(fact_key, clean_result_text),
                tags=(row_tag, 'boldtext' if i == 0 else 'normaltext')  # make first column bold
            )

    def populate_all_warriors_stats(self):
        fights_to_use = self.all_fights_unfiltered if self.is_all_warriors_vs_all_managers.get() else self.current_fights
        for row in self.all_warriors_stats_table.get_children(): self.all_warriors_stats_table.delete(row)
        self.all_warriors_stats_table.tag_configure('oddrow', background='#f9f9f9')
        self.all_warriors_stats_table.tag_configure('evenrow', background='white')
        
        stats = compute_all_warriors_vs_manager_stats(fights_to_use)
        self.all_warriors_manager_stats_data = stats
        for i, stat in enumerate(stats):
            row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            # Insert using the raw manager string as the Treeview item id so we can reference it directly later
            manager_iid = stat.get("Manager_Raw", stat.get("Manager"))
            # Use iid to store Manager_Raw for later lookup on double-click
            try:
                self.all_warriors_stats_table.insert('', 'end', iid=manager_iid, values=(
                    stat["Manager"], stat["Total Fights"], stat["Wins"], stat["Losses"],
                    stat["Kills"], stat["Win %"], stat["Record"]
                ), tags=(row_tag,))
            except tk.TclError:
                # If iid is invalid for some reason fallback to no iid
                self.all_warriors_stats_table.insert('', 'end', values=(
                    stat["Manager"], stat["Total Fights"], stat["Wins"], stat["Losses"],
                    stat["Kills"], stat["Win %"], stat["Record"]
                ), tags=(row_tag,))

    def update_manager_stats_tab(self, warrior, warrior_fights):
        self.manager_warrior_label.config(text=warrior)
        for row in self.manager_stats_table.get_children(): self.manager_stats_table.delete(row)
        self.manager_stats_table.tag_configure('oddrow', background='#f9f9f9')
        self.manager_stats_table.tag_configure('evenrow', background='white')
        
        stats = compute_warrior_vs_manager_stats(warrior_fights)
        for i, stat in enumerate(stats):
            row_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.manager_stats_table.insert('', 'end', values=(
                stat["Manager"], stat["Wins"], stat["Losses"], stat["Kills"], stat["Record"]
            ), tags=(row_tag,))
            
# --- ENTRY POINT ---

def main():
    manager_name, manager_number = prompt_manager_selection()
    if not manager_name or not manager_number:
        messagebox.showinfo("Exit", "No manager selected.")
        return
    
    dir_path = select_directory()
    while not newsletters_found(dir_path):
        messagebox.showinfo("No Newsletters", "No newsletter (.xml) files found in the selected directory.")
        dir_path = select_directory(force=True)
        if not dir_path:
            messagebox.showinfo("Exit", "No directory selected.")
            return
            
    turn_range = prompt_turn_range()
    if not turn_range:
        messagebox.showinfo("Exit", "Turn range selection cancelled.")
        return
    start_turn, end_turn = turn_range

    root = tk.Tk()
    root.withdraw() 
    
    # --- Title Font Setup: Using system font Castellar ---
    custom_font_name = "Castellar"
    custom_font_size = 30
    TITLE_FONT_TUPLE = (custom_font_name, custom_font_size, "italic")
    # --- END Title Font Setup ---
    
    splash = show_loading_splash(root)
    root.update()
    
    def data_processing_task():
        try:
            # 1. Attempt to load from cache
            cached_data = load_data_from_cache(dir_path, manager_number, start_turn, end_turn)
            
            if cached_data:
                # UNPACK CACHE
                all_fights = cached_data['all_fights']
                all_arena_fights = cached_data['all_arena_fights']
                all_min_turn = cached_data['all_min_turn']
                all_max_turn = cached_data['all_max_turn']
                living_warriors = cached_data['living_warriors']
                
                # Build manager_dict from cache if available, otherwise build it fresh
                manager_dict = build_manager_dict_from_turns(dir_path, 0, 999999)
                
                # Small delay to ensure the splash screen has time to render before destroying
                # (Optional, but makes the UI feel less glitchy on instant loads)
                time.sleep(0.5) 
                
            else:
                # 2. NO CACHE FOUND - PROCESS NORMALLY
                manager_dict = build_manager_dict_from_turns(dir_path, 0, 999999) 
                all_fights = smart_data_collection(dir_path, start_turn, end_turn, manager_dict, manager_number)
                all_arena_fights, all_min_turn, all_max_turn = collect_all_data(dir_path, manager_dict)
                
                end_turn_num = end_turn
                living_warriors = set()
                for fight in all_fights:
                    if extract_turn_number(fight["Turn"]) == end_turn_num: 
                        living_warriors.add(fight["Warrior"])
                
                # 3. SAVE TO CACHE FOR NEXT TIME
                data_to_cache = {
                    'all_fights': all_fights,
                    'all_arena_fights': all_arena_fights,
                    'all_min_turn': all_min_turn,
                    'all_max_turn': all_max_turn,
                    'living_warriors': living_warriors
                }
                save_data_to_cache(data_to_cache, dir_path, manager_number, start_turn, end_turn)

            # Pass TITLE_FONT_TUPLE and additional parameters to handle_results
            root.after(0, lambda: handle_results(all_fights, manager_name, living_warriors, TITLE_FONT_TUPLE, all_arena_fights, all_min_turn, all_max_turn, dir_path, manager_dict))
            
        except Exception as e: 
            root.after(0, lambda exception=e: handle_error(exception))

    # Modified to accept additional parameters
    def handle_results(all_fights, manager_name, living_warriors, title_font_tuple, all_arena_fights, all_min_turn, all_max_turn, dir_path, manager_dict): 
        if splash:
            if hasattr(splash, '_after_id'): splash.after_cancel(splash._after_id) 
            splash.destroy()
        root.destroy() 
        if not all_fights:
            temp_root = tk.Tk(); temp_root.withdraw()
            messagebox.showinfo("Exit", f"No fights found for manager {manager_name} ({manager_number}) in requested turn range.")
            temp_root.destroy(); return
        facts = compute_facts(all_fights)
        team_warriors = build_team_warrior_map(all_fights)
        # Pass additional parameters to WarriorGUI
        app = WarriorGUI(team_warriors, all_fights, start_turn, end_turn, facts, manager_name, living_warriors, title_font_tuple, all_arena_fights, all_min_turn, all_max_turn, dir_path, manager_dict)
        app.mainloop()

    def handle_error(e):
        if splash:
            if hasattr(splash, '_after_id'): splash.after_cancel(splash._after_id) 
            splash.destroy()
        root.destroy()
        temp_root = tk.Tk(); temp_root.withdraw()
        messagebox.showerror("Error", f"An error occurred during data processing: {e}")
        temp_root.destroy()

    thread = threading.Thread(target=data_processing_task)
    thread.start()
    root.mainloop()

if __name__ == "__main__":
    main()