# heartbeat_request.py

from network.base_request import BaseRequest
from tool import DataProto_pb2

class HeartbeatRequest(BaseRequest):
    def __init__(self, app_face):
        super().__init__(app_face, DataProto_pb2.ActionCode.Value("Heartbeat"))

    def _send_heartbeat(self):
        if not self.app_face.client_manager.connected:
            return

        pack = DataProto_pb2.MainPack()
        pack.requestCode = DataProto_pb2.RequestCode.Value("Fish")
        pack.actionCode = DataProto_pb2.ActionCode.Value("Heartbeat")
        pack.returnCode = DataProto_pb2.ReturnCode.Value("Success")

        self.on_send_request(pack)

    def on_receive_request(self, pack):
        # print("[HeartbeatRequest] 收到服务端心跳请求，准备回应")
        self._send_heartbeat()