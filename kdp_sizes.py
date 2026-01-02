"""
Amazon KDP Book Size Definitions
All sizes are in inches (width x height)
"""

# Standard Amazon KDP Book Sizes
KDP_SIZES = {
    "5 x 8 in": (5, 8),
    "5.25 x 8 in": (5.25, 8),
    "5.5 x 8.5 in": (5.5, 8.5),
    "6 x 9 in": (6, 9),
    "6.14 x 9.21 in": (6.14, 9.21),
    "6.69 x 9.61 in": (6.69, 9.61),
    "7 x 10 in": (7, 10),
    "7.44 x 9.69 in": (7.44, 9.69),
    "7.5 x 9.25 in": (7.5, 9.25),
    "8 x 10 in": (8, 10),
    "8.5 x 8.5 in": (8.5, 8.5),
    "8.5 x 11 in": (8.5, 11),
    "8.27 x 11.69 in (A4)": (8.27, 11.69),
}

# DPI for high-quality print
PRINT_DPI = 300

# Bleed settings (in inches) - Amazon KDP requires 0.125 inch bleed for full-bleed
BLEED_SIZE = 0.125

def get_size_names():
    """Return list of available size names"""
    return list(KDP_SIZES.keys())

def get_size_dimensions(size_name):
    """Return (width, height) in inches for given size name"""
    return KDP_SIZES.get(size_name, (8.5, 11))

def inches_to_pixels(inches, dpi=PRINT_DPI):
    """Convert inches to pixels at given DPI"""
    return int(inches * dpi)

def get_page_pixels(size_name, dpi=PRINT_DPI):
    """Return (width_px, height_px) for given size at specified DPI"""
    width, height = get_size_dimensions(size_name)
    return (inches_to_pixels(width, dpi), inches_to_pixels(height, dpi))
