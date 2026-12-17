from math import cos, pi, sin
from src.assets.assets import Assets
from src.models.graph import Graph
from src.models.zone import Zone, ZoneType
from src.scheduling.scheduler import Move
from src.simulation.simulation import Simulation
import pygame


class GraphicalRenderer:
    """Draws the map and animates the planned drone movements."""

    WIDTH: int = 1280
    HEIGHT: int = 720
    MARGIN: int = 110
    MAX_SCALE: float = 180.0
    ZONE_RADIUS: int = 20
    FPS: int = 60
    TURN_MS: int = 700

    def __init__(self, graph: Graph, plans: list[list[Move]]) -> None:
        """Open the window and prepare the planned simulation."""
        self.graph = graph
        self.turn_tokens: list[list[str]] = Simulation(plans).turn_tokens()
        self.current_turn: int = 0
        self.paused: bool = False
        self.elapsed_ms: int = 0
        self.fullscreen: bool = False
        self.windowed_size: tuple[int, int] = (self.WIDTH, self.HEIGHT)
        self.single_step: bool = False

        start: Zone | None = graph.start
        assert start is not None
        self.drone_positions: dict[int, tuple[float, float] | None] = {
            drone_id: (float(start.x), float(start.y))
            for drone_id in range(1, graph.nb_drones + 1)
        }
        self.drone_motions: dict[
            int,
            tuple[tuple[float, float], tuple[float, float]],
        ] = {}

        pygame.init()
        self.screen: pygame.Surface = pygame.display.set_mode(
            self.windowed_size, pygame.RESIZABLE
        )
        pygame.display.set_caption("Fly-in")
        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.font: pygame.font.Font = pygame.font.Font(None, 22)
        self.assets: Assets = Assets(self.screen.get_size())

        self.min_x: int = 0
        self.min_y: int = 0
        self.scale: float = 1.0
        self.offset_x: float = 0.0
        self.offset_y: float = 0.0
        self.background: pygame.Surface | None = None

        self._update_layout()
        self._advance_turn()

    def _update_layout(self) -> None:
        """Recalculate map placement and background for the current window."""
        xs: list[int] = [zone.x for zone in self.graph.zones.values()]
        ys: list[int] = [zone.y for zone in self.graph.zones.values()]
        self.min_x, self.min_y = min(xs), min(ys)
        range_x: int = max(xs) - self.min_x
        range_y: int = max(ys) - self.min_y

        width, height = self.screen.get_size()
        avail_w: float = max(width - 2 * self.MARGIN, 1)
        avail_h: float = max(height - 2 * self.MARGIN, 1)
        self.scale = min(
            avail_w / max(range_x, 1),
            avail_h / max(range_y, 1),
            self.MAX_SCALE,
        )
        self.offset_x = (width - range_x * self.scale) / 2
        self.offset_y = (height - range_y * self.scale) / 2

        if self.assets.background is not None:
            self.background = pygame.transform.smoothscale(
                self.assets.background, (width, height)
            )
        else:
            self.background = None

    def _to_pixel(self, x: float, y: float) -> tuple[int, int]:
        """Convert map coordinates to screen pixels."""
        px: float = self.offset_x + (x - self.min_x) * self.scale
        py: float = self.offset_y + (y - self.min_y) * self.scale
        return round(px), round(py)

    def _color(self, name: str | None, default: str = "gray") -> pygame.Color:
        """Return the requested color or a default if it is unknown."""
        try:
            return pygame.Color(name or default)
        except ValueError:
            return pygame.Color(default)

    def _draw_background(self) -> None:
        """Draw the background image or a flat color."""
        if self.background is not None:
            self.screen.blit(self.background, (0, 0))
        else:
            self.screen.fill((5, 5, 20))

    def _draw_text(
        self,
        text: str,
        center: tuple[int, int],
        color: tuple[int, int, int] = (255, 255, 255),
    ) -> None:
        """Draw text centered on a point."""
        label: pygame.Surface = self.font.render(text, True, color)
        self.screen.blit(label, label.get_rect(center=center))

    def _draw_halo(
        self, center: tuple[int, int], color: pygame.Color, radius: int
    ) -> None:
        """Draw a soft glow around a zone."""
        reach: int = radius + 16
        glow: pygame.Surface = pygame.Surface(
            (reach * 2, reach * 2), pygame.SRCALPHA
        )
        steps: int = 8
        for i in range(steps):
            alpha: int = 10 + i * 7
            current: int = reach - i * (reach - radius) // steps
            pygame.draw.circle(
                glow,
                (color.r, color.g, color.b, alpha),
                (reach, reach),
                current,
            )
        self.screen.blit(glow, glow.get_rect(center=center))

    def _draw_connections(self) -> None:
        """Draw all connections beneath the zones."""
        for conn in self.graph.connections.values():
            start_px: tuple[int, int] = self._to_pixel(
                conn.zone_a.x, conn.zone_a.y
            )
            end_px: tuple[int, int] = self._to_pixel(
                conn.zone_b.x, conn.zone_b.y
            )
            blocked: bool = conn.zone_a.is_blocked or conn.zone_b.is_blocked
            if blocked:
                pygame.draw.line(
                    self.screen, (50, 50, 60), start_px, end_px, 2
                )
                continue

            glow: tuple[int, int, int] = (35, 50, 90)
            core: tuple[int, int, int] = (110, 140, 210)
            pygame.draw.line(self.screen, glow, start_px, end_px, 9)
            pygame.draw.line(self.screen, core, start_px, end_px, 3)

            if conn.max_link_capacity > 1:
                mid: tuple[int, int] = (
                    (start_px[0] + end_px[0]) // 2,
                    (start_px[1] + end_px[1]) // 2,
                )
                pygame.draw.circle(self.screen, (20, 25, 50), mid, 13)
                pygame.draw.circle(self.screen, core, mid, 13, 1)
                self._draw_text(str(conn.max_link_capacity), mid)

    def _is_dead_end(self, zone: Zone) -> bool:
        """Return whether a regular zone has at most one connection."""
        if zone.is_start or zone.is_end or zone.is_blocked:
            return False
        return len(self.graph.connections_of(zone)) <= 1

    def _draw_zones(self) -> None:
        """Draw zones, including blocked zones and dead ends."""
        for zone in self.graph.zones.values():
            if zone.is_blocked or self._is_dead_end(zone):
                self._draw_blocked(zone)
                center: tuple[int, int] = self._to_pixel(zone.x, zone.y)
                self._draw_text(
                    zone.name,
                    (center[0], center[1] + self.ZONE_RADIUS + 14),
                )
            else:
                self._draw_reachable_zone(zone)

    def _draw_reachable_zone(self, zone: Zone) -> None:
        """Draw a reachable zone with its label and type."""
        center: tuple[int, int] = self._to_pixel(zone.x, zone.y)
        color: pygame.Color = self._color(zone.color)
        radius: int = self.ZONE_RADIUS
        if zone.is_start or zone.is_end:
            radius += 6

        self._draw_halo(center, color, radius)
        pygame.draw.circle(self.screen, color, center, radius)

        ring_color: tuple[int, int, int] = (255, 255, 255)
        ring_width: int = 2
        if zone.zone_type == ZoneType.RESTRICTED:
            ring_color = (255, 70, 70)
            ring_width = 4
        elif zone.zone_type == ZoneType.PRIORITY:
            pygame.draw.circle(
                self.screen, (255, 215, 0), center, radius + 5, 2
            )
        pygame.draw.circle(self.screen, ring_color, center, radius, ring_width)

        self._draw_text(zone.name, (center[0], center[1] + radius + 14))

        tag: str = ""
        tag_color: tuple[int, int, int] = (120, 255, 140)
        if zone.is_start:
            tag = "START"
        elif zone.is_end:
            tag = "GOAL"
            tag_color = (255, 210, 90)
        if tag:
            self._draw_text(
                tag, (center[0], center[1] - radius - 14), tag_color
            )

        capacity: int | None = zone.capacity
        if capacity is not None and capacity > 1:
            badge: tuple[int, int] = (center[0] + radius, center[1] - radius)
            pygame.draw.circle(self.screen, (20, 25, 50), badge, 13)
            pygame.draw.circle(self.screen, (255, 255, 255), badge, 13, 1)
            self._draw_text(f"x{capacity}", badge)

    def _draw_blocked(self, zone: Zone) -> None:
        """Draw a blocked zone or dead end as a black hole."""
        center: tuple[int, int] = self._to_pixel(zone.x, zone.y)
        hole: pygame.Surface | None = self.assets.black_hole
        if hole is not None:
            self.screen.blit(hole, hole.get_rect(center=center))
            return
        pygame.draw.circle(self.screen, (0, 0, 0), center, self.ZONE_RADIUS)
        pygame.draw.circle(
            self.screen, (255, 140, 40), center, self.ZONE_RADIUS, 3
        )

    def _advance_turn(self) -> None:
        """Start animating every drone movement in the next turn."""
        if self.current_turn >= len(self.turn_tokens):
            return

        self.drone_motions.clear()
        self.elapsed_ms = 0

        for token in self.turn_tokens[self.current_turn]:
            drone_text, label = token.split("-", 1)
            drone_id: int = int(drone_text[1:])
            start: tuple[float, float] | None = self.drone_positions[drone_id]

            if start is None:
                continue

            target: tuple[float, float] | None = None

            if label in self.graph.zones:
                zone: Zone = self.graph.zones[label]
                target = (float(zone.x), float(zone.y))
                if zone is self.graph.end:
                    self.drone_positions[drone_id] = None
                else:
                    self.drone_positions[drone_id] = target

            else:
                origin_name, separator, destination_name = label.partition("-")
                if not separator:
                    continue

                origin: Zone | None = self.graph.zones.get(origin_name)
                destination: Zone | None = self.graph.zones.get(destination_name)
                if origin is None or destination is None:
                    continue

                target = (
                    (origin.x + destination.x) / 2,
                    (origin.y + destination.y) / 2,
                )
                self.drone_positions[drone_id] = target

            if target is not None:
                self.drone_motions[drone_id] = (start, target)

        self.current_turn += 1

    def _draw_drones(self) -> None:
        """Draw drones at their interpolated positions."""
        progress: float = min(self.elapsed_ms / self.TURN_MS, 1.0)

        for drone_id, position in self.drone_positions.items():
            motion = self.drone_motions.get(drone_id)

            if motion is not None:
                start, target = motion
                position = (
                    start[0] + (target[0] - start[0]) * progress,
                    start[1] + (target[1] - start[1]) * progress,
                )

            if position is None:
                continue

            center: tuple[int, int] = self._to_pixel(*position)
            ship: pygame.Surface | None = self.assets.ship

            if ship is not None:
                rect: pygame.Rect = ship.get_rect(center=center)
                self.screen.blit(ship, rect)
            else:
                pygame.draw.circle(
                    self.screen, (255, 245, 120), center, 8
                )

            self._draw_text(f"D{drone_id}", (center[0], center[1] - 25))

    def _draw_status(self) -> None:
        """Draw the turn counter and keyboard controls."""
        total: int = len(self.turn_tokens)
        state: str = "Paused" if self.paused else "Playing"
        if self.current_turn >= total:
            state = "Finished"

        width, height = self.screen.get_size()
        self._draw_text(
            f"Turn {self.current_turn}/{total}  |  {state}",
            (width // 2, 28),
        )
        self._draw_text(
            "SPACE: pause/resume   RIGHT: next turn   R: restart   "
            "F11: fullscreen   ESC: quit",
            (width // 2, height - 24),
        )

    def _restart(self) -> None:
        """Return all drones and the turn counter to their initial state."""
        start: Zone | None = self.graph.start
        assert start is not None

        for drone_id in self.drone_positions:
            self.drone_positions[drone_id] = (float(start.x), float(start.y))

        self.drone_motions.clear()
        self.current_turn = 0
        self.elapsed_ms = 0
        self.single_step = False
        self.paused = False
        self._advance_turn()

    def _toggle_fullscreen(self) -> None:
        """Switch between the resizable window and fullscreen."""
        if self.fullscreen:
            self.screen = pygame.display.set_mode(
                self.windowed_size, pygame.RESIZABLE
            )
            self.fullscreen = False
        else:
            self.windowed_size = self.screen.get_size()
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.fullscreen = True
        self._update_layout()

    def run(self) -> None:
        """Run the animation until the user closes the window."""
        running: bool = True
        try:
            while running:
                elapsed: int = self.clock.tick(self.FPS)

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False

                    elif event.type == pygame.VIDEORESIZE:
                        if not self.fullscreen:
                            self.screen = pygame.display.set_mode(
                                event.size, pygame.RESIZABLE
                            )
                            self._update_layout()

                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            running = False

                        elif event.key == pygame.K_F11:
                            self._toggle_fullscreen()

                        elif event.key == pygame.K_SPACE:
                            self.paused = not self.paused

                        elif event.key == pygame.K_RIGHT and self.paused:
                            if (
                                self.drone_motions
                                and self.elapsed_ms < self.TURN_MS
                            ):
                                self.single_step = True
                            else:
                                self._advance_turn()
                                self.single_step = True

                            self.paused = False

                        elif event.key == pygame.K_r:
                            self._restart()

                if not self.paused and self.drone_motions:
                    self.elapsed_ms = min(
                        self.elapsed_ms + elapsed,
                        self.TURN_MS,
                    )

                    if self.elapsed_ms >= self.TURN_MS:
                        if self.single_step:
                            self.paused = True
                            self.single_step = False
                        elif self.current_turn < len(self.turn_tokens):
                            self._advance_turn()

                self._draw_background()
                self._draw_connections()
                self._draw_zones()
                self._draw_drones()
                self._draw_status()
                pygame.display.flip()
        finally:
            pygame.quit()
