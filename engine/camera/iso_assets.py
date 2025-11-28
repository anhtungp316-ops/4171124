import arcade
import arcade.shape_list
from camera.iso_utils import to_screen, PIXELS_PER_METER

class IsoAssets:
    """
    资源管理器
    职责：生成和持有纹理、网格形状
    """
    def __init__(self):
        self.tex_idle = self._make_circle_tex(arcade.color.RED)
        self.tex_chase = self._make_circle_tex(arcade.color.ORANGE)
        self.grid_lines = self._create_iso_grid()

    def _make_circle_tex(self, color):
        return arcade.make_circle_texture(int(0.25 * PIXELS_PER_METER), color)

    def _create_iso_grid(self):
        """生成静态网格模板"""
        lines = arcade.shape_list.ShapeElementList()
        color = (255, 255, 255, 30) 
        
        range_m = 100 
        step = 1.0 
        
        # 纵向线
        for x in range(-range_m, range_m + 1, int(step)):
            p1 = to_screen(x, -range_m)
            p2 = to_screen(x, range_m)
            lines.append(arcade.shape_list.create_line(p1[0], p1[1], p2[0], p2[1], color, 1))
            
        # 横向线
        for y in range(-range_m, range_m + 1, int(step)):
            p1 = to_screen(-range_m, y)
            p2 = to_screen(range_m, y)
            lines.append(arcade.shape_list.create_line(p1[0], p1[1], p2[0], p2[1], color, 1))
            
        return lines
