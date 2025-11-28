import arcade
from player.player_sports_method import PlayerSportsMethod
from player.sports.man_bones_draw import ManBonesRenderer

# [核心] 骨骼在世界空间中的比例尺固定为 32像素/米
# 摄像机的缩放(Zoom)会自动放大/缩小这个世界，不需要我们在逻辑里乘
PIXELS_PER_METER = 32.0

class EditBonesMethod:
    """
    骨骼编辑器控制器 (世界空间修正版)
    """
    def __init__(self, game_instance):
        self.game = game_instance
        self.body = PlayerSportsMethod(self.game.map_mgr.middle.micro)
        self.renderer = ManBonesRenderer()
        self.last_projected = []

    def on_update(self, delta_time, player_lx, player_ly, logic_vx, logic_vy):
        self.body.update(delta_time, logic_vx, logic_vy, player_lx, player_ly)

    def draw(self):
        """
        渲染躯体 (在世界坐标系下绘制)
        """
        # 1. 获取玩家在世界空间的位置
        # player_sprite 已经被 IsometricView 放在了正确的世界像素坐标上
        sx = self.game.iso_view.player_sprite.center_x
        sy = self.game.iso_view.player_sprite.center_y
        
        # 2. [核心修复] 固定渲染比例
        # 不再乘以 camera.zoom！骨骼的大小是物理固定的。
        render_scale = PIXELS_PER_METER 
        
        # 3. 计算投影 (World Space Projection)
        # 计算出的 last_projected 里的坐标是 世界像素坐标
        self.last_projected = self.body.skeleton.get_projected_bones(sx, sy, scale=render_scale)
        
        # 4. 绘制
        self.renderer.draw(self.last_projected, scale=render_scale)

    def on_mouse_press(self, screen_x, screen_y, button):
        if button == arcade.MOUSE_BUTTON_LEFT:
            # [核心修复] 点击判定改为世界空间
            # 1. 将屏幕鼠标坐标 -> 世界坐标
            unprojected = self.game.iso_view.camera.unproject((screen_x, screen_y))
            world_x, world_y = unprojected[0], unprojected[1]
            
            # 2. 判定比例也固定为 32
            scale_ppm = PIXELS_PER_METER
            
            # 3. 传入世界坐标进行判定
            # 因为 last_projected 存的也是世界坐标，所以可以直接比对
            hit, msg = self.body.handle_hit(
                world_x, world_y, 
                self.last_projected, 
                scale_ppm
            )
            
            if hit:
                print(f"[Bones] {msg}")
                return True 
        return False

    def on_key_press(self, key):
        if key == arcade.key.SPACE:
            print("TEST: 断左腿 (Sever LThigh)")
            self.game.player_trauma.apply_damage('LThigh', 200, "Test Cut")
        elif key == arcade.key.K:
            print("TEST: 烂左臂 (Crush LArm)")
            self.game.player_trauma.apply_damage('LArm', 110, "Test Crush")
