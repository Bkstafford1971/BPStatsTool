import re
import tkinter as tk
from tkinter import ttk
from collections import defaultdict

# --- Text Content from NL130.txt (Full Content for all sections) ---

NL130_CONTENT = """
Arena : Veteran's Blade                                                     Date/Time Stamp: 11-02-2002  09:11:35                                                                                                                   
Team List  (Ranked by best Wins/Loss ratio)                                                                                                             
Team                                                               Player   ###  Team Name (Team Number)           W       L       K       %      ###     
1  UNDER GROUND MOLES (308)           5       0       0     100       111     
2  5 BIG ORCS (290)                  26       9       2      74        76     
3  LET'S ROCK (240)                  89      31      10      74        68     
4  CEREAL KILLERS (54)              344     121      25      73        17     
5  FEMME FATALES (53)               357     130      30      73        17     
6  PIT LEGENDS (51)                 359     131      19      73        16     
7  THROWBACKS (148)                 287     108       4      72        16     
8  THE MORAL MAJORITY (52)          354     138      25      71        17     
9  DUKE NO KERAI (19)               135      55       7      71         8     
10  JUNKYARD DAWGS (55)              340     149      26      69        17     
11  HORDES OF HALFLINGS (230)         66      29       3      69        82     
12  UNDERTAKERS (56)               317     142      28      69        17     
13  KLUD & SALLY KILLERS (106)       282     128       9      68         4     
14  MADKILLERS (205)               112      53      15      67        71     
15  WARRIORS OF DOOM (28)            530     254      36      67        11     
16  THE HEAD HUNTERS (73)            353     178      14      66        23     
17  EAGLE CLAW (191)               126      69      14      64        68     
18  DUKES DRACONIAN ARMY (20)        323     177       8      64         8     
19  FATES DEALERS (30)               491     270      39      64        11     
20  CRITICAL OVERLOAD (31)           461     266      27      63        11     
21  RAMPAGE (182)                  126      74      12      63        68     
22  GOBS OF GORE GANG (7)            463     272      25      62         4     
23  DEMONCLAN (196)                113      67      14      62        71     
24  MEDIEVAL MARAUDERS (27)          475     286      41      62        11     
25  ELVEN MILITIA (221)               53      32       4      62        76     
26  LORDS OF NOWHERE (207)           104      66       3      61        68     
27  THE FORCES OF DUKE (18)          354     225      22      61         8     
28  TOTAL CHAOS (218)                 67      43       3      60        72     
29  STREET FIGHTERS (74)             298     198      10      60        23     
30  DUKE'S CONSCRIPTIONS (17)        364     242      24      60         8     
31  RELIGIOUS HALF-ORCS! (223)        27      18       1      60        82     
32  PITT CREW (86)                     3       2       0      60         3     
33  DEATH BY EXPERIMENT (304)          9       6       1      60        98     
34  BROTHER OF BOB (176)              90      60       4      60        62     
35  DANNY'S DTA'S (238)               48      32       2      60        82     
36  THE ESC LIVES AGAIN (78)          89      61       2      59        19     
37  THE HOUSE OF PAIN (29)           503     350      33      58        11     
38  SKULL CRACKERS (252)              53      37       9      58        64     
39  THE ANTI-BLOODLORDS (66)         326     229      16      58         4     
40  PITTED AGAINST (121)             234     166      11      58        30     
41  ANOTHER TRY (108)                141     104       6      57        30     
42  DUKES OF DEATH (16)              413     305      27      57         8     
43  FELLOWSHIP O T RING (225)         77      58       2      57        82     
44  TBO FOR HIRE (99)                287     218      24      56        19     
45  ECC HERO'S (24)                  454     345      35      56         9     
46  THE RC'S ENFORCERS (6)           428     327      29      56         4     
47  LORDS OF IRELAND (43)            364     280      22      56        14     
48  THE MAD DAWGS (72)               295     228      12      56        23     
49  TWISTED SISTERS (46)             477     369      45      56        15     
50  5 THINGS TO KNOW (241)            59      46       6      56        79     
51  HERPETOLOGY (60)                 423     330      22      56        18     
52  STAR TROOPERS (75)               282     220      12      56        23     
53  THE FALL OF LIGHT (233)           73      57       6      56        71     
54  LEFTOVERS (47)                   383     302      20      55        15     
55  BAD START (119)                  226     179      18      55        30     
56  BLOOD PIT GLADIATORS (25)        450     358      31      55         9     
57  THE BLACK COMPANY (61)           534     427      40      55        18     
58  NEO-WOBBLY CRUSADERS (22)        450     363      32      55         9     
59  LOOKING FOR BLOOD (44)           380     308      26      55        14     
60  JAMIK'S OLD SCHOOL (26)           80      65       7      55        10     
61  TBO WARTIME SCREAM (84)          297     243      24      55        19     
62  THE MOLE'S (294)                  11       9       0      55       111     
63  STALKERS REVENGE (37)            379     312      27      54        13     
64  PT PRIDE (144)                   200     165      13      54        30     
65  PLATINUM KNIGHTS (59)            430     357      17      54        18     
66  DWARVES AGAIN (42)               379     315      25      54        14     
67  THE DAISY GANG (189)             101      84       3      54        62     
68  FAT WRECK (3)                    117      98       1      54         3     
69  MARAUDERS OF FATE (232)           68      57       3      54        64     
70  ANNIHILATORS (57)                458     384      27      54        18     
71  STALKERS HOMEGUARD (39)          396     337      22      54        13     
72  KILLING TIME (76)                291     255      13      53        23     
73  LAST CHANCE (146)                189     166       9      53        30     
74  MISUNDERSTOOD (48)               330     292      14      53        15     
75  GHOST RIDERS (21)                423     378      31      52         9     
76  DARK LEGION (247)                 50      45       3      52        90     
77  UNNATURAL DISASTERS (149)        205     185       9      52        15     
78  VICIOUS CIRCLE (258)              42      38       2      52        90     
79  FROM THE FOREST (216)             63      57       3      52        72     
80  TOMBSTONE WARRIORS (23)          230     210       8      52         9     
81  BAD KARMA (167)                  161     149       5      51        56     
82  WILD ANIMALS 3RD ED. (105)       264     246      11      51        14     
83  APOCALYPSE DEMONS (226)           46      44       3      51        79     
84  WRECKING CREW (41)               369     356      13      50        13     
85  TBO WAVE OF PAIN (67)            344     332      25      50        19     
86  ELITES (199)                      89      86       5      50        76     
87  PUNK ROCK OVERKILL (4)           280     271      14      50         3     
88  UP N DOWN (155)                  235     230      16      50        52     
89  THE PALLBEARERS (125)            221     219       5      50        15     
90  ANKN-MORPORK WATCH (278)          20      20       2      50        85     
91  DEATH BY POISON (306)              5       5       0      50        98     
92  LAST CALL (169)                  151     154       7      49        56     
93  DEATH BY 1000 CLUBS (261)         42      43       1      49        98     
94  FREAKS OF FRED (186)              96      99       6      49        62     
95  STALKERS VENOM (38)              329     342      23      49        13     
96  ORCLAND RAIDERS (263)             39      41       4      48        93     
97  LIVE AND LET DIE (213)            78      82       6      48        72     
98  HIRELINGS (180)                  107     113       3      48        52     
99  PACT OF BLOOD (174)              140     150      10      48        56     
100  SQUIRES OF SCRAPS (45)           336     365      25      47        14     
101  STALKERS MISFITS (40)            336     365      21      47        13     
102  MALADIES OF MAN (187)             91      99       9      47        72     
103  RIEKLAND REAVERS (255)            43      47       2      47        93     
104  MALICIOUS 5 (212)                 74      81       7      47        64     
105  THE RED DEATH (217)               62      68       8      47        79     
106  TBO PAST WARRIORS (93)           246     279      19      46        19     
107  TWISTED UPBRINGING (208)          74      86       4      46        64     
108  DAWN OF DEATH (215)               55      65       7      45        71     
109  WARGIRLS (153)                    16      19       0      45        52     
110  RANDOMLY GENERATED (203)          80      95       3      45        72     
111  HEAVY METAL (161)                145     174      11      45        56     
112  THE BOBS OF BLOODPIT (58)        325     390      17      45        18     
113  THE BLOODBRINGERS (171)          134     161      12      45        56     
114  REIKLAND RAIDERS (270)            27      33       0      45        85     
115  FINAL FANTASY (234)               56      69       2      44        82     
116  THE INGROWN TOENAILS (178)       114     141       2      44        62     
117  LEGIONS (202)                     76      94       1      44        76     
118  BLOOD OATH (251)                  41      54       4      43        90     
119  FORCE OF NATURE (181)             86     114       4      43        64     
120  SPAM SPAM (179)                  107     143       5      42        62     
121  BEARDED HICKSTERS (282)           23      32       1      41        79     
122  LOST SOLDIERS (219)               55      80       2      40        71     
123  SAPPHIRE'S DEMISE (253)           36      54       2      40        90     
124  WHEDON'S WARRIORS (296)            6       9       0      40       102     
125  RAPPERS DELIGHT (243)             43      67       3      39        76     
126  ELVEN ORGY (220)                  48      77       4      38        79     
127  GOUGED EYE (244)                  36      59       0      37        85     
128  A LINK TO THE PAST (164)         123     202       7      37        52     
129  NEMESISTERS (80)                  13      22       0      37         3     
130  VESTIAN RENEGADES (266)           27      48       3      36        93     
131  ILNEVAL'S MENAGERIE (274)         23      42       0      35        93     
132  DEATH BY INSANITY (268)           24      46       0      34        98     
133  GROUP OF VILE DEMONS (259)        28      57       5      32        94     
134  HUMAN'S UNITED (273)              18      37       0      32        85     
135  LOOSERS (154)                    149     318       7      31        52     
136  SILVER WARRIORS (257)             23      52       1      30        85     
137  ALASTARI HEROES (272)             19      51       1      27        93     
138  *NIXIES (267)                     13      52       0      20        92     
139  FISMITS (254)                     14      61       0      18        92     
140  NIGHT TERRORS (284)                5      25       0      16       102     
141  OTHER MOLE'S (303)                 0      15       0       0       111     
142  TWO THOUSAND MANIACS (299)         0       5       0       0       102     
                                                                 This turn's Player List  (in no particular order)                           
                                                                            Registered?
###  Player Name                                                            120  DA BOSS                                  
                              121  TASTYCOW V TASTYCOW                                                    120  DA BOSS           
                                                     121  TASTYCOW V TASTYCOW                                    Unregistered     92  
MR. GRUNT                                              Unregistered     93  BRANDEN K STAFFORD                                     Unregistered     56  
ICARUS FALLING                                         Unregistered     76  VALCOR AURTHOR                                         Unregistered     85  GOUGED EYE 
INC.                                        Unregistered     17  BEAV                                                   Unregistered  
   94  THE DEMON                                              Unregistered    102  BALTHUS DIRE                                         
  Unregistered     14  DAVRON                                                 Unregistered     30  MJ                                   
                  Unregistered     72  PALOR                                                  Unregistered     98  REED DOSSCOM                 
                          Unregistered      8  DUKE                                                   Unregistered     64  BLACK FOXX       
                                      Unregistered     71  SOLINCAR NELFLAN                                       Unversed     52  FALGUND        
                                        Unregistered     62  BOB HURGLEMEYER                                        Unregistered     23  THE WARLORD    
                                        Unregistered     68  PAPASMURF                                              Unregistered    111  THE 
MOLE                                               Unregistered     79  RED DEATH                                             
 Unregistered     11  THE OVERLORD                                           Unregistered      9  BANDIT                                        
         Unregistered     18  DEATH                                                  Unregistered      3  NEMESIS                          
                      Unregistered     82  DANNY D BLOODY                                         Unregistered     16  GERN BLANSTEN                    
                      Unregistered     13  STALKER                                                Unregistered      4  NADS               
                                    Unregistered      1  THE KEEPER                                             Unregistered     90  CAESAR INVICTUS  
                                      Unregistered     15  WIDOW                                                  Unregistered     
19  THE MASTER                                             Unregistered     10  JAMIK                                             
                                                                                 This Turn's Fight List ('*' denotes challenger)             
HITMAN (54) defeats DORNOB* (29) . . . . . . . . . . . 4
PROCTOLOGIST (52) defeats LITTLE TERROR* (84) . . . . . 2
SMASHER* (259) defeats SWINGIN' UTTER (3) . . . . . . . 3 KILL!!
WARRIOR A (1) defeats WARRIOR B (2) . . . . . . . . . . 1
WARRIOR C (3) defeats WARRIOR D (4) . . . . . . . . . . 5 KILL!!
"""

# --- Parsing Functions (from previous successful steps) ---

def extract_players(text_content):
    """
    Extracts Player IDs and Names from the "This turn's Player List" section.
    """
    start_marker = "This turn's Player List"
    end_marker = "This Turn's Fight List"
    
    start_index = text_content.find(start_marker)
    end_index = text_content.find(end_marker)
    
    if start_index == -1 or end_index == -1:
        return {}
        
    player_list_text = text_content[start_index:end_index]

    # Clean and process text
    cleaned_text = re.sub(r'\|\s*(Registered\?|Unregistered|###\s+Player\s+Name|Unversed)\s*', ' ', player_list_text, flags=re.IGNORECASE)
    cleaned_text = re.sub(r'\n', ' ', cleaned_text)
    cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
    
    # Manual clean-up for specific names observed to be split across lines
    cleaned_text = cleaned_text.replace("GOUGED EYE INC.", "GOUGED EYE INC") 
    cleaned_text = cleaned_text.replace("THE MOLE ", "THE MOLE")
    
    # Regex pattern: (ID) (Name) followed by a space and another ID or end of string
    pattern = r'(\d{1,3})\s+(.+?)(?=\s\d{1,3}|\s*$)'
    matches = re.findall(pattern, cleaned_text)
    
    unique_players = {}
    for player_id, player_name in matches:
        final_name = player_name.strip().replace("GOUGED EYE INC", "GOUGED EYE INC.") 
        unique_players[player_id] = final_name

    return unique_players


def extract_teams_and_map(text_content):
    """
    Extracts Team Name, Team ID, and the associated Player ID from the "Team List" section.
    
    Returns:
        1. A dictionary mapping Player ID to a list of their Teams:
           {player_id: [(team_name, team_id), ...], ...}
        2. A list of all extracted team data for the separate dictionary tab.
        3. A map of Team ID to Team Name: {team_id: team_name, ...}
    """
    start_marker = "Team List"
    end_marker = "This turn's Player List"
    
    start_index = text_content.find(start_marker)
    end_index = text_content.find(end_marker)
    
    if start_index == -1 or end_index == -1:
        return defaultdict(list), [], {}
        
    team_list_text = text_content[start_index:end_index]

    teams_by_manager = defaultdict(list)
    all_teams_list = []
    team_id_to_name = {}
    
    team_list_text = team_list_text.replace('\xa0', ' ')
    
    # Regex for teams: Rank + TeamName + (TeamID) + StatsBlock + ManagerID
    pattern = r'^\s*(\d{1,3})\s+(.+?)\s+\((\d+)\)(.*)\s+(\d{1,3})\s*$'

    for line in team_list_text.splitlines():
        if re.match(r'^\s*\d+\s', line.strip()):
            
            match = re.search(pattern, line.strip()) 
            
            if match:
                rank = match.group(1)
                team_name = match.group(2).strip().replace('  ', ' ')
                team_id = match.group(3)
                stats_block_raw = match.group(4).strip()
                manager_id = match.group(5)
                
                stats = re.split(r'\s+', stats_block_raw)
                stats = [s for s in stats if s] 
                
                w, l, k, perc = ('?' for _ in range(4))
                if len(stats) >= 4:
                    w, l, k, perc = stats[0], stats[1], stats[2], stats[3]
                    
                teams_by_manager[manager_id].append((team_name, team_id))
                team_id_to_name[team_id] = team_name # Save the team ID to Name map
                
                all_teams_list.append({
                    'Rank': rank,
                    'Team Name': team_name,
                    'Team ID': team_id,
                    'W': w,
                    'L': l,
                    'K': k,
                    '%': perc,
                    'Manager ID': manager_id
                })

    return teams_by_manager, all_teams_list, team_id_to_name

# --- NEW Function: Extract Fight Results ---

def extract_fight_results(text_content):
    """
    Parses the "This Turn's Fight List" section to extract all warrior-level fight results.
    
    Returns:
        A list of dictionaries containing fight details:
        [{'Winner': 'HITMAN', 'WinnerTeamID': '54', 'Loser': 'DORNOB', 'LoserTeamID': '29', 'Result': 'Win/Kill'}, ...]
    """
    start_marker = "This Turn's Fight List"
    # End marker is usually the end of the file or next main section, so we capture to end.
    start_index = text_content.find(start_marker)
    
    if start_index == -1:
        return []
        
    fight_list_text = text_content[start_index:]
    
    # CRITICAL REGEX for Fight List:
    # 1. Winner Warrior Name (and optional *)
    # 2. Winner Team ID
    # 3. Loser Warrior Name (and optional *)
    # 4. Loser Team ID
    # 5. KILL!! indicator (optional)
    # \s*[\.\s]*\d+\s* -> Matches the dot/space separator and the final time/duration
    pattern = r'^\s*([\w\s\'-]+?)\s*\(((\d+))\)\s*(?:defeats|vs)\s*([\w\s\'-]+?)\s*\(((\d+))\)\s*[\.\s]*\d+\s*(\s*KILL!!)?\s*$'
    
    results = []
    
    for line in fight_list_text.splitlines():
        # Clean up any non-standard space characters first
        line = line.replace('\xa0', ' ').strip() 
        
        # Check if the line is a fight result
        if any(keyword in line for keyword in ['defeats', 'vs']) and '(' in line:
            match = re.search(pattern, line)
            
            if match:
                winner_warrior_raw = match.group(1).strip()
                winner_team_id = match.group(3)
                loser_warrior_raw = match.group(4).strip()
                loser_team_id = match.group(6)
                is_kill = bool(match.group(7))
                
                # Strip the optional '*' challenge marker from the warrior names
                winner_warrior = winner_warrior_raw.replace('*', '').strip()
                loser_warrior = loser_warrior_raw.replace('*', '').strip()
                
                # Assign results
                winner_result = 'Kill' if is_kill else 'Win'
                loser_result = 'Dead' if is_kill else 'Loss'
                
                # Record the data for both winner and loser in a unified format
                results.append({
                    'Warrior Name': winner_warrior,
                    'Team ID': winner_team_id,
                    'Result': winner_result,
                    'Opponent': loser_warrior,
                    'Opponent Team ID': loser_team_id,
                    'Fight Outcome': 'VICTORY'
                })
                
                results.append({
                    'Warrior Name': loser_warrior,
                    'Team ID': loser_team_id,
                    'Result': loser_result,
                    'Opponent': winner_warrior,
                    'Opponent Team ID': winner_team_id,
                    'Fight Outcome': 'DEFEAT'
                })
                
    return results

# --- GUI Function (Updated for 3 Tabs) ---

def create_gui(player_data, team_map, team_id_to_name, fight_results):
    """
    Creates a tkinter GUI with tabs for the hierarchical map, team dictionary, and fight results.
    """
    root = tk.Tk()
    root.title(f"Blood Pit Data Viewer - {len(team_id_to_name)} Teams, {len(fight_results)//2} Fights")
    
    # Main Notebook (Tabbed Interface)
    notebook = ttk.Notebook(root)
    notebook.pack(pady=10, padx=10, fill='both', expand=True)

    # ----------------------------------------------------
    # TAB 1: Manager-Team Mapping 
    # ----------------------------------------------------
    map_frame = ttk.Frame(notebook, padding="10")
    notebook.add(map_frame, text='1. Manager-Team Map')
    
    ttk.Label(map_frame, text="Manager-Team Mapping (Collapsible Tree)", font=("Helvetica", 12, "bold")).pack(pady=5)
    
    tree = ttk.Treeview(map_frame, columns=('Teams'), show='tree headings')
    tree.heading('#0', text='Manager Name (ID)', anchor=tk.W)
    tree.heading('Teams', text='Teams Mapped', anchor=tk.W)
    
    vsb = ttk.Scrollbar(map_frame, orient="vertical", command=tree.yview)
    vsb.pack(side='right', fill='y')
    tree.configure(yscrollcommand=vsb.set)
    tree.pack(fill=tk.BOTH, expand=True)

    relevant_player_ids = sorted([pid for pid in player_data if pid in team_map], key=lambda x: int(x))
    
    for player_id in relevant_player_ids:
        player_name = player_data.get(player_id, "UNKNOWN MANAGER")
        parent_text = f"{player_name} ({player_id})"
        
        parent_node = tree.insert('', 'end', text=parent_text, open=False) 
        
        teams = team_map.get(player_id, [])
        if teams:
            teams.sort(key=lambda x: int(x[1])) 
            for team_name, team_id in teams:
                child_text = f"{team_name} ({team_id})"
                tree.insert(parent_node, 'end', text=' ' * 4 + child_text, tags=('child',)) 

    # ----------------------------------------------------
    # TAB 2: Team Dictionary 
    # ----------------------------------------------------
    dict_frame = ttk.Frame(notebook, padding="10")
    # all_teams_list is not directly passed but can be reconstructed from team_map for clean display,
    # but since the full team data list is returned from the extraction, we use that list.
    _, all_teams_list, _ = extract_teams_and_map(NL130_CONTENT) # Re-extract for the list format
    notebook.add(dict_frame, text=f'2. Team Dictionary ({len(all_teams_list)} Teams)')

    ttk.Label(dict_frame, text="All Extracted Team Data (Rank, Name, Stats, Manager ID)", font=("Helvetica", 12, "bold")).pack(pady=5)
    
    text_scroll = ttk.Scrollbar(dict_frame)
    text_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    team_text_area = tk.Text(
        dict_frame, 
        wrap="none", 
        yscrollcommand=text_scroll.set, 
        width=85, 
        height=20,
        font=("Courier", 10)
    )
    team_text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    text_scroll.config(command=team_text_area.yview)

    header = f"{'Rank':<5}{'Team Name':<35}{'Team ID':<8}{'W':<5}{'L':<5}{'K':<5}{'%':<5}{'Manager ID':<10}\n"
    separator = "-" * 78 + "\n"
    
    team_text_area.insert(tk.END, header)
    team_text_area.insert(tk.END, separator)
    
    all_teams_list.sort(key=lambda x: int(x['Rank']))
    
    for team in all_teams_list:
        line = f"{team['Rank']:<5}{team['Team Name']:<35}{team['Team ID']:<8}{team['W']:<5}{team['L']:<5}{team['K']:<5}{team['%']:<5}{team['Manager ID']:<10}\n"
        team_text_area.insert(tk.END, line)
        
    team_text_area.config(state=tk.DISABLED)

    # ----------------------------------------------------
    # TAB 3: Fight Results
    # ----------------------------------------------------
    results_frame = ttk.Frame(notebook, padding="10")
    notebook.add(results_frame, text=f'3. Fight Results ({len(fight_results)//2} Fights)')

    ttk.Label(results_frame, text="Warrior-Level Fight Outcomes", font=("Helvetica", 12, "bold")).pack(pady=5)
    
    # Setup Treeview for Fight Results
    fight_tree = ttk.Treeview(
        results_frame, 
        columns=('Team Name', 'Team ID', 'Result', 'Opponent', 'Opponent Team ID'), 
        show='headings'
    )
    
    # Define Column Headings and Widths
    fight_tree.heading('Team Name', text='Team Name', anchor=tk.W)
    fight_tree.heading('Team ID', text='T.ID', anchor=tk.CENTER)
    fight_tree.heading('Result', text='Result', anchor=tk.CENTER)
    fight_tree.heading('Opponent', text='Opponent', anchor=tk.W)
    fight_tree.heading('Opponent Team ID', text='Opp. T.ID', anchor=tk.CENTER)
    
    fight_tree.column('#0', width=150, anchor=tk.W) # Warrior Name
    fight_tree.column('Team Name', width=200, anchor=tk.W)
    fight_tree.column('Team ID', width=50, anchor=tk.CENTER)
    fight_tree.column('Result', width=70, anchor=tk.CENTER)
    fight_tree.column('Opponent', width=150, anchor=tk.W)
    fight_tree.column('Opponent Team ID', width=70, anchor=tk.CENTER)

    # Scrollbars
    hsb = ttk.Scrollbar(results_frame, orient="horizontal", command=fight_tree.xview)
    hsb.pack(side='bottom', fill='x')
    vsb = ttk.Scrollbar(results_frame, orient="vertical", command=fight_tree.yview)
    vsb.pack(side='right', fill='y')
    
    fight_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    fight_tree.pack(fill=tk.BOTH, expand=True)
    
    # Populate the Fight Treeview
    for result in fight_results:
        team_name = team_id_to_name.get(result['Team ID'], "UNKNOWN TEAM")
        
        # Color coding for results
        tags = (result['Result'].lower(),) # 'win', 'loss', 'kill', 'dead'
        
        fight_tree.insert('', 'end', 
            text=result['Warrior Name'],
            values=(
                team_name,
                result['Team ID'],
                result['Result'],
                result['Opponent'],
                result['Opponent Team ID']
            ),
            tags=tags
        )

    # Configure tags for color-coding
    fight_tree.tag_configure('kill', background='#F0C4C4', foreground='red') # Light red background for a Kill
    fight_tree.tag_configure('dead', background='#B0B0B0', foreground='black') # Gray background for Dead
    fight_tree.tag_configure('win', background='#D0F0D0', foreground='green') # Light green for a Win
    fight_tree.tag_configure('loss', background='#F0F0D0', foreground='darkgoldenrod') # Light yellow for a Loss

    # Run the GUI event loop
    root.mainloop()

# --- Main Execution ---
if __name__ == "__main__":
    # 1. Extract Player ID/Name mapping
    player_data = extract_players(NL130_CONTENT)

    # 2. Extract Team List, map to Player IDs, and create Team ID to Name lookup
    team_map, all_teams_list, team_id_to_name = extract_teams_and_map(NL130_CONTENT)

    # 3. Extract Fight Results
    fight_results = extract_fight_results(NL130_CONTENT)
    
    print(f"Extraction Summary:")
    print(f"  - Players: {len(player_data)}")
    print(f"  - Teams: {len(all_teams_list)}")
    print(f"  - Fights Processed: {len(fight_results)//2}") # Each fight yields two results (winner, loser)
    
    # 4. Create the Tabbed GUI
    create_gui(player_data, team_map, team_id_to_name, fight_results)