from machine import Pin
import time
 
led = Pin(5, Pin.OUT)
button = Pin(4, Pin.IN, Pin.PULL_UP)
 
while True:
    led.value(1 - button.value())
    time.sleep_ms(10)