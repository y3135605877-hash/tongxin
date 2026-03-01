# base_request.py

class BaseRequest:
    def __init__(self, app_face, action_code):
        """
        :param app_face:   应用门面实例
        :param action_code:int 或枚举，唯一标识该请求
        """
        self.app_face = app_face
        self.action_code = action_code
        # 注册自己到 RequestManager
        self.app_face.request_manager.add_request(self)

    def on_receive_request(self, pack):
        """收到对应 action_code 的消息时调用"""
        raise NotImplementedError

    def on_send_request(self, pack):
        """发包统一入口"""
        #print(f"send pack : {pack}")
        self.app_face.send(pack)

    def destroy(self):
        """模块卸载时，移除自己"""
        self.app_face.request_manager.remove_request(self.action_code)
