README: CPU AND MEMORY INTENSIVE WORKLOAD
What this program does 
This program tests how background work affects the time taken by a small foreground task
It runs four tests which are:
1.baseline which has no background work
2.CPU only with 2 workers doing repeated calculations
3.Memory copy with one worker repeatedly copying large arrays
4. Combined CPU only and Memory only procedures
The program runs ten trials for each test. It saves the measurement in CSV files.

Requirements
1.A windows 11 computer with python installed.
2.An internet connection installing packages and libraries.
3.The files benchmark.py, raw_results.csv and summary.csv

Setup
1.Put benchmark.py in a folder, for example CPU_Experiment.
2.Open that folder in File Explorer.
3.Click the address bar, type powershell, and press Enter.
   PowerShell will open in that folder.
4.Check that Python is installed by running:
   py --version
5.Install the required packages by running:
   py -m pip install numpy psutil
How to run the program
1. In PowerShell, go to the folder that contains benchmark.py.
2. Run:
   py benchmark.py
3. Leave the computer alone while the test runs. It is best to plug in
   the laptop and close other heavy programs.
4. Wait until the program prints Finished.
The program creates a folder named results. Inside it, it saves: -
raw_results.csv: the results from every trial. - summary.csv: the
average and other summary values for each test.
What the summary file means:
1.condition: the test that was run.
2.description: a short explanation of the test.
3.trials: the number of trials in that test.
4.mean seconds: the average time taken by the foreground task in
  seconds.
5.standard deviation seconds: how much the trial times varied.
6.min seconds: the shortest recorded time.
7.max seconds: the longest recorded time.
8.slowdown percent vs baseline: how much slower the average was
  compared with the baseline average. A larger positive number means a
  longer average time than baseline.
Important notes
The summary.csv included with the research paper contains the results
already collected for that experiment. You do not need to run the
program again just to read this file.

Running the program again will write new files to the results folder
and can replace files with the same names. Keep a safe copy of the
original raw_results.csv and summary.csv before running another
test.

Files to keep together
Keep these files for the project:benchmark.py,raw_results.csv,
summary.csv and README.md