from PIL import Image, ImageDraw
import math

class TextScroller:
    def __init__(self, width, height, font, color=(255, 255, 255), speed=1):
        self.width = width
        self.height = height
        self.font = font
        self.color = color

        self.speed = speed 
        self.separator = "   " 
        
        self.text = ""
        self.scroll_pos = 0.0
        
        self.full_image = None
        self.is_scrolling = False
        self.loop_width = 0

    def set_text(self, text):
        if text == self.text:
            return
            
        self.text = text
        self.scroll_pos = 0.0

        # Measure text using getbbox for height, but getlength for width
        bbox = self.font.getbbox(text)
        text_height = max(self.height, bbox[3] - bbox[1])
        
        # Typography fix: Use getlength() and ceil() for accuracy
        text_width = math.ceil(self.font.getlength(text))

        # CASE A: Text fits?
        if text_width <= self.width:
            self.is_scrolling = False
            self.full_image = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(self.full_image)
            offset = (self.width - text_width) // 2
            draw.text((offset, 0), text, font=self.font, fill=self.color)
            return

        # CASE B: Infinite Scroll
        self.is_scrolling = True
        
        sep_width = math.ceil(self.font.getlength(self.separator))
        self.loop_width = text_width + sep_width
        
        total_width = (text_width + sep_width) * 2
        self.full_image = Image.new("RGBA", (total_width, text_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(self.full_image)
        
        # Draw Copy 1
        draw.text((0, 0), text, font=self.font, fill=self.color)
        # Draw Copy 2
        draw.text((text_width + sep_width, 0), text, font=self.font, fill=self.color)

    def render(self) -> Image.Image:
        if not self.is_scrolling or not self.full_image:
            return self.full_image if self.full_image else Image.new("RGBA", (self.width, self.height))

        self.scroll_pos += self.speed

        if self.scroll_pos >= self.loop_width:
            self.scroll_pos %= self.loop_width

        x = int(self.scroll_pos)
        
        return self.full_image.crop((x, 0, x + self.width, self.height))