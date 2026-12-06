import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from bayesian.gui import BayesianGui
from gui import Gui


def test_live_controls_and_rendering():
    view = BayesianGui()
    view.handle_action("step")
    assert view.session.scans == 1
    view.draw()
    view.handle_action("reset")
    assert view.session.scans == 0
    view.handle_action("new")
    assert view.session.seed == 1
    view.handle_action("noise")
    assert view.noise == "high"
    assert view.session.sensor.false_positive == 0.2
    view.handle_action("configuration")
    assert view.session.configuration == "dense"
    assert view.handle_action("back")
    pygame.quit()


def test_entry_callback_restores_original_display():
    called = []
    def open_view():
        called.append(True)
        pygame.display.set_mode((1000, 720))
        return True
    grid = [[""] * 20 for _ in range(20)]
    view = Gui(grid, lambda: grid, on_bayesian=open_view)
    assert view.open_bayesian()
    assert called == [True]
    assert view.screen.get_size() == view.get_screen_size()
    assert not view.bayesian_button.colliderect(view.adversarial_button)
    pygame.quit()
