import asyncio
import threading
import time
from typing import Tuple, Optional
from bleak import BleakScanner, BleakClient


class MyBleM5Gyro:
    """M5StickS3からBLE経由でジャイロ・ボタン状態を受信するライブラリ"""

    DEVICE_NAME = "M5StickS3-Gyro"
    TX_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"

    def __init__(self, device_name: str = DEVICE_NAME, deadzone: float = 0.5):
        self.device_name = device_name
        # 微小なドリフト（静止時のズレ）を抑えるためのしきい値 [deg/s]
        self.deadzone = deadzone

        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._client: Optional[BleakClient] = None
        self._stop_event = threading.Event()
        self._connected_event = threading.Event()
        self._lock = threading.Lock()

        # 最新の受信データ（角速度 deg/s）
        self._gx = 0.0
        self._gy = 0.0
        self._gz = 0.0
        self._btn_a = False
        self._btn_b = False

        # 積分して算出した角度（deg）
        self._pitch = 0.0
        self._yaw = 0.0
        self._roll = 0.0
        self._last_time: Optional[float] = None

        # オフセット（キャリブレーション用）
        self._offset_gx = 0.0
        self._offset_gy = 0.0
        self._offset_gz = 0.0

    def connect(self, timeout: float = 10.0) -> bool:
        """M5StickS3を検索して接続し、バックグラウンドでデータ受信を開始する"""
        if self.is_connected():
            return True

        self._stop_event.clear()
        self._connected_event.clear()
        self.reset_angles()

        self._thread = threading.Thread(
            target=self._run_loop, args=(timeout,), daemon=True
        )
        self._thread.start()

        return self._connected_event.wait(timeout=timeout + 5.0)

    def disconnect(self):
        """BLE接続を切断し、バックグラウンドスレッドを終了する"""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._connected_event.clear()

    def is_connected(self) -> bool:
        """現在M5StickS3と接続中かどうかを返す"""
        return (
            self._client is not None
            and self._client.is_connected
            and not self._stop_event.is_set()
        )

    def reset_angles(self):
        """現在の姿勢を基準 (pitch=0, yaw=0, roll=0) に初期化する"""
        with self._lock:
            self._pitch = 0.0
            self._yaw = 0.0
            self._roll = 0.0
            self._last_time = time.perf_counter()

    def calibrate(self, duration: float = 1.0):
        """静止状態で呼び出し、ジャイロのオフセット（ドリフト）を測定してゼロ補正する"""
        samples_x, samples_y, samples_z = [], [], []
        end_time = time.perf_counter() + duration
        while time.perf_counter() < end_time:
            with self._lock:
                samples_x.append(self._gx + self._offset_gx)
                samples_y.append(self._gy + self._offset_gy)
                samples_z.append(self._gz + self._offset_gz)
            time.sleep(0.02)

        if samples_x:
            with self._lock:
                self._offset_gx = sum(samples_x) / len(samples_x)
                self._offset_gy = sum(samples_y) / len(samples_y)
                self._offset_gz = sum(samples_z) / len(samples_z)
        self.reset_angles()

    def get_gyro(self) -> Tuple[float, float, float]:
        """最新のジャイロ角速度 (gx, gy, gz) [deg/s] を返す"""
        with self._lock:
            return self._gx, self._gy, self._gz

    def get_angles(self) -> Tuple[float, float, float]:
        """最新の姿勢角 (pitch, yaw, roll) [deg] を返す"""
        with self._lock:
            return self._pitch, self._yaw, self._roll

    def get_buttons(self) -> Tuple[bool, bool]:
        """最新のボタン押下状態 (btnA, btnB) を返す"""
        with self._lock:
            return self._btn_a, self._btn_b

    def get_all(self) -> dict:
        """全データを辞書形式で返す"""
        with self._lock:
            return {
                "gx": self._gx,
                "gy": self._gy,
                "gz": self._gz,
                "pitch": self._pitch,
                "yaw": self._yaw,
                "roll": self._roll,
                "btnA": self._btn_a,
                "btnB": self._btn_b,
            }

    # --- 内部処理（バックグラウンドスレッド） ---

    def _handle_data(self, sender, data: bytearray):
        try:
            now = time.perf_counter()
            text = data.decode("utf-8").strip()
            gx, gy, gz, btn_a, btn_b = text.split(",")

            raw_gx, raw_gy, raw_gz = float(gx), float(gy), float(gz)

            with self._lock:
                # オフセット補正
                cx = raw_gx - self._offset_gx
                cy = raw_gy - self._offset_gy
                cz = raw_gz - self._offset_gz

                # デッドゾーン処理（静止時のわずかな揺れを無視）
                if abs(cx) < self.deadzone:
                    cx = 0.0
                if abs(cy) < self.deadzone:
                    cy = 0.0
                if abs(cz) < self.deadzone:
                    cz = 0.0

                self._gx, self._gy, self._gz = cx, cy, cz
                self._btn_a = (int(btn_a) == 1)
                self._btn_b = (int(btn_b) == 1)

                # 時間積分で pitch / yaw / roll を更新
                if self._last_time is not None:
                    dt = now - self._last_time
                    # 異常なdt（一時停止後など）は無視
                    if 0.0 < dt < 0.5:
                        self._pitch += cx * dt
                        self._roll += cy * dt
                        self._yaw += cz * dt
                self._last_time = now

        except Exception:
            pass

    def _run_loop(self, timeout: float):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._ble_task(timeout))
        finally:
            self._loop.close()

    async def _ble_task(self, timeout: float):
        device = await BleakScanner.find_device_by_name(
            self.device_name, timeout=timeout
        )
        if device is None:
            return

        async with BleakClient(device) as client:
            self._client = client
            self._last_time = time.perf_counter()
            await client.start_notify(self.TX_UUID, self._handle_data)
            self._connected_event.set()

            while client.is_connected and not self._stop_event.is_set():
                await asyncio.sleep(0.05)

            if client.is_connected:
                await client.stop_notify(self.TX_UUID)
            self._client = None