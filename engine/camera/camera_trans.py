import arcade
import math
import camera.iso_utils as iso_utils

class CameraTransform:
    """
    摄像机变换控制器 (矩阵修复版)
    """
    def __init__(self):
        self.rotation_index = 0 
        
        self.lbl_x = arcade.Text("X", 0, 0, arcade.color.RED, 12, anchor_x="center", anchor_y="center", bold=True)
        self.lbl_y = arcade.Text("Y", 0, 0, arcade.color.GREEN, 12, anchor_x="center", anchor_y="center", bold=True)
        self.lbl_z = arcade.Text("Z", 0, 0, arcade.color.CYAN, 12, anchor_x="center", anchor_y="center", bold=True)

    def rotate_cw(self):
        self.rotation_index = (self.rotation_index + 1) % 4

    def rotate_ccw(self):
        self.rotation_index = (self.rotation_index - 1) % 4

    # --- 坐标转换核心 ---

    def to_screen_transformed(self, lx, ly):
        """逻辑 -> 屏幕 (带旋转)"""
        rx, ry = self._apply_rotation(lx, ly)
        return iso_utils.to_screen(rx, ry)

    def screen_vec_to_logic_transformed(self, sx, sy):
        """屏幕输入向量 -> 逻辑向量 (带旋转修正)"""
        dlx, dly = iso_utils.screen_vec_to_logic_vec(sx, sy)
        return self._apply_rotation_inverse(dlx, dly)

    def _apply_rotation(self, x, y):
        """逻辑 -> 视觉"""
        if self.rotation_index == 0: return x, y
        if self.rotation_index == 1: return y, -x
        if self.rotation_index == 2: return -x, -y
        if self.rotation_index == 3: return -y, x
        return x, y

    def _apply_rotation_inverse(self, x, y):
        """视觉 -> 逻辑 (逆矩阵)"""
        if self.rotation_index == 0: return x, y
        if self.rotation_index == 1: return -y, x 
        if self.rotation_index == 2: return -x, -y
        # [核心修复] Index 3 的逆矩阵是 (y, -x)
        if self.rotation_index == 3: return y, -x 
        return x, y

    # --- UI 绘制 ---

    def draw_axis_indicator(self, center_x=60, center_y=60, scale=40):
        start_x, start_y = center_x, center_y
        
        # 计算轴在屏幕上的方向
        axis_x = self.to_screen_transformed(1, 0)
        axis_y = self.to_screen_transformed(0, 1)
        
        def normalize_scale(vec):
            l = math.sqrt(vec[0]**2 + vec[1]**2)
            if l == 0: return 0, 0
            return (vec[0]/l)*scale, (vec[1]/l)*scale

        x_end = normalize_scale(axis_x)
        y_end = normalize_scale(axis_y)
        
        # X Axis (Red)
        arcade.draw_line(start_x, start_y, start_x + x_end[0], start_y + x_end[1], arcade.color.RED, 3)
        self.lbl_x.x = start_x + x_end[0]*1.4
        self.lbl_x.y = start_y + x_end[1]*1.4
        self.lbl_x.draw()
        
        # Y Axis (Green)
        arcade.draw_line(start_x, start_y, start_x + y_end[0], start_y + y_end[1], arcade.color.GREEN, 3)
        self.lbl_y.x = start_x + y_end[0]*1.4
        self.lbl_y.y = start_y + y_end[1]*1.4
        self.lbl_y.draw()
        
        # Z Axis (Cyan)
        arcade.draw_line(start_x, start_y, start_x, start_y + scale, arcade.color.CYAN, 3)
        self.lbl_z.x = start_x
        self.lbl_z.y = start_y + scale + 15
        self.lbl_z.draw()
        
        arcade.draw_circle_filled(start_x, start_y, 4, arcade.color.WHITE)
