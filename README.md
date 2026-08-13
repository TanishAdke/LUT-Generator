# Cinematic LUT Generator

A Python-based desktop application that automatically extracts cinematic color palettes from reference images (anime, games, movies) and generates a `.cube` Look-Up Table (LUT) for use in Premiere Pro, Vegas, DaVinci Resolve, and other video editors.

## How It Works
Instead of using basic global color mapping, this tool uses a **Luminance-Based Split Toning** algorithm:
1. **Shadows**: Extracts deep colors and maps them strictly to the darkest regions of the LUT.
2. **Midtones**: Preserves core skin tones and average brightness levels.
3. **Highlights**: Extracts bright colors and maps them to the highlights of the LUT.
4. **Smoothstep Interpolation**: Uses mathematical smoothing to prevent color banding in your final footage.

## Requirements
To run the source code, you will need Python 3.x and the following packages:
```
pip install -r requirements.txt
```

## Running the App
Run the main script to launch the GUI:
```
python main.py
```

## Building the Executable
To build a standalone `.exe` so you don't need Python installed, run the provided PowerShell script:
```
./build_exe.ps1
```
The compiled executable will be located in `dist/LUT Generator/`.
