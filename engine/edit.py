import sys
import os

# --- 路径补丁 ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)
# ----------------

import arcade
import math

try:
    from map.map_manager import MapManager
    from map.y_axis_allot import YAxisEditor
    from player.trauma_sys import TraumaSystem
    from player.player_move_logic import PlayerMoveLogic
    from isometric_view import IsometricView
    from camera.camera_edit_tool import CameraEditTool
    
    # 引入拆分后的控制器
    from basic.edit_method import EditLogic
    from basic.macro_method import MacroMapHandler
    from basic.edit_ui import EditUI
    from basic.edit_bones_method import EditBonesMethod
    
except ImportError as e:
    print(f"导入错误: {e}")
    raise

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
WINDOW_TITLE = "Snake Engine - Final Integrated"

class SnakeEngine(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, WINDOW_TITLE, resizable=True)
        
        # 1. Model (数据层)
        self.map_mgr = MapManager()
        self.player_trauma = TraumaSystem(weight=75.0, gender="Male")
        
        # 2. View (视图层)
        self.iso_view = IsometricView(SCREEN_WIDTH, SCREEN_HEIGHT)
        
        # 3. Controllers (控制与逻辑层)
        self.player_ctrl = PlayerMoveLogic()       # 移动输入计算
        self.y_editor = YAxisEditor()              # 地形编辑逻辑
        self.bones_ctrl = EditBonesMethod(self)    # 骨骼逻辑控制器
        self.macro_ctrl = MacroMapHandler(self)    # 大地图控制器
        self.control = EditLogic(self)             # 总输入控制器
        
        # 4. Tools & UI
        self.edit_tool = CameraEditTool()
        self.ui = EditUI(SCREEN_WIDTH, SCREEN_HEIGHT)
        
        # 5. State
        self.fps_timer = 0
        self.frame_count = 0
        self.current_fps = 0
        self.map_dirty_flag = False
        self.show_macro_map = False

    def setup(self):
        self.background_color = arcade.color.DARK_SLATE_GRAY
        self.iso_view.setup_player()
        self.iso_view.sync_walls(self.map_mgr.middle.micro.obstacles, self.map_mgr.middle.micro.y_axis)
        print(">>> 引擎启动: 骨骼、判定、地图系统全功能就绪")

    def on_update(self, delta_time):
        if self.show_macro_map: return

        # 1. 计算移动 (logic_vx, logic_vy 是归一化的方向向量)
        logic_vx, logic_vy = self.player_ctrl.update(self.iso_view.trans)
        
        # 2. 更新地图
        prev_sector = self.map_mgr.middle.current_sector
        state_snapshot = self.map_mgr.update(delta_time, logic_vx, logic_vy)
        
        if self.map_mgr.middle.current_sector != prev_sector:
            self.map_dirty_flag = True

        # 3. 更新创伤
        self.player_trauma.tick(delta_time)
        if self.player_trauma.is_dead:
            self.iso_view.player_sprite.color = arcade.color.RED

        # 4. 更新骨骼 (委托给 bones_ctrl)
        p_lx = state_snapshot['player_local'][0]
        p_ly = state_snapshot['player_local'][1]
        
        # 传入完整的速度向量以便计算朝向
        self.bones_ctrl.on_update(delta_time, p_lx, p_ly, logic_vx, logic_vy)

        # 5. 更新视图
        self.iso_view.sync(state_snapshot, delta_time)
        
        self.iso_view.sync_walls(
            self.map_mgr.middle.micro.obstacles, 
            self.map_mgr.middle.micro.y_axis, 
            force=self.map_dirty_flag
        )
        self.map_dirty_flag = False
        
        # 6. 统计与UI
        self.frame_count += 1
        self.fps_timer += delta_time
        if self.fps_timer >= 1.0:
            self.current_fps = self.frame_count
            self.frame_count = 0
            self.fps_timer = 0
            self.ui.update_data(self)

    def on_draw(self):
        self.clear()
        
        if self.show_macro_map:
            self.macro_ctrl.draw()
        else:
            self.iso_view.draw_world()
            
            # 绘制骨骼 (在 World Space)
            self.iso_view.camera.use_world() 
            self.bones_ctrl.draw()
            
            self.control.place_tool.draw_preview()
            self.edit_tool.draw()
            self.iso_view.draw_ui(self.ui)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.show_macro_map:
            self.control.on_mouse_press(x, y, button, modifiers)
            return

        # 1. [骨骼判定] 优先处理
        # 传入原始屏幕坐标 x, y (不需要 unproject，因为判定是在屏幕空间进行的)
        is_hit_bone = self.bones_ctrl.on_mouse_press(x, y, button)
        
        # 2. [地图编辑] 只有没点中骨骼时，才进行地图编辑
        if not is_hit_bone:
            self.control.on_mouse_press(x, y, button, modifiers)

    def _snap_camera_to_player(self):
        lx = self.map_mgr.global_x % 1000.0
        ly = self.map_mgr.global_y % 1000.0
        sx, sy = self.iso_view.trans.to_screen_transformed(lx, ly)
        self.iso_view.camera.world_camera.position = (sx, sy)

    # --- 委托 ---
    def on_key_press(self, key, modifiers):
        # 骨骼测试按键 (Space, K)
        self.bones_ctrl.on_key_press(key)
        # 通用按键
        self.control.on_key_press(key, modifiers)

    def on_key_release(self, key, modifiers): self.control.on_key_release(key, modifiers)
    def on_mouse_scroll(self, x, y, scroll_x, scroll_y): self.control.on_mouse_scroll(x, y, scroll_x, scroll_y)
    def on_mouse_motion(self, x, y, dx, dy): self.control.on_mouse_motion(x, y, dx, dy)
    def on_mouse_release(self, x, y, button, modifiers): self.control.on_mouse_release(x, y, button, modifiers)
    def on_resize(self, width, height): super().on_resize(width, height)

if __name__ == "__main__":
    window = SnakeEngine()
    window.setup()
    arcade.run()
