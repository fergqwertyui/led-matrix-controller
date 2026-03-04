import requests
import json
import time
import os
import math
from PIL import Image, ImageDraw, ImageFont
from .base import BaseWidget

class WeatherWidget(BaseWidget):
    def __init__(self):
        super().__init__()
        self.temp = "--"
        self.code = 0
        self.is_day = 1 # Default to day
        self.font = ImageFont.truetype("backend/fonts/TeenyTinyPixls.ttf", 7)
        
        # Load and scale icons to 32x32 immediately
        self.icons = {
            "cloudy": self._load_icon("backend/widgets/icons/cloudy.png"),
            "rain1": self._load_icon("backend/widgets/icons/rain_frame1.png"),
            "rain2": self._load_icon("backend/widgets/icons/rain_frame2.png"),
            "snow1": self._load_icon("backend/widgets/icons/snow_frame1.png"),
            "snow2": self._load_icon("backend/widgets/icons/snow_frame2.png"),
            "sunny": self._load_icon("backend/widgets/icons/sunny.png"),
            "partly_sunny": self._load_icon("backend/widgets/icons/partly_sunny.png"),
            "sunny_night": self._load_icon("backend/widgets/icons/sunny_night.png"),
            "partly_sunny_night": self._load_icon("backend/widgets/icons/partly_sunny_night.png"),
        }

        self.lat = 51.5074
        self.lon = -0.1278
        self.cache_file = "weather_cache.json"
        self.cache_duration = 300
        self.load_cache()

    def _load_icon(self, path):
        try:
            img = Image.open(path).convert("RGBA")
            return img
        except Exception as e:
            print(f"Error loading icon {path}: {e}")
            return None

    def load_cache(self):
        if not os.path.exists(self.cache_file): return False
        try:
            with open(self.cache_file, "r") as f:
                data = json.load(f)
            
            # Check if cache is fresh AND if it contains the new 'is_day' key
            if time.time() - data.get("timestamp", 0) < self.cache_duration:
                self.temp = data["temp"]
                self.code = data["code"]
                self.is_day = data["is_day"]
                return True
        except: pass 
        return False

    def save_cache(self):
        data = {
            "temp": self.temp, 
            "code": self.code, 
            "is_day": self.is_day,
            "timestamp": time.time()
        }
        with open(self.cache_file, "w") as f: json.dump(data, f)

    def update(self):
        if self.load_cache(): return
        try:
            # API returns is_day (1 = Day, 0 = Night)
            url = f"https://api.open-meteo.com/v1/forecast?latitude={self.lat}&longitude={self.lon}&current_weather=true"
            response = requests.get(url, timeout=5).json()
            current = response.get("current_weather", {})
            
            self.temp = round(current.get("temperature", 0))
            self.code = current.get("weathercode", 0)
            self.is_day = current.get("is_day", 1) 
            
            self.save_cache()
        except Exception as e: print(f"Weather Fetch Error: {e}")

    def render(self, width, height) -> Image.Image:
        image = Image.new("RGB", (width, height), (0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Determine Bobbing (Only for static icons)
        bob_offset = int(math.sin(time.time() * 2) * 2) # Speed * 2, Amplitude 2px
        
        # Determine Animation Frame (Only for animated icons)
        use_frame_2 = (time.time() % 1.0) > 0.5 # Swaps every 0.5 seconds

        icon = None
        y_pos = 0 # Default position

        # --- CLOUDY (Code 3) ---
        if self.code == 3:
            icon = self.icons["cloudy"]
            y_pos = bob_offset # Static icon -> Bob

        # --- RAIN (Codes 61, 63, 65, 80, 81, 82) ---
        elif self.code in [61, 63, 65, 80, 81, 82]:
            icon_key = "rain2" if use_frame_2 else "rain1"
            icon = self.icons[icon_key]
            y_pos = 0 # Animated -> No Bob

        # --- SNOW (Codes 71, 73, 75) ---
        elif self.code in [71, 73, 75]:
            icon_key = "snow2" if use_frame_2 else "snow1"
            icon = self.icons[icon_key]
            y_pos = 0 # Animated -> No Bob

        # --- SUNNY (Code 0) ---
        elif self.code == 0:
            icon_key = "sunny" if self.is_day else "sunny_night"
            icon = self.icons[icon_key]
            y_pos = bob_offset # Static icon -> Bob

        # --- PARTLY SUNNY (Codes 1, 2) ---
        elif self.code in [1, 2]:
            icon_key = "partly_sunny" if self.is_day else "partly_sunny_night"
            icon = self.icons[icon_key]
            y_pos = bob_offset # Static icon -> Bob

        # --- RENDER ICON ---
        if icon:
            image.paste(icon, (0, y_pos), icon)
        else:
            # Fallback if no icon found or unknown code
            if self.code not in [0, 1, 2, 3, 61, 63, 65, 80, 81, 82, 71, 73, 75]:
                draw.text((5, 12), "?", font=self.font, fill=(100, 100, 100))

        # --- TEMP TEXT ---
        temp_str = f"{self.temp}°C"
        # Anchor 'rm' = Right Middle. Positioned at width-2.
        draw.text((width - 2, 16), temp_str, font=self.font, fill=(255, 255, 255), anchor="rm")

        return image