import arcade

# 地块颜色配置
BLOCK_COLORS = {
    'City': arcade.color.GRAY,
    'Town': arcade.color.DIM_GRAY,
    'Hwy':  arcade.color.YELLOW,
    'Rural': arcade.color.FOREST_GREEN,
    'Sub':  arcade.color.OLIVE,
    'Lake': arcade.color.OCEAN_BOAT_BLUE
}

class MacroMapHandler:
    """
    大地图控制器 (高性能文本渲染版 - 修复)
    """
    def __init__(self, game_instance):
        self.game = game_instance
        self.layout = {
            'start_x': 0, 'start_y': 0, 'block_size': 0
        }
        
        # 预先创建 8x8=64 个 Text 对象池
        self.grid_texts = []
        for _ in range(64):
            # [修复] start_x/start_y -> x/y
            t = arcade.Text(
                text="", 
                x=0, y=0, 
                color=arcade.color.WHITE, 
                font_size=10, 
                anchor_x="center", anchor_y="center",
                multiline=True, width=100
            )
            self.grid_texts.append(t)
            
        # 预创建标题对象
        # [修复] start_x/start_y -> x/y
        self.title_text = arcade.Text(
            text="MACRO MAP (Click to Teleport)", 
            x=0, y=0, 
            color=arcade.color.WHITE, 
            font_size=20, 
            anchor_x="center"
        )

    def toggle(self):
        """切换开关"""
        self.game.show_macro_map = not self.game.show_macro_map

    def draw(self):
        """绘制 8x8 宏观地图"""
        self.game.iso_view.camera.use_ui()
        
        screen_w = self.game.width
        screen_h = self.game.height
        
        # 绘制背景
        arcade.draw_polygon_filled([
            (0, 0), (screen_w, 0), (screen_w, screen_h), (0, screen_h)
        ], (0, 0, 0, 200))
        
        # 计算布局
        margin = 50
        map_size = min(screen_w, screen_h) - margin * 2
        block_size = map_size / 8
        start_x = (screen_w - map_size) / 2
        start_y = (screen_h - map_size) / 2
        
        self.layout = {'start_x': start_x, 'start_y': start_y, 'block_size': block_size}
        
        grid = self.game.map_mgr.macro.grid
        
        # 遍历绘制
        text_idx = 0
        for r in range(8):
            for c in range(8):
                block = grid[r][c]
                color = BLOCK_COLORS.get(block.b_type, arcade.color.WHITE)
                
                # 计算位置
                cx = start_x + c * block_size + block_size/2
                cy = start_y + r * block_size + block_size/2
                
                # 绘制方块
                half = (block_size - 2) / 2
                l, r_x = cx - half, cx + half
                b, t = cy - half, cy + half
                arcade.draw_polygon_filled([(l, b), (r_x, b), (r_x, t), (l, t)], color)
                
                # [优化] 复用 Text 对象
                text_obj = self.grid_texts[text_idx]
                text_obj.text = f"{block.b_type}\nZs:{int(block.current_zombies)}"
                # Arcade 3.0 中 Text 对象更新位置直接赋值 x, y 属性
                text_obj.x = cx
                text_obj.y = cy
                text_obj.draw()
                
                text_idx += 1

        # 绘制玩家红点
        px = (self.game.map_mgr.global_x / 8000.0) * map_size + start_x
        py = (self.game.map_mgr.global_y / 8000.0) * map_size + start_y
        arcade.draw_circle_filled(px, py, 5, arcade.color.RED)
        
        # [优化] 绘制标题
        self.title_text.x = screen_w / 2
        self.title_text.y = screen_h - 30
        self.title_text.draw()

    def handle_click(self, mouse_x, mouse_y):
        """处理点击传送"""
        start_x = self.layout['start_x']
        start_y = self.layout['start_y']
        block_size = self.layout['block_size']
        
        if block_size == 0: return
        
        c = int((mouse_x - start_x) / block_size)
        r = int((mouse_y - start_y) / block_size)
        
        if 0 <= r < 8 and 0 <= c < 8:
            print(f"[Teleport] Jumping to Sector ({r}, {c})...")
            target_gx = c * 1000.0 + 500.0
            target_gy = r * 1000.0 + 500.0
            
            self.game.map_mgr.global_x = target_gx
            self.game.map_mgr.global_y = target_gy
            self.game.show_macro_map = False
            self.game._snap_camera_to_player()
