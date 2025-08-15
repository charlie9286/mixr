from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
from skimage import color
import colour
from scipy.optimize import minimize

app = Flask(__name__)
CORS(app)

# Define available colors with their RGBA values, lightfastness, and pigment strength
available_colors = {
    'Black': {'rgba': (23, 23, 23, 1.0), 'lightfastness': 10, 'pigment_strength': 9},
    'Titanium White': {'rgba': (245, 245, 245, 1.0), 'lightfastness': 10, 'pigment_strength': 5},
    'Emerald Green': {'rgba': (6, 150, 76, 1.0), 'lightfastness': 7, 'pigment_strength': 7},
    'Lemon Yellow': {'rgba': (255, 255, 16, 1.0), 'lightfastness': 7, 'pigment_strength': 5},
    'Ultramarine': {'rgba': (4, 9, 119, 1.0), 'lightfastness': 10, 'pigment_strength': 7},
    'Phthalo Blue': {'rgba': (82, 116, 255, 1.0), 'lightfastness': 10, 'pigment_strength': 9},
    'Cerulean Blue': {'rgba': (0, 128, 238, 1.0), 'lightfastness': 10, 'pigment_strength': 6},
    'Cobalt Blue': {'rgba': (0, 87, 172, 1.0), 'lightfastness': 10, 'pigment_strength': 7},
    'Perm Blue Violet': {'rgba': (72, 11, 129, 1), 'lightfastness': 10, 'pigment_strength': 8},
    'Crimson Red': {'rgba': (255, 26, 26, 1), 'lightfastness': 7, 'pigment_strength': 7},
    'Carmine': {'rgba': (182, 0, 13, 1), 'lightfastness': 7, 'pigment_strength': 8},
    'Rose': {'rgba': (218, 58, 76, 1.0), 'lightfastness': 7, 'pigment_strength': 6},
    'Orange': {'rgba': (239, 118, 32, 1.0), 'lightfastness': 7, 'pigment_strength': 6},
    'Grey': {'rgba': (225, 209, 196, 1.0), 'lightfastness': 7, 'pigment_strength': 4},
    'Green Pale': {'rgba': (0, 145, 101, 1), 'lightfastness': 10, 'pigment_strength': 5},
    'Raw Umber': {'rgba': (92, 43, 10, 1), 'lightfastness': 10, 'pigment_strength': 7},
    'Yellow Ochre': {'rgba': (215, 160, 65, 1), 'lightfastness': 10, 'pigment_strength': 5},
    'Gold Ochre': {'rgba': (231, 144, 29, 1), 'lightfastness': 10, 'pigment_strength': 6},
    'Raw Sienna': {'rgba': (211, 138, 62, 1), 'lightfastness': 10, 'pigment_strength': 5},
    'Burnt Sienna': {'rgba': (200, 98, 53, 1), 'lightfastness': 10, 'pigment_strength': 6},
    'Naples Yellow': {'rgba': (245, 222, 81, 1), 'lightfastness': 10, 'pigment_strength': 4},
    'Cadmium Yellow': {'rgba': (246, 210, 5, 1), 'lightfastness': 7, 'pigment_strength': 9},
    'Burnt Umber': {'rgba': (50, 23, 0, 1.0), 'lightfastness': 10, 'pigment_strength': 7},
    'Vermilion': {'rgba': (244, 29, 4, 1), 'lightfastness': 7, 'pigment_strength': 8},
    'Viridian': {'rgba': (8, 54, 57, 1), 'lightfastness': 10, 'pigment_strength': 7},
    'Fluorescent Peach Red': {'rgba': (255, 112, 177, 1), 'lightfastness': 10, 'pigment_strength': 5},
}

# Precompute LAB values for all available colors
def initialize_color_data():
    for color_name, color_data in available_colors.items():
        rgba = color_data['rgba']
        lab = rgba_to_lab(rgba)
        available_colors[color_name]['lab'] = lab

def rgba_to_lab(rgba):
    """Convert RGBA color to LAB color space."""
    rgb = np.array(rgba[:3]) / 255.0
    lab = color.rgb2lab(rgb[np.newaxis, np.newaxis, :])
    return lab[0, 0, :]

def srgb_to_linear(srgb):
    srgb = srgb / 255.0
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    return linear

def linear_to_srgb(linear):
    srgb = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    return srgb * 255.0

def color_distance(lab_alpha1, lab_alpha2):
    """Calculate color distance between two LAB colors, including alpha."""
    lab1, alpha1 = lab_alpha1[:3], lab_alpha1[3]
    lab2, alpha2 = lab_alpha2[:3], lab_alpha2[3]
    delta_e = colour.delta_E(lab1, lab2, method='CIE 2000')
    delta_alpha = abs(alpha1 - alpha2)
    total_distance = delta_e + delta_alpha
    return total_distance

def adjust_lightness(lab_alpha, lighten=True, factor=0.1):
    """Adjust the lightness of a LAB color."""
    L, a, b, alpha = lab_alpha
    if lighten:
        L = min(100, L + factor * (100 - L))
    else:
        L = max(0, L - factor * L)
    return np.array([L, a, b, alpha])

def blend_over_white(rgba):
    """Blend an RGBA color over a white background."""
    r, g, b, a = rgba
    a = np.clip(a, 0, 1)
    foreground = np.array([r, g, b], dtype=float) * a
    background = np.array([255, 255, 255], dtype=float) * (1 - a)
    blended_rgb = foreground + background
    blended_rgb = np.clip(blended_rgb, 0, 255)
    return blended_rgb.astype(int)

def parse_rgba_string(rgba_str):
    rgba_values = rgba_str.replace('rgba(', '').replace(')', '').split(',')
    return tuple(int(v) if i < 3 else float(v) for i, v in enumerate(rgba_values))

def calculate_mixed_color(mix_ratios):
    """Calculate the mixed RGBA color based on mix ratios and pigment strength."""
    # Compute effective amounts using inverse pigment strength
    amounts = {}
    for color, ratio in mix_ratios.items():
        pigment_strength = available_colors[color]['pigment_strength']
        # Using inverse pigment strength to amplify effect of low-strength pigments
        effective_strength = 1 / pigment_strength
        amounts[color] = ratio * effective_strength

    total_amount = sum(amounts.values())
    if total_amount == 0:
        return (0, 0, 0, 0)

    weights = {color: amount / total_amount for color, amount in amounts.items()}
    weights_array = np.array(list(weights.values()))
    colors_rgba = np.array([available_colors[color]['rgba'] for color in weights.keys()])

    # Mix colors in linear RGB space using weights
    colors_linear_rgb = np.array([srgb_to_linear(colors_rgba[i, :3]) for i in range(len(colors_rgba))])
    mixed_linear_rgb = np.sum(colors_linear_rgb.T * weights_array, axis=1)

    # Convert back to sRGB
    mixed_rgb = linear_to_srgb(mixed_linear_rgb)
    mixed_rgb = np.clip(mixed_rgb, 0, 255).astype(int)

    # Mix alpha values
    alphas = colors_rgba[:, 3]
    mixed_alpha = np.dot(alphas, weights_array)
    mixed_alpha = np.clip(mixed_alpha, 0, 1.0)

    return tuple(mixed_rgb.tolist() + [round(mixed_alpha, 2)])

def select_paints(target_lab_alpha, max_paints=4, base_threshold=7):
    distances = {}
    for color_name, color_data in available_colors.items():
        color_lab_alpha = np.append(color_data['lab'], color_data['rgba'][3])
        dist = color_distance(color_lab_alpha, target_lab_alpha)
        distances[color_name] = dist

    sorted_paints = sorted(distances.items(), key=lambda x: x[1])
    selected_paints = [sorted_paints[0][0]]
    current_distance = sorted_paints[0][1]
    threshold = base_threshold + current_distance * 1.1

    for color_name, dist in sorted_paints[1:]:
        weight_factor = 1 + 0.05 * (len(selected_paints) - 1)
        adjusted_distance = dist * weight_factor
        if adjusted_distance <= threshold and len(selected_paints) < max_paints:
            selected_paints.append(color_name)
        if len(selected_paints) >= max_paints:
            break

    # Ensure Titanium White is included when necessary
    target_L = target_lab_alpha[0]
    if target_L > 70:  # Assuming bright colors have L* > 70
        has_dark_high_pigment = any(
            (available_colors[color]['lab'][0] < 50 and available_colors[color]['pigment_strength'] >= 7)
            for color in selected_paints
        )
        if has_dark_high_pigment and 'Titanium White' not in selected_paints:
            selected_paints.append('Titanium White')
            if len(selected_paints) > max_paints:
                selected_paints = selected_paints[:max_paints]

    return selected_paints

def compute_color_differences(target_rgb, selected_paints):
    """Compute color differences between target RGB and selected paints."""
    color_differences = {}
    for color in selected_paints:
        paint_rgb = np.array(available_colors[color]['rgba'][:3])
        diff = np.linalg.norm(paint_rgb - target_rgb)
        color_differences[color] = diff
    return color_differences

def compute_maximum_ratios(color_differences):
    """Compute maximum ratios for each paint based on color differences."""
    diffs = np.array(list(color_differences.values()))
    diffs = np.maximum(diffs, 1e-6)
    inv_diffs = 1 / diffs
    inv_diffs /= inv_diffs.sum()
    min_max_ratio = 0.05
    max_ratios = min_max_ratio + inv_diffs * (1 - min_max_ratio)
    max_ratios_dict = {
        color: max_ratios[i] for i, color in enumerate(color_differences.keys())
    }
    return max_ratios_dict

def optimize_mixing_ratios(target_lab_alpha, selected_paints):
    target_rgb = color.lab2rgb(target_lab_alpha[:3][np.newaxis, np.newaxis, :])[0, 0, :] * 255
    color_differences = compute_color_differences(target_rgb, selected_paints)
    max_ratios_dict = compute_maximum_ratios(color_differences)

    pigment_strengths = np.array([available_colors[color]['pigment_strength'] for color in selected_paints])
    inverse_strengths = 1 / (pigment_strengths + 1e-6)  # Avoid division by zero

    def objective(ratios):
        # Effective amounts using inverse pigment strength
        effective_amounts = ratios * inverse_strengths
        total_effective_amount = np.sum(effective_amounts)
        if total_effective_amount == 0:
            return 1e6  # Large value to penalize zero amounts

        weights = effective_amounts / total_effective_amount
        colors_rgba = np.array([available_colors[color]['rgba'] for color in selected_paints])
        colors_linear_rgb = np.array([srgb_to_linear(colors_rgba[i, :3]) for i in range(len(colors_rgba))])

        # Mix colors in linear RGB space using weights
        mixed_linear_rgb = np.sum(colors_linear_rgb.T * weights, axis=1)

        # Convert back to sRGB
        mixed_rgb = linear_to_srgb(mixed_linear_rgb)
        mixed_rgb = np.clip(mixed_rgb, 0, 255).astype(int)
        mixed_alpha = np.dot(colors_rgba[:, 3], weights)
        mixed_lab = color.rgb2lab(mixed_rgb[np.newaxis, np.newaxis, :])[0, 0, :]
        mixed_lab_alpha = np.append(mixed_lab, mixed_alpha)
        distance = color_distance(mixed_lab_alpha, target_lab_alpha)

        # Penalize the use of paints with higher pigment strengths
        pigment_penalty = np.sum(pigment_strengths * ratios)

        # Encourage the use of Titanium White when necessary
        titanium_white_index = None
        if 'Titanium White' in selected_paints:
            titanium_white_index = selected_paints.index('Titanium White')
            # If the target color is bright and dark paints are used, encourage Titanium White usage
            target_L = target_lab_alpha[0]
            if target_L > 70:
                has_dark_high_pigment = any(
                    (available_colors[color]['lab'][0] < 50 and available_colors[color]['pigment_strength'] >= 7)
                    for i, color in enumerate(selected_paints) if ratios[i] > 0 and color != 'Titanium White'
                )
                if has_dark_high_pigment:
                    # Penalize low usage of Titanium White
                    titanium_white_usage = ratios[titanium_white_index]
                    white_penalty = 10 * (0.2 - titanium_white_usage) if titanium_white_usage < 0.2 else 0
                    distance += white_penalty

        # Increase the weight of the pigment penalty
        total_penalty = distance + pigment_penalty * 0.1  # Adjust multiplier as needed

        return total_penalty

    max_ratios = np.array([max_ratios_dict[color] for color in selected_paints])
    initial_guess = max_ratios / max_ratios.sum()
    bounds = [(0, max_ratios_dict[color]) for color in selected_paints]
    constraints = {'type': 'eq', 'fun': lambda x: np.sum(x) - 1}
    result = minimize(
        objective, initial_guess, method='SLSQP', bounds=bounds, constraints=constraints
    )

    if result.success:
        ratios = result.x
        ratios = np.where(ratios < 0.01, 0, ratios)
        total = ratios.sum()
        if total > 0:
            ratios /= total
        mix_ratios = {
            color: round(ratios[i], 2)
            for i, color in enumerate(selected_paints) if ratios[i] > 0
        }
        return mix_ratios
    else:
        print("Optimization failed.")
        return None

def generate_mixes(target_rgba):
    output = {}
    blended_rgb = blend_over_white(target_rgba)
    target_rgb = blended_rgb / 255.0
    target_lab = color.rgb2lab(target_rgb[np.newaxis, np.newaxis, :])[0, 0, :]
    target_lab_alpha = np.append(target_lab, 1.0)

    # Generate Slightly Lighter Mix
    lighter_lab_alpha = adjust_lightness(target_lab_alpha, lighten=True, factor=0.05)
    selected_paints_lighter = select_paints(lighter_lab_alpha)
    lighter_mix_ratios = optimize_mixing_ratios(lighter_lab_alpha, selected_paints_lighter)
    lighter_mix = {
        'ratios': lighter_mix_ratios,
        'mixed_color': calculate_mixed_color(lighter_mix_ratios)
    }

    # Actual Mix
    selected_paints_actual = select_paints(target_lab_alpha)
    actual_mix_ratios = optimize_mixing_ratios(target_lab_alpha, selected_paints_actual)
    actual_mix = {
        'ratios': actual_mix_ratios,
        'mixed_color': calculate_mixed_color(actual_mix_ratios)
    }

    # Generate Slightly Darker Mix
    darker_lab_alpha = adjust_lightness(target_lab_alpha, lighten=False, factor=0.05)
    selected_paints_darker = select_paints(darker_lab_alpha)
    darker_mix_ratios = optimize_mixing_ratios(darker_lab_alpha, selected_paints_darker)
    darker_mix = {
        'ratios': darker_mix_ratios,
        'mixed_color': calculate_mixed_color(darker_mix_ratios)
    }

    output['lighter_mix'] = lighter_mix
    output['actual_mix'] = actual_mix
    output['darker_mix'] = darker_mix

    return output

@app.route('/post_colour', methods=['POST'])
def handle_colour_post():
    colour_data = request.json.get('colour')
    print(f"Received color: {colour_data}")
    rgba_tuple = parse_rgba_string(colour_data)
    result = generate_mixes(rgba_tuple)
    return jsonify({'status': 'success', **result})

if __name__ == '__main__':
    initialize_color_data()
    app.run(debug=True, host='0.0.0.0', port=8030)
