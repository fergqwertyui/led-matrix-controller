from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def get_status():
    if not display:
        return {"status": "booting"}
    return {"on": display.on, "brightness": display.brightness, "mode": active_widget}

@router.post("/control/brightness/{level}")
def set_brightness(level: float):
    if not display: return {"error": "Display not ready"}
    
    if level > 1.0:
        level = level / 100.0
    display.brightness = max(0.0, min(1.0, level))
    
    print(f"Brightness set to: {display.brightness}")
    
    # SAVE SETTINGS
    save_settings()
    
    return {"status": "ok", "brightness": display.brightness}

@router.post("/control/power/{state}")
def set_power(state: bool):
    if not display: return {"error": "Display not ready"}
    display.on = state
    
    print(f"Power set to: {display.on}")
    
    # SAVE SETTINGS
    save_settings()
    
    return {"status": "ok"}
