import numpy as np
import cv2
import time

from sympy import false, true
from init import init
from pushKey import push
from player_controller import PlayerController 

from my_ble_m5_gyro import MyBleM5Gyro
from my_libs.video_capture.my_cap_av2 import VideoCapture
from my_libs.detector.my_mediapipe import MyMediaPipe

dev = 0

def main():
    cap = VideoCapture(dev) # カメラを使う
    player = PlayerController()

    mym5 = MyBleM5Gyro("M5StickS3-6C3F")
    if not mym5.connect(timeout=10.0):
        print("接続できませんでした。")

    mymp = MyMediaPipe()

    init() # 初期化（Minecraft Educationのウィンドウを検出，配置する）

    FLG_FORWARD = false
    while cap.isOpened():
        ret, frame = cap.read() # 1フレーム（1コマ）読み込む（ret...成功／失敗，frame...コマ画像）

        if ret==False:
            return

        res_frame = frame.copy() # 結果を落書きするようにフレームをコピー
        image = mymp.get_mp_image(frame) # フレームをmediapipeで使えるように変換

        plist = mymp.get_hand(image) # 手を検出
        # 右手（"right"）が検出されている場合
        if plist["right"]:
            points = plist["right"][0]
            if points[8].y < points[6].y:
                player.forward_start()
                FLG_FORWARD = true
            else:
                player.forward_stop()
                FLG_FORWARD = false            

        if mym5 and mym5.is_connected():
            _, _, gz = mym5.get_gyro()
            if gz < -5.0:
                player.turn_right(gz)

        cv2.imshow("frame", res_frame)
        
        if cv2.waitKey(1)==ord('q'):
            break

    push('esc')
    cap.release()
    cv2.destroyAllWindows()


if __name__=='__main__':
    main()
