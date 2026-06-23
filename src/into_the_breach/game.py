from device.controller import AppiumController


class IntoTheBreachGame:
    def __init__(self, device: AppiumController):
        self.device = device

    def exit_game(self) -> None:
        """
        Exit the active game session via the in-game Options menu.
        press_back exits to the Android home screen in Into the Breach — do NOT use it.
        Instead, locate the in-game Options/Menu button and tap Save & Exit.
        """
        # Tap the in-game Options button (typically top-right or bottom corner)
        self.device.tap(500, 100)
        self.device.wait(1.5)
        # Tap Save & Exit button (typically located around center-lower coordinates)
        self.device.tap(500, 700)
        self.device.wait(1.0)
