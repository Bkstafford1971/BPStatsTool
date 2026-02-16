import os
import re
from collections import Counter

def extract_damage_statements(xml_content):
    """Extract damage statements from XML fight log content."""
    damage_statements = []
    
    try:
        # Find CDATA section
        cdata_match = re.search(r'<!\[CDATA\[(.*?)\]\]>', xml_content, re.DOTALL)
        if not cdata_match:
            return damage_statements
        
        cdata_content = cdata_match.group(1)
        lines = cdata_content.split('\n')
        in_fight_section = False
        
        for line in lines:
            line = line.rstrip('\n')
            
            # Check if we're entering the fight section
            if line.strip().startswith('MINUTE'):
                in_fight_section = True
                continue
            
            # Check if we're at the end of fight section
            if line.strip().startswith('JUST AVERAGE has trained') or 'has trained in' in line:
                in_fight_section = False
                continue
            
            # Only process lines in fight section
            if in_fight_section and line:
                # Look for indented damage statements
                # They're usually 3+ spaces at the start, not empty, and don't start with common fight action words
                if (len(line) >= 3 and line[:3] == '   ' and line[3:].strip() and
                    not line.strip().startswith('*') and
                    not any(line.strip().startswith(word) for word in 
                           ['JUST', 'The referee', 'A spectator', 'Someone', 'Some', 
                            'There', 'The fans', 'The clouds', 'The pounding', 
                            'The warriors', 'The battle', 'ARKADY', 'PRIMAL', 'TERRIBAD',
                            'MALVEGIL', 'DREW'])):
                    
                    statement = line.strip()
                    # Additional filtering for damage statements
                    if (statement and 
                        (statement[0].islower() or 
                         statement.startswith('A ') or 
                         statement.startswith('An ') or 
                         statement.startswith('The ') or 
                         statement.startswith('...') or 
                         statement.startswith('New') or 
                         statement.startswith('Blood') or 
                         statement.startswith('Body') or 
                         statement.startswith('Little') or 
                         statement.startswith('Moderate') or 
                         statement.startswith('Some'))):
                        damage_statements.append(statement)
    
    except Exception as e:
        print(f"Error parsing: {e}")
    
    return damage_statements

def find_xml_files(root_dir):
    """Find all XML files recursively."""
    xml_files = []
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            if file.lower().endswith('.xml'):
                xml_files.append(os.path.join(root, file))
    return xml_files

def process_fight_logs(parent_dir):
    """Main processing function."""
    xml_files = find_xml_files(parent_dir)
    
    if not xml_files:
        print(f"No XML files found in {parent_dir}")
        return
    
    all_statements = []
    
    for i, xml_file in enumerate(xml_files, 1):
        try:
            with open(xml_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            statements = extract_damage_statements(content)
            all_statements.extend(statements)
            
            if i % 100 == 0:
                print(f"Processed {i} files...")
                
        except Exception as e:
            print(f"Error with {xml_file}: {e}")
    
    # Get unique statements and counts
    unique_statements = sorted(set(all_statements))
    statement_counts = Counter(all_statements)
    
    # Create output
    output_dir = os.path.join(parent_dir, "damage_analysis")
    os.makedirs(output_dir, exist_ok=True)
    
    # Save unique statements
    with open(os.path.join(output_dir, "unique_statements.txt"), 'w', encoding='utf-8') as f:
        f.write(f"Found {len(unique_statements)} unique statements from {len(xml_files)} fights\n")
        f.write("=" * 60 + "\n\n")
        for stmt in unique_statements:
            f.write(f"{stmt}\n")
    
    # Save with frequencies
    with open(os.path.join(output_dir, "statements_with_counts.txt"), 'w', encoding='utf-8') as f:
        f.write(f"Found {len(unique_statements)} unique statements from {len(xml_files)} fights\n")
        f.write(f"Total statements: {len(all_statements)}\n")
        f.write("=" * 60 + "\n\n")
        for stmt, count in statement_counts.most_common():
            f.write(f"{count:4d} | {stmt}\n")
    
    print(f"\nAnalysis complete!")
    print(f"Processed {len(xml_files)} fight logs")
    print(f"Found {len(all_statements)} total damage statements")
    print(f"Found {len(unique_statements)} unique damage statements")
    print(f"\nResults saved to: {output_dir}")
    
    return unique_statements, statement_counts

# Usage
if __name__ == "__main__":
    # Set your parent directory here
    PARENT_DIR = r"C:\BPClient\bpclient\A001\M0093"  # Change this to your directory
    
    if os.path.exists(PARENT_DIR):
        unique_statements, counts = process_fight_logs(PARENT_DIR)
    else:
        print(f"Directory not found: {PARENT_DIR}")
        print("Please update the PARENT_DIR variable in the script.")