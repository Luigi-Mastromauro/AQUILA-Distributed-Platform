import os

PARAMS_DIR = "PARAMS"
NUM_PARAMS_FILES = 40

def print_parameters():
    for i in range(1, NUM_PARAMS_FILES + 1):
        params_file = os.path.join(PARAMS_DIR, f"params{i}.txt")
        
        if os.path.exists(params_file):
            with open(params_file, "r") as f:
                print(f"Contents of {params_file}:")
                for line in f:
                    print(line.strip())
                print("\n")
        else:
            print(f"{params_file} does not exist.\n")

if __name__ == "__main__":
    print_parameters()

