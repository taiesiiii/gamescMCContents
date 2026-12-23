import time
from init import init
from pushKey import push
from upKey import upKey
from downKey import downKey

def forward(sec):
    downKey('w')
    time.sleep(sec)
    upKey('w')

def main():
    init() # 初期化（Minecraft Educationのウィンドウを検出，配置する）
    push('h') # pushKey.py内のpush関数で'h'ボタンを押してヘルプを閉じる

    # 処理時間を計る
    start = time.perf_counter() # 開始時間
    forward(10) # 前に進む関数に引数10（秒）を指定する
    end = time.perf_counter() # 終了時間
    print(end-start,"sec") # "終了時間 - 開始時間" + "sec"を出力する


if __name__=='__main__':
    main()
