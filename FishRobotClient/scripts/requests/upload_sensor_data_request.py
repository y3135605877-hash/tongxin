# UploadSensorDataRequest.py

import threading
import time
from network.base_request import BaseRequest
from tool import DataProto_pb2
from data.fish_data import FishData

class UploadSensorDataRequest(BaseRequest):
    def __init__(self, app_face, hz=3):
        super().__init__(app_face, DataProto_pb2.ActionCode.Value("WriteSensorData"))
        self._interval = 1.0 / hz
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop_event.is_set():
            self._upload()
            time.sleep(self._interval)

    def _upload(self):
        if not self.app_face.client_manager.connected:
            return

        pack = DataProto_pb2.MainPack()
        pack.requestCode = DataProto_pb2.RequestCode.Value("Fish")
        pack.actionCode  = DataProto_pb2.ActionCode.Value("WriteSensorData")
        pack.fishData.CopyFrom(FishData.get_sensor_data())

        self.on_send_request(pack)

    def destroy(self):
        self._stop_event.set()
        self._thread.join()
        super().destroy()