import sys
import os
import arcade
import math

current_file = os.path.abspath(__file__)
engine_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))
if engine_dir not in sys.path:
    sys.path.insert(0, engine_dir)

from player.sports.animebasic.tester_logic import TesterLogic
from player.sports.animebasic.tester_ui import TesterUI
from player.sports.man_bones_hitbox import HITBOX_CONFIG

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PIXELS_PER_METER = 32.0
RENDER_SCALE = 250.0 

class SportsTestWindow(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, "3D Lotus-Root Hitbox Tester")
        self.background_color = arcade.color.DARK_SLATE_GRAY
        
        self.logic = TesterLogic()
        self.ui = TesterUI(self, self.logic)
        self.offset_x = SCREEN_WIDTH / 2 
        self.offset_y = SCREEN_HEIGHT / 2 
        self.last_projected = []

    def on_draw(self):
        self.clear()
        
        projected = self.logic.skeleton.get_projected_bones(self.offset_x, self.offset_y, scale=RENDER_SCALE)
        self.last_projected = projected 
        
        # 1. 绘制 Hitbox (平头矩形)
        for p in projected:
            name = p['name']
            if name == 'root' or "clavicle" in name or "hip" in name: continue
            
            radius_m = 0.04
            for key in HITBOX_CONFIG:
                if key in name:
                    radius_m = HITBOX_CONFIG[key]['r']
                    break
            radius_px = radius_m * RENDER_SCALE
            
            # 绘制 OBB (有向矩形)
            # 计算垂直向量
            dx = p['x2'] - p['x1']
            dy = p['y2'] - p['y1']
            length = math.hypot(dx, dy)
            
            if length > 0:
                # 单位法向量
                nx = -dy / length
                ny = dx / length
                
                # 偏移量
                ox = nx * radius_px
                oy = ny * radius_px
                
                # 矩形四个点
                p1 = (p['x1'] + ox, p['y1'] + oy)
                p2 = (p['x2'] + ox, p['y2'] + oy)
                p3 = (p['x2'] - ox, p['y2'] - oy)
                p4 = (p['x1'] - ox, p['y1'] - oy)
                
                # 绘制线框
                arcade.draw_polygon_outline([p1, p2, p3, p4], (0, 255, 0, 150), 2)

        # 2. 绘制骨骼
        for p in projected:
            color = arcade.color.WHITE
            if "left" in p['name']: color = arcade.color.SKY_BLUE
            if "right" in p['name']: color = (255, 100, 100)
            
            if p.get('is_broken', False):
                color = arcade.color.GRAY

            arcade.draw_line(p['x1'], p['y1'], p['x2'], p['y2'], color, 2)
            # 关节画小一点，避免遮挡视线
            arcade.draw_circle_filled(p['x1'], p['y1'], 2, arcade.color.GRAY)
            
            short_name = p['name'].replace('left_', 'L_').replace('right_', 'R_')
            arcade.draw_text(short_name, p['x1'], p['y1'], color, 8)

        self.ui.draw()

    def on_update(self, delta_time):
        self.logic.update(delta_time)
        self.ui.update_status_text()

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            if not self.last_projected: return
            hit, msg = self.logic.handle_shoot(x, y, self.last_projected, RENDER_SCALE)
            self.ui.feedback_text.value = msg
            self.ui.feedback_text.color = arcade.color.RED if hit else arcade.color.YELLOW

    def on_key_press(self, key, modifiers):
        if key == arcade.key.R:
            self.logic.reset()
            self.ui._init_status_labels()
            self.logic.skeleton.camera_yaw = 0.0
        elif key == arcade.key.A: self.logic.skeleton.camera_yaw += 0.1
        elif key == arcade.key.D: self.logic.skeleton.camera_yaw -= 0.1

    def on_key_release(self, key, modifiers): pass

if __name__ == "__main__":
    window = SportsTestWindow()
    arcade.run()
