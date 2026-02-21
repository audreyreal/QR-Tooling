import argparse
import random
import os
import sys

def process_file(nations_file, regions, output_dir=None):
    try:
        with open(nations_file, 'r', encoding='utf-8') as f:
            nations = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"Error reading nations file '{nations_file}': {e}")
        return

    if not nations:
        print(f"Warning: Nations file '{nations_file}' is empty. Skipping.")
        return

    # Combine lists
    combined = []
    # zip() stops at the shortest iterator
    for nation, region in zip(nations, regions):
        combined.append(f"{nation},{region}")
        
    random.shuffle(combined)
    
    # Determine output filename
    base_name = os.path.basename(nations_file)
    name, ext = os.path.splitext(base_name)
    output_filename = f"{name} plus regions{ext}"
    
    if output_dir:
        output_path = os.path.join(output_dir, output_filename)
    else:
        output_path = os.path.join(os.path.dirname(nations_file), output_filename)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for line in combined:
                f.write(line + '\n')
        print(f"Created '{output_path}' with {len(combined)} entries.")
    except Exception as e:
        print(f"Error writing output file '{output_path}': {e}")

def main():
    parser = argparse.ArgumentParser(description="Combine nations and regions lists.")
    parser.add_argument("nations_input", help="Path to a file or directory containing nation lists")
    parser.add_argument("regions_file", help="Path to the file containing the list of regions")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.nations_input):
        print(f"Error: Input '{args.nations_input}' not found.")
        sys.exit(1)
        
    if not os.path.isfile(args.regions_file):
        print(f"Error: Regions file '{args.regions_file}' not found.")
        sys.exit(1)

    try:
        with open(args.regions_file, 'r', encoding='utf-8') as f:
            regions = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"Error reading regions file: {e}")
        sys.exit(1)
        
    if not regions:
        print("Error: Regions file is empty.")
        sys.exit(1)

    if os.path.isdir(args.nations_input):
        # Process all files in the directory
        for filename in os.listdir(args.nations_input):
            file_path = os.path.join(args.nations_input, filename)
            if os.path.isfile(file_path):
                # Avoid processing the output files if they are in the same dir and we re-run
                if " plus regions" in filename:
                    continue
                process_file(file_path, regions, args.nations_input)
    else:
        process_file(args.nations_input, regions)

if __name__ == "__main__":
    main()
