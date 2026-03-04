import socket
from PIL import Image, ImageEnhance

class DisplayManager:
    def __init__(self, ip="10.0.0.2", port=1337):
        self.ip = ip
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.brightness = 1.0  # 0.0 to 1.0
        self.on = True

    def send_frame(self, image: Image.Image):
        if not self.on:
            # Send black frame if "off"
            image = Image.new("RGB", image.size, (0, 0, 0))
        elif self.brightness < 1.0:
            enhancer = ImageEnhance.Brightness(image)
            image = enhancer.enhance(self.brightness)

        # FlaschenTaschen Protocol (PPM)
        header = f"P6\n{image.width} {image.height}\n255\n".encode('ascii')
        data = header + image.convert("RGB").tobytes()
        self.sock.sendto(data, (self.ip, self.port))