import sys
import os
import math
import arcade

# --- 路径补丁 ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)
# ----------------

try:
    from map.map_manager import MapManager
    from map.y_axis_allot import YAxisEditor
    from player.trauma_sys import TraumaSystem
    from player.player_move_logic import PlayerMoveLogic
    from isometric_view import IsometricView
    from camera.camera_edit_tool import CameraEditTool
    
    from basic.edit_method import EditLogic
    from basic.macro_method import MacroMapHandler
    from basic.edit_ui import EditUI
    from basic.edit_bones_method import EditBonesMethod
    from function.bones_for_edit import BonesForEditPanel
    
except ImportError as e:
    print(f"导入错误: {e}")
    raise

# [配置] 窗口布局
GAME_VIEW_WIDTH = 1280
PANEL_WIDTH = 400
SCREEN_WIDTH = GAME_VIEW_WIDTH + PANEL_WIDTH 
SCREEN_HEIGHT = 720
WINDOW_TITLE = "Snake Engine - Integrated Workbench"

class SnakeEngine(arcade.Window):
    def __init__(self):
        # [核心修改] resizable=False 禁止调整窗口大小
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, WINDOW_TITLE, resizable=False)
        
        # 1. Model
        self.map_mgr = MapManager()
        self.player_trauma = TraumaSystem(weight=75.0, gender="Male")
        
        # 2. View
        self.iso_view = IsometricView(GAME_VIEW_WIDTH, SCREEN_HEIGHT)
        
        # 3. Controllers
        self.player_ctrl = PlayerMoveLogic()
        self.y_editor = YAxisEditor()
        self.bones_ctrl = EditBonesMethod(self)
        self.macro_ctrl = MacroMapHandler(self)
        self.control = EditLogic(self)
        
        # 右侧集成面板
        self.side_panel = BonesForEditPanel(self, x_start=GAME_VIEW_WIDTH, width=PANEL_WIDTH)
        
        # 4. Tools & UI
        self.edit_tool = CameraEditTool()
        self.ui = EditUI(GAME_VIEW_WIDTH, SCREEN_HEIGHT)
        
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
        
        # 初始化视口
        self._update_viewports()
        
        print(">>> 引擎启动: 固定窗口模式")

    def _update_viewports(self):
        """设置左侧游戏区域的视口"""
        # 使用 camera_settings 中修复后的方法
        self.iso_view.camera.set_viewport_rect(0, 0, GAME_VIEW_WIDTH, self.height)

    def on_update(self, delta_time):
        if self.show_macro_map: return

        logic_vx, logic_vy = self.player_ctrl.update(self.iso_view.trans)
        
        prev_sector = self.map_mgr.middle.current_sector
        state_snapshot = self.map_mgr.update(delta_time, logic_vx, logic_vy)
        
        if self.map_mgr.middle.current_sector != prev_sector:
            self.map_dirty_flag = True

        self.player_trauma.tick(delta_time)
        if self.player_trauma.is_dead:
            self.iso_view.player_sprite.color = arcade.color.RED

        p_lx = state_snapshot['player_local'][0]
        p_ly = state_snapshot['player_local'][1]
        
        self.bones_ctrl.on_update(delta_time, p_lx, p_ly, logic_vx, logic_vy)

        self.iso_view.sync(state_snapshot, delta_time)
        
        self.iso_view.sync_walls(
            self.map_mgr.middle.micro.obstacles, 
            self.map_mgr.middle.micro.y_axis, 
            force=self.map_dirty_flag
        )
        self.map_dirty_flag = False
        
        self.frame_count += 1
        self.fps_timer += delta_time
        if self.fps_timer >= 1.0:
            self.current_fps = self.frame_count
            self.frame_count = 0
            self.fps_timer = 0
            self.ui.update_data(self)
            
        self.side_panel.update()

    def on_draw(self):
        self.clear()
        
        if self.show_macro_map:
            self.macro_ctrl.draw()
        else:
            self.iso_view.draw_world()
            
            self.iso_view.camera.use_world() 
            self.bones_ctrl.draw()
            
            self.control.place_tool.draw_preview()
            self.edit_tool.draw()
            
            self.iso_view.draw_ui(self.ui)
            
        # 绘制右侧面板 (临时切换到全屏视口)
        ctx = self.ctx
        ctx.viewport = (0, 0, self.width, self.height)
        ctx.projection_2d = (0, self.width, 0, self.height)
        
        self.side_panel.draw()

    def on_mouse_press(self, x, y, button, modifiers):
        if x > GAME_VIEW_WIDTH:
            self.side_panel.on_mouse_press(x, y, button)
            return

        if self.show_macro_map:
            self.control.on_mouse_press(x, y, button, modifiers)
            return

        self.control.on_mouse_press(x, y, button, modifiers)

    def _snap_camera_to_player(self):
        lx = self.map_mgr.global_x % 1000.0
        ly = self.map_mgr.global_y % 1000.0
        sx, sy = self.iso_view.trans.to_screen_transformed(lx, ly)
        self.iso_view.camera.world_camera.position = (sx, sy)

    def on_key_press(self, key, modifiers):
        self.side_panel.on_key_press(key)
        self.control.on_key_press(key, modifiers)

    def on_key_release(self, key, modifiers): self.control.on_key_release(key, modifiers)
    def on_mouse_scroll(self, x, y, scroll_x, scroll_y): self.control.on_mouse_scroll(x, y, scroll_x, scroll_y)
    def on_mouse_motion(self, x, y, dx, dy): 
        if x < GAME_VIEW_WIDTH:
            self.control.on_mouse_motion(x, y, dx, dy)
            
    def on_mouse_release(self, x, y, button, modifiers): self.control.on_mouse_release(x, y, button, modifiers)

if __name__ == "__main__":
    window = SnakeEngine()
    window.setup()
    arcade.run()
