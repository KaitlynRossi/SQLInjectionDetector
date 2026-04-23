import argparse
import os
import Scanner
import time

start_time = time.perf_counter()

#Use argument parser to create CLI tool 
parser = argparse.ArgumentParser()
parser.add_argument("-f", "--file", help="Path to a Python file")
parser.add_argument("-d", "--folder", help="Path to a Python Repo")
args = parser.parse_args()

def scanFile(file):
    with open(file, "r") as f:
        code = f.read()
        Scanner.detectSqli(code, file)

def scanFolder(folder):
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith('.py'):
                scanFile(os.path.join(root, file))
    
if args.file:
    scanFile(args.file)
elif args.folder:
    scanFolder(args.folder)
else:
    print('This tool requires a file or folder to scan')

end_time = time.perf_counter()

print("Execution time: ", end_time - start_time)