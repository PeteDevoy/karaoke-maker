#!/usr/bin/env python3
"""Create default gradient background image."""

from PIL import Image, ImageDraw
import os


def create_gradient(width, height, top_color, bottom_color, output_path):
    """Create a gradient background image."""
    image = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(image)

    for y in range(height):
        # Linear interpolation between colors
        ratio = y / height
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)

        draw.line([(0, y), (width, y)], fill=(r, g, b))

    image.save(output_path)
    print(f"Created gradient background: {output_path}")


if __name__ == "__main__":
    # Ensure assets directory exists
    os.makedirs("assets", exist_ok=True)

    # Create default blue-purple gradient
    create_gradient(
        1920,
        1080,
        (30, 60, 114),    # Dark blue
        (142, 45, 226),   # Purple
        "assets/default_bg.png"
    )
