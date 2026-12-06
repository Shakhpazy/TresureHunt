"""Live Bayesian heatmap using the existing Pygame palette."""
import pygame

from bayesian.environment import CONFIGURATIONS, NOISE_LEVELS
from bayesian.session import BayesianSession
from grid import STATIC_WALLS, TRAP
from gui import (BACKGROUND_COLOR, BUTTON_AREA_BACKGROUND, BUTTON_BACKGROUND,
                 BUTTON_TEXT_COLOR, GRID_COLOR, START_BACKGROUND, TRAP_BACKGROUND, WALL_BACKGROUND)

CELL_SIZE = 32
SCREEN_SIZE = (1000, 720)


class BayesianGui:
    def __init__(self, seed=0):
        pygame.init()
        self.screen = pygame.display.set_mode(SCREEN_SIZE)
        pygame.display.set_caption("Treasure Hunt - Bayesian inference")
        self.font = pygame.font.Font(None, 23)
        self.small_font = pygame.font.Font(None, 19)
        self.session = BayesianSession(seed)
        self.noise = "medium"
        self.running = False
        self.next_step_at = 0
        self.buttons = {name: pygame.Rect(680, 58 + index * 44, 300, 34)
                        for index, name in enumerate(("run", "step", "reset", "new", "noise", "configuration", "back"))}

    def handle_action(self, action):
        if action == "back":
            return True
        if action == "run":
            self.running = not self.running and not self.session.finished()
        elif action == "step":
            self.running = False
            self.session.step()
        else:
            self.running = False
            if action == "reset":
                self.session.reset()
            elif action == "new":
                self.session.reset(seed=self.session.seed + 1)
            elif action == "noise":
                names = list(NOISE_LEVELS)
                self.noise = names[(names.index(self.noise) + 1) % len(names)]
                self.session.reset(sensor=NOISE_LEVELS[self.noise])
            elif action == "configuration":
                names = list(CONFIGURATIONS)
                selected = names[(names.index(self.session.configuration) + 1) % len(names)]
                self.session.reset(configuration=selected)
        return False

    def text(self, text, position, color=(30, 41, 59), small=False):
        font = self.small_font if small else self.font
        self.screen.blit(font.render(text, True, color), position)

    def draw(self):
        session = self.session
        self.screen.fill(BACKGROUND_COLOR)
        pygame.draw.rect(self.screen, BUTTON_AREA_BACKGROUND, (660, 0, 340, 720))
        self.text("Bayesian treasure hunt - hidden treasure locations", (20, 18))
        posterior = session.belief.posterior()
        maximum = max(posterior.values(), default=0) or 1
        visited = set(session.path)
        for row, values in enumerate(session.grid):
            for col, symbol in enumerate(values):
                cell = row, col
                rect = pygame.Rect(10 + col * CELL_SIZE, 52 + row * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                intensity = posterior.get(cell, 0) / maximum
                color = (255, int(250 - 170 * intensity), int(235 - 200 * intensity))
                if symbol == STATIC_WALLS:
                    color = WALL_BACKGROUND
                elif symbol == TRAP:
                    color = TRAP_BACKGROUND
                elif cell in visited:
                    color = (213, 230, 240)
                pygame.draw.rect(self.screen, color, rect)
                pygame.draw.rect(self.screen, GRID_COLOR, rect, 1)
                if symbol == TRAP:
                    self.text("X", (rect.x + 9, rect.y + 8), BUTTON_TEXT_COLOR)
                if cell == session.environment.position:
                    pygame.draw.circle(self.screen, START_BACKGROUND, rect.center, 12)
        labels = dict(run="Pause" if self.running else "Run hunt", step="Step scan / move",
                      reset="Reset same seed", new="New seed", noise=f"Noise: {self.noise} >",
                      configuration=f"Grid: {session.configuration} >", back="Back to search algorithms")
        for name, rect in self.buttons.items():
            pygame.draw.rect(self.screen, BUTTON_BACKGROUND, rect)
            self.text(labels[name], (rect.x + 12, rect.y + 7), BUTTON_TEXT_COLOR)
        result = session.result()
        lines = [f"Seed {session.seed} | FP {session.sensor.false_positive:.2f} / FN {session.sensor.false_negative:.2f}",
                 f"Treasures: {result['treasures']} / {result['total_treasures']}",
                 f"Moves: {session.moves} / {session.max_moves}",
                 f"Scans: {session.scans} | readings: {session.readings}",
                 f"Entropy: {session.belief.entropy():.3f} bits",
                 f"Traps: {result['traps']} | score: {result['score']:.2f}",
                 f"Compute time: {session.elapsed:.3f}s", session.last_action,
                 "Complete" if result["success"] else "Move limit reached" if result["capped"] else "Exploring",
                 "Orange = higher belief (auto-scaled)", "Blue = visited; green = agent", "Space run/pause | N step | Esc back"]
        for index, line in enumerate(lines):
            self.text(line, (680, 384 + index * 25), BUTTON_TEXT_COLOR, small=True)
        self.text(f"Heatmap peak: {maximum:.5f} | A* routes around known walls/traps", (12, 695), small=True)
        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return False
                action = None
                if event.type == pygame.KEYDOWN:
                    action = {pygame.K_SPACE: "run", pygame.K_n: "step", pygame.K_ESCAPE: "back"}.get(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = next((name for name, rect in self.buttons.items() if rect.collidepoint(event.pos)), None)
                if action and self.handle_action(action):
                    return True
            if self.running and pygame.time.get_ticks() >= self.next_step_at:
                self.session.step()
                self.running = not self.session.finished()
                self.next_step_at = pygame.time.get_ticks() + 35
            self.draw()
            clock.tick(60)


if __name__ == "__main__":
    BayesianGui().run()
    pygame.quit()
