# app_face.py

from network.request_manager import RequestManager
from network.client_manager import ClientManager
from tool import DataProto_pb2


class AppFace:
    def __init__(self, host, port):
        self.request_manager = RequestManager(self)
        self.client_manager  = ClientManager(self, host, port)
        self._request_modules = []  # 用于追踪已注册的请求模块实例

    def start(self):
        """启动时初始化模块"""
        self._init_requests()
        self.request_manager.on_init()
        self.client_manager.on_init()

    def _init_requests(self):
        """
        统一在这里加载所有请求模块。
        新增模块时只需导入并添加实例。
        """
        from requests.upload_sensor_data_request import UploadSensorDataRequest
        from requests.receive_move_request import ReceiveMoveRequest
        from requests.heartbeat_request import HeartbeatRequest

        self._request_modules.append(ReceiveMoveRequest(self))
        self._request_modules.append(HeartbeatRequest(self))
        self._request_modules.append(UploadSensorDataRequest(self))

    def destroy(self):
        """退出时反向销毁模块"""
        # 退出请求
        pack = DataProto_pb2.MainPack()
        pack.requestCode = DataProto_pb2.RequestCode.Value("Fish")
        pack.actionCode = DataProto_pb2.ActionCode.Value("Quit")
        self.send(pack)

        self.client_manager.on_destroy()
        self.request_manager.on_destroy()
        self._destroy_requests()

    def send(self, pack):
        """所有请求模块通过此方法发送数据包"""
        self.client_manager.send(pack)

    def handle_response(self, pack):
        """ClientManager 收到包后调用，进入分发"""
        self.request_manager.handle_receive_request(pack)



    def _destroy_requests(self):
        """确保所有模块正确注销"""
        for module in self._request_modules:
            module.destroy()
        self._request_modules.clear()