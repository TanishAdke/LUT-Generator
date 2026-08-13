# Build script for LUT Generator
# We use --onedir for faster startup, or --onefile if a single exe is strictly preferred.
# The user wants an 'exe', --onedir still provides an exe but in a folder. Let's use --onedir for stability and speed,
# but rename the output folder for convenience.

pyinstaller --noconfirm --onedir --windowed --name "LUT Generator" main.py
