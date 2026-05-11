"""
Image generation utilities for text overlays.
"""

import os
from PIL import Image, ImageDraw, ImageFont
from config.constants import BACKGROUND_IMAGE_PATH, FONT_PATH


def text_on_image(
    text: str,
    output_path: str,
    font_path: str = FONT_PATH,
    font_size: int = 80,
    text_color: tuple = (255, 255, 255, 255),
    box_color: tuple = (0, 0, 0, 128),
    box_shape: str = "rounded_rectangle",
    corner_radius: int = 20,
    padding_left: int = 15,
    padding_right: int = 15,
    padding_top: int = 30,
    padding_bottom: int = 40,
    side_image_path: str = None,
    side: str = "left",
    side_image_scale: float = 1.0,
    side_image_padding: int = 20,
    image_text_spacing: int = 20,
):
    """Generate an image with text overlay."""
    background = Image.open(BACKGROUND_IMAGE_PATH).convert("RGBA")
    bg_width, bg_height = background.size

    font = ImageFont.truetype(font_path, font_size)
    dummy_draw = ImageDraw.Draw(background)
    text_bbox = dummy_draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]

    # Double left/right padding if no icon
    if not side_image_path:
        padding_left *= 2
        padding_right *= 2

    extra_left = 0
    extra_right = 0
    side_img_resized = None
    side_img_width = 0

    if side_image_path:
        side_img = Image.open(side_image_path).convert("RGBA")
        target_height = int((text_height + padding_top + padding_bottom - 2 * side_image_padding) * side_image_scale)
        aspect_ratio = side_img.width / side_img.height
        side_img_resized = side_img.resize((int(target_height * aspect_ratio), target_height))
        side_img_width = side_img_resized.width
        if side == "left":
            extra_left = side_img_width + image_text_spacing + 2 * side_image_padding
        else:  # right
            extra_right = side_img_width + image_text_spacing + 2 * side_image_padding

    box_width = text_width + padding_left + padding_right + extra_left + extra_right
    box_height = text_height + padding_top + padding_bottom

    x = (bg_width - box_width) // 2
    y = (bg_height - box_height) // 2

    crop_left = max(x - padding_left, 0)
    crop_top = max(y - padding_top, 0)
    crop_right = min(x + box_width + padding_right, bg_width)
    crop_bottom = min(y + box_height + padding_bottom, bg_height)
    cropped_bg = background.crop((crop_left, crop_top, crop_right, crop_bottom))

    box_x = padding_left
    box_y = padding_top
    box_coords = [box_x, box_y, box_x + box_width, box_y + box_height]

    overlay = Image.new("RGBA", cropped_bg.size, (255, 255, 255, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    if box_shape == "ellipse":
        overlay_draw.ellipse(box_coords, fill=box_color)
    elif box_shape == "rounded_rectangle":
        overlay_draw.rounded_rectangle(box_coords, radius=corner_radius, fill=box_color)
    else:
        overlay_draw.rectangle(box_coords, fill=box_color)

    combined = Image.alpha_composite(cropped_bg, overlay)

    if side_img_resized:
        group_width = text_width + side_img_width + image_text_spacing
        content_x = box_x + ((box_width - padding_left - padding_right - group_width) // 2) + padding_left
        img_y = box_y + side_image_padding

        if side == "left":
            img_x = content_x
            text_x = img_x + side_img_width + image_text_spacing
        else:  # right
            text_x = content_x
            img_x = text_x + text_width + image_text_spacing

        combined.paste(side_img_resized, (img_x, img_y), side_img_resized)
    else:
        text_x = box_x + ((box_width - padding_left - padding_right - text_width) // 2) + padding_left

    text_y = box_y + padding_top
    combined_draw = ImageDraw.Draw(combined)
    combined_draw.text((text_x, text_y), text, font=font, fill=text_color)

    combined.save(output_path, format="PNG")