import numpy as np
import cv2

def extract_palette(image, num_colors=5):
    """
    Extract dominant colors from an image using KMeans clustering.
    Returns a list of RGB tuples.
    """
    if isinstance(image, str):
        # Read from path
        img = cv2.imread(image)
        if img is None:
            raise ValueError(f"Could not read image at {image}")
        image = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
    # Resize for faster processing
    small_image = cv2.resize(image, (150, 150))
    reshaped = small_image.reshape((-1, 3)).astype(np.float32)
    
    # cv2.kmeans parameters
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
    _, labels, centers = cv2.kmeans(reshaped, num_colors, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    
    # Sort colors by frequency
    labels = labels.flatten()
    counts = np.bincount(labels)
    sorted_indices = np.argsort(counts)[::-1]
    
    colors = centers[sorted_indices]
    return colors.astype(int)

def generate_lut(image_path, output_path, size=33):
    """
    Generate a 3D LUT (.cube) using Luminance-Based Split Toning.
    This preserves the specific tints in shadows, midtones, and highlights.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image at {image_path}")
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    img_lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    
    # 1. Extract Luminance Zones from Reference
    L = img_lab[:, :, 0]
    A = img_lab[:, :, 1]
    B = img_lab[:, :, 2]
    
    shadow_mask = L < 33
    midtone_mask = (L >= 33) & (L < 66)
    highlight_mask = L >= 66
    
    # Default to neutral if a zone is empty
    def get_mean_ab(mask):
        if np.any(mask):
            return np.mean(A[mask]), np.mean(B[mask])
        return 0.0, 0.0 # Neutral a, b
        
    s_a, s_b = get_mean_ab(shadow_mask)
    m_a, m_b = get_mean_ab(midtone_mask)
    h_a, h_b = get_mean_ab(highlight_mask)
    
    # Contrast mapping for L channel (Reinhard on L only)
    ref_l_mean = np.mean(L)
    ref_l_std = np.std(L)
    
    # 2. Generate Identity LUT
    r = np.linspace(0, 1, size)
    g = np.linspace(0, 1, size)
    b = np.linspace(0, 1, size)
    R, G, B_cube = np.meshgrid(r, g, b, indexing='ij')
    identity_lut = np.stack([R, G, B_cube], axis=-1).astype(np.float32)
    identity_flat = identity_lut.reshape(-1, 1, 3)
    
    # Convert to LAB
    src_lab = cv2.cvtColor(identity_flat, cv2.COLOR_RGB2LAB)
    src_l = src_lab[:, 0, 0]
    src_a = src_lab[:, 0, 1]
    src_b = src_lab[:, 0, 2]
    
    src_l_mean = np.mean(src_l)
    src_l_std = np.std(src_l)
    if src_l_std == 0: src_l_std = 1.0
    
    # 3. Apply L contrast mapping (S-Curve approximation)
    # We blend this so it's not too aggressive on exposure
    target_l = ((src_l - src_l_mean) * (ref_l_std / src_l_std)) + ref_l_mean
    out_l = src_l * 0.4 + target_l * 0.6 # 60% contrast matching
    out_l = np.clip(out_l, 0, 100)
    
    # 4. Apply Split Toning to A and B channels
    def smoothstep(edge0, edge1, x):
        x = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
        return x * x * (3 - 2 * x)
        
    # Weights based on luminance (0 to 100)
    w_shadow = 1.0 - smoothstep(0, 50, src_l)
    w_highlight = smoothstep(50, 100, src_l)
    w_midtone = 1.0 - w_shadow - w_highlight
    
    target_a = (w_shadow * s_a) + (w_midtone * m_a) + (w_highlight * h_a)
    target_b = (w_shadow * s_b) + (w_midtone * m_b) + (w_highlight * h_b)
    
    # Blend original colors with cinematic tint (80% tint intensity)
    intensity = 0.8
    out_a = src_a * (1 - intensity) + target_a * intensity
    out_b = src_b * (1 - intensity) + target_b * intensity
    
    # Merge and convert back to RGB
    out_lab = np.stack([out_l, out_a, out_b], axis=-1).reshape(-1, 1, 3).astype(np.float32)
    out_rgb_flat = cv2.cvtColor(out_lab, cv2.COLOR_LAB2RGB)
    out_rgb_flat = np.clip(out_rgb_flat, 0, 1)
    
    out_cube = out_rgb_flat.reshape(size, size, size, 3)
    
    with open(output_path, 'w') as f:
        f.write('TITLE "Advanced Split Toning LUT"\n')
        f.write(f'LUT_3D_SIZE {size}\n')
        f.write(f'DOMAIN_MIN 0.0 0.0 0.0\n')
        f.write(f'DOMAIN_MAX 1.0 1.0 1.0\n\n')
        for b_i in range(size):
            for g_i in range(size):
                for r_i in range(size):
                    r_val, g_val, b_val = out_cube[r_i, g_i, b_i]
                    f.write(f"{r_val:.6f} {g_val:.6f} {b_val:.6f}\n")
