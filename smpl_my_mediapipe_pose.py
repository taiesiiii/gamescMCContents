import numpy as np
import cv2
from my_libs.video_capture.my_cap_av2 import VideoCapture
from my_libs.detector.my_mediapipe import MyMediaPipe

dev = 0 # カメラの番号

def main():
    cap = VideoCapture(dev) # カメラを使う
    ht = cap.get(cv2.CAP_PROP_FRAME_HEIGHT) # カメラの解像度（高さ）
    wt = cap.get(cv2.CAP_PROP_FRAME_WIDTH) # カメラの解像度（幅）

    mymp = MyMediaPipe() # MediaPipeを使う
    pose_connect = mymp.get_connections("pose") # ポーズ検出の時に線でつなぐための情報

    while cap.isOpened(): # カメラからフレームを連続して読み込むための繰り返し
        ret, frame = cap.read() # 1フレーム（1コマ）読み込む（ret...成功／失敗，frame...コマ画像）

        if ret==False:
            return

        f_no = cap.get(cv2.CAP_PROP_POS_FRAMES) # 開始してから何枚目のフレーム？
        f_msec = cap.get(cv2.CAP_PROP_POS_MSEC) # 開始してから何ミリ秒？

        res_frame = frame.copy() # 結果を落書きするようにフレームをコピー
        image = mymp.get_mp_image(frame) # フレームをmediapipeで使えるように変換
        plist = mymp.get_pose(image) # mediapipeを使ってポーズ検出

        if plist: # ポーズ検出対象者がいるなら
            pose_landmark = plist[0] # 1人目の人のデータだけ取得
            #for con in pose_connect:
            #    if pose_landmark[con.start].visibility > 0.1 and pose_landmark[con.end].visibility > 0.1:
            #        cv2.line(res_frame, (pose_landmark[con.start].x, pose_landmark[con.start].y), (pose_landmark[con.end].x, pose_landmark[con.end].y), [0,255,0], 1)
            cv2.circle(res_frame, (pose_landmark[10].x, pose_landmark[10].y), 2, [0,255,0], -1)
            print(pose_landmark[10].x, pose_landmark[10].y)

        cv2.imshow("frame", res_frame)
        
        if cv2.waitKey(1)==ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__=='__main__':
    main()