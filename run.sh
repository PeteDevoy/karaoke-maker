#!/bin/bash
# Run script for Karaoke Maker

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found!"
    echo "Please run ./setup.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check for incompatible GPU and disable CUDA if needed
# This prevents errors on older GPUs (CUDA capability < 7.0)
if [ -z "$CUDA_VISIBLE_DEVICES" ]; then
    GPU_COMPAT=$(python3 -c "
import torch
import sys
try:
    if torch.cuda.is_available():
        cap = torch.cuda.get_device_capability(0)
        if cap[0] < 7:
            sys.exit(1)  # Incompatible
except:
    pass
sys.exit(0)  # Compatible or no GPU
" 2>/dev/null)

    if [ $? -eq 1 ]; then
        echo "Note: Incompatible GPU detected - using CPU mode"
        export CUDA_VISIBLE_DEVICES=-1
    fi
fi

# Run the application
python main.py
