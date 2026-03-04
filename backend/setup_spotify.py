import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv

# Load the .env file
load_dotenv()

def setup():
    scope = "user-read-playback-state,user-read-currently-playing"
    
    sp_oauth = SpotifyOAuth(scope=scope, open_browser=False)
    
    # Get the authorization URL
    auth_url = sp_oauth.get_authorize_url()
    
    print("-------------------------------------------------")
    print("1. Click this URL to log in (open it on your laptop):")
    print(auth_url)
    print("-------------------------------------------------")
    print("2. After you log in, you will be redirected to a page that fails to load.")
    print("   (It will look like 'http://localhost:8888/callback?code=...')")
    print("3. COPY that entire URL from your browser address bar.")
    print("-------------------------------------------------")
    
    response = input("Paste the redirected URL here: ")
    
    code = sp_oauth.parse_response_code(response)
    token = sp_oauth.get_access_token(code)
    
    print("Success! Token saved to .cache file.")

if __name__ == "__main__":
    setup()