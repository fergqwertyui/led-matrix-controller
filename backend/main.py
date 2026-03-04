import asyncio
import json
import os
from fastapi import FastAPI
from contextlib import asynccontextmanager
from .core.display import DisplayManager
from .core.alexa import AlexaListener

# Import your widgets
from .widgets.spotify import SpotifyWidget
from .widgets.clock import ClockWidget
from .widgets.weather import WeatherWidget
from .widgets.tfl import TflWidget


# 1. Global State
display = None
alexa = None # Add this
widgets = {}
active_widget = "tfl"
SETTINGS_FILE = "server_settings.json"

def update_power(state: bool):
    if display:
        display.on = state
        save_settings()

def update_brightness(level: float):
    if display:
        display.brightness = max(0.0, min(1.0, level))
        save_settings()

# --- PERSISTENCE HELPERS ---
def save_settings():
    """Saves current brightness and power state to a file."""
    if not display: return
    data = {
        "brightness": display.brightness,
        "on": display.on,
        # We don't save 'active_widget' because the cycle_loop overwrites it anyway
    }
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(data, f)
        print(f"💾 Settings saved: {data}")
    except Exception as e:
        print(f"Error saving settings: {e}")

def load_settings():
    """Restores settings from file if it exists."""
    if not display or not os.path.exists(SETTINGS_FILE): return
    
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
            
        display.brightness = data.get("brightness", 1.0)
        display.on = data.get("on", True)
        print(f"📂 Settings loaded: {data}")
    except Exception as e:
        print(f"Error loading settings: {e}")

def switch_active_widget(widget_name: str):
    global active_widget
    # Validate it exists
    if widget_name in widgets:
        active_widget = widget_name
        print(f"🔄 Switched to widget: {widget_name}")
        # Optional: Save this as the "preferred" widget in settings?

def control_spotify(command: str):
    """Handles Play, Pause, Next, Previous"""
    if "spotify" not in widgets: return
    
    sp = widgets["spotify"].sp # Access the spotipy client directly
    try:
        if command == "Play": sp.start_playback()
        elif command == "Pause": sp.pause_playback()
        elif command == "Next": sp.next_track()
        elif command == "Previous": sp.previous_track()
        
        # Force an immediate update so the screen changes
        asyncio.create_task(asyncio.to_thread(widgets["spotify"].update))
        
    except Exception as e:
        print(f"Spotify Control Error: {e}")

async def render_loop():
    while True:
        try:
            if not widgets or not display:
                await asyncio.sleep(1)
                continue

            if widgets.get("spotify") and widgets["spotify"].is_playing:
                frame = widgets["spotify"].render(64, 32)
            else:
                current_app = widgets.get(active_widget, widgets.get("clock"))
                if current_app:
                    frame = current_app.render(64, 32)
                else:
                    await asyncio.sleep(1)
                    continue
            
            display.send_frame(frame)
            await asyncio.sleep(1/30) 
            
        except Exception as e:
            print(f"Render Error: {e}")
            await asyncio.sleep(1)

async def fast_data_loop():
    while True:
        try:
            if widgets.get("spotify"):
                await asyncio.to_thread(widgets["spotify"].update)
        except Exception as e:
            print(f"Spotify Thread Error: {e}")
        await asyncio.sleep(2)

async def data_loop():
    while True:
        try:
            if widgets.get("weather"):
                print("Fetching weather...")
                await asyncio.to_thread(widgets["weather"].update)
            if widgets.get("tfl"):
                await asyncio.to_thread(widgets["tfl"].update)
        except Exception as e:
            print(f"Weather Thread Error: {e}")
        await asyncio.sleep(60)

async def cycle_loop():
    global active_widget
    cycle_order = ["weather", "clock", "tfl"]
    idx = 0
    while True:
        active_widget = cycle_order[idx]
        idx = (idx + 1) % len(cycle_order)
        await asyncio.sleep(10)

# 4. Lifecycle Manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    global display, widgets, alexa
    
    print("--- SERVER STARTUP ---")
    
    # Initialize Display
    display = DisplayManager()
    load_settings()
    
    # Initialize Widgets
    try:
        widgets["clock"] = ClockWidget()
        widgets["weather"] = WeatherWidget()
        widgets["tfl"] = TflWidget() 
        widgets["spotify"] = SpotifyWidget()
        print("All Widgets Loaded")
    except Exception as e:
        print(f"STARTUP ERROR: {e}")
    try:
        alexa = AlexaListener(
            on_power=update_power,
            on_brightness=update_brightness,
            on_switch_widget=switch_active_widget, 
            on_media_control=control_spotify       
        )
        
        asyncio.create_task(alexa.start())
        
        print("Alexa Listener Started")
    except Exception as e:
        print(f"Alexa Error: {e}")
    
    # Start Loops
    render_task = asyncio.create_task(render_loop())
    data_task = asyncio.create_task(data_loop())
    fast_data_task = asyncio.create_task(fast_data_loop())
    cycle_task = asyncio.create_task(cycle_loop())
    
    yield
    
    print("--- SERVER SHUTDOWN ---")
    render_task.cancel()
    data_task.cancel()
    fast_data_task.cancel()
    cycle_task.cancel()

app = FastAPI(lifespan=lifespan)
