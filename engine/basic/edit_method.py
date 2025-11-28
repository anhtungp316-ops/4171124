import arcade
from map.map_serializer import MapSerializer
from basic.edit_place_method import EditPlaceTool
# [新增] 导入 iso_utils
import camera.iso_utils as iso_utils

class EditLogic:
    def __init__(self, game_instance):
        self.game = game_instance
        self.place_tool = EditPlaceTool(game_instance)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.S and (modifiers & arcade.key.MOD_CTRL):
            MapSerializer.save_map(self.game.map_mgr.middle.micro, "level_01")
            return
        elif key == arcade.key.L and (modifiers & arcade.key.MOD_CTRL):
            if MapSerializer.load_map(self.game.map_mgr.middle.micro, "level_01"):
                self.game.map_dirty_flag = True
            return
        elif key == arcade.key.L:
             if not (modifiers & arcade.key.MOD_CTRL):
                self.game.macro_ctrl.toggle()
                return
        
        if self.game.show_macro_map: return

        if key == arcade.key.W: self.game.player_ctrl.input_y = 1
        elif key == arcade.key.S: self.game.player_ctrl.input_y = -1
        elif key == arcade.key.A: self.game.player_ctrl.input_x = -1
        elif key == arcade.key.D: self.game.player_ctrl.input_x = 1
        elif key == arcade.key.K: self.game.player_trauma.apply_damage('LThigh', 50, "Debug")
        elif key == arcade.key.UP: self.game.y_editor.change_layer(1)
        elif key == arcade.key.DOWN: self.game.y_editor.change_layer(-1)
        elif key == arcade.key.LEFT:
            self.game.iso_view.trans.rotate_ccw()
            self.game.map_dirty_flag = True 
            self.game._snap_camera_to_player()
        elif key == arcade.key.RIGHT:
            self.game.iso_view.trans.rotate_cw()
            self.game.map_dirty_flag = True
            self.game._snap_camera_to_player()

    def on_key_release(self, key, modifiers):
        if self.game.show_macro_map: return
        if key in (arcade.key.W, arcade.key.S): self.game.player_ctrl.input_y = 0
        if key in (arcade.key.A, arcade.key.D): self.game.player_ctrl.input_x = 0
        if key in (arcade.key.LCTRL, arcade.key.RCTRL, arcade.key.LSHIFT, arcade.key.RSHIFT):
            self.place_tool.end_drag(is_confirm=False)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.game.show_macro_map: return
        self.game.iso_view.camera.handle_scroll(scroll_y)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.game.show_macro_map: return
        
        unprojected = self.game.iso_view.camera.unproject((x, y))
        wx, wy = unprojected[0], unprojected[1]
        
        # [修复] 使用 iso_utils 而不是 IsometricView
        vis_lx, vis_ly = iso_utils.screen_pos_to_logic_pos(wx, wy)
        real_lx, real_ly = self.game.iso_view.trans._apply_rotation_inverse(vis_lx, vis_ly)
        
        import math
        GRID = 0.25
        snap_lx = math.floor(real_lx / GRID) * GRID + (GRID/2)
        snap_ly = math.floor(real_ly / GRID) * GRID + (GRID/2)
        
        self.game.edit_tool.selected_lx = snap_lx
        self.game.edit_tool.selected_ly = snap_ly
        
        sx, sy = self.game.iso_view.trans.to_screen_transformed(snap_lx, snap_ly)
        self.game.edit_tool.cursor_sprite.center_x = sx
        self.game.edit_tool.cursor_sprite.center_y = sy
        self.game.edit_tool.cursor_sprite.visible = True
        
        if self.place_tool.is_dragging:
            self.place_tool.update_drag(snap_lx, snap_ly)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.game.show_macro_map:
            if button == arcade.MOUSE_BUTTON_LEFT: self.game.macro_ctrl.handle_click(x, y)
            return

        lx = self.game.edit_tool.selected_lx
        ly = self.game.edit_tool.selected_ly
        
        is_ctrl = modifiers & arcade.key.MOD_CTRL
        is_shift = modifiers & arcade.key.MOD_SHIFT
        
        if is_ctrl or is_shift:
            mode = 'LINE' if is_ctrl else 'RECT'
            is_remove = (button == arcade.MOUSE_BUTTON_RIGHT)
            self.place_tool.start_drag(lx, ly, mode, is_remove)
            return
        
        micro = self.game.map_mgr.middle.micro
        changed = False
        if button == arcade.MOUSE_BUTTON_LEFT:
            changed = self.game.y_editor.handle_click(lx, ly, micro, is_remove=False)
        elif button == arcade.MOUSE_BUTTON_RIGHT:
            changed = self.game.y_editor.handle_click(lx, ly, micro, is_remove=True)
        
        if changed:
            self.game.map_dirty_flag = True

    def on_mouse_release(self, x, y, button, modifiers):
        if not self.place_tool.is_dragging: return
        
        tool_is_remove = self.place_tool.is_remove
        valid_release = False
        if tool_is_remove and button == arcade.MOUSE_BUTTON_RIGHT:
            valid_release = True
        elif not tool_is_remove and button == arcade.MOUSE_BUTTON_LEFT:
            valid_release = True
            
        if valid_release:
            points = self.place_tool.end_drag(is_confirm=True)
            if points:
                micro = self.game.map_mgr.middle.micro
                changed = False
                for (lx, ly) in points:
                    if self.game.y_editor.handle_click(lx, ly, micro, is_remove=tool_is_remove):
                        changed = True
                if changed:
                    self.game.map_dirty_flag = True
