import math

# --- Y轴配置 ---
Y_AXIS_MIN = 0.0
Y_AXIS_MAX = 128.0
GRID_SIZE = 0.25  # 网格精度 0.25m

# 阻挡标准
# 高度 >= 2m 的物体被视为无法看穿的墙
BLOCK_HEIGHT_THRESHOLD = 2.0  

class YAxisSystem:
    def __init__(self):
        # 稀疏高度图: key=(gx, gy), value=height
        self.height_map = {}

    def set_obstacle(self, x_meter, y_meter, height):
        gx = int(x_meter / GRID_SIZE)
        gy = int(y_meter / GRID_SIZE)
        
        if height <= 0:
            if (gx, gy) in self.height_map:
                del self.height_map[(gx, gy)]
        else:
            self.height_map[(gx, gy)] = height

    def get_height(self, x_meter, y_meter):
        gx = int(x_meter / GRID_SIZE)
        gy = int(y_meter / GRID_SIZE)
        return self.height_map.get((gx, gy), 0.0)

    def is_movement_blocked(self, x_meter, y_meter):
        """检查物理碰撞"""
        h = self.get_height(x_meter, y_meter)
        return h >= BLOCK_HEIGHT_THRESHOLD

    def check_vision_blocked(self, zombie_obj, player_pos_3d):
        """
        检测视线是否被阻挡
        True = 看不见 (被挡住)
        False = 看得见
        """
        zx, zy = zombie_obj.x, zombie_obj.y
        px, py = player_pos_3d[0], player_pos_3d[1]
        
        # 转换到网格坐标
        start_gx = int(zx / GRID_SIZE)
        start_gy = int(zy / GRID_SIZE)
        end_gx = int(px / GRID_SIZE)
        end_gy = int(py / GRID_SIZE)

        # 使用 Bresenham 算法遍历网格
        return self._raycast_bresenham(start_gx, start_gy, end_gx, end_gy)

    def _raycast_bresenham(self, x0, y0, x1, y1):
        """
        Bresenham 直线算法：遍历从 (x0, y0) 到 (x1, y1) 的所有格子
        如果遇到任何一个阻挡物，返回 True
        """
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        x, y = x0, y0
        
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        
        err = dx - dy
        
        while True:
            # 检查当前格子是否是墙
            # (忽略起点和终点本身，防止还没出门就被自己脚下的判定挡住)
            if (x != x0 or y != y0) and (x != x1 or y != y1):
                if self._is_grid_blocked(x, y):
                    return True # 视线被阻挡

            if x == x1 and y == y1:
                break
                
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy
                
        return False # 全程无阻挡

    def _is_grid_blocked(self, gx, gy):
        """检查单个网格是否阻挡视线"""
        height = self.height_map.get((gx, gy), 0.0)
        return height >= BLOCK_HEIGHT_THRESHOLD

# --- 测试代码 ---
if __name__ == "__main__":
    y_sys = YAxisSystem()
    
    # 造一堵墙在 (10, 10)
    print(">>> 放置墙壁 @ (10, 10)...")
    y_sys.set_obstacle(10.0, 10.0, 3.0)
    
    class MockObj:
        def __init__(self, x, y): self.x, self.y = x, y
    
    zombie = MockObj(8.0, 10.0)  # 左边
    player = (12.0, 10.0, 0)     # 右边
    
    is_blocked = y_sys.check_vision_blocked(zombie, player)
    print(f"视线检测: {is_blocked} (预期: True)")
