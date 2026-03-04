from PIL import Image

class BaseWidget:
    def __init__(self):
        self.active = False

    async def update(self):
        """Fetch data (e.g., check Spotify API). Run this less often."""
        pass

    def render(self, width, height) -> Image.Image:
        """Return a PIL Image to display. Run this 30fps."""
        return Image.new("RGB", (width, height), (0, 0, 0))