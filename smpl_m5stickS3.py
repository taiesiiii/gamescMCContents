import time
from my_ble_m5_gyro import MyBleM5Gyro

def main():
    m5 = MyBleM5Gyro()

    print("接続中...")
    if not m5.connect(timeout=10.0):
        print("接続できませんでした。")
        exit()

    print("1秒間、M5StickS3を平らに置いて静止してください（キャリブレーション中）...")
    m5.calibrate(duration=1.0)
    print("キャリブレーション完了！ Ctrl+C で終了します。")

    try:
        while m5.is_connected():
            pitch, yaw, roll = m5.get_angles()
            btn_a, btn_b = m5.get_buttons()

            print(f"Pitch={pitch:6.1f}  Yaw={yaw:6.1f}  Roll={roll:6.1f} | A={btn_a} B={btn_b}")

            # 例：BtnBを押したら現在の角度を (0, 0, 0) にリセット
            if btn_b:
                m5.reset_angles()
                print("-> 角度を初期化しました！")

            time.sleep(0.05)

    except KeyboardInterrupt:
        print("\n終了します...")
    finally:
        m5.disconnect()
        print("切断しました。")

if __name__=='__main__':
    main()
