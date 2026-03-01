import io
from typing import Callable
from google.protobuf.internal.encoder import _VarintEncoder
from google.protobuf.internal.decoder import _DecodeVarint
from tool import DataProto_pb2

class Message:
    def __init__(self):
        self.buffer = bytearray()
        self.read_pos = 0

    def read_buffer(self, data: bytes, handle_request: Callable[[DataProto_pb2.MainPack], None]):
        """
        从原始 TCP 数据流中解析 delimited Protobuf 消息
        """
        self.buffer.extend(data)
        try:
            while True:
                if self.read_pos >= len(self.buffer):
                    break

                # 尝试解码一个 varint（长度）
                msg_len, new_pos = _DecodeVarint(self.buffer, self.read_pos)
                if new_pos == self.read_pos:
                    break  # 长度未接收完整

                # 检查是否接收到了完整的消息体
                if len(self.buffer) - new_pos < msg_len:
                    break  # 等待更多数据

                # 反序列化 MainPack 消息体
                msg_data = self.buffer[new_pos: new_pos + msg_len]
                pack = DataProto_pb2.MainPack()
                pack.ParseFromString(msg_data)

                # 处理消息
                handle_request(pack)

                # 更新读取位置
                self.read_pos = new_pos + msg_len

            # 清理已读数据
            if self.read_pos > 0:
                self.buffer = self.buffer[self.read_pos:]
                self.read_pos = 0

        except Exception as e:
            print(f"[Message] 解码异常: {e}")
            self.buffer.clear()
            self.read_pos = 0

    @staticmethod
    def pack_data(pack: DataProto_pb2.MainPack) -> bytes:
        """
        使用 delimited 编码打包数据（varint + proto 数据）
        """
        serialized = pack.SerializeToString()
        out = io.BytesIO()
        _VarintEncoder()(out.write, len(serialized), True)
        out.write(serialized)
        return out.getvalue()

    @staticmethod
    def pack_data_udp(pack: DataProto_pb2.MainPack) -> bytes:
        """
        UDP 不使用 delimited，保持原始 Protobuf 格式（可选）
        """
        return pack.SerializeToString()

    def reset(self):
        self.buffer.clear()
        self.read_pos = 0
