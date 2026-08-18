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

def get_color_transfer_params(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read reference image at {image_path}")
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    img_lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    
    L = img_lab[:, :, 0]
    A = img_lab[:, :, 1]
    B = img_lab[:, :, 2]
    
    shadow_mask = L < 33
    midtone_mask = (L >= 33) & (L < 66)
    highlight_mask = L >= 66
    
    def get_mean_ab(mask):
        if np.any(mask):
            return np.mean(A[mask]), np.mean(B[mask])
        return 0.0, 0.0
        
    s_a, s_b = get_mean_ab(shadow_mask)
    m_a, m_b = get_mean_ab(midtone_mask)
    h_a, h_b = get_mean_ab(highlight_mask)
    
    ref_l_mean = np.mean(L)
    ref_l_std = np.std(L)
    ref_a_std = np.std(A)
    ref_b_std = np.std(B)
    
    return {
        's_a': s_a, 's_b': s_b,
        'm_a': m_a, 'm_b': m_b,
        'h_a': h_a, 'h_b': h_b,
        'l_mean': ref_l_mean, 'l_std': ref_l_std,
        'a_std': ref_a_std, 'b_std': ref_b_std
    }

def smoothstep(edge0, edge1, x):
    x = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return x * x * (3 - 2 * x)

def apply_color_math(src_flat_rgb, params):
    src_lab = cv2.cvtColor(src_flat_rgb, cv2.COLOR_RGB2LAB)
    src_l = src_lab[:, 0, 0]
    src_a = src_lab[:, 0, 1]
    src_b = src_lab[:, 0, 2]
    
    src_l_mean = np.mean(src_l)
    src_l_std = np.std(src_l)
    if src_l_std == 0: src_l_std = 1.0
    
    src_a_std = np.std(src_a)
    if src_a_std == 0: src_a_std = 1.0
    
    src_b_std = np.std(src_b)
    if src_b_std == 0: src_b_std = 1.0
    
    # Contrast mapping (reduced to 30% to prevent blowouts)
    target_l = ((src_l - src_l_mean) * (params['l_std'] / src_l_std)) + params['l_mean']
    out_l = src_l * 0.7 + target_l * 0.3
    out_l = np.clip(out_l, 0, 100)
    
    # Split Toning
    w_shadow = 1.0 - smoothstep(0, 50, src_l)
    w_highlight = smoothstep(50, 100, src_l)
    w_midtone = 1.0 - w_shadow - w_highlight
    
    tint_a = (w_shadow * params['s_a']) + (w_midtone * params['m_a']) + (w_highlight * params['h_a'])
    tint_b = (w_shadow * params['s_b']) + (w_midtone * params['m_b']) + (w_highlight * params['h_b'])
    
    # Scale variance to match reference vibrance (blended 50% for safety)
    target_a_var = (src_a * (params['a_std'] / src_a_std))
    target_b_var = (src_b * (params['b_std'] / src_b_std))
    
    # Additive Tinting: Preserve variance, offset by the tint
    intensity = 0.75
    out_a = (src_a * 0.5 + target_a_var * 0.5) + (tint_a * intensity)
    out_b = (src_b * 0.5 + target_b_var * 0.5) + (tint_b * intensity)
    
    out_lab = np.stack([out_l, out_a, out_b], axis=-1).reshape(-1, 1, 3).astype(np.float32)
    out_rgb_flat = cv2.cvtColor(out_lab, cv2.COLOR_LAB2RGB)
    out_rgb_flat = np.clip(out_rgb_flat, 0, 1)
    
    return out_rgb_flat

def generate_lut(image_path, output_path, size=33):
    params = get_color_transfer_params(image_path)
    
    r = np.linspace(0, 1, size)
    g = np.linspace(0, 1, size)
    b = np.linspace(0, 1, size)
    R, G, B_cube = np.meshgrid(r, g, b, indexing='ij')
    identity_lut = np.stack([R, G, B_cube], axis=-1).astype(np.float32)
    identity_flat = identity_lut.reshape(-1, 1, 3)
    
    out_rgb_flat = apply_color_math(identity_flat, params)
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

def preview_lut(reference_path, trial_path):
    """
    Returns a graded numpy array of the trial image in RGB format (0-255 uint8).
    """
    params = get_color_transfer_params(reference_path)
    
    trial_img = cv2.imread(trial_path)
    if trial_img is None:
        raise ValueError(f"Could not read trial image at {trial_path}")
        
    trial_rgb = cv2.cvtColor(trial_img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    h, w, c = trial_rgb.shape
    trial_flat = trial_rgb.reshape(-1, 1, 3)
    
    out_flat = apply_color_math(trial_flat, params)
    out_rgb = out_flat.reshape(h, w, 3)
    
    return (out_rgb * 255).astype(np.uint8)

