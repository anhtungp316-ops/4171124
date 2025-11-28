import arcade
import math
from player.sports.man_bones_hitbox import HITBOX_CONFIG

class ManBonesRenderer:
    """
    骨骼渲染器 (线条瘦身版)
    """
    def __init__(self):
        self.color_bone = arcade.color.WHITE
        self.color_rotten = (80, 80, 80) 
        self.color_joint = arcade.color.BLUE
        # [修复] 线条变细，小于 Hitbox 宽度
        self.line_width = 1.5
        self.show_hitbox = True 

    def draw(self, skeleton_or_data, screen_x=0, screen_y=0, scale=32.0):
        projected = []
        if hasattr(skeleton_or_data, 'get_projected_bones'):
            projected = skeleton_or_data.get_projected_bones(screen_x, screen_y, scale)
        elif isinstance(skeleton_or_data, list):
            projected = skeleton_or_data
        else:
            return

        # 1. 绘制 Hitbox (绿色平头矩形)
        if self.show_hitbox:
            for p in projected:
                name = p['name']
                if name == 'root' or "clavicle" in name or "hip" in name: continue
                
                radius_m = 0.04
                for key in HITBOX_CONFIG:
                    if key in name:
                        radius_m = HITBOX_CONFIG[key]['r']
                        break
                
                radius_px = radius_m * scale
                
                x1, y1, x2, y2 = p['x1'], p['y1'], p['x2'], p['y2']
                dx, dy = x2 - x1, y2 - y1
                length = math.hypot(dx, dy)
                
                if length > 0:
                    nx, ny = -dy/length, dx/length
                    ox, oy = nx * radius_px, ny * radius_px
                    
                    p1 = (x1 + ox, y1 + oy)
                    p2 = (x2 + ox, y2 + oy)
                    p3 = (x2 - ox, y2 - oy)
                    p4 = (x1 - ox, y1 - oy)
                    
                    arcade.draw_polygon_filled([p1, p2, p3, p4], (0, 255, 0, 80))
                    arcade.draw_polygon_outline([p1, p2, p3, p4], (0, 255, 0, 160), 1)

        # 2. 绘制骨骼线条
        for p in projected:
            name = p['name']
            x1, y1, x2, y2 = p['x1'], p['y1'], p['x2'], p['y2']
            
            draw_color = self.color_rotten if p.get('is_broken') else self.color_bone
            
            arcade.draw_line(x1, y1, x2, y2, draw_color, self.line_width)

            if name == 'head':
                radius_m = HITBOX_CONFIG['head']['r'] * 0.8 
                radius_px = radius_m * scale
                head_color = self.color_rotten if p.get('is_broken') else arcade.color.GRAY
                arcade.draw_circle_filled(x2, y2, radius_px, head_color)
            else:
                # [修复] 关节画小一点
                arcade.draw_circle_filled(x1, y1, 2, self.color_joint)
