# request_manager.py

from network.base_manager import BaseManager

class RequestManager(BaseManager):
    def __init__(self, app_face):
        super().__init__(app_face)
        # action_code -> BaseRequest 实例
        self._request_dict = {}

    def add_request(self, request):
        self._request_dict[request.action_code] = request

    def remove_request(self, action_code):
        self._request_dict.pop(action_code, None)

    def handle_receive_request(self, pack):
        """
        :param pack: 任何带有 .action_code 属性的“包”
        """
        handler = self._request_dict.get(pack.actionCode)
        if handler:
            handler.on_receive_request(pack)
        else:
            print(f"[WARN] 没有找到处理器 for action_code={pack.actionCode}")
