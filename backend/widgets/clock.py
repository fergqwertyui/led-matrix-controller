from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from .base import BaseWidget

class ClockWidget(BaseWidget):
    def __init__(self):
        super().__init__()
        self.font = ImageFont.truetype("backend/fonts/TeenyTinyPixls.ttf", 5)
        self.big_font = ImageFont.truetype("backend/fonts/TeenyTinyPixls.ttf", 8)

    def render(self, width, height) -> Image.Image:
        image = Image.new("RGB", (width, height), (0, 0, 0))
        draw = ImageDraw.Draw(image)

        now = datetime.now()
        time_str = now.strftime("%H:%M:%S")     # e.g. "14:30"
        date_str = now.strftime("%a %d %b")  # e.g. "Fri 16 Jan"
        
        draw.text((width / 2, 10), date_str, font=self.font, fill=(180, 180, 180), anchor="mm")
        
    
        draw.text((width / 2, 22), time_str, font=self.big_font, fill=(255, 255, 255), anchor="mm")

        return image