"""Launch training — output goes to stdout, .bat redirects to file"""
import sys, os, datetime
TRAINING_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(TRAINING_DIR))
os.chdir(PROJECT_ROOT)
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, TRAINING_DIR)

print(f"[{datetime.datetime.now()}] Starting 30-epoch training...", flush=True)
print(f"Python: {sys.executable}", flush=True)

sys.argv = ['train', '--data_dir', './dataset', '--epochs', '30', '--batch_size', '32']
from train import main
main()
print(f"[{datetime.datetime.now()}] Done.", flush=True)
