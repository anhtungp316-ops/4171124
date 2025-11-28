import math

class PlayerMoveLogic:
    """
    玩家移动控制器
    职责：接收原始输入，结合摄像机角度，计算最终逻辑速度
    """
    def __init__(self):
        self.input_x = 0
        self.input_y = 0
        self.logic_vx = 0.0
        self.logic_vy = 0.0

    def update(self, camera_transform):
        """
        计算逻辑向量
        :param camera_transform: CameraTransform 实例，用于获取当前旋转角度
        :return: (logic_vx, logic_vy)
        """
        raw_x = self.input_x
        raw_y = self.input_y
        
        self.logic_vx = 0.0
        self.logic_vy = 0.0
        
        if raw_x != 0 or raw_y != 0:
            # 1. 调用 Trans 模块进行带旋转的转换
            # 这会确保按下 "W"(上) 永远对应屏幕上方，无论地图怎么转
            lx_dir, ly_dir = camera_transform.screen_vec_to_logic_transformed(raw_x, raw_y)
            
            # 2. 归一化 (防止斜向加速)
            length = math.sqrt(lx_dir**2 + ly_dir**2)
            if length > 0.001:
                self.logic_vx = lx_dir / length
                self.logic_vy = ly_dir / length
        
        return self.logic_vx, self.logic_vy
