DEFAULT_BACKGROUND_COLOR = "#3577B4"
DEFAULT_FOREGROUND_COLOR = "#EB6648"
NOT_SIGNIFICANT_COLOR = "#828282"


def point_colors(background: str, foreground: str) -> dict[str, str]:
    return {
        "down-regulated": background,
        "up-regulated": foreground,
        "not significant": NOT_SIGNIFICANT_COLOR,
    }
