# Optional training tools

These scripts are not required to run the web demo. They expect local training inputs in the ignored `dataset/` directory and write optional weights under the ignored `model/` directory.

```bash
python tools/training/download_dataset.py
python tools/training/train.py --data_dir ./dataset --epochs 30
```

The training dataset and generated weights are intentionally not part of the public repository. Document their source and license before sharing them.
