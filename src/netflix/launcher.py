from device.controller import AppiumController


class NetflixLauncher:
    def __init__(self, device: AppiumController):
        self.device = device

    def launch(self) -> None:
        """Launch the Netflix application."""
        self.device.open_netflix()
        self.device.wait(2)

    def select_profile(self, profile_name: str) -> bool:
        """Find and select the user profile avatar."""
        return self.device.tap_element_by_text(profile_name)

    def navigate_to_games(self) -> bool:
        """Tap the Games tab in the bottom navigation menu."""
        return self.device.tap_element_by_text("Games")
