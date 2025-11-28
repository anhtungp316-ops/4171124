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
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, "3D Bone Editor (Click to Select)")
        self.background_color = arcade.color.DARK_SLATE_GRAY
        
        # 1. 初始化 Logic
        self.logic = AnimeEditLogic()
        
        # 2. 初始化 UI
        self.ui = AnimeEditUI(self, self.logic)
        
        # 3. 状态文本
        self.status_text = arcade.Text("", 10, SCREEN_HEIGHT - 20, arcade.color.YELLOW, 12)
        
        # 缓存每一帧的投影数据，用于点击检测
        self.last_projected_bones = []

    def on_draw(self):
        self.clear()
        
        # 1. 应用姿态并计算投影
        self.logic.apply_current_frame_to_skeleton()
        
        # 2. 获取投影数据 (放大显示)
        cx, cy = SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 80
        self.last_projected_bones = self.logic.skeleton.get_projected_bones(cx, cy, scale=150.0)
        
        # 3. 绘制骨骼
        for p in self.last_projected_bones:
            color = arcade.color.WHITE
            # 高亮选中的骨骼
            if p['name'] == self.logic.selected_bone:
                color = arcade.color.YELLOW
            elif "left" in p['name']:
                color = arcade.color.SKY_BLUE
            elif "right" in p['name']:
                color = (255, 100, 100) # Red
            elif p['name'] == 'pelvis':
                color = arcade.color.LIGHT_GREEN
            
            # 画骨骼线
            arcade.draw_line(p['x1'], p['y1'], p['x2'], p['y2'], color, 4)
            # 画关节圆点 (选中时变大)
            radius = 6 if p['name'] == self.logic.selected_bone else 4
            arcade.draw_circle_filled(p['x1'], p['y1'], radius, arcade.color.GRAY)

        # 4. 绘制 UI
        self.ui.manager.draw()
        
        # 5. 绘制状态文字
        self.status_text.text = f"Action: {self.logic.current_action} | Frame: {self.logic.current_frame} | Selected: {self.logic.selected_bone}"
        self.status_text.draw()

    def on_mouse_press(self, x, y, button, modifiers):
        # 1. UI 点击优先
        # Arcade 的 UIManager 会自动处理 UI 点击，但我们在这里可以做一个简单的判断：
        # 如果鼠标没点到任何 UI 控件，才去检测骨骼
        
        # 2. 检测骨骼点击
        # 我们使用上一帧的投影数据进行检测
        clicked_bone = self.logic.get_bone_at_point(x, y, self.last_projected_bones, threshold=10.0)
        
        if clicked_bone:
            print(f"Selected Bone: {clicked_bone}")
            self.logic.selected_bone = clicked_bone
            # 通知 UI 更新滑块位置到新骨骼的数值
            self.ui.update_sliders()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.S:
            self.logic.save_data()

if __name__ == "__main__":
    window = AnimeEditorWindow()
    arcade.run()
