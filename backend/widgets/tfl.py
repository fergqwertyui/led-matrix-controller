import os
import requests
from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from .base import BaseWidget

load_dotenv()

# --- Data Models ---
class TflArrival(BaseModel):
    line_name: str = Field(alias='lineName')
    time_to_station: int = Field(alias='timeToStation')
    platform_name: str | None = Field(alias='platformName')

class TflStopPointResponse(BaseModel):
    arrivals: list[TflArrival]

class ArrivalsByLine(BaseModel):
    line_name: str
    times: list[int]

# --- Widget ---
class TflWidget(BaseWidget):
    def __init__(self, bus_stop_ids=["490010040N"], tube_stop_id="940GZZLUMTC"): 
        super().__init__()
        self.api_key = os.getenv("TFL_API_KEY")
        if not self.api_key:
            raise ValueError("TFL_API_KEY not set in environment variables")
        
        self.walking_time_seconds = 300 # Filter out arrivals closer than 5 mins

        self.bus_urls = [f"https://api.tfl.gov.uk/StopPoint/{bus_stop_id}/Arrivals?app_key={self.api_key}" for bus_stop_id in bus_stop_ids] 
        self.tube_url = f"https://api.tfl.gov.uk/StopPoint/{tube_stop_id}/Arrivals?app_key={self.api_key}"
        
        self.bus_arrivals = []    
        self.tube_arrivals = []
        self.has_disruption = False
        
        self.font = ImageFont.truetype("backend/fonts/TeenyTinyPixls.ttf", 5)

    def extractArrivals(self, response: TflStopPointResponse, platform_filter: str | None = None, name_override: str | None = None) -> list[ArrivalsByLine]:
        grouped = {}
        for item in response.arrivals:
            # 1. Filter by Platform (partial match, e.g. "Southbound" in "Southbound - Platform 1")
            if platform_filter:
                p_name = item.platform_name or ""
                if platform_filter not in p_name:
                    continue

            # 2. Filter by Walking Time
            seconds = item.time_to_station
            if seconds < self.walking_time_seconds: 
                continue

            # 3. Grouping
            line = name_override if name_override else item.line_name
            
            if line not in grouped: 
                grouped[line] = []
            grouped[line].append(seconds)

        final_arrival_list = []
        # Sort lines by their soonest arrival
        sorted_lines = sorted(grouped.items(), key=lambda x: min(x[1]))
        
        for line, times in sorted_lines: 
            times.sort() # Sort times for this specific line
            final_arrival_list.append(ArrivalsByLine(line_name=line, times=times))
        
        return final_arrival_list

    def update(self):
        """Fetch Bus, Tube, and Disruption status"""
        try:
            # 1. Bus arrivals
            bus_data = requests.get(self.bus_url, timeout=3).json()
            bus_res = TflStopPointResponse(arrivals=bus_data)
            self.bus_arrivals = self.extractArrivals(bus_res)

            # 2. Tube arrivals
            tube_data = requests.get(self.tube_url, timeout=3).json()
            tube_res = TflStopPointResponse(arrivals=tube_data)
            self.tube_arrivals = self.extractArrivals(
                tube_res,
                platform_filter="Southbound", # Changed param name to reflect usage
                name_override="Northern"
            )

            # 3. Disruption Check
            self.has_disruption = True
            
            status_url = f"https://api.tfl.gov.uk/Line/northern/Status?app_key={self.api_key}"
            status_res = requests.get(status_url, timeout=3).json()
            
            if status_res:
                # status_res is a list of line statuses
                line_stat = status_res[0].get('lineStatuses', [])
                if line_stat:
                    desc = line_stat[0].get('statusSeverityDescription', '')
                    if desc != "Good Service":
                        self.has_disruption = True
            
        except Exception as e:
            print(f"TfL Error: {e}")

    def render(self, width, height) -> Image.Image:
        image = Image.new("RGB", (width, height), (0, 0, 0))
        draw = ImageDraw.Draw(image)
        current_y = 2
        
        # Combine items
        items = []
        for b in self.bus_arrivals: items.append({"type": "bus", "data": b})
        for t in self.tube_arrivals: items.append({"type": "tube", "data": t})

        # Sort combined list by the very first arrival time of each line
        # x['data'].times is a list of ints (seconds)
        items.sort(key=lambda x: x["data"].times[0] if x["data"].times else 99999)

        if not items:
            draw.text((width/2, height/2), "NO DATA", font=self.font, fill=(50, 50, 50), anchor="mm")
            return image

        # Render Loop (Max 3 rows)
        for i, item in enumerate(items[:3]): 
            data = item["data"] # This is an ArrivalsByLine object
            line_name = data.line_name
            
            # Convert Seconds to Minutes
            # Take first 2 times, convert to mins, join with commas
            time_strs = [str(round(t/60)) for t in data.times[:2]]
            times_str = ", ".join(time_strs) + "m"

            # --- Draw Badge ---
            bbox = draw.textbbox((0, 0), line_name, font=self.font)
            text_w = bbox[2] - bbox[0]
            box_w = text_w + 3
            box_h = 7
            
            if item["type"] == "bus":
                bg_color = (204, 0, 0) # Red
            else:
                bg_color = (50, 50, 50) # Dark Grey (Visible on Black)

            draw.rectangle([(0, current_y), (box_w, current_y + box_h)], fill=bg_color)
            
            # Draw Text inside Badge
            draw.text((2, current_y + 4), line_name, font=self.font, fill=(255, 255, 255), anchor="lm")
            
            # --- Draw Times ---
            # Draw immediately to the right of the badge
            draw.text((box_w + 3, current_y + 4), times_str, font=self.font, fill=(255, 255, 0), anchor="lm")
            
            current_y += 10

        # --- Draw Disruption Hazard ---
        if self.has_disruption:
            x, y = 58, 24
            points = [(x+2, y), (x, y+4), (x+4, y+4)]
            draw.polygon(points, fill=(255, 200, 0)) 

        return image