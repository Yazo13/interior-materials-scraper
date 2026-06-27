"""კედლის საღებავის რეალური ფერები — კურირებული პალიტრა (10 ფერი).

ეს არ მოდის სკრაპერიდან: მაღაზიებში საღებავი თეთრი ფუძით იყიდება და ფერს
ადგილზე უმატებენ (tinting), ანუ კატალოგში ფიქსირებული ფერი არ არსებობს.
3D-ში მომხმარებელი ამ პალიტრიდან ირჩევს კედლის ფერს (color picker swatch).
"""

# ნამდვილი, ინტერიერისთვის გავრცელებული ფერები (name_ka, name_en, hex)
WALL_PAINT_COLORS = [
    ("თეთრი", "Pure White", "#FFFFFF"),
    ("რძისფერი", "Cream", "#F4ECD8"),
    ("ღია ნაცრისფერი", "Light Gray", "#D6D2CB"),
    ("ანთრაციტი", "Charcoal", "#3C3F41"),
    ("ღია ცისფერი", "Powder Blue", "#C3D8E6"),
    ("ღრმა ლურჯი", "Navy Blue", "#2C3E50"),
    ("ფისტისფერი", "Sage Green", "#A7B89B"),
    ("ქვიშისფერი", "Sand Beige", "#E2D2B3"),
    ("ტერაკოტა", "Terracotta", "#C16A4F"),
    ("ვარდისფერი", "Blush Pink", "#E7C9C6"),
]

CATEGORY = "wall-paint-colors"


def get_color_materials() -> list[dict]:
    """ფერები material-ის ფორმატში (იგივე ველები + `color` hex)."""
    out = []
    for i, (name_ka, name_en, hex_code) in enumerate(WALL_PAINT_COLORS, 1):
        out.append({
            "source": "curated",
            "category": CATEGORY,
            "sku": f"color-{i:02d}",
            "name": f"{name_ka} ({name_en})",
            "name_en": name_en,
            "color": hex_code,        # ← მთავარი ველი 3D-სთვის
            "url": None,
            "image": None,
            "price": None,
            "old_price": None,
            "currency": None,
            "unit": "m2",
            "dimensions": None,
            "scraped_at": None,
        })
    return out
