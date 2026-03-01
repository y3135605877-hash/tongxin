# sensor_data_sub.py
import rospy
from std_msgs.msg import Float32

from data.fish_data import FishData


class SensorSubscriber:
    def __init__(self):
        FishData.set_voltage(12.5)
        FishData.set_water_temp(7.51)
        FishData.set_diving_depth(0.32)
        FishData.set_PH(7.6)
        FishData.set_turbidity(1.1)

        # 订阅电池电压
        rospy.Subscriber("/battery/voltage", Float32, self.battery_callback)
        # 订阅水温数据
        rospy.Subscriber("/sensor/water_temp", Float32, self.water_temp_callback)
        # 订阅潜水深度数据
        rospy.Subscriber("/sensor/diving_depth", Float32, self.diving_depth_callback)
        # 订阅PH数据
        rospy.Subscriber("/sensor/PH",Float32, self.PH_callback)
        # 订阅混浊度数据
        rospy.Subscriber("/sensor/turbidity", Float32, self.turbidity_callback)


    def battery_callback(self, msg):
        FishData.set_voltage(msg.data)

    def water_temp_callback(self, msg):
        FishData.set_water_temp(msg.data)

    def diving_depth_callback(self, msg):
        FishData.set_diving_depth(msg.data)

    def PH_callback(self,msg):
        FishData.set_PH(msg.data)

    def turbidity_callback(self,msg):
        FishData.set_turbidity(msg.data)
