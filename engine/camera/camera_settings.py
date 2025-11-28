import arcade

def lerp(a, b, t):
    """线性插值"""
    return a + (b - a) * t

# [核心修复] 创建一个简单的 Viewport 替身类
# Arcade 3.0 的 Camera2D 需要 viewport 属性有一个 lbwh_int 属性
# 我们自己造一个，就不需要 import arcade.gl.Viewport 了，避免 ImportError
class ViewportShim:
    def __init__(self, left, bottom, width, height):
        self.left = int(left)
        self.bottom = int(bottom)
        self.width = int(width)
        self.height = int(height)
    
    @property
    def lbwh_int(self):
        return (self.left, self.bottom, self.width, self.height)

class CameraSettings:
    """
    摄像机管理器
    职责：管理世界摄像机和UI摄像机，处理平滑跟随、缩放、视口裁切
    """
    def __init__(self):
        # Arcade 3.0 推荐使用 Camera2D
        self.world_camera = arcade.Camera2D()
        self.ui_camera = arcade.Camera2D()
        
        # 缩放参数
        self.target_zoom = 1.0
        self.zoom_speed = 0.1
        self.min_zoom = 0.33 # 约 1/3 (看更远)
        self.max_zoom = 3.0  # 3倍 (看更近)

    def set_viewport_rect(self, left, bottom, width, height):
        """
        [核心修复] 设置摄像机的渲染视口
        使用 ViewportShim 包装元组，防止 AttributeError
        """
        vp = ViewportShim(left, bottom, width, height)
        self.world_camera.viewport = vp
        self.ui_camera.viewport = vp

    def update_smooth(self, target_x, target_y, smoothness=0.1):
        """平滑跟随位置 & 平滑缩放"""
        # 1. 位置平滑
        curr_x, curr_y = self.world_camera.position
        new_x = lerp(curr_x, target_x, smoothness)
        new_y = lerp(curr_y, target_y, smoothness)
        self.world_camera.position = (new_x, new_y)
        
        # 2. 缩放平滑
        curr_zoom = self.world_camera.zoom
        # 如果差距很小直接到位，防止抖动
        if abs(curr_zoom - self.target_zoom) < 0.001:
            self.world_camera.zoom = self.target_zoom
        else:
            new_zoom = lerp(curr_zoom, self.target_zoom, smoothness)
            self.world_camera.zoom = new_zoom

    def handle_scroll(self, scroll_y):
        """
        处理鼠标滚轮
        :param scroll_y: 滚轮增量 (+1 或 -1)
        """
        zoom_increment = 0.1 * scroll_y
        self.target_zoom += zoom_increment
        
        # 限制范围
        self.target_zoom = max(self.min_zoom, min(self.max_zoom, self.target_zoom))

    def use_world(self):
        self.world_camera.use()

    def use_ui(self):
        self.ui_camera.use()

    def unproject(self, screen_pos):
        """将屏幕坐标转换为世界坐标 (自动处理缩放)"""
        return self.world_camera.unproject(screen_pos)

    @property
    def position(self):
        return self.world_camera.position
