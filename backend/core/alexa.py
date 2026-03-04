import os
import asyncio
from sinricpro import SinricPro, SinricProSpeaker, SinricProConfig
from dotenv import load_dotenv

load_dotenv()

class AlexaListener:
    def __init__(self, on_power, on_brightness, on_switch_widget, on_media_control):
        self.app_key = os.getenv("SINRIC_KEY")
        self.secret = os.getenv("SINRIC_SECRET")
        self.device_id = os.getenv("SINRIC_DEVICE_ID") 

        # Control Functions passed from main.py
        self.control_power = on_power
        self.control_brightness = on_brightness
        self.control_widget = on_switch_widget
        self.control_media = on_media_control

        self.sinric = SinricPro.get_instance()
        
        self.speaker = SinricProSpeaker(self.device_id)
        
        
        self.speaker.on_power_state(self.handle_power)
        self.speaker.on_volume(self.handle_volume)        # Maps Volume -> Brightness
        self.speaker.on_mute(self.handle_mute)            # Maps Mute -> Power Off
        self.speaker.on_media_control(self.handle_media)  # Next/Pause/Play
        self.speaker.on_mode_state(self.handle_mode)      # Maps Mode -> Widget Switch

        # 4. Add device
        self.sinric.add(self.speaker)

    async def start(self):
        """Starts the connection asynchronously."""
        print("☁️ Connecting to SinricPro...")
        config = SinricProConfig(self.app_key, self.secret)
        # This initiates the websocket connection
        await self.sinric.begin(config)


    async def handle_power(self, state: bool):
        print(f"Alexa: Power {'ON' if state else 'OFF'}")
        self.control_power(state)
        return True

    async def handle_volume(self, volume: int):
        print(f"Alexa: Brightness set to {volume}")
        # Alexa sends 0-100, we convert to float 0.0-1.0
        self.control_brightness(volume / 10.0)
        return True

    async def handle_mute(self, mute: bool):
        print(f"Alexa: Mute {'ON' if mute else 'OFF'}")
        # Logic: If Mute is ON, turn Screen OFF. If Mute is OFF, turn Screen ON.
        self.control_power(not mute)
        return True

    async def handle_media(self, control: str):
        print(f"Alexa: Media -> {control}")
        # control is 'Play', 'Pause', 'Next', 'Previous', 'Stop'
        self.control_media(control)
        return True

    async def handle_mode(self, mode: str, instance_id: str):
        print(f"🗣️ Alexa: Input/Mode -> {mode}")
        mode_str = mode.lower()
        
        if "clock" in mode_str: self.control_widget("clock")
        elif "weather" in mode_str: self.control_widget("weather")
        elif "tube" in mode_str or "bus" in mode_str: self.control_widget("tfl")
        elif "spotify" in mode_str or "music" in mode_str: self.control_widget("spotify")
        
        return True