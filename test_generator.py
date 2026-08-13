import cv2
import numpy as np
from lut_generator import extract_palette, generate_lut

def test():
    print("Generating test image...")
    # Create a simple orange-tinted test image (like a desert scene)
    img = np.zeros((300, 300, 3), dtype=np.uint8)
    img[:, :] = [50, 150, 250] # BGR orange-ish
    # Add some variation
    img = cv2.randn(img, (50, 150, 250), (20, 30, 40))
    cv2.imwrite("test_image.jpg", img)

    print("Extracting palette...")
    palette = extract_palette("test_image.jpg")
    print(f"Palette: {palette}")

    print("Generating LUT...")
    generate_lut("test_image.jpg", "test_lut.cube", size=33)
    
    print("Test passed! LUT saved to test_lut.cube")

if __name__ == "__main__":
    test()
