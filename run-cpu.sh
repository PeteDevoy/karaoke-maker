#!/bin/bash
# Run Karaoke Maker in CPU-only mode (for incompatible GPUs)

echo "Starting Karaoke Maker in CPU mode..."
echo "GPU acceleration disabled (use for incompatible or older GPUs)"
echo ""

# Force CPU mode
export CUDA_VISIBLE_DEVICES=-1

# Run the app
./run.sh
