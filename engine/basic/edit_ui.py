import arcade

class EditUI:
    """
    编辑器 UI 管理器 (修复属性访问)
    """
    def __init__(self, screen_width, screen_height):
        self.width = screen_width
        self.height = screen_height
        
        self.debug_text = arcade.Text("", 10, screen_height - 10, arcade.color.WHITE, 12, anchor_y="top", multiline=True, width=300)
        self.editor_text = arcade.Text("", 10, screen_height - 120, arcade.color.YELLOW, 14, anchor_y="top")
        self.trauma_text = arcade.Text("", screen_width - 10, screen_height - 10, arcade.color.GREEN, 14, anchor_x="right", anchor_y="top")
        self.help_text = arcade.Text("L: Map | Scroll: Zoom | Click: Stack | Ctrl/Shift: Place | Right: Del", screen_width/2, 20, arcade.color.LIGHT_GRAY, 14, anchor_x="center")

    def update_data(self, game):
        # [修复] 通过 assets 访问纹理
        chasing_count = sum(1 for z in game.iso_view.zombie_map.values() if z.texture == game.iso_view.assets.tex_chase)
        
        zoom_level = game.iso_view.camera.world_camera.zoom
        rot_deg = game.iso_view.trans.rotation_index * 90
        
        self.debug_text.value = (
            f"FPS: {game.current_fps}\n"
            f"Pos: ({game.map_mgr.global_x:.1f}, {game.map_mgr.global_y:.1f})\n"
            f"Sector: {game.map_mgr.middle.current_sector}\n"
            f"Zoom: {zoom_level:.2f}x\n"
            f"Rot: {rot_deg}°\n"
            f"Zombies: {len(game.iso_view.zombie_map)} (Aggro: {chasing_count})"
        )
        
        self.editor_text.value = f"EDIT LAYER: {game.y_editor.current_layer:.2f}m"
        
        ts = game.player_trauma
        self.trauma_text.color = arcade.color.GREEN if not ts.is_dead else arcade.color.RED
        self.trauma_text.value = f"HP: {int(ts.current_blood)}ml"

    def draw(self):
        self.debug_text.draw()
        self.editor_text.draw()
        self.trauma_text.draw()
        self.help_text.draw()
