# Cinematic LUT Generator

A Python desktop application that extracts cinematic color palettes from reference images (anime, games, movies) and exports a `.cube` Look-Up Table (LUT) compatible with Premiere Pro, DaVinci Resolve, Vegas Pro, and other NLEs.

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-color%20processing-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-2ea043?style=flat-square)

---

## How It Works

Instead of global color mapping, the generator uses **Luminance-Based Split Toning**:

1. **Shadows:** Extracts deep tones and maps them strictly to the darkest luminance regions.
2. **Midtones:** Preserves core skin tones and balanced mid-brightness levels.
3. **Highlights:** Extracts bright tones and blends them smoothly into the upper range.
4. **Smoothstep Interpolation:** Smooths transitions across luminance bands to prevent visible banding.

## Tech Stack

- **NumPy** & **OpenCV** — image processing and LUT math
- **scikit-learn** — palette clustering
- **Pillow** — image loading and previews
- **CustomTkinter** — desktop GUI

## Getting Started

```bash
pip install -r requirements.txt
python main.py
```

## Building a Standalone Executable

```powershell
./build_exe.ps1
```

The compiled executable is generated in `dist/LUT Generator/`.

## License

Licensed under the [MIT License](LICENSE).
