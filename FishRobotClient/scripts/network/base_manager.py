# base_manager.py

class BaseManager:
    def __init__(self, app_face):
        self.app_face = app_face

    def on_init(self):
        """启动时调用"""
        pass

    def on_destroy(self):
        """退出时调用"""
        pass
