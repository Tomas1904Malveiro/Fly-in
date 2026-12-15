from src.assets.assets import Assets
from src.models.connection import Connection
from src.models.graph import Graph
from src.models.zone import Zone
import pygame


class GraphicalRenderer:
    """Draws the network (and later the drones) in a pygame window."""

    WIDTH: int = 1280
    HEIGHT: int = 720
    MARGIN: int = 110
    MAX_SCALE: float = 180.0
    ZONE_RADIUS: int = 20
    FPS: int = 60

    def __init__(self, graph: Graph) -> None:
        """Open the window and prepare the coordinate conversion."""
        self.graph = graph
        pygame.init()
        self.screen: pygame.Surface = pygame.display.set_mode(
            (self.WIDTH, self.HEIGHT)
        )
        pygame.display.set_caption("Fly-in")
        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.font: pygame.font.Font = pygame.font.Font(None, 22)
        self.assets: Assets = Assets((self.WIDTH, self.HEIGHT))

        self.min_x: int = 0
        self.min_y: int = 0
        self.scale: float = 1.0
        self.offset_x: float = 0.0
        self.offset_y: float = 0.0
        self._compute_scale()

    def _compute_scale(self) -> None:
        """Work out how map coordinates become pixels."""
        xs: list[int] = [z.x for z in self.graph.zones.values()]
        ys: list[int] = [z.y for z in self.graph.zones.values()]
        self.min_x, self.min_y = min(xs), min(ys)
        range_x: int = max(xs) - self.min_x
        range_y: int = max(ys) - self.min_y

        avail_w: float = self.WIDTH - 2 * self.MARGIN
        avail_h: float = self.HEIGHT - 2 * self.MARGIN
        self.scale = min(
            avail_w / max(range_x, 1),
            avail_h / max(range_y, 1),
            self.MAX_SCALE,
        )
        self.offset_x = (self.WIDTH - range_x * self.scale) / 2
        self.offset_y = (self.HEIGHT - range_y * self.scale) / 2

    def _to_pixel(self, x: float, y: float) -> tuple[int, int]:
        """Convert map coordinates to screen pixels."""
        px: float = self.offset_x + (x - self.min_x) * self.scale
        py: float = self.offset_y + (y - self.min_y) * self.scale
        return round(px), round(py)

    def _color(self, name: str | None, default: str = "gray") -> pygame.Color:
        """Return the color for a name, or the default if it is unknown."""
        try:
            return pygame.Color(name or default)
        except ValueError:
            return pygame.Color(default)

    def _draw_background(self) -> None:
        """Draw the space background (or a flat color without image)."""
        if self.assets.background is not None:
            self.screen.blit(self.assets.background, (0, 0))
        else:
            self.screen.fill((5, 5, 20))

    def _draw_connections(self) -> None:
        """Draw every connection, below the zones."""
        conn: Connection
        for conn in self.graph.connections.values():
            start_px: tuple[int, int] = self._to_pixel(
                conn.zone_a.x, conn.zone_a.y
            )
            end_px: tuple[int, int] = self._to_pixel(
                conn.zone_b.x, conn.zone_b.y
            )
            dimmed: bool = conn.zone_a.is_blocked or conn.zone_b.is_blocked
            color: tuple[int, int, int] = (50, 50, 60)
            if not dimmed:
                color = (90, 110, 160)
            pygame.draw.line(self.screen, color, start_px, end_px, 3)
            # TODO 1: brilho. Desenha primeiro uma linha mais larga e
            #   escura por baixo, e depois a fina e clara por cima.
            # TODO 2: se conn.max_link_capacity > 1, escrever o número
            #   no ponto médio da ligação.

    def _draw_zones(self) -> None:
        """Draw every zone."""
        zone: Zone
        for zone in self.graph.zones.values():
            if zone.is_blocked:
                self._draw_blocked(zone)
            else:
                self._draw_zone(zone)

    def _draw_zone(self, zone: Zone) -> None:
        """Draw a reachable zone as a disc in its own color."""
        center: tuple[int, int] = self._to_pixel(zone.x, zone.y)
        color: pygame.Color = self._color(zone.color)
        pygame.draw.circle(self.screen, color, center, self.ZONE_RADIUS)
        pygame.draw.circle(
            self.screen, (255, 255, 255), center, self.ZONE_RADIUS, 2
        )
        label: pygame.Surface = self.font.render(
            zone.name, True, (255, 255, 255)
        )
        rect: pygame.Rect = label.get_rect(
            center=(center[0], center[1] + self.ZONE_RADIUS + 14)
        )
        self.screen.blit(label, rect)
        # TODO 3: halo à volta da zona (círculos concêntricos numa
        #   Surface com pygame.SRCALPHA, colados com blit).
        # TODO 4: distinguir os tipos pelo anel: restricted a vermelho,
        #   priority mais grosso ou duplo.
        # TODO 5: start e end maiores, com o texto "START" / "GOAL".
        # TODO 6: se zone.max_drones > 1, escrever o número ao lado.

    def _draw_blocked(self, zone: Zone) -> None:
        """Draw a blocked zone as a black hole."""
        center: tuple[int, int] = self._to_pixel(zone.x, zone.y)
        hole: pygame.Surface | None = self.assets.black_hole
        if hole is not None:
            self.screen.blit(hole, hole.get_rect(center=center))
            return
        pygame.draw.circle(self.screen, (0, 0, 0), center, self.ZONE_RADIUS)
        pygame.draw.circle(
            self.screen, (255, 140, 40), center, self.ZONE_RADIUS, 3
        )

    def run(self) -> None:
        """Run the window loop until the user closes it."""
        running: bool = True
        try:
            while running:
                self.clock.tick(self.FPS)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            running = False
                self._draw_background()
                self._draw_connections()
                self._draw_zones()
                pygame.display.flip()
        finally:
            pygame.quit()
