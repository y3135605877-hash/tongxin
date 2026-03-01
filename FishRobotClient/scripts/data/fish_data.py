# fish_data.py
import threading
from tool import DataProto_pb2


class FishData:
    _lock = threading.Lock()

    _sensor_data = DataProto_pb2.FishData()

    # ========== 全量 Get / Set ==========

    @classmethod
    def get_sensor_data(cls):
        with cls._lock:
            copy = DataProto_pb2.FishData()
            copy.CopyFrom(cls._sensor_data)
            return copy

    @classmethod
    def set_sensor_data(cls, new_data):
        with cls._lock:
            cls._sensor_data.CopyFrom(new_data)


    # ========== SensorData 字段级访问 ==========

    @classmethod
    def get_voltage(cls):
        with cls._lock:
            return cls._sensor_data.Voltage

    @classmethod
    def set_voltage(cls, voltage):
        with cls._lock:
            cls._sensor_data.Voltage = voltage

    @classmethod
    def get_water_temp(cls):
        with cls._lock:
            return cls._sensor_data.WaterTemp

    @classmethod
    def set_water_temp(cls, temp):
        with cls._lock:
            cls._sensor_data.WaterTemp = temp

    @classmethod
    def get_diving_depth(cls):
        with cls._lock:
            return cls._sensor_data.DivingDepth

    @classmethod
    def set_diving_depth(cls, depth):
        with cls._lock:
            cls._sensor_data.DivingDepth = depth

    @classmethod
    def get_PH(cls):
        with cls._lock:
            return cls._sensor_data.PH

    @classmethod
    def set_PH(cls, ph):
        with cls._lock:
            cls._sensor_data.PH = ph

    @classmethod
    def get_turbidity(cls):
        '''获取混浊度'''
        with cls._lock:
            return cls._sensor_data.Turbidity

    @classmethod
    def set_turbidity(cls, turbidity):
        """设置混浊度"""
        with cls._lock:
            cls._sensor_data.Turbidity = turbidity