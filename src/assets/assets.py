from pathlib import Path
import pygame
import sys

ASSETS_DIR = Path(__file__).resolve().parent


class Assets:
    """Loads the GUI images. Any image that fails to load is None."""

    def __init__(self, window_size: tuple[int, int]) -> None:
        """Load and prepare every image (needs the display created)."""
        self.background: pygame.Surface | None = self._load_background(
            window_size
        )
        self.ship: pygame.Surface | None = self._load_ship(64)
        self.black_hole: pygame.Surface | None = self._load_black_hole(110)

    def _load(self, name: str) -> pygame.Surface | None:
        """Load one file, or return None if anything goes wrong."""
        try:
            image: pygame.Surface = pygame.image.load(str(ASSETS_DIR / name))
            return image.convert_alpha()
        except (pygame.error, FileNotFoundError):
            print(f"warning: could not load {name}", file=sys.stderr)
            return None

    def _load_background(
        self, size: tuple[int, int]
    ) -> pygame.Surface | None:
        """Scale the background to the window and darken it."""
        image: pygame.Surface | None = self._load("background.jpg")
        if image is None:
            return None

        image = pygame.transform.smoothscale(image, size)
        shade: pygame.Surface = pygame.Surface(size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        image.blit(shade, (0, 0))
        return image

    def _load_ship(self, width: int) -> pygame.Surface | None:
        """Trim the empty margins and scale the ship keeping its ratio."""
        image: pygame.Surface | None = self._load("ship.png")
        if image is None:
            return None

        image = image.subsurface(image.get_bounding_rect()).copy()
        height: int = width * image.get_height() // image.get_width()
        return pygame.transform.smoothscale(image, (width, height))

    def _load_black_hole(self, diameter: int) -> pygame.Surface | None:
        """Cut the black hole to a soft-edged circle and scale it."""
        image: pygame.Surface | None = self._load("black_hole.png")
        if image is None:
            return None

        width, height = image.get_size()
        center: tuple[int, int] = (width // 2, height // 2)
        radius: int = int(min(width, height) * 0.42)
        feather: int = 30
        mask: pygame.Surface = pygame.Surface((width, height), pygame.SRCALPHA)

        for i in range(feather):
            alpha: int = 255 * (i + 1) // feather
            pygame.draw.circle(
                mask, (255, 255, 255, alpha), center, radius - i
            )

        image.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return pygame.transform.smoothscale(image, (diameter, diameter))
