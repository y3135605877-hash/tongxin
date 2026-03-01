# receive_move_request.py
from datetime import datetime
import rospy
from std_msgs.msg import UInt8MultiArray
from network.base_request import BaseRequest
from tool import DataProto_pb2

class ReceiveMoveRequest(BaseRequest):
    def __init__(self, app_face):
        super().__init__(app_face, DataProto_pb2.ActionCode.Value("FishMove"))
        self.publisher = rospy.Publisher("radio_receiver", UInt8MultiArray, queue_size=10)

    def on_receive_request(self, pack):
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        rospy.loginfo(f"[{timestamp}] 【收到移动指令】：Receive {pack.fishMoveStr}")

        try:
            # 将 "1E-7F-FE-FF-7F-7F" -> [30, 127, 254, 255, 127, 127]
            byte_list = [int(x, 16) for x in pack.fishMoveStr.split("-")]
            msg = UInt8MultiArray()
            msg.data = byte_list
            self.publisher.publish(msg)
            rospy.loginfo(f"[{timestamp}] 【发布成功】：{byte_list}")
        except Exception as e:
            rospy.logerr(f"[{timestamp}] 【解析或发布失败】：{e}")

    def destroy(self):
        super().destroy()
