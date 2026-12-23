import pydirectinput
import sys
pydirectinput.PAUSE = 0

def downKey(key):
    pydirectinput.keyDown(key)

if __name__ == '__main__':
    downKey(sys.argv[1])