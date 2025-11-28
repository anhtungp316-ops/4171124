import sys
import os
import arcade

# 路径补丁
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from player.sports.animebasic.anime_edit_logic import AnimeEditLogic
from player.sports.animebasic.anime_edit_ui import AnimeEditUI

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720

class AnimeEditorWindow(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, "3D Bone Editor (Independent)")
        self.background_color = arcade.color.DARK_SLATE_GRAY
        
        self.logic = AnimeEditLogic()
        self.ui = AnimeEditUI(self, self.logic)
        self.status_text = arcade.Text("", 10, SCREEN_HEIGHT - 20, arcade.color.YELLOW, 12)
        self.last_projected_bones = []

    def on_draw(self):
        self.clear()
        
        self.logic.apply_current_frame_to_skeleton()
        
        cx, cy = SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 80
        self.last_projected_bones = self.logic.skeleton.get_projected_bones(cx, cy, scale=150.0)
        
        for p in self.last_projected_bones:
            color = arcade.color.WHITE
            if p['name'] == self.logic.selected_bone:
                color = arcade.color.YELLOW
            elif "left" in p['name']:
                color = arcade.color.SKY_BLUE
            elif "right" in p['name']:
                color = (255, 100, 100)
            
            arcade.draw_line(p['x1'], p['y1'], p['x2'], p['y2'], color, 4)
            radius = 6 if p['name'] == self.logic.selected_bone else 4
            arcade.draw_circle_filled(p['x1'], p['y1'], radius, arcade.color.GRAY)

        self.ui.draw()
        
        self.status_text.text = f"Action: {self.logic.current_action} | Frame: {self.logic.current_frame} | Selected: {self.logic.selected_bone}"
        self.status_text.draw()

    def on_mouse_press(self, x, y, button, modifiers):
        # 1. UI 点击 (简单防穿透)
        # 实际上 UIManager 会吞掉点击，所以这里主要是处理点到骨骼
        clicked_bone = self.logic.get_bone_at_point(x, y, self.last_projected_bones, threshold=10.0)
        
        if clicked_bone:
            print(f"Selected Bone: {clicked_bone}")
            self.logic.selected_bone = clicked_bone
            # 更新 UI 中的滑块
            self.ui.update_sliders()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.S:
            self.logic.save_data()

if __name__ == "__main__":
    window = AnimeEditorWindow()
    arcade.run()
