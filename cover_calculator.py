"""
Amazon KDP Cover Calculator and Generator
Calculates cover dimensions based on page count and generates print-ready covers
"""

# Amazon KDP Paper Types and their page thickness (in inches per page)
PAPER_TYPES = {
    "White Paper": 0.002252,      # Standard white paper
    "Cream Paper": 0.002500,      # Cream/off-white paper
    "Color Paper (Premium)": 0.002347,  # Premium color paper
    "Color Paper (Standard)": 0.002143,  # Standard color paper
}

# Amazon KDP Bleed Settings
BLEED_SIZE = 0.125  # inches

# Safe zone (keep text/important elements away from edges)
SAFE_ZONE = 0.25  # inches from each edge

# Spine minimum width requirements
MIN_SPINE_FOR_TEXT = 0.5  # inches (minimum to display spine text)


class KDPCoverCalculator:
    """
    Calculate Amazon KDP cover dimensions based on book specifications
    
    Formula:
    - Spine Width = Page Count × Paper Thickness
    - Full Cover Width = Front Width + Spine Width + Back Width + (2 × Bleed)
    - Full Cover Height = Page Height + (2 × Bleed)
    """
    
    def __init__(self, page_width, page_height, page_count, paper_type="White Paper", has_bleed=True):
        """
        Initialize cover calculator
        
        Args:
            page_width: Interior page width in inches
            page_height: Interior page height in inches
            page_count: Total number of pages (must be even)
            paper_type: Type of paper (affects spine width)
            has_bleed: Whether to include bleed area
        """
        self.page_width = page_width
        self.page_height = page_height
        self.page_count = page_count
        self.paper_type = paper_type
        self.has_bleed = has_bleed
        self.bleed = BLEED_SIZE if has_bleed else 0
        
        # Get paper thickness
        self.paper_thickness = PAPER_TYPES.get(paper_type, PAPER_TYPES["White Paper"])
        
    def calculate_spine_width(self):
        """Calculate spine width based on page count"""
        return self.page_count * self.paper_thickness
    
    def calculate_cover_dimensions(self):
        """
        Calculate full cover dimensions
        
        Returns:
            dict with all cover dimensions
        """
        spine_width = self.calculate_spine_width()
        
        # Full cover dimensions (with bleed)
        full_width = (self.page_width * 2) + spine_width + (self.bleed * 2)
        full_height = self.page_height + (self.bleed * 2)
        
        # Individual component dimensions
        front_width = self.page_width + self.bleed  # includes outside bleed only
        back_width = self.page_width + self.bleed   # includes outside bleed only
        
        # Safe zones (where to keep text/important elements)
        safe_left = self.bleed + SAFE_ZONE
        safe_right = full_width - self.bleed - SAFE_ZONE
        safe_top = self.bleed + SAFE_ZONE
        safe_bottom = full_height - self.bleed - SAFE_ZONE
        
        # Spine boundaries on the full cover
        spine_start_x = self.page_width + self.bleed  # where spine begins
        spine_end_x = spine_start_x + spine_width     # where spine ends
        
        return {
            # Full cover
            "full_width": full_width,
            "full_height": full_height,
            
            # Spine
            "spine_width": spine_width,
            "spine_start_x": spine_start_x,
            "spine_end_x": spine_end_x,
            "can_have_spine_text": spine_width >= MIN_SPINE_FOR_TEXT,
            
            # Component widths
            "front_width": front_width,
            "back_width": back_width,
            
            # Bleed
            "bleed": self.bleed,
            
            # Safe zones
            "safe_zone": SAFE_ZONE,
            "safe_left": safe_left,
            "safe_right": safe_right,
            "safe_top": safe_top,
            "safe_bottom": safe_bottom,
            
            # Paper info
            "paper_type": self.paper_type,
            "page_count": self.page_count,
            
            # Pixel dimensions at 300 DPI
            "full_width_px": int(full_width * 300),
            "full_height_px": int(full_height * 300),
            "spine_width_px": int(spine_width * 300),
        }
    
    def get_cover_summary(self):
        """Get a human-readable summary of cover dimensions"""
        dims = self.calculate_cover_dimensions()
        
        summary = f"""
Amazon KDP Cover Dimensions
===========================
Page Size: {self.page_width}" × {self.page_height}"
Page Count: {self.page_count} pages
Paper Type: {self.paper_type}
Bleed: {'Yes (0.125")' if self.has_bleed else 'No'}

Full Cover: {dims['full_width']:.3f}" × {dims['full_height']:.3f}"
            ({dims['full_width_px']} × {dims['full_height_px']} px at 300 DPI)

Spine Width: {dims['spine_width']:.3f}" ({dims['spine_width_px']} px)
Spine Text: {'✓ Allowed' if dims['can_have_spine_text'] else '✗ Too narrow'}

Front Cover: {dims['front_width']:.3f}" × {dims['full_height']:.3f}"
Back Cover: {dims['back_width']:.3f}" × {dims['full_height']:.3f}"
"""
        return summary.strip()


def get_paper_types():
    """Return list of available paper types"""
    return list(PAPER_TYPES.keys())


def calculate_minimum_pages_for_spine_text(page_width, page_height, paper_type="White Paper"):
    """
    Calculate minimum page count needed for spine text
    
    Returns:
        int: Minimum page count for spine text (0.5" spine)
    """
    thickness = PAPER_TYPES.get(paper_type, PAPER_TYPES["White Paper"])
    return int(MIN_SPINE_FOR_TEXT / thickness) + 1


# Example usage
if __name__ == "__main__":
    # Example: 8.5x8.5 inch book with 50 pages
    calc = KDPCoverCalculator(
        page_width=8.5,
        page_height=8.5,
        page_count=50,
        paper_type="White Paper",
        has_bleed=True
    )
    
    print(calc.get_cover_summary())
    print("\nDetailed dimensions:")
    for key, value in calc.calculate_cover_dimensions().items():
        print(f"  {key}: {value}")
