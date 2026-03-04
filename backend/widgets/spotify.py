import requests
import time  
import spotipy

from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from dotenv import load_dotenv
from pydantic import BaseModel

from spotipy.oauth2 import SpotifyOAuth

from .base import BaseWidget
from .scroller import TextScroller

class SpotifyAlbumCover(BaseModel):
    url: str

class SpotifyAlbum(BaseModel):
    images: list[SpotifyAlbumCover]

class SpotifyArtist(BaseModel):
    name: str

class SpotifyItem(BaseModel):
    album: SpotifyAlbum
    artists: list[SpotifyArtist]
    name: str
    duration_ms: int

class SpotifyCurrentlyPlaying(BaseModel):
    is_playing: bool
    progress_ms: int
    item: SpotifyItem

load_dotenv()

class SpotifyWidget(BaseWidget):
    def __init__(self):
        super().__init__()
        self.is_playing = False
        self.album_art = None
        self.font = ImageFont.truetype("backend/fonts/TeenyTinyPixls.ttf", 5)
        
        self.title_scroller = TextScroller(30, 9, self.font, color=(255, 255, 255), speed=0.5)
        self.artist_scroller = TextScroller(30, 9, self.font, color=(180, 180, 180), speed=0.5)

        self.sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            scope="user-read-playback-state,user-read-currently-playing",
            open_browser=False
        ))
        
        self.duration_ms = 1
        self.progress_ms = 0
        self.last_update_time = time.time()

    def update(self):
        """Fetch current song data (Runs in background thread)"""
        try:
            current = SpotifyCurrentlyPlaying(**self.sp.current_playback() or {})
            
            if current and current.is_playing:
                self.is_playing = True
                item = current.item
                new_song = item.name
                new_artist = item.artists[0].name

                self.title_scroller.set_text(new_song)
                self.artist_scroller.set_text(new_artist)

                self.progress_ms = current.progress_ms
                self.duration_ms = item.duration_ms
                self.last_update_time = time.time()

                # Album Art Logic
                images = item.album.images
                if images:
                    image_url = images[-1].url
                    self.fetch_album_art(image_url)
            else:
                self.is_playing = False

        except Exception as e:
            print(f"Spotify Error: {e}")

    def fetch_album_art(self, url: str):
        """Download and resize image only if it changed"""
        try:
            response = requests.get(url)
            img = Image.open(BytesIO(response.content))
            self.album_art = img.resize((32, 32)) 
        except:
            pass

    def render(self, width: int, height: int) -> Image.Image:
        image = Image.new("RGB", (width, height), (0, 0, 0))
        
        if not self.is_playing:
            return image

        if self.album_art:
            image.paste(self.album_art, (0, 0))

        title_frame = self.title_scroller.render()
        artist_frame = self.artist_scroller.render()

        image.paste(title_frame, (33, 4), title_frame)
        image.paste(artist_frame, (33, 16), artist_frame)
        
        draw = ImageDraw.Draw(image)
        
        # Background bar
        draw.rectangle([(33, 29), (62, 30)], fill=(50, 50, 50)) 

        # Calculate estimated progress:
        time_since_update = (time.time() - self.last_update_time) * 1000
        current_progress = self.progress_ms + time_since_update
        
        
        ratio = min(1.0, max(0.0, current_progress / self.duration_ms))
        bar_width = int(ratio * 29)

        # Filled bar
        draw.rectangle([(33, 29), (33 + bar_width, 30)], fill=(255, 255, 255))

        return image